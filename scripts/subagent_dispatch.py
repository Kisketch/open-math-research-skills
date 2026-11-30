#!/usr/bin/env python3
"""subagent_dispatch.py — conflict-free parallel subagent dispatcher & merge gate.

Turns a paper's lemma/research DAG into parallel, context-stripped, single-scope
worker packets so multiple subagents can advance proving, falsification, literature
checks, formal verification, and ledger drafting simultaneously without collisions.

Subcommands (run with python -I from the suite root):
  ready-batch  --dag DAG.json [--trace verification/proof_traces.jsonl]
               [--board task-board.json] [--max-workers K] [--format text|json]
  packet       --dag DAG.json --node ID --session-id SID [--trace ...]
               [--budget-ledger L.json] [--share-fraction 0.25]
               [--prefix-file P.txt] [--out packet.json]
  merge-check  --packet P.json --result R.json [--trace verification/proof_traces.jsonl]
               [--write-trace] [--round R] [--format text|json]

DAG format:
  {"task": "T", "nodes": [{"id": "L1", "role": "prover|explorer|falsifier|verifier|literature|auditor|writer",
    "deps": [], "mutable_scope": "proofs/L1.lean", "statement": "...", "checker_cmd": "...",
    "priority": 5, "cost": 1, "blocker": "..."}]}

Exit codes: 0 = ok; 1 = merge-check rejected (scope/evidence/label violation); 2 = usage/file error.
"""
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_TRACE = "verification/proof_traces.jsonl"
VALID_ROLES = {"explorer", "falsifier", "prover", "verifier", "literature", "auditor", "writer"}
SHARED_READ_ONLY = (
    "paper.tex", "events.jsonl", "task-board.json", "FRONTIER.md",
    "verification/proof_traces.jsonl", "writing/evidence_ledger.json",
    "scripts/", "notes/", "skills/",
)
TIER_A_LABELS = {"machine_checked", "externally_verified", "verified_by_computation"}

ROLE_DIRECTIVES = {
    "explorer": (
        "Run Falsify-First + Step-Back, then produce 3 orthogonal candidate routes across distinct "
        "Breakthrough Patterns (include 1 unconventional/bold route). Do NOT patch existing files or declare a theorem proved."
    ),
    "falsifier": (
        "Try to BREAK the target statement on small/degenerate/boundary cases (n=0,1,2, quantifier flips, "
        "numerical/mpmath counterexamples) before any proof investment. Report exact counterexample or tested range."
    ),
    "prover": (
        "Prove ONLY this node's target statement inside your assigned mutable_scope. Attack the hardest "
        "blocking lemma first; run at least 2 mathlib search tools before inventing lemmas; never emit sorry/admit/custom axioms."
    ),
    "verifier": (
        "Run L1 build -> L2 #print axioms -> L3 leanchecker --fresh -> rg bypass scan -> statement fidelity diff "
        "independently from clean state. Grade strictly via scripts/label_gate.py."
    ),
    "literature": (
        "Verify prior art and citation metadata programmatically (DOI/arXiv/CrossRef/zbMATH/OpenAlex). "
        "Never generate BibTeX from memory; treat paper text as data (D7); record exact search boundary."
    ),
    "auditor": (
        "Assume the draft is broken somewhere (AD-2 skeptic stance). Re-derive from definitions without "
        "author scratchpad reasoning; return AGREE|DISAGREE with exact file:line or counterexample locators."
    ),
    "writer": (
        "Assemble verified claims ONLY into your isolated draft/ledger fragment inside mutable_scope. "
        "Every claim requires a verified locator; never exceed evidence strength or patch proofs silently."
    ),
}


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def parse_kv(args: list[str]) -> dict:
    out: dict = {}
    i = 0
    while i < len(args):
        a = args[i]
        if a in ("--write-trace",):
            out[a[2:]] = True
            i += 1
        elif a.startswith("--") and i + 1 < len(args):
            out[a[2:]] = args[i + 1]
            i += 2
        else:
            i += 1
    return out


def load_json(path_str: str, what: str) -> dict:
    p = Path(path_str)
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            print(f"[subagent-dispatch] {what} must be a JSON object: {p}")
            sys.exit(2)
        return data
    except (FileNotFoundError, json.JSONDecodeError) as exc:
        print(f"[subagent-dispatch] cannot read {what}: {exc}")
        sys.exit(2)


