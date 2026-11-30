#!/usr/bin/env python3
"""auto_research.py — no-ask auto-direction & autonomous loop engine.

Cycle: LEARN -> GAPS -> CANDIDATES -> DECIDE -> FANOUT -> EXECUTE -> ADJUDICATE -> TRACE -> CONVERGE.
Never asks the user. Missing information resolves via the assumption protocol; empty viable
candidate sets park with an event (exit 3); budget caps (90% switch / breach) and consecutive
no-progress trigger a machine stop + handoff summary (exit 4).

Subcommands (run with python -I from the suite root):
  candidates   --task T --acceptance A.json [--trace ...] [--probes P.json] [--precedent]
               [--learned L.json] [--deadends D.md] [--quarantine DIR] [--plateau]
               [--format text|json] [--out C.json]
  decide       --candidates C.json [--max-cost N] [--fanout K] [--format text|json] [--out D.json]
  log-decision --round-log R.jsonl --decision D.json
  learn        --task T [--trace ...] [--format text|json] [--out L.json]
  fanout       --decision D.json --lanes K [--format text|json] [--out F.json]
  adjudicate   --fanout F.json --results R.json [--format text|json] [--out A.json]
  converge     --task T [--acceptance A.json] [--trace ...] [--round-log R.jsonl]
               [--window K] [--format text|json]
  run          --task T --acceptance A.json [--trace ...] [--round-log R.jsonl]
               [--rounds N] [--lanes K] [--window K] [--max-cost N] [--probes P.json]
               [--budget LEDGER.json] [--no-progress-limit N] [--handoff H.md]
               [--escalate Q.jsonl] [--deadends D.md] [--quarantine DIR]
               [--parallel] [--plateau] [--execute CMD] [--format text|json]

Exit codes:
  decide: 0=chosen, 3=parked, 2=error
  run:    0=converged or rounds exhausted (dry/partial), 3=parked, 4=budget/no-progress stop, 2=error
  others: 0=ok, 1=refused, 2=error (a file or option that cannot be read exactly)

Safety notes:
- --execute runs the given command with the caller's permissions; there is no sandbox.
- A hook must report a structured result: a JSON object in plan["result_file"] or, if that
  file does not exist, as its whole output or the last line of its output. It needs "status"
  (success|partial|failure), and success and partial also need text in "evidence". Anything
  else is a failure, and so is any nonzero exit code, whatever status the hook reports.
- Only a scope that reaches DONE-SUCCESS for the first time in the run counts as progress.
  States come from guard_lib.scope_states, so a success whose inputs changed is STALE (open).
- Candidates that hit stop-loss are dropped, including probes whose id or target is the stopped
  scope. This is checked against the trace even without --learned. To allow one, set
  "stop_loss_override" in that scope's acceptance item to a reason of at least 10 characters.
  A target reworded as new text is a new route here; use --deadends to look for those.
- With --budget, each round is charged as soon as its hooks end, before anything else can
  fail. Usage counts even if the rest of the report is refused. A ledger or usage amount that
  is not a finite, non-negative number stops the run (exit 4). A missing or null amount counts
  as 0, and so does usage that cannot be known: no readable report, or a hook that timed out.
- A damaged trace record stops every command (exit 2). If `run` stops on an error, it tries
  both to record a run_error in the round log and to write the handoff file; if one of them
  cannot be written, the error message says so.
- WIN, DONE-SUCCESS and "converged" are based on self-reported results. They are not audits,
  and they never replace an independent review.
"""
import concurrent.futures
import hashlib
import importlib.util
import json
import locale
import math
import os
import shlex
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_TRACE = "verification/proof_traces.jsonl"
FAIL_PENALTY = 2
SKIP_RETRY_VALUE = 2
OPTIONS = {
    "candidates": {"task", "acceptance", "trace", "probes", "learned", "deadends", "quarantine", "format", "out"},
    "decide": {"candidates", "max-cost", "fanout", "format", "out"},
    "log-decision": {"round-log", "decision", "format"},
    "learn": {"task", "trace", "format", "out"},
    "fanout": {"decision", "lanes", "format", "out"},
    "adjudicate": {"fanout", "results", "format", "out"},
    "converge": {"task", "acceptance", "trace", "round-log", "window", "format"},
    "run": {"task", "acceptance", "trace", "round-log", "rounds", "lanes", "window", "max-cost", "probes", "budget",
            "no-progress-limit", "handoff", "escalate", "deadends", "quarantine", "execute", "format"},
}
FLAGS = {"candidates": {"precedent", "plateau"}, "run": {"parallel", "plateau"}}
STOPWORDS = {
    "the", "a", "an", "of", "to", "in", "for", "and", "or", "with", "via", "by", "on", "is",
    "are", "that", "this", "from", "failed", "failure", "attempt", "route", "conjecture",
}


