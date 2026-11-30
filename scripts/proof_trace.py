#!/usr/bin/env python3
"""proof_trace.py — proof-reasoning archive I/O (what was done, what was not, what worked).

Every proof attempt opens a trace and closes it with an outcome. States recorded:
success | failure (+lesson) | partial (+lesson) | skipped (+reason) | never-started
(implicit: in the acceptance list, absent from the archive). Nothing is implied.

Usage (run with -I, from the suite root; default archive verification/proof_traces.jsonl):
  python -I scripts/proof_trace.py start --task T --scope S [--round R] [--kind K] [--detail D]
  python -I scripts/proof_trace.py step  --task T --scope S [--round R] --detail D
      [--assumption A --because B --would-change-if W]
  python -I scripts/proof_trace.py done  --task T --scope S [--round R]
      --outcome success|failure|partial --evidence E [--lesson L] [--detail D]
  python -I scripts/proof_trace.py skip  --task T --scope S [--round R] --reason R [--considered C]
  python -I scripts/proof_trace.py invalidate --task T (--scope S | --assumption A) --reason R [--round R]
  python -I scripts/proof_trace.py report --task T [--acceptance A.json] [--format text|json]
  python -I scripts/proof_trace.py gaps   --task T [--acceptance A.json] [--format text|json]

Kinds: acceptance | probe | retry | tier | bold-probe (default: acceptance).
Rules: done requires --evidence; failure/partial require --lesson (>=10 chars);
skip/invalidate require --reason (>=10 chars); --assumption requires --because.
A success becomes STALE when a result it used changes (see scope_states in guard_lib.py);
STALE is a gap. Every command refuses an archive with a damaged record (exit 2) instead of
skipping the record. Writers lock the archive. --task and --scope are used exactly as given,
without surrounding spaces, and invalidate refuses a scope or assumption that is not in the
archive. A result recorded with `done` gets a new version each time, but has no session or file
hash, so subagent_dispatch.py never treats it as audited.
A verification run without a closed trace is treated as not run.
"""
import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

