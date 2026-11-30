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

Safety notes:
- --execute runs the given command with the caller's permissions; there is no sandbox.
- A nonzero hook exit code is always a failure, whatever status the hook reports.
- Only a scope that reaches DONE-SUCCESS for the first time in the run counts as progress.
- Candidates that hit stop-loss are dropped unless their acceptance item sets
  "stop_loss_override" to a reason of at least 10 characters.
- WIN, DONE-SUCCESS and "converged" are based on self-reported results. They are not audits,
  and they never replace an independent review.
"""
import concurrent.futures
import hashlib
import importlib.util
import json
import math
import os
import re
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
CAPS = ("rounds", "tokens", "seconds", "cost")
STOPWORDS = {
    "the", "a", "an", "of", "to", "in", "for", "and", "or", "with", "via", "by", "on", "is",
    "are", "that", "this", "from", "failed", "failure", "attempt", "route", "conjecture",
}


def _load_gate():
    """Load the sibling gate by path: `python -I` keeps scripts/ off sys.path."""
    path = Path(__file__).resolve().with_name("adjudicate_gate.py")
    spec = importlib.util.spec_from_file_location("fms_adjudicate_gate", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def err(msg: str) -> int:
    print(f"[auto-research] {msg}")
    return 1


def load_json(path_str: str, what: str):
    p = Path(path_str)
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except FileNotFoundError:
        print(f"[auto-research] {what} file not found: {p}")
        sys.exit(2)
    except json.JSONDecodeError as exc:
        print(f"[auto-research] {what} file is not valid JSON: {exc}")
        sys.exit(2)


def save_json(path_str: str, payload: dict) -> None:
    p = Path(path_str)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def append_jsonl(path_str: str, rec: dict) -> None:
    p = Path(path_str)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def load_traces(path: Path) -> list:
    recs = []
    if not path.is_file():
        return recs
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            recs.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return recs


def scope_stats(task: str, recs: list) -> dict:
    """Chronological scope -> {state, fails, successes, partials, lessons, evidence, same_cause_streak}."""
    events = ("trace_start", "trace_step", "trace_done", "trace_skip", "trace_invalidate")
    stats: dict = {}
    for r in recs:
        if r.get("task") != task:
            continue
        ev = r.get("event")
        if ev not in events:
            continue
        s = r.get("scope", "?")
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
    result = {}
    for s, st in stats.items():
        ev, lo = st["latest_event"], st["latest_outcome"]
        if ev == "trace_invalidate" or lo == "invalidated":
            state = "FAILED"
        elif ev == "trace_start":
            state = "UNFINISHED"
        elif ev == "trace_step":
            state = "UNFINISHED"  # a step after a close re-opens the scope
        elif lo == "success":
            state = "DONE-SUCCESS"
        elif lo == "partial":
            state = "PARTIAL"
        elif lo == "failure":
            state = "FAILED"
        elif st["skipped"]:
            state = "SKIPPED"
        else:
            state = "UNFINISHED"
        result[s] = {"state": state, **st}
    return result


def scope_success(task: str, recs: list) -> tuple[set, dict]:
    stats = scope_stats(task, recs)
    ok = {s for s, st in stats.items() if st["state"] == "DONE-SUCCESS"}
    return ok, {s: st["state"] for s, st in stats.items()}


def parse_kv(args: list) -> dict:
    out: dict = {}
    i = 0
    while i < len(args):
        a = args[i]
        if a in ("--precedent", "--parallel", "--plateau"):
            out[a[2:]] = True
            i += 1
        elif a.startswith("--") and i + 1 < len(args):
            out[a[2:]] = args[i + 1]
            i += 2
        else:
            i += 1
    return out


def _tokens(text: str) -> set[str]:
    return {t for t in re.findall(r"[a-z0-9_]+|[\u4e00-\u9fff]{2,}", text.lower())
            if t not in STOPWORDS and len(t) > 1}


def _text_similarity(a: str, b: str) -> float:
    ta, tb = _tokens(a), _tokens(b)
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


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


def cmd_learn(kv: dict) -> int:
    task = kv.get("task", "")
    if not task:
        return err("learn requires --task T.")
    recs = load_traces(Path(kv.get("trace", DEFAULT_TRACE)))
    stats = scope_stats(task, recs)
    learned = {}
    stop_losses = 0
    total_fails = 0
    total_ok = 0
    for s, st in stats.items():
        delta, reason, stop_loss = learned_adjustment(s, st)
        if stop_loss:
            stop_losses += 1
        total_fails += st["fails"]
        if st["state"] == "DONE-SUCCESS":
            total_ok += 1
        learned[s] = {
            "state": st["state"], "fails": st["fails"],
            "same_cause_streak": st["same_cause_streak"],
            "successes": st["successes"], "partials": st["partials"],
            "delta": delta, "stop_loss_triggered": stop_loss,
            "reason": reason or "no adjustment",
            "last_lesson": st["lessons"][-1] if st["lessons"] else "",
        }
    plateau = stop_losses > 0 or (total_fails >= 2 and total_ok == 0)
    payload = {"task": task, "plateau_detected": plateau, "learned": learned}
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


def apply_learned(base_value: int, scope: str, learned: dict) -> tuple[int, str, bool]:
    adj = learned.get(scope, {})
    return max(1, base_value + adj.get("delta", 0)), adj.get("reason", ""), bool(adj.get("stop_loss_triggered"))


def cmd_candidates(kv: dict) -> int:
    task = kv.get("task", "")
    if not task:
        return err("candidates requires --task T.")
    if not kv.get("acceptance"):
        return err("candidates requires --acceptance A.json.")
    acc = load_json(kv["acceptance"], "acceptance")
    items = acc.get("items", []) if isinstance(acc, dict) else acc
    recs = load_traces(Path(kv.get("trace", DEFAULT_TRACE)))
    ok, state = scope_success(task, recs)
    stats = scope_stats(task, recs)
    precedent = bool(kv.get("precedent"))
    learned_doc = load_json(kv["learned"], "learned") if kv.get("learned") else {}
    learned = learned_doc.get("learned", {})
    plateau = bool(kv.get("plateau")) or bool(learned_doc.get("plateau_detected"))
    deadends_path = kv.get("deadends", "")
    quarantine_dir = kv.get("quarantine", "")

    gate, corpus = None, []
    if deadends_path or quarantine_dir:
        gate = _load_gate()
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
        if cur in ("FAILED", "PARTIAL", "UNFINISHED"):
            kind = "retry-failed"
        elif cur == "SKIPPED":
            kind = "attempt-skipped"
        else:
            kind = "next-acceptance"
        value, why, stop_loss = apply_learned(base_v if cur != "FAILED" else max(1, base_v - 1),
                                              iid, learned)
        rationale = it.get("tier", it.get("detail", "acceptance item"))
        if why and why != "no adjustment":
            rationale += f" [learned: {why}]"
        override = str(it.get("stop_loss_override") or "").strip()
        if stop_loss and len(override) >= 10:
            stop_loss = False
            rationale += f" [stop-loss override: {override}]"
        cand = {
            "id": iid, "kind": kind, "target": iid,
            "value": value, "cost": cost, "deps": deps,
            "deps_met": all(d in ok for d in deps),
            "stop_loss_switch": stop_loss, "rationale": rationale,
        }
        if it.get("pattern_id"):
            cand["pattern_id"] = it["pattern_id"]
        cands.append(cand)

    for s, st in stats.items():
        if st["state"] == "SKIPPED" and s not in acceptance_ids:
            value, why, stop_loss = apply_learned(SKIP_RETRY_VALUE, s, learned)
            rationale = "previously skipped scope"
            if why and why != "no adjustment":
                rationale += f" [learned: {why}]"
            cands.append({"id": f"retry-skipped:{s}", "kind": "attempt-skipped",
                          "target": s, "value": value, "cost": 1, "deps": [],
                          "deps_met": True, "stop_loss_switch": stop_loss,
                          "rationale": rationale})

    if kv.get("probes"):
        probes = load_json(kv["probes"], "probes")
        plist = probes.get("probes", []) if isinstance(probes, dict) else probes
        for p in plist:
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
            value, why, stop_loss = apply_learned(p.get("value", default_val), pid, learned)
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
                "bold": bold, "stop_loss_switch": stop_loss, "rationale": rationale,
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
    data = load_json(kv["candidates"], "candidates")
    task = data.get("task", "?")
    cands = data.get("candidates", [])
    max_cost = float(kv["max-cost"]) if kv.get("max-cost") is not None else None
    fanout = int(kv.get("fanout", "1"))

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
    decision = load_json(kv["decision"], "decision")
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
    lanes_n = int(kv.get("lanes", "3"))
    decision = load_json(kv["decision"], "decision")
    lanes = decision.get("lanes") or ([decision["chosen"]] if decision.get("chosen") else [])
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
            print(f"  lane {lane['lane']}: {c['kind']} {c['id']} "
                  f"(value={c.get('value')} cost={c.get('cost')})")
    return 0


def cmd_adjudicate(kv: dict) -> int:
    if not kv.get("fanout") or not kv.get("results"):
        return err("adjudicate requires --fanout F.json --results R.json.")
    fanout = load_json(kv["fanout"], "fanout")
    results = load_json(kv["results"], "results")
    lanes = fanout.get("lanes", [])
    outs = results.get("results", []) if isinstance(results, dict) else results
    by_lane = {r.get("lane"): r for r in outs if isinstance(r, dict)}

    scored = []
    for lane in lanes:
        n = lane.get("lane")
        r = by_lane.get(n, {})
        status = r.get("status", "missing")
        evidence = r.get("evidence", "")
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
    ok, _ = scope_success(task, load_traces(trace_path))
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
    recs = load_traces(trace_path)
    full_stats = scope_stats(task, recs)
    win_stats = scope_stats(task, windowed_recs(recs, task, window))
    successes = sum(1 for st in full_stats.values() if st["state"] == "DONE-SUCCESS")
    open_gaps = sum(1 for st in full_stats.values()
                    if st["state"] in ("FAILED", "PARTIAL", "UNFINISHED", "SKIPPED"))
    never_started = 0
    acc_total = 0
    if acc_path:
        acc = load_json(acc_path, "acceptance")
        items = acc.get("items", []) if isinstance(acc, dict) else acc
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
            acc_items = load_json(acc_path, "acceptance")
            items = acc_items.get("items", []) if isinstance(acc_items, dict) else acc_items
            if all(full_stats.get(it.get("id", "?"), {}).get("state") == "DONE-SUCCESS" for it in items):
                converged = True
                reason = f"all {acc_total} acceptance item(s) DONE-SUCCESS with 0 open gaps"
            else:
                reason = f"{successes}/{acc_total} acceptance item(s) done, open_gaps={open_gaps}, never_started={never_started}"
        else:
            reason = (f"not converged: {successes} done, {open_gaps} open gap(s), "
                      f"{never_started} never-started (acceptance={acc_total}, progress={h})")
    else:
        win_ok = sum(1 for st in win_stats.values() if st["state"] == "DONE-SUCCESS")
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
    window = int(kv.get("window", "3"))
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


def _usage(value) -> float:
    """Usage from a hook; anything that is not finite and non-negative counts as 0."""
    try:
        x = float(value or 0)
    except (TypeError, ValueError):
        return 0.0
    return x if math.isfinite(x) and x >= 0 else 0.0


def _parse_hook_output(stdout_text: str, stderr_text: str, rc: int, res_file: Path) -> dict:
    """Parse a hook result. A nonzero exit code always overrides the reported status."""
    res = _reported_result(stdout_text, stderr_text, rc, res_file)
    if rc != 0 and res.get("status") != "failure":
        res = {**res, "reported_status": res.get("status"), "status": "failure",
               "lesson": f"execute hook exited with code {rc} but reported '{res.get('status')}'"}
    return res


def _reported_result(stdout_text: str, stderr_text: str, rc: int, res_file: Path) -> dict:
    if res_file.is_file():
        try:
            obj = json.loads(res_file.read_text(encoding="utf-8"))
            if isinstance(obj, dict) and obj.get("status"):
                return obj
        except (OSError, json.JSONDecodeError):
            pass
    lines = [l.strip() for l in stdout_text.splitlines() if l.strip()]
    if lines:
        try:
            obj = json.loads(lines[-1])
            if isinstance(obj, dict) and obj.get("status"):
                return obj
        except json.JSONDecodeError:
            pass
    combined = (stdout_text + "\n" + stderr_text).strip()
    tail = combined.splitlines()[-1] if combined else ""
    return {
        "status": "success" if rc == 0 else "failure",
        "evidence": tail or f"exit_code={rc}",
        "lesson": "" if rc == 0 else (tail or f"execute hook exited with code {rc}"),
    }


def run_execute_hook(execute_cmd: str, plan: dict, tmp_dir: Path) -> dict:
    with tempfile.NamedTemporaryFile("w", suffix=".json", dir=str(tmp_dir), delete=False,
                                     encoding="utf-8") as f:
        res_file = tmp_dir / f"hook_res_{plan['round']}_{plan['lane']}.json"
        plan["result_file"] = str(res_file)
        json.dump(plan, f, ensure_ascii=False)
        plan_path = f.name
    try:
        proc = subprocess.run(_split_cmd(execute_cmd) + [plan_path],
                              capture_output=True, text=True, timeout=3600)
        parsed = _parse_hook_output(proc.stdout or "", proc.stderr or "", proc.returncode, res_file)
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


def check_budget_ledger(ledger_path: Path) -> tuple[str, list[str], dict]:
    """Returns (state: ok|hot|breached, keys, ledger_dict)."""
    ledger = load_json(str(ledger_path), "budget ledger")
    caps, used = ledger.get("caps", {}), ledger.get("used", {})
    breached = [k for k in CAPS if used.get(k, 0) >= caps.get(k, 0) > 0]
    if breached:
        return "breached", breached, ledger
    hot = [k for k in CAPS if caps.get(k, 0) > 0 and used.get(k, 0) >= 0.9 * caps[k]]
    if hot:
        return "hot", hot, ledger
    return "ok", [], ledger


def update_budget_ledger(ledger_path: Path, rounds_delta: float, tokens_delta: float,
                         seconds_delta: float, cost_delta: float) -> tuple[str, list[str]]:
    ledger = load_json(str(ledger_path), "budget ledger")
    used = ledger.setdefault("used", {k: 0 for k in CAPS})
    used["rounds"] = used.get("rounds", 0) + rounds_delta
    used["tokens"] = used.get("tokens", 0) + tokens_delta
    used["seconds"] = round(used.get("seconds", 0) + seconds_delta, 3)
    used["cost"] = round(used.get("cost", 0) + cost_delta, 6)
    save_json(str(ledger_path), ledger)
    state, keys, _ = check_budget_ledger(ledger_path)
    return state, keys


def write_handoff(path: str, task: str, rnd: int, reason: str, trace_path: Path,
                  conv: dict, extra_note: str = "") -> None:
    if not path:
        return
    recs = load_traces(trace_path)
    stats = scope_stats(task, recs)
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
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")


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
    task = kv.get("task", "")
    if not task or not kv.get("acceptance"):
        return err("run requires --task T --acceptance A.json.")
    trace_path = Path(kv.get("trace", DEFAULT_TRACE))
    round_log = kv.get("round-log", "rounds.jsonl")
    rounds = int(kv.get("rounds", "5"))
    lanes_n = int(kv.get("lanes", "2"))
    window = int(kv.get("window", "3"))
    max_cost = kv.get("max-cost")
    execute_cmd = kv.get("execute", "")
    probes = kv.get("probes", "")
    budget_file = Path(kv["budget"]) if kv.get("budget") else None
    no_prog_limit = int(kv.get("no-progress-limit", "3"))
    handoff_path = kv.get("handoff", "")
    escalate_path = kv.get("escalate", "")
    parallel = bool(kv.get("parallel"))
    fmt = kv.get("format", "text")

    tmp = Path(tempfile.mkdtemp(prefix="auto-run-"))
    no_prog_streak = 0
    ever_done, _ = scope_success(task, load_traces(trace_path))
    last_rnd = 0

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
            bstate, bkeys, _ = check_budget_ledger(budget_file)
            if bstate in ("breached", "hot"):
                label = "budget_90pct_switch" if bstate == "hot" else "budget_cap_breached"
                append_jsonl(round_log, {"ts": now(), "type": label, "round": rnd, "task": task, "keys": bkeys})
                write_handoff(handoff_path, task, rnd, f"{label} on {bkeys}", trace_path, conv)
                _record_escalation(escalate_path, "T7", f"task {task} stopped: {label} ({bkeys})", f"keys={bkeys}")
                if fmt == "json":
                    print(json.dumps({"status": label, "round": rnd, "keys": bkeys, **conv}, ensure_ascii=False, indent=2))
                else:
                    print(f"[auto-research] run: {label} on {bkeys} at round {rnd}; handoff persisted.")
                return 4

        lk = {"task": task, "trace": str(trace_path), "out": str(tmp / f"l{rnd}.json"), "format": "json"}
        # Compute learned deltas quietly to tmp file.
        recs = load_traces(trace_path)
        stats = scope_stats(task, recs)
        learned_map = {}
        stop_losses = 0
        total_fails, total_ok = 0, 0
        for s, st in stats.items():
            delta, reason, sl = learned_adjustment(s, st)
            if sl:
                stop_losses += 1
            total_fails += st["fails"]
            if st["state"] == "DONE-SUCCESS":
                total_ok += 1
            learned_map[s] = {"state": st["state"], "fails": st["fails"], "same_cause_streak": st["same_cause_streak"],
                              "successes": st["successes"], "partials": st["partials"], "delta": delta,
                              "stop_loss_triggered": sl, "reason": reason or "no adjustment",
                              "last_lesson": st["lessons"][-1] if st["lessons"] else ""}
        plateau = bool(kv.get("plateau")) or stop_losses > 0 or (total_fails >= 2 and total_ok == 0)
        save_json(lk["out"], {"task": task, "plateau_detected": plateau, "learned": learned_map})

        ck2 = {"task": task, "acceptance": kv["acceptance"], "trace": str(trace_path),
               "learned": lk["out"], "out": str(tmp / f"c{rnd}.json"), "format": "json"}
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

        outs = []
        tok_sum, cost_sum = 0.0, 0.0
        for lane_id, res in hook_outs:
            outs.append({
                "lane": lane_id,
                "status": res.get("status", "failure"),
                "evidence": res.get("evidence", ""),
                "lesson": res.get("lesson", ""),
            })
            tok_sum += _usage(res.get("tokens"))
            cost_sum += _usage(res.get("cost"))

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

        done_now, _ = scope_success(task, load_traces(trace_path))
        no_prog_streak = 0 if done_now - ever_done else no_prog_streak + 1
        ever_done |= done_now

        if budget_file:
            bstate, bkeys = update_budget_ledger(budget_file, 1, tok_sum, elapsed, cost_sum)
            if bstate in ("breached", "hot"):
                label = "budget_90pct_switch" if bstate == "hot" else "budget_cap_breached"
                conv_after = evaluate_convergence(task, trace_path, window, kv["acceptance"])
                append_jsonl(round_log, {"ts": now(), "type": label, "round": rnd, "task": task, "keys": bkeys})
                write_handoff(handoff_path, task, rnd, f"{label} on {bkeys}", trace_path, conv_after)
                if fmt == "json":
                    print(json.dumps({"status": label, "round": rnd, "keys": bkeys, **conv_after}, ensure_ascii=False, indent=2))
                else:
                    print(f"[auto-research] run: {label} after round {rnd} on {bkeys}; handoff persisted.")
                return 4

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
    if len(sys.argv) < 2 or sys.argv[1] not in (
            "candidates", "decide", "log-decision", "learn", "fanout",
            "adjudicate", "converge", "run"):
        print(__doc__)
        return 2
    action = sys.argv[1]
    kv = parse_kv(sys.argv[2:])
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
    sys.exit(main())