def _load(name: str):
    """Load a sibling module by path: `python -I` keeps scripts/ off sys.path."""
    spec = importlib.util.spec_from_file_location(name, Path(__file__).resolve().with_name(name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


guard = _load("guard_lib")


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def err(msg: str) -> int:
    print(f"[auto-research] {msg}")
    return 1


def load_json(path_str: str, what: str):
    return guard.read_json(path_str, f"{what} file")


def load_items(path_str: str, what: str, key: str) -> list:
    """A list of objects with text ids, either bare or under `key`."""
    data = load_json(path_str, what)
    items = data.get(key, []) if isinstance(data, dict) else data
    if not isinstance(items, list) or not all(
            isinstance(x, dict) and guard.clean(x.get("id")) and isinstance(x.get("deps", []), list)
            and all(guard.clean(d) for d in x.get("deps", []))
            and all(guard.is_amount(x.get(k, 1)) for k in ("value", "cost"))
            and isinstance(x.get("target", ""), str) for x in items):
        raise guard.GuardError(f"the {what} file needs a list of objects with a text 'id'; 'deps' must be a list "
                               "of ids, 'target' must be text, and 'value' and 'cost' must be non-negative numbers")
    return items


def save_json(path_str: str, payload: dict) -> None:
    p = Path(path_str)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
                 errors="backslashreplace")


def append_jsonl(path_str: str, rec: dict) -> None:
    guard.append_records(Path(path_str), [rec], path_str)


def scope_stats(task: str, recs: list) -> dict:
    """Chronological scope -> {state, fails, successes, partials, lessons, evidence, same_cause_streak}."""
    stats: dict = {}
    for r in recs:
        ev, s = r["event"], r["scope"]
        if r["task"] != task or ev == "trace_audit":
            continue
        st = stats.setdefault(s, {
            "started": False, "fails": 0, "successes": 0, "partials": 0,
            "lessons": [], "evidence": [], "skipped": None,
            "latest_event": "", "latest_outcome": "", "same_cause_streak": 0,
        })
        st["latest_event"] = ev
        if ev == "trace_start":
            st["started"] = True
            st["latest_outcome"] = ""
        elif ev == "trace_done":
            o = r.get("outcome", "")
            st["latest_outcome"] = o
            if o == "success":
                st["successes"] += 1
                st["same_cause_streak"] = 0
            elif o == "partial":
                st["partials"] += 1
                st["same_cause_streak"] = 0
            elif o == "failure":
                st["fails"] += 1
                lesson = str(r.get("lesson", "")).strip()
                prev = st["lessons"][-1] if st["lessons"] else ""
                if lesson and prev and _text_similarity(lesson, prev) >= 0.45:
                    st["same_cause_streak"] += 1
                else:
                    st["same_cause_streak"] = 1
            if r.get("lesson"):
                st["lessons"].append(r["lesson"])
            if r.get("evidence"):
                st["evidence"].append(r["evidence"])
        elif ev == "trace_skip":
            st["skipped"] = r.get("reason", "")
            st["latest_outcome"] = "skipped"
        elif ev == "trace_invalidate":
            st["latest_outcome"] = "invalidated"
            st["fails"] += 1
            if r.get("reason"):
                st["lessons"].append(f"invalidated: {r['reason']}")
    shared = guard.scope_states(task, recs)
    return {s: {**st, "state": shared[s]["state"]} for s, st in stats.items()}


def scope_success(task: str, recs: list) -> tuple[set, dict]:
    stats = scope_stats(task, recs)
    ok = {s for s, st in stats.items() if st["state"] == "DONE-SUCCESS"}
    return ok, {s: st["state"] for s, st in stats.items()}


def _text_similarity(a: str, b: str) -> float:
    return guard.overlap(a, b, STOPWORDS)


def _novelty_reject(text: str, corpus: list, gate, threshold: float = 0.60) -> tuple[bool, float, str]:
    sim, src = gate.closest_entry(text, corpus)
    return sim >= threshold, round(sim, 3), src


def learned_adjustment(scope: str, st: dict) -> tuple[int, str, bool]:
    """Learned value delta from trace history. Returns (delta, reason, stop_loss_triggered)."""
    fails = st.get("fails", 0)
    streak = st.get("same_cause_streak", 0)
    if fails >= 3 or streak >= 2:
        penalty = -FAIL_PENALTY - max(0, fails - 3)
        return penalty, f"{fails} failure(s) (same_cause_streak={streak}): stop-loss switch pattern/route", True
    if fails in (1, 2):
        return -1, f"{fails} recorded failure(s): retry at lower priority with lesson applied", False
    if st.get("partials", 0):
        return 0, "partial progress recorded: continue with recorded lesson", False
    return 0, "", False


def compute_learned(task: str, recs: list) -> dict:
    """What the trace says about each scope: value changes, stop-loss and plateau."""
    learned = {}
    stop_losses = total_fails = total_ok = 0
    for s, st in scope_stats(task, recs).items():
        delta, reason, stop_loss = learned_adjustment(s, st)
        stop_losses += stop_loss
        total_fails += st["fails"]
        total_ok += st["state"] == "DONE-SUCCESS"
        learned[s] = {
            "state": st["state"], "fails": st["fails"],
            "same_cause_streak": st["same_cause_streak"],
            "successes": st["successes"], "partials": st["partials"],
            "delta": delta, "stop_loss_triggered": stop_loss,
            "reason": reason or "no adjustment",
            "last_lesson": st["lessons"][-1] if st["lessons"] else "",
        }
    plateau = stop_losses > 0 or (total_fails >= 2 and total_ok == 0)
    return {"task": task, "plateau_detected": plateau, "learned": learned}


def cmd_learn(kv: dict) -> int:
    task = kv.get("task", "")
    if not task:
        return err("learn requires --task T.")
    payload = compute_learned(task, guard.load_trace(kv.get("trace", DEFAULT_TRACE)))
    plateau, learned = payload["plateau_detected"], payload["learned"]
    if kv.get("out"):
        save_json(kv["out"], payload)
    if kv.get("format") == "json":
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"[auto-research] learned adjustments for task '{task}' (plateau={plateau}):")
        for s in sorted(learned):
            l = learned[s]
            sl = " [STOP-LOSS]" if l["stop_loss_triggered"] else ""
            print(f"  {l['state']:13} {s}: delta={l['delta']:+d}{sl} — {l['reason']}")
    return 0


def apply_learned(base_value: int, scope: str, learned: dict) -> tuple[int, str]:
    adj = learned.get(scope, {})
    return max(1, base_value + adj.get("delta", 0)), adj.get("reason", "")