def _load_guard():
    """Load guard_lib.py by path: `python -I` keeps scripts/ off sys.path."""
    spec = importlib.util.spec_from_file_location("guard_lib", Path(__file__).resolve().with_name("guard_lib.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


guard = _load_guard()

OUTCOMES = guard.OUTCOMES
KINDS = ("acceptance", "probe", "retry", "tier", "bold-probe")
DEFAULT_TRACE = "verification/proof_traces.jsonl"
OPTIONS = {
    "start": {"task", "scope", "round", "kind", "detail", "trace"},
    "step": {"task", "scope", "round", "detail", "assumption", "because", "would-change-if", "trace"},
    "done": {"task", "scope", "round", "outcome", "evidence", "lesson", "detail", "trace"},
    "skip": {"task", "scope", "round", "reason", "considered", "trace"},
    "invalidate": {"task", "scope", "assumption", "reason", "round", "trace"},
    "report": {"task", "acceptance", "format", "trace"},
    "gaps": {"task", "acceptance", "format", "trace"},
}


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def err(msg: str) -> int:
    print(f"[proof-trace] {msg}")
    return 1


def append(path: Path, rec: dict) -> None:
    guard.append_trace(path, [rec])


def scope_states(task: str, recs: list) -> dict:
    """scope -> {state, outcomes, lessons, evidence, skipped, assumptions, ...}; guard_lib decides the state."""
    states: dict = {}
    for r in recs:
        if r["task"] != task or r["event"] == "trace_audit":
            continue
        st = states.setdefault(r["scope"], {"started": False, "outcomes": [], "lessons": [],
                                            "evidence": [], "skipped": None, "assumptions": [],
                                            "latest_event": "", "latest_outcome": ""})
        ev = r["event"]
        st["latest_event"] = ev
        if ev == "trace_start":
            st["started"] = True
            st["latest_outcome"] = ""
        elif ev == "trace_step":
            if r.get("assumption"):
                st["assumptions"].append({
                    "assumption": r["assumption"],
                    "because": r.get("because", ""),
                    "would_change_if": r.get("would-change-if", ""),
                })
        elif ev == "trace_done":
            st["outcomes"].append(r["outcome"])
            st["latest_outcome"] = r["outcome"]
            if r.get("lesson"):
                st["lessons"].append(r["lesson"])
            if r.get("evidence"):
                st["evidence"].append(r["evidence"])
        elif ev == "trace_skip":
            st["skipped"] = r.get("reason", "")
            st["latest_outcome"] = "skipped"
        elif ev == "trace_invalidate":
            st["latest_outcome"] = "invalidated"
            if r.get("reason"):
                st["lessons"].append(f"invalidated: {r['reason']}")
    shared = guard.scope_states(task, recs)
    return {s: {**st, "state": shared[s]["state"], "verified": shared[s]["verified"]} for s, st in states.items()}


def load_acceptance(path_str: str):
    if not path_str:
        return None
    data = guard.read_json(path_str, "acceptance file")
    items = data.get("items", []) if isinstance(data, dict) else data
    if not isinstance(items, list) or not all(isinstance(x, dict) and guard.clean(x.get("id")) for x in items):
        raise guard.GuardError("the acceptance file needs a list of items that each have an 'id'")
    return items


def cmd_report(task: str, recs: list, items, fmt: str = "text") -> int:
    states = scope_states(task, recs)
    if fmt == "json":
        checklist = []
        if items is not None:
            for it in items:
                iid = it.get("id", "?")
                cur = states.get(iid, {}).get("state", "NEVER-STARTED")
                checklist.append({"id": iid, "state": cur, "done": cur == "DONE-SUCCESS"})
        print(json.dumps({"task": task, "scopes": states, "checklist": checklist},
                         ensure_ascii=False, indent=2))
        return 0
    print(f"[proof-trace] coverage for task '{task}': {len(states)} traced scopes")
    for s in sorted(states):
        st = states[s]
        extra = ""
        if st["state"] in ("FAILED", "PARTIAL") and st["lessons"]:
            extra = f" | lesson: {st['lessons'][-1][:100]}"
        if st["state"] == "SKIPPED":
            extra = f" | reason: {(st['skipped'] or '')[:100]}"
        print(f"  {st['state']:13} {s}{extra}")
    if items is not None:
        print("[proof-trace] acceptance checklist:")
        for it in items:
            iid = it.get("id", "?")
            ok = states.get(iid, {}).get("state") == "DONE-SUCCESS"
            cur = states.get(iid, {}).get("state", "NEVER-STARTED")
            print(f"  [{'x' if ok else ' '}] {iid} ({cur})")
    return 0


def cmd_gaps(task: str, recs: list, items, fmt: str) -> int:
    states = scope_states(task, recs)
    gaps = []
    for s, st in states.items():
        if st["state"] == "FAILED":
            gaps.append({"category": "FAILED", "scope": s,
                         "note": st["lessons"][-1] if st["lessons"] else "no lesson recorded"})
        elif st["state"] == "PARTIAL":
            gaps.append({"category": "PARTIAL", "scope": s,
                         "note": st["lessons"][-1] if st["lessons"] else "no lesson recorded"})
        elif st["state"] == "UNFINISHED":
            gaps.append({"category": "UNFINISHED", "scope": s,
                         "note": "started but never closed"})
        elif st["state"] == "STALE":
            gaps.append({"category": "STALE", "scope": s,
                         "note": "a result it used has changed or is no longer verified; redo it"})
        elif st["state"] == "SKIPPED":
            gaps.append({"category": "SKIPPED", "scope": s,
                         "note": (st["skipped"] or "")[:160]})
    if items is not None:
        for it in items:
            iid = it.get("id", "?")
            if states.get(iid, {}).get("state") not in ("DONE-SUCCESS",):
                if iid not in states:
                    gaps.append({"category": "NOT-STARTED", "scope": iid,
                                 "note": it.get("tier", it.get("detail", "acceptance item"))})
    if fmt == "json":
        print(json.dumps({"task": task, "gaps": gaps}, ensure_ascii=False, indent=2))
    else:
        if not gaps:
            print(f"[proof-trace] no open gaps for task '{task}'.")
        for g in gaps:
            print(f"  {g['category']:12} {g['scope']} — {g['note']}")
    return 0


def cmd_invalidate(task: str, trace_path: Path, kv: dict) -> int:
    reason = kv.get("reason", "")
    if len(reason.strip()) < 10:
        return err("invalidate requires --reason R (>=10 chars).")
    target_scope = kv.get("scope", "")
    target_assumption = kv.get("assumption", "")
    if not target_scope and not target_assumption:
        return err("invalidate requires --scope S or --assumption A.")
    scopes_to_reopen: list[str] = []
    new: list[dict] = []

    def add_records(recs: list) -> None:
        """Runs while the archive is locked, so it sees the latest records."""
        guard.check_trace(recs)
        states = scope_states(task, recs)
        if target_scope and target_scope not in states:
            raise guard.GuardError(f"task '{task}' has no scope '{target_scope}'; nothing was invalidated")
        needle = target_assumption.strip().lower()
        matches = [s for s, st in states.items() if needle
                   and any(needle in a.get("assumption", "").lower() for a in st["assumptions"])]
        if target_assumption and not matches:
            raise guard.GuardError(f"task '{task}' has no scope with the assumption '{target_assumption}'; "
                                   "nothing was invalidated")
        scopes_to_reopen.extend(dict.fromkeys(([target_scope] if target_scope else []) + matches))
        for s in scopes_to_reopen:
            rec = {"ts": now(), "task": task, "scope": s, "round": kv.get("round", "-"),
                   "event": "trace_invalidate", "reason": reason}
            if target_assumption:
                rec["assumption"] = target_assumption
            new.append(rec)

    guard.append_records(trace_path, new, f"trace {trace_path}", add_records)
    print(f"[proof-trace] OK: invalidated {len(scopes_to_reopen)} scope(s): {', '.join(scopes_to_reopen)}.")
    return 0


def main() -> int:
    if len(sys.argv) < 2 or sys.argv[1] not in (
            "start", "step", "done", "skip", "invalidate", "report", "gaps"):
        print(__doc__)
        return 2
    action = sys.argv[1]
    kv = guard.parse_options(sys.argv[2:], OPTIONS[action])
    task = kv.get("task", "")
    if not task:
        return err("missing --task T (traces are per task-entry).")
    for name in ("task", "scope"):
        if kv.get(name, "") != kv.get(name, "").strip():
            raise guard.GuardError(f"--{name} must not have surrounding spaces")
    trace_path = Path(kv.get("trace", DEFAULT_TRACE))

    if action in ("report", "gaps"):
        recs = guard.load_trace(trace_path)
        items = load_acceptance(kv.get("acceptance", ""))
        fmt = kv.get("format", "text")
        if action == "report":
            return cmd_report(task, recs, items, fmt)
        return cmd_gaps(task, recs, items, fmt)

    if action == "invalidate":
        return cmd_invalidate(task, trace_path, kv)

    scope = kv.get("scope", "")
    if not scope:
        return err("missing --scope S (what proof route / verification run this is).")
    round_ = kv.get("round", "-")
    base = {"ts": now(), "task": task, "scope": scope, "round": round_}

    if action == "start":
        kind = kv.get("kind", "acceptance")
        if kind not in KINDS:
            return err(f"bad --kind '{kind}'. Legal: {'|'.join(KINDS)}.")
        rec = {**base, "event": "trace_start", "kind": kind}
        if kv.get("detail"):
            rec["detail"] = kv["detail"]
        append(trace_path, rec)
        print(f"[proof-trace] OK: trace opened task={task} scope={scope} kind={kind}.")
        return 0

    if action == "step":
        if not kv.get("detail"):
            return err("step requires --detail D (what was just established).")
        rec = {**base, "event": "trace_step", "detail": kv["detail"]}
        if kv.get("assumption"):
            if not kv.get("because"):
                return err("--assumption requires --because (why it is the reasonable reading).")
            rec["assumption"] = kv["assumption"]
            rec["because"] = kv["because"]
            if kv.get("would-change-if"):
                rec["would-change-if"] = kv["would-change-if"]
        append(trace_path, rec)
        print(f"[proof-trace] OK: step recorded scope={scope}.")
        return 0

    if action == "done":
        outcome = kv.get("outcome", "")
        if outcome not in OUTCOMES:
            return err(f"bad --outcome '{outcome}'. Legal: {'|'.join(OUTCOMES)}.")
        if not kv.get("evidence"):
            return err("done requires --evidence E (log path / locator / command).")
        lesson = kv.get("lesson", "")
        if outcome in ("failure", "partial") and len(lesson.strip()) < 10:
            return err("failure/partial require --lesson L (>=10 chars, D9 one-line lesson).")
        rec = {**base, "event": "trace_done", "outcome": outcome,
               "evidence": kv["evidence"]}
        if lesson:
            rec["lesson"] = lesson
        if kv.get("detail"):
            rec["detail"] = kv["detail"]
        append(trace_path, rec)
        print(f"[proof-trace] OK: scope={scope} closed as {outcome}.")
        return 0

    if action == "skip":
        reason = kv.get("reason", "")
        if len(reason.strip()) < 10:
            return err("skip requires --reason R (>=10 chars, why it stays untouched).")
        rec = {**base, "event": "trace_skip", "reason": reason}
        if kv.get("considered"):
            rec["considered"] = kv["considered"]
        append(trace_path, rec)
        print(f"[proof-trace] OK: scope={scope} marked skipped.")
        return 0

    print(__doc__)
    return 2


if __name__ == "__main__":
    guard.run_main(main, "proof-trace")