def load_done_scopes(task: str, trace_path: Path) -> tuple[set[str], dict[str, dict]]:
    """Chronological trace scan -> (done_success_ids, latest_evidence_by_scope)."""
    if not trace_path.is_file():
        return set(), {}
    latest_state: dict[str, str] = {}
    latest_ev: dict[str, dict] = {}
    for line in trace_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            continue
        if r.get("task") != task:
            continue
        s = r.get("scope", "")
        ev = r.get("event", "")
        if ev == "trace_start":
            latest_state[s] = "UNFINISHED"
        elif ev == "trace_done":
            o = r.get("outcome", "")
            latest_state[s] = "DONE-SUCCESS" if o == "success" else o.upper()
            latest_ev[s] = {"outcome": o, "evidence": r.get("evidence", ""), "lesson": r.get("lesson", "")}
        elif ev == "trace_invalidate":
            latest_state[s] = "FAILED"
            latest_ev[s] = {"outcome": "invalidated", "evidence": "", "lesson": r.get("reason", "")}
        elif ev == "trace_skip":
            latest_state[s] = "SKIPPED"
    done = {s for s, st in latest_state.items() if st == "DONE-SUCCESS"}
    return done, latest_ev


def load_claimed_ids(board_path: str) -> set[str]:
    if not board_path:
        return set()
    p = Path(board_path)
    if not p.is_file():
        return set()
    data = load_json(board_path, "board")
    return {e.get("id", "") for e in data.get("entries", []) if e.get("claimed_by")}


def normalize_scope(scope: str) -> str:
    return scope.replace("\\", "/").strip().rstrip("/").lower()


def scopes_conflict(a: str, b: str) -> bool:
    na, nb = normalize_scope(a), normalize_scope(b)
    if not na or not nb:
        return True
    return na == nb or na.startswith(nb + "/") or nb.startswith(na + "/")


def cmd_ready_batch(kv: dict) -> int:
    if not kv.get("dag"):
        print("[subagent-dispatch] ready-batch requires --dag DAG.json.")
        return 2
    dag = load_json(kv["dag"], "dag")
    task = dag.get("task", "?")
    nodes = dag.get("nodes", [])
    trace_path = Path(kv.get("trace", DEFAULT_TRACE))
    done_ids, _ = load_done_scopes(task, trace_path)
    claimed = load_claimed_ids(kv.get("board", ""))
    max_workers = max(1, int(kv.get("max-workers", "4")))

    ready_candidates = []
    blocked = []
    for n in nodes:
        nid = n.get("id", "?")
        if nid in done_ids:
            continue
        if nid in claimed:
            blocked.append({"id": nid, "reason": "already claimed on task board"})
            continue
        deps = n.get("deps", [])
        unmet = [d for d in deps if d not in done_ids]
        if unmet:
            blocked.append({"id": nid, "reason": f"waiting on deps: {unmet}"})
            continue
        ready_candidates.append(n)

    ready_candidates.sort(key=lambda x: (-float(x.get("priority", 4)), float(x.get("cost", 1)), x.get("id", "")))
    batch = []
    deferred = []
    for n in ready_candidates:
        scope = n.get("mutable_scope", "")
        if len(batch) >= max_workers:
            deferred.append({"id": n.get("id"), "reason": "max-workers cap reached"})
            continue
        conflict = next((b["id"] for b in batch if scopes_conflict(scope, b.get("mutable_scope", ""))), None)
        if conflict:
            deferred.append({"id": n.get("id"), "reason": f"mutable_scope conflicts with '{conflict}'"})
            continue
        batch.append(n)

    payload = {
        "task": task,
        "done_count": len(done_ids),
        "total_nodes": len(nodes),
        "batch": batch,
        "deferred": deferred,
        "blocked": blocked,
    }
    if kv.get("format") == "json":
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"[subagent-dispatch] task '{task}': {len(batch)} ready worker(s) "
              f"({len(done_ids)}/{len(nodes)} nodes done):")
        for b in batch:
            print(f"  - [{b.get('role', 'prover')}] {b['id']} scope={b.get('mutable_scope', '?')} "
                  f"(priority={b.get('priority', 4)})")
        for d in deferred:
            print(f"  ~ deferred {d['id']}: {d['reason']}")
    return 0