def cmd_candidates(kv: dict) -> int:
    task = kv.get("task", "")
    if not task:
        return err("candidates requires --task T.")
    if not kv.get("acceptance"):
        return err("candidates requires --acceptance A.json.")
    items = load_items(kv["acceptance"], "acceptance", "items")
    recs = guard.load_trace(kv.get("trace", DEFAULT_TRACE))
    ok, state = scope_success(task, recs)
    stats = scope_stats(task, recs)
    precedent = bool(kv.get("precedent"))
    learned_doc = guard.read_object(kv["learned"], "learned file") if kv.get("learned") else {}
    learned = learned_doc.get("learned", {})
    if not isinstance(learned, dict) or not all(
            isinstance(x, dict) and type(x.get("delta", 0)) is int and isinstance(x.get("reason", ""), str)
            for x in learned.values()):
        raise guard.GuardError("the learned file is invalid; make it again with `learn`")
    # The trace always counts, so a missing or old --learned file cannot turn stop-loss off.
    overrides = {guard.text_key(it["id"]): guard.clean(it.get("stop_loss_override")) for it in items}
    stopped = {guard.text_key(s) for source in (learned, compute_learned(task, recs)["learned"])
               for s, x in source.items() if x.get("stop_loss_triggered")}

    def is_stopped(*names: str) -> bool:
        keys = {guard.text_key(n) for n in names} & stopped
        return any(len(overrides.get(k, "")) < 10 for k in keys)

    plateau = bool(kv.get("plateau")) or bool(learned_doc.get("plateau_detected"))
    deadends_path = kv.get("deadends", "")
    quarantine_dir = kv.get("quarantine", "")

    gate, corpus = None, []
    if deadends_path or quarantine_dir:
        gate = _load("adjudicate_gate")
        corpus = gate.collect_corpus(deadends_path, quarantine_dir)

    cands = []
    filtered = []
    acceptance_ids: set[str] = set()
    for it in items:
        iid = it.get("id", "?")
        acceptance_ids.add(iid)
        if iid in ok:
            continue
        base_v = it.get("value", 4)
        cost = it.get("cost", 1)
        deps = it.get("deps", [])
        cur = state.get(iid)
        if cur in ("FAILED", "PARTIAL", "UNFINISHED", "STALE"):
            kind = "retry-failed"
        elif cur == "SKIPPED":
            kind = "attempt-skipped"
        else:
            kind = "next-acceptance"
        value, why = apply_learned(base_v if cur != "FAILED" else max(1, base_v - 1), iid, learned)
        rationale = it.get("tier", it.get("detail", "acceptance item"))
        if why and why != "no adjustment":
            rationale += f" [learned: {why}]"
        override = overrides[guard.text_key(iid)]
        if guard.text_key(iid) in stopped and len(override) >= 10:
            rationale += f" [stop-loss override: {override}]"
        cand = {
            "id": iid, "kind": kind, "target": iid,
            "value": value, "cost": cost, "deps": deps,
            "deps_met": all(d in ok for d in deps),
            "stop_loss_switch": is_stopped(iid), "rationale": rationale,
        }
        if it.get("pattern_id"):
            cand["pattern_id"] = it["pattern_id"]
        cands.append(cand)

    for s, st in stats.items():
        if st["state"] == "SKIPPED" and s not in acceptance_ids:
            value, why = apply_learned(SKIP_RETRY_VALUE, s, learned)
            rationale = "previously skipped scope"
            if why and why != "no adjustment":
                rationale += f" [learned: {why}]"
            cands.append({"id": f"retry-skipped:{s}", "kind": "attempt-skipped",
                          "target": s, "value": value, "cost": 1, "deps": [],
                          "deps_met": True, "stop_loss_switch": is_stopped(s),
                          "rationale": rationale})

    if kv.get("probes"):
        for p in load_items(kv["probes"], "probes", "probes"):
            bold = bool(p.get("bold"))
            pid = p.get("id", "?")
            probe_text = f"{p.get('target', pid)} {p.get('rationale', '')}"
            if gate is not None:
                # Check the route on its own too, so a long rationale cannot hide a repeat.
                checks = [_novelty_reject(t, corpus, gate) for t in (p.get("target", pid), probe_text)]
                dup, sim, src = max(checks, key=lambda c: c[1])
                if dup:
                    filtered.append({"id": pid, "similarity": sim, "closest_source": src})
                    continue
            default_val = 2 if (precedent and bold) else (1 if bold else 2)
            if bold and plateau:
                default_val = max(default_val, 4)
            value, why = apply_learned(p.get("value", default_val), pid, learned)
            if bold and plateau:
                value = max(value, 4)
            rationale = p.get("rationale", "agent-proposed probe")
            if bold and plateau:
                rationale += " [plateau-boosted bold lane]"
            if why and why != "no adjustment":
                rationale += f" [learned: {why}]"
            cands.append({
                "id": pid, "kind": "bold-probe" if bold else "agent-probe",
                "target": p.get("target", pid), "value": value,
                "cost": p.get("cost", 1), "deps": p.get("deps", []),
                "deps_met": all(d in ok for d in p.get("deps", [])),
                "bold": bold, "stop_loss_switch": is_stopped(pid, p.get("target", pid)), "rationale": rationale,
            })

    payload = {"task": task, "plateau_detected": plateau, "candidates": cands, "filtered": filtered}
    if kv.get("out"):
        save_json(kv["out"], payload)
    if kv.get("format") == "json":
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"[auto-research] {len(cands)} candidate direction(s) for task '{task}' (plateau={plateau}):")
        for c in sorted(cands, key=rank_key):
            flag = "" if c["deps_met"] else " [DEPS-UNMET]"
            sl = " [STOP-LOSS-SWITCH]" if c.get("stop_loss_switch") else ""
            print(f"  value={c['value']} cost={c['cost']} {c['kind']:16} "
                  f"{c['id']}{flag}{sl} — {c['rationale']}")
        for x in filtered:
            print(f"  filtered as a near-duplicate: {x['id']} "
                  f"(similarity={x['similarity']}, closest={x['closest_source']})")
    return 0


def rank_key(c: dict):
    return (-c.get("value", 0), c.get("cost", 1), c.get("id", ""))


def cmd_decide(kv: dict) -> int:
    if not kv.get("candidates"):
        return err("decide requires --candidates candidates.json.")
    data = guard.read_object(kv["candidates"], "candidates file")
    task = data.get("task", "?")
    cands = load_items(kv["candidates"], "candidates", "candidates")
    max_cost = guard.number(kv, "max-cost", None, float)
    fanout = guard.number(kv, "fanout", 1)

    eliminated, viable = [], []
    for c in cands:
        if not c.get("deps_met", True):
            eliminated.append({"id": c["id"], "reason": "unmet dependencies"})
        elif c.get("stop_loss_switch"):
            eliminated.append({"id": c["id"], "reason": "stop-loss: switch route, or record stop_loss_override"})
        elif max_cost is not None and c.get("cost", 1) > max_cost:
            eliminated.append({"id": c["id"],
                               "reason": f"cost {c['cost']} over max-cost {kv['max-cost']}"})
        else:
            viable.append(c)
    viable.sort(key=rank_key)

    if not viable:
        record = {"ts": now(), "task": task, "chosen": None, "lanes": [],
                  "eliminated": eliminated, "park": True}
        if kv.get("out"):
            save_json(kv["out"], record)
        if kv.get("format") == "json":
            print(json.dumps(record, ensure_ascii=False, indent=2))
        else:
            print(f"[auto-research] PARK task '{task}': no viable candidate "
                  f"({len(eliminated)} eliminated). Write the lesson + event, take the next entry.")
            for e in eliminated:
                print(f"  out: {e['id']} — {e['reason']}")
        return 3

    lanes = viable[:max(1, fanout)]
    rest = viable[max(1, fanout):]
    for c in rest:
        eliminated.append({"id": c["id"],
                           "reason": f"ranked below lane cutoff ({lanes[-1]['id']}) "
                                     f"(value {c.get('value')} vs {lanes[-1].get('value')})"})
    record = {"ts": now(), "task": task, "chosen": lanes[0], "lanes": lanes,
              "eliminated": eliminated, "park": False}
    if kv.get("out"):
        save_json(kv["out"], record)
    if kv.get("format") == "json":
        print(json.dumps(record, ensure_ascii=False, indent=2))
    else:
        names = ", ".join(f"{c['kind']} {c['id']}" for c in lanes)
        print(f"[auto-research] DECIDED task '{task}': {len(lanes)} lane(s): {names}.")
        print(f"  rationale: {lanes[0].get('rationale', '')}")
        for e in eliminated:
            print(f"  out: {e['id']} — {e['reason']}")
    return 0


def cmd_log_decision(kv: dict) -> int:
    if not kv.get("round-log") or not kv.get("decision"):
        return err("log-decision requires --round-log R.jsonl --decision decision.json.")
    decision = guard.read_object(kv["decision"], "decision file")
    if "chosen" not in decision and not decision.get("park"):
        return err("decision file carries no chosen direction and no park flag.")
    rec = {"ts": now(), "type": "auto_direction_decision", **decision}
    append_jsonl(kv["round-log"], rec)
    if kv.get("format") != "json":
        print(f"[auto-research] OK: decision logged to {kv['round-log']}.")
    return 0


def cmd_fanout(kv: dict) -> int:
    if not kv.get("decision"):
        return err("fanout requires --decision decision.json.")
    lanes_n = guard.number(kv, "lanes", 3)
    decision = guard.read_object(kv["decision"], "decision file")
    lanes = decision.get("lanes") or ([decision["chosen"]] if decision.get("chosen") else [])
    if not isinstance(lanes, list) or not all(isinstance(c, dict) and guard.clean(c.get("id")) for c in lanes):
        raise guard.GuardError("the decision's lanes must be a list of objects with a text 'id'")
    lanes = lanes[:max(1, lanes_n)]
    if not lanes:
        return err("decision carries no lanes (parked?). Nothing to fan out.")
    payload = {"ts": now(), "task": decision.get("task", "?"), "lanes": [
        {"lane": i + 1, "candidate": c} for i, c in enumerate(lanes)]}
    if kv.get("out"):
        save_json(kv["out"], payload)
    if kv.get("format") == "json":
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"[auto-research] fanned out to {len(payload['lanes'])} lane(s):")
        for lane in payload["lanes"]:
            c = lane["candidate"]
            print(f"  lane {lane['lane']}: {c.get('kind', '')} {c['id']} "
                  f"(value={c.get('value')} cost={c.get('cost')})")
    return 0


def cmd_adjudicate(kv: dict) -> int:
    if not kv.get("fanout") or not kv.get("results"):
        return err("adjudicate requires --fanout F.json --results R.json.")
    fanout = guard.read_object(kv["fanout"], "fanout file")
    results = load_json(kv["results"], "results")
    lanes = fanout.get("lanes", [])
    outs = results.get("results", []) if isinstance(results, dict) else results
    for what, rows in (("lane", lanes), ("result", outs)):
        if not isinstance(rows, list) or not all(isinstance(r, dict) and type(r.get("lane")) is int for r in rows):
            raise guard.GuardError(f"each {what} must be an object with a whole-number 'lane'")
        if len({r["lane"] for r in rows}) != len(rows):
            raise guard.GuardError(f"more than one {what} has the same 'lane' number")
    if not all(isinstance(lane.get("candidate", {}), dict) for lane in lanes):
        raise guard.GuardError("each lane's 'candidate' must be an object")
    by_lane = {r["lane"]: r for r in outs}

    scored = []
    for lane in lanes:
        n = lane.get("lane")
        r = by_lane.get(n, {})
        status = r.get("status", "missing")
        evidence = guard.clean(r.get("evidence"))
        if status == "success" and evidence:
            score, verdict = 3, "WIN"
        elif status == "partial" and evidence:
            score, verdict = 2, "CONTINUE"
        elif status == "failure":
            score, verdict = 1, "LOSE"
        else:
            score, verdict = 0, "DISCARD"
        scored.append({"lane": n, "candidate": lane.get("candidate", {}),
                       "status": status, "evidence": evidence, "score": score,
                       "verdict": verdict,
                       "lesson": r.get("lesson", "")})
    scored.sort(key=lambda s: (-s["score"], s["lane"]))
    winner = next((s for s in scored if s["verdict"] == "WIN"), None)
    if winner is None:
        winner = next((s for s in scored if s["verdict"] == "CONTINUE"), None)
    payload = {"ts": now(), "task": fanout.get("task", "?"), "lanes": scored,
               "winner": winner["lane"] if winner else None,
               "action": "adopt-winner" if winner and winner["verdict"] == "WIN"
                         else ("continue-partial" if winner else "abandon-all-with-lessons")}
    if kv.get("out"):
        save_json(kv["out"], payload)
    if kv.get("format") == "json":
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        for s in scored:
            c = s["candidate"]
            print(f"  lane {s['lane']}: {s['verdict']} ({s['status']}) "
                  f"{c.get('kind', '')} {c.get('id', '')}")
        print(f"[auto-research] adjudicated: {payload['action']}"
              + (f" (lane {payload['winner']})" if payload["winner"] else ""))
    return 0