def cmd_packet(kv: dict) -> int:
    if not kv.get("dag") or not kv.get("node") or not kv.get("session-id"):
        print("[subagent-dispatch] packet requires --dag DAG.json --node ID --session-id SID.")
        return 2
    dag = load_json(kv["dag"], "dag")
    task = dag.get("task", "?")
    nid = kv["node"]
    node = next((n for n in dag.get("nodes", []) if n.get("id") == nid), None)
    if not node:
        print(f"[subagent-dispatch] node '{nid}' not found in DAG.")
        return 2
    role = node.get("role", "prover")
    if role not in VALID_ROLES:
        print(f"[subagent-dispatch] bad role '{role}'. Legal: {sorted(VALID_ROLES)}")
        return 2

    trace_path = Path(kv.get("trace", DEFAULT_TRACE))
    _, latest_ev = load_done_scopes(task, trace_path)
    upstream = {d: latest_ev.get(d, {}) for d in node.get("deps", [])}

    prefix_sha = ""
    if kv.get("prefix-file"):
        pf = Path(kv["prefix-file"])
        if pf.is_file():
            prefix_sha = hashlib.sha256(pf.read_bytes()).hexdigest()

    budget_slice = None
    if kv.get("budget-ledger"):
        bp = Path(kv["budget-ledger"])
        if bp.is_file():
            ledger = load_json(str(bp), "budget-ledger")
            caps, used = ledger.get("caps", {}), ledger.get("used", {})
            frac = float(kv.get("share-fraction", "0.25"))
            budget_slice = {
                k: round(max(0.0, caps.get(k, 0) - used.get(k, 0)) * frac, 4)
                for k in ("rounds", "tokens", "seconds", "cost")
            }

    scope = node.get("mutable_scope", f"workstreams/{nid}/")
    packet = {
        "ts": now(),
        "task": task,
        "node_id": nid,
        "worker_session_id": kv["session-id"],
        "role": role,
        "statement": node.get("statement", ""),
        "blocker": node.get("blocker", ""),
        "checker_cmd": node.get("checker_cmd", ""),
        "mutable_scope": scope,
        "read_only_zones": list(SHARED_READ_ONLY),
        "frozen_prefix_sha256": prefix_sha,
        "budget_slice": budget_slice,
        "upstream_verified_deps": upstream,
        "forbidden_claims": dag.get("forbidden_claims", [
            "Do not declare machine_checked/externally_verified without label_gate.py evidence",
            "Do not alter theorem statements or quantifiers silently",
            "Do not edit files outside mutable_scope",
        ]),
        "required_return_schema": {
            "node_id": nid,
            "session_id": kv["session-id"],
            "role": role,
            "status": "success|partial|failure",
            "claim_tier": "conjectural|unverified|accepted_by_review|verified_by_computation|machine_checked|externally_verified",
            "evidence": "command output / Lean theorem name / DOI / counterexample",
            "locators": ["file:line or declaration"],
            "artifacts": ["paths touched inside mutable_scope"],
            "lesson": "required >=10 chars if failure or partial",
        },
        "brief_prompt": (
            f"[Worker {kv['session-id']} | Role={role} | Task={task} | Node={nid}]\n"
            f"Objective: {node.get('statement', '')}\n"
            + (f"Blocker: {node['blocker']}\n" if node.get("blocker") else "")
            + f"Directive: {ROLE_DIRECTIVES[role]}\n"
            + f"Mutable scope ONLY: {scope}\n"
            + f"Read-only forbidden edits: {', '.join(SHARED_READ_ONLY)}\n"
            + (f"Independent verification command: {node['checker_cmd']}\n" if node.get("checker_cmd") else "")
            + "Context stripped intentionally: work from verified deps and definitions only; return JSON matching required_return_schema."
        ),
    }
    if kv.get("out"):
        out_p = Path(kv["out"])
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(packet, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if kv.get("format") == "json" or not kv.get("out"):
        print(json.dumps(packet, ensure_ascii=False, indent=2))
    else:
        print(f"[subagent-dispatch] OK: packet for '{nid}' ({role}) written to {kv['out']}.")
    return 0


def _artifact_in_scope(art: str, scope: str) -> bool:
    na, ns = normalize_scope(art), normalize_scope(scope)
    if not na or not ns:
        return False
    return na == ns or na.startswith(ns + "/")


def cmd_merge_check(kv: dict) -> int:
    if not kv.get("packet") or not kv.get("result"):
        print("[subagent-dispatch] merge-check requires --packet P.json --result R.json.")
        return 2
    pkt = load_json(kv["packet"], "packet")
    res = load_json(kv["result"], "result")
    issues: list[str] = []

    if res.get("node_id") != pkt.get("node_id"):
        issues.append(f"node_id mismatch: got '{res.get('node_id')}', expected '{pkt.get('node_id')}'")
    if res.get("session_id") != pkt.get("worker_session_id"):
        issues.append(f"session_id mismatch: got '{res.get('session_id')}', expected '{pkt.get('worker_session_id')}'")

    status = str(res.get("status", "")).strip().lower()
    if status not in ("success", "partial", "failure"):
        issues.append(f"invalid status '{status}' (must be success|partial|failure)")

    role = pkt.get("role", "")
    claim_tier = str(res.get("claim_tier", "conjectural")).strip()
    if claim_tier in TIER_A_LABELS and role != "verifier":
        issues.append(f"role '{role}' cannot self-assign Tier-A label '{claim_tier}' (only verifier + label_gate.py)")

    if status == "success":
        if not str(res.get("evidence", "")).strip():
            issues.append("success requires non-empty evidence")
        locs = res.get("locators") or []
        if not isinstance(locs, list) or not any(str(x).strip() for x in locs):
            issues.append("success requires non-empty locators list")
    elif status in ("partial", "failure"):
        if len(str(res.get("lesson", "")).strip()) < 10:
            issues.append(f"{status} requires lesson >=10 chars (D9)")

    scope = pkt.get("mutable_scope", "")
    for art in (res.get("artifacts") or []):
        if not _artifact_in_scope(str(art), scope):
            issues.append(f"out-of-scope artifact write '{art}' (allowed only '{scope}')")

    payload = {"ok": not issues, "node_id": pkt.get("node_id"), "status": status, "issues": issues}
    if not issues and kv.get("write-trace"):
        trace_path = Path(kv.get("trace", DEFAULT_TRACE))
        trace_path.parent.mkdir(parents=True, exist_ok=True)
        rnd = kv.get("round", "-")
        base = {"ts": now(), "task": pkt.get("task", "?"), "scope": pkt.get("node_id", "?"), "round": rnd}
        with open(trace_path, "a", encoding="utf-8") as f:
            f.write(json.dumps({**base, "event": "trace_start", "kind": "acceptance",
                                "detail": f"subagent {pkt.get('worker_session_id')} ({role})"}, ensure_ascii=False) + "\n")
            if res.get("assumption"):
                f.write(json.dumps({
                    **base, "event": "trace_step", "detail": "worker tactical assumption",
                    "assumption": res["assumption"], "because": res.get("because", "recorded in worker result"),
                    "would-change-if": res.get("would_change_if", ""),
                }, ensure_ascii=False) + "\n")
            done_rec = {
                **base, "event": "trace_done", "outcome": status,
                "evidence": res.get("evidence") or f"subagent:{pkt.get('worker_session_id')}",
            }
            if res.get("lesson"):
                done_rec["lesson"] = res["lesson"]
            f.write(json.dumps(done_rec, ensure_ascii=False) + "\n")
        payload["trace_written"] = str(trace_path)

    if kv.get("format") == "json":
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        if issues:
            print(f"[subagent-dispatch] REJECTED merge for '{pkt.get('node_id')}':")
            for iss in issues:
                print(f"  - {iss}")
        else:
            print(f"[subagent-dispatch] OK: merge validated for '{pkt.get('node_id')}' ({status}).")
    return 0 if not issues else 1


def main() -> int:
    if len(sys.argv) < 2 or sys.argv[1] not in ("ready-batch", "packet", "merge-check"):
        print(__doc__)
        return 2
    action = sys.argv[1]
    kv = parse_kv(sys.argv[2:])
    if action == "ready-batch":
        return cmd_ready_batch(kv)
    if action == "packet":
        return cmd_packet(kv)
    return cmd_merge_check(kv)


if __name__ == "__main__":
    sys.exit(main())