def progress_hash(task: str, trace_path: Path) -> str:
    """Hash of the scopes that are DONE-SUCCESS; failures, skips and retries do not change it."""
    ok, _ = scope_success(task, guard.load_trace(trace_path))
    return hashlib.sha256("|".join(sorted(ok)).encode("utf-8")).hexdigest()[:16]


def windowed_recs(recs: list, task: str, window: int) -> list:
    """Only events from the last `window` distinct rounds."""
    # Order rounds by first appearance: as strings, "10" would sort before "2".
    rounds = list(dict.fromkeys(r.get("round", "-") for r in recs
                                if r.get("task") == task and r.get("event") == "trace_done"))
    if not rounds or window <= 0:
        return [r for r in recs if r.get("task") == task]
    keep = set(rounds[-window:])
    return [r for r in recs if r.get("task") == task and r.get("round", "-") in keep]


def evaluate_convergence(task: str, trace_path: Path, window: int, acc_path: str = "") -> dict:
    recs = guard.load_trace(trace_path)
    full_stats = scope_stats(task, recs)
    in_window = {r["scope"] for r in windowed_recs(recs, task, window)}
    successes = sum(1 for st in full_stats.values() if st["state"] == "DONE-SUCCESS")
    open_gaps = sum(1 for st in full_stats.values()
                    if st["state"] != "DONE-SUCCESS")
    never_started = 0
    acc_total = 0
    if acc_path:
        items = load_items(acc_path, "acceptance", "items")
        acc_total = len(items)
        for it in items:
            iid = it.get("id", "?")
            if iid not in full_stats:
                never_started += 1
    h = progress_hash(task, trace_path)
    converged = False
    if acc_path:
        if acc_total > 0 and never_started == 0 and open_gaps == 0 and successes > 0:
            # Verify every acceptance item actually reached DONE-SUCCESS.
            if all(full_stats.get(it.get("id", "?"), {}).get("state") == "DONE-SUCCESS" for it in items):
                converged = True
                reason = f"all {acc_total} acceptance item(s) DONE-SUCCESS with 0 open gaps"
            else:
                reason = f"{successes}/{acc_total} acceptance item(s) done, open_gaps={open_gaps}, never_started={never_started}"
        else:
            reason = (f"not converged: {successes} done, {open_gaps} open gap(s), "
                      f"{never_started} never-started (acceptance={acc_total}, progress={h})")
    else:
        win_ok = sum(1 for s, st in full_stats.items() if s in in_window and st["state"] == "DONE-SUCCESS")
        if open_gaps == 0 and successes > 0 and win_ok > 0:
            converged = True
            reason = f"no open gaps with {successes} success(es) on record: contract progress, move on"
        elif not full_stats:
            reason = "no traces yet: start execution before checking convergence"
        else:
            reason = f"{successes} success(es), {open_gaps} open gap(s): keep going (progress={h})"
    return {
        "task": task, "successes": successes, "open_gaps": open_gaps,
        "never_started": never_started, "acceptance_total": acc_total,
        "progress_hash": h, "converged": converged, "reason": reason, "window": window,
    }


def cmd_converge(kv: dict) -> int:
    task = kv.get("task", "")
    if not task:
        return err("converge requires --task T.")
    window = guard.number(kv, "window", 3)
    trace_path = Path(kv.get("trace", DEFAULT_TRACE))
    payload = evaluate_convergence(task, trace_path, window, kv.get("acceptance", ""))
    if kv.get("format") == "json":
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"[auto-research] converge task '{task}': successes={payload['successes']} "
              f"open_gaps={payload['open_gaps']} never_started={payload['never_started']} progress={payload['progress_hash']}")
        print(f"  → {'CONVERGED: ' + payload['reason'] if payload['converged'] else payload['reason']}")
    return 0


def _split_cmd(cmd: str) -> list[str]:
    parts = shlex.split(cmd, posix=(os.name != "nt"))
    if os.name == "nt":
        cleaned = []
        for p in parts:
            if len(p) >= 2 and ((p[0] == '"' and p[-1] == '"') or (p[0] == "'" and p[-1] == "'")):
                cleaned.append(p[1:-1])
            else:
                cleaned.append(p)
        return cleaned
    return parts


def _parse_hook_output(stdout: bytes, stderr: bytes, rc: int, res_file: Path) -> dict:
    """A valid structured result, or a failure. A nonzero exit code is always a failure.

    Usage is kept even if the rest of the report is refused, so it is always charged.
    """
    tail = stderr.decode("utf-8", "replace").strip().split("\n")[-1][:300]
    res: dict = {}
    try:
        res = _read_report(stdout, res_file)
        _check_report(res)
    except guard.GuardError as exc:
        reason = f"execute hook exited with code {rc}" if rc else f"the hook gave no valid result: {exc}"
        return {"status": "failure", "evidence": tail or f"exit_code={rc}", "lesson": reason,
                **{k: res[k] for k in ("tokens", "cost") if k in res}}
    if rc != 0 and res["status"] != "failure":
        res = {**res, "reported_status": res["status"], "status": "failure",
               "lesson": f"execute hook exited with code {rc} but reported '{res['status']}'"}
    return res


def _decode_output(data: bytes) -> str:
    """UTF-8 or the system's own encoding (on Windows, programs often use that)."""
    for encoding in ("utf-8", locale.getpreferredencoding(False)):
        try:
            return data.decode(encoding)
        except (UnicodeDecodeError, LookupError):
            continue
    raise guard.GuardError("its output is not valid text")


def _read_report(stdout: bytes, res_file: Path) -> dict:
    """The JSON object in the result file if there is one, else in the whole output or its last line."""
    if os.path.lexists(res_file):
        return guard.read_object(res_file, "its result file")
    text = _decode_output(stdout).strip()
    try:
        res = guard.parse_json(text, "its output")
    except guard.GuardError:
        res = guard.parse_json(text.split("\n")[-1], "the last line of its output")
    if not isinstance(res, dict):
        raise guard.GuardError("its output must be a JSON object")
    return res


def _check_report(res: dict) -> None:
    if res.get("status") not in guard.OUTCOMES:
        raise guard.GuardError(f"'status' must be one of {'|'.join(guard.OUTCOMES)}")
    if res["status"] != "failure" and not guard.clean(res.get("evidence")):
        raise guard.GuardError(f"status '{res['status']}' needs text in 'evidence'")
    if not all(isinstance(res.get(k, ""), str) for k in ("evidence", "lesson")):
        raise guard.GuardError("'evidence' and 'lesson' must be text")


def run_execute_hook(execute_cmd: str, plan: dict, tmp_dir: Path) -> dict:
    with tempfile.NamedTemporaryFile("w", suffix=".json", dir=str(tmp_dir), delete=False,
                                     encoding="utf-8") as f:
        res_file = Path(f.name + ".result")
        plan["result_file"] = str(res_file)
        json.dump(plan, f, ensure_ascii=False)
        plan_path = f.name
    try:
        proc = subprocess.run(_split_cmd(execute_cmd) + [plan_path], capture_output=True, timeout=3600)
        parsed = _parse_hook_output(proc.stdout, proc.stderr, proc.returncode, res_file)
        parsed["exit_code"] = proc.returncode
        return parsed
    except subprocess.TimeoutExpired:
        return {"status": "failure", "evidence": "timeout after 3600s",
                "lesson": "execute hook timed out after 3600s", "exit_code": 124}
    except (OSError, ValueError) as exc:
        return {"status": "failure", "evidence": f"hook did not start: {exc}",
                "lesson": f"execute hook could not be started: {exc}", "exit_code": 127}
    finally:
        for p in (Path(plan_path), res_file):
            try:
                p.unlink()
            except OSError:
                pass


def budget_stop(ledger_path: Path) -> tuple[str, list[str]]:
    """(stop label, caps concerned), or ("", []) if the run may continue."""
    state, keys = guard.budget_state(guard.load_ledger(ledger_path))
    return {"hot": "budget_90pct_switch", "breached": "budget_cap_breached"}.get(state, ""), keys


def charge_usage(ledger_path: Path, elapsed: float, results: list) -> tuple[str, list[str]]:
    """Charge one round. Invalid or overflowing usage is left out of the ledger and stops the run."""
    amounts, bad = {"rounds": 1, "seconds": elapsed}, []
    for key in ("tokens", "cost"):
        values = [0 if r.get(key) is None else r[key] for r in results]
        try:
            total = math.fsum(values) if all(guard.is_amount(v) for v in values) else None
        except OverflowError:
            total = None
        if guard.is_amount(total):
            amounts[key] = total
        else:
            bad.append(key)
    guard.charge_ledger(ledger_path, amounts)
    return ("budget_invalid_usage", bad) if bad else budget_stop(ledger_path)


def write_handoff(path: str, task: str, rnd: int, reason: str, trace_path: Path,
                  conv: dict, extra_note: str = "") -> None:
    if not path:
        return
    stats = scope_stats(task, guard.load_trace(trace_path))
    lines = [
        f"## Duty handoff summary round-{rnd} ({now()[:10]})",
        f"- Task: `{task}`",
        f"- Stop / exit trigger: {reason}",
        f"- Progress hash: `{conv.get('progress_hash', '')}` "
        f"(success={conv.get('successes', 0)}, open_gaps={conv.get('open_gaps', 0)}, "
        f"never_started={conv.get('never_started', 0)})",
        "- Scopes traced:",
    ]
    for s in sorted(stats):
        st = stats[s]
        lesson = f" — lesson: {st['lessons'][-1]}" if st["lessons"] else ""
        lines.append(f"  - `{s}`: `{st['state']}` (fails={st['fails']}){lesson}")
    if extra_note:
        lines.append(f"- Notes: {extra_note}")
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("\n".join(lines) + "\n", encoding="utf-8", errors="backslashreplace")


def _record_escalation(queue_path: str, source: str, outcome: str, dissent: str) -> None:
    if not queue_path:
        return
    raw = f"{now()}|{source}|{outcome}".encode("utf-8")
    entry = {
        "ts": now(),
        "entry_id": "eq-" + hashlib.sha256(raw).hexdigest()[:12],
        "tier": "normal",
        "source": source,
        "decision": {"mechanism": "conservative-default", "outcome": outcome, "dissent": dissent},
        "context": {"artifact_hashes": [], "round_log_ref": ""},
        "required_human_action": "review",
        "status": "open",
    }
    append_jsonl(queue_path, entry)


def cmd_run(kv: dict) -> int:
    """Run the loop. An error leaves a run_error record and a handoff file if it can, then exits 2."""
    if not kv.get("task") or not kv.get("acceptance"):
        return err("run requires --task T --acceptance A.json.")
    try:
        return run_rounds(kv)
    except Exception as exc:
        message = str(exc) if isinstance(exc, guard.GuardError) else f"{type(exc).__name__}: {exc}"

        def record() -> None:
            append_jsonl(kv.get("round-log", "rounds.jsonl"),
                         {"ts": now(), "type": "run_error", "task": kv["task"], "error": message})

        def handoff() -> None:
            if kv.get("handoff"):
                p = Path(kv["handoff"])
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(f"## Duty handoff summary ({now()[:10]})\n- Task: `{kv['task']}`\n"
                             f"- Stop / exit trigger: error: {message}\n", encoding="utf-8",
                             errors="backslashreplace")

        failed = []
        for what, write in (("run_error record", record), ("handoff file", handoff)):
            try:
                write()
            except Exception as second:
                failed.append(f"the {what} could not be written ({second})")
        raise guard.GuardError("; ".join([f"run stopped: {message}", *failed])) from exc


def run_rounds(kv: dict) -> int:
    task = kv["task"]
    trace_path = Path(kv.get("trace", DEFAULT_TRACE))
    round_log = kv.get("round-log", "rounds.jsonl")
    rounds = guard.number(kv, "rounds", 5)
    lanes_n = guard.number(kv, "lanes", 2)
    window = guard.number(kv, "window", 3)
    max_cost = kv.get("max-cost")
    execute_cmd = kv.get("execute", "")
    probes = kv.get("probes", "")
    budget_file = Path(kv["budget"]) if kv.get("budget") else None
    no_prog_limit = guard.number(kv, "no-progress-limit", 3)
    handoff_path = kv.get("handoff", "")
    escalate_path = kv.get("escalate", "")
    parallel = bool(kv.get("parallel"))
    fmt = kv.get("format", "text")

    tmp = Path(tempfile.mkdtemp(prefix="auto-run-"))
    no_prog_streak = 0
    ever_done, _ = scope_success(task, guard.load_trace(trace_path))
    last_rnd = 0

    def stop_for_budget(label: str, keys: list, rnd: int, detail: str) -> int:
        conv_now = evaluate_convergence(task, trace_path, window, kv["acceptance"])
        append_jsonl(round_log, {"ts": now(), "type": label, "round": rnd, "task": task, "keys": keys,
                                 "detail": detail})
        write_handoff(handoff_path, task, rnd, f"{label} on {keys}", trace_path, conv_now, detail)
        _record_escalation(escalate_path, "T7", f"task {task} stopped: {label} ({keys})", detail or f"keys={keys}")
        if fmt == "json":
            print(json.dumps({"status": label, "round": rnd, "keys": keys, **conv_now}, ensure_ascii=False, indent=2))
        else:
            print(f"[auto-research] run: {label} on {keys} at round {rnd}; handoff persisted. {detail}".rstrip())
        return 4

    for rnd in range(1, rounds + 1):
        last_rnd = rnd
        conv = evaluate_convergence(task, trace_path, window, kv["acceptance"])
        if conv["converged"]:
            write_handoff(handoff_path, task, rnd - 1, f"converged: {conv['reason']}", trace_path, conv)
            if fmt == "json":
                print(json.dumps({"status": "converged", "rounds_run": rnd - 1, **conv}, ensure_ascii=False, indent=2))
            else:
                print(f"[auto-research] run: converged after {rnd - 1} round(s) ({conv['reason']}).")
            return 0

        if budget_file:
            try:
                label, keys = budget_stop(budget_file)
            except guard.GuardError as exc:
                return stop_for_budget("budget_invalid_ledger", [], rnd, str(exc))
            if label:
                return stop_for_budget(label, keys, rnd, "")

        # Write what the trace teaches to a temporary file, without printing it.
        learned_path = str(tmp / f"l{rnd}.json")
        learned_doc = compute_learned(task, guard.load_trace(trace_path))
        plateau = bool(kv.get("plateau")) or learned_doc["plateau_detected"]
        save_json(learned_path, {**learned_doc, "plateau_detected": plateau})

        ck2 = {"task": task, "acceptance": kv["acceptance"], "trace": str(trace_path),
               "learned": learned_path, "out": str(tmp / f"c{rnd}.json"), "format": "json"}
        if probes:
            ck2["probes"] = probes
        if kv.get("deadends"):
            ck2["deadends"] = kv["deadends"]
        if kv.get("quarantine"):
            ck2["quarantine"] = kv["quarantine"]
        if plateau:
            ck2["plateau"] = True
        # Build candidates without noisy stdout in run mode.
        import io
        from contextlib import redirect_stdout
        with redirect_stdout(io.StringIO()):
            if cmd_candidates(ck2) != 0:
                return 2
            dk = {"candidates": ck2["out"], "out": str(tmp / f"d{rnd}.json"),
                  "fanout": str(lanes_n), "format": "json"}
            if max_cost:
                dk["max-cost"] = max_cost
            rc = cmd_decide(dk)
        if rc == 3:
            cmd_log_decision({"round-log": round_log, "decision": dk["out"], "format": "json"})
            write_handoff(handoff_path, task, rnd, "parked (no viable candidate)", trace_path, conv)
            _record_escalation(escalate_path, "T6", f"task {task} parked at round {rnd}", "no viable candidate")
            if fmt == "json":
                print(json.dumps({"status": "parked", "round": rnd, **conv}, ensure_ascii=False, indent=2))
            else:
                print(f"[auto-research] run: parked at round {rnd} (no viable candidate).")
            return 3
        if rc != 0:
            return 2
        cmd_log_decision({"round-log": round_log, "decision": dk["out"], "format": "json"})

        if not execute_cmd:
            write_handoff(handoff_path, task, rnd, "dry planning round complete", trace_path, conv)
            if fmt == "json":
                dec = load_json(dk["out"], "decision")
                print(json.dumps({"status": "dry_planned", "round": rnd, "decision": dec}, ensure_ascii=False, indent=2))
            else:
                print(f"[auto-research] run: round {rnd} decided (dry, no --execute hook).")
            return 0

        decision = load_json(dk["out"], "decision")
        lanes = decision.get("lanes", [])
        t0 = time.monotonic()
        plans = [{"task": task, "lane": i, "candidate": c,
                  "trace": str(trace_path), "round_log": round_log, "round": rnd}
                 for i, c in enumerate(lanes, 1)]
        if parallel and len(plans) > 1:
            with concurrent.futures.ThreadPoolExecutor(max_workers=len(plans)) as pool:
                hook_outs = list(pool.map(lambda pl: (pl["lane"], run_execute_hook(execute_cmd, pl, tmp)), plans))
        else:
            hook_outs = [(pl["lane"], run_execute_hook(execute_cmd, pl, tmp)) for pl in plans]
        elapsed = time.monotonic() - t0

        # Charge the round now, before anything else can fail; stop only after it is logged.
        budget_stop_args = None
        if budget_file:
            try:
                label, keys = charge_usage(budget_file, elapsed, [res for _, res in hook_outs])
                detail = ("a hook reported an amount that is not a finite, non-negative number"
                          if label == "budget_invalid_usage" else "")
            except guard.GuardError as exc:
                label, keys, detail = "budget_invalid_ledger", [], str(exc)
            if label:
                budget_stop_args = (label, keys, rnd, detail)

        outs = []
        for lane_id, res in hook_outs:
            outs.append({
                "lane": lane_id,
                "status": res.get("status", "failure"),
                "evidence": res.get("evidence", ""),
                "lesson": res.get("lesson", ""),
            })

        save_json(str(tmp / f"r{rnd}.json"), {"results": outs})
        with redirect_stdout(io.StringIO()):
            cmd_fanout({"decision": dk["out"], "lanes": str(len(lanes)),
                        "out": str(tmp / f"f{rnd}.json"), "format": "json"})
            cmd_adjudicate({"fanout": str(tmp / f"f{rnd}.json"), "results": str(tmp / f"r{rnd}.json"),
                            "out": str(tmp / f"a{rnd}.json"), "format": "json"})
        adj_doc = load_json(str(tmp / f"a{rnd}.json"), "adjudication")
        cur_hash = progress_hash(task, trace_path)
        append_jsonl(round_log, {
            "ts": now(), "type": "round_adjudication", "round": rnd,
            "task": task, "progress_hash": cur_hash,
            "winner": adj_doc.get("winner"), "action": adj_doc.get("action"),
            "lanes": adj_doc.get("lanes", []),
        })
        if adj_doc.get("action") == "abandon-all-with-lessons":
            _record_escalation(escalate_path, "T6", f"round {rnd} abandon-all-with-lessons",
                               "; ".join(x.get("lesson", "") for x in outs if x.get("lesson")) or "all lanes failed")

        done_now, _ = scope_success(task, guard.load_trace(trace_path))
        no_prog_streak = 0 if done_now - ever_done else no_prog_streak + 1
        ever_done |= done_now

        if budget_stop_args:
            return stop_for_budget(*budget_stop_args)

        if no_prog_limit > 0 and no_prog_streak >= no_prog_limit:
            conv_after = evaluate_convergence(task, trace_path, window, kv["acceptance"])
            append_jsonl(round_log, {"ts": now(), "type": "no_progress_breaker", "round": rnd,
                                     "task": task, "streak": no_prog_streak, "progress_hash": cur_hash})
            write_handoff(handoff_path, task, rnd,
                          f"no-progress breaker ({no_prog_streak} round(s) without a new success, hash={cur_hash})",
                          trace_path, conv_after)
            _record_escalation(escalate_path, "T6", f"no-progress breaker at round {rnd}",
                               f"hash={cur_hash}; {no_prog_streak} round(s) without a new success")
            if fmt == "json":
                print(json.dumps({"status": "no_progress_breaker", "round": rnd,
                                  "streak": no_prog_streak, **conv_after}, ensure_ascii=False, indent=2))
            else:
                print(f"[auto-research] run: no-progress breaker triggered at round {rnd} "
                      f"({no_prog_streak} round(s) without a new success, hash={cur_hash}).")
            return 4

        if fmt != "json":
            print(f"[auto-research] run: round {rnd} executed {len(lanes)} lane(s) -> {adj_doc.get('action')}.")

    conv_end = evaluate_convergence(task, trace_path, window, kv["acceptance"])
    if conv_end["converged"]:
        write_handoff(handoff_path, task, last_rnd, f"converged: {conv_end['reason']}", trace_path, conv_end)
        if fmt == "json":
            print(json.dumps({"status": "converged", "rounds_run": last_rnd, **conv_end}, ensure_ascii=False, indent=2))
        else:
            print(f"[auto-research] run: converged after {last_rnd} round(s) ({conv_end['reason']}).")
        return 0
    write_handoff(handoff_path, task, last_rnd, f"rounds exhausted ({rounds}); contract still open", trace_path, conv_end)
    if fmt == "json":
        print(json.dumps({"status": "rounds_exhausted", "rounds_run": last_rnd, **conv_end}, ensure_ascii=False, indent=2))
    else:
        print(f"[auto-research] run: rounds exhausted ({rounds}); contract still open.")
    return 0


def main() -> int:
    if len(sys.argv) < 2 or sys.argv[1] not in OPTIONS:
        print(__doc__)
        return 2
    action = sys.argv[1]
    kv = guard.parse_options(sys.argv[2:], OPTIONS[action], FLAGS.get(action, set()))
    if action == "candidates":
        return cmd_candidates(kv)
    if action == "decide":
        return cmd_decide(kv)
    if action == "log-decision":
        return cmd_log_decision(kv)
    if action == "learn":
        return cmd_learn(kv)
    if action == "fanout":
        return cmd_fanout(kv)
    if action == "adjudicate":
        return cmd_adjudicate(kv)
    if action == "converge":
        return cmd_converge(kv)
    return cmd_run(kv)


if __name__ == "__main__":
    guard.run_main(main, "auto-research")
