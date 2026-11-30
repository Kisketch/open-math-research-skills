#!/usr/bin/env python3
"""adjudicate_gate.py — dual adversarial adjudication, escalation queue, and novelty gate.

Enforces full-auto-spec.md §4.1(a), §4.4, §4.5(6), and §5:
- dual-verdict: isolated AD-1 (advocate) vs AD-2 (adversary); fail-closed to CONSERVATIVE_DEFAULT
  on missing AD-2 or --producer-session, session/family contamination, missing locators,
  or any DISAGREE. Session IDs are self-reported; the gate only checks that they differ.
- queue-add / queue-list / queue-resolve: append-only autopilot/escalation-queue.jsonl writer.
- novelty-check: text-similarity screen against deadends.md & conjectures/bold/. In Markdown
  tables it compares the route column (or each cell if there is none); Chinese uses character
  bigrams. It can miss reworded routes, so "novel" never replaces a manual dead-end review.

Subcommands (run with python -I from suite root):
  dual-verdict  --subject S --trigger T1|...|T7|domain1..5 --ad1 A1.json [--ad2 A2.json]
                --producer-session SID [--require-cross-family]
                [--queue autopilot/escalation-queue.jsonl] [--round-log R.jsonl] [--out V.json]
  queue-add     --queue Q.jsonl --tier normal|highest --source T1..T9|INV-n --mechanism M
                --outcome O --action none|review|release|approve-guard-change [--dissent D]
  queue-list    --queue Q.jsonl [--open] [--format text|json]
  queue-resolve --queue Q.jsonl --entry-id ID --status annotated:approved|annotated:rejected|resolved [--note N]
  novelty-check (--candidate TEXT | --candidate-file PATH) [--deadends PATH] [--quarantine DIR]
                [--threshold 0.60] [--format text|json]

Exit codes: dual-verdict 0=EXECUTE, 3=CONSERVATIVE_DEFAULT; novelty-check 0=novel, 1=duplicate; 2=usage error.
"""
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

VALID_TRIGGERS = {"T1", "T2", "T3", "T4", "T5", "T6", "T7", "domain1", "domain2", "domain3", "domain4", "domain5"}
QUEUE_TIERS = {"normal", "highest"}
QUEUE_ACTIONS = {"none", "review", "release", "approve-guard-change"}
RESOLVE_STATES = {"annotated:approved", "annotated:rejected", "resolved"}

STOPWORDS = {
    "the", "a", "an", "of", "to", "in", "for", "and", "or", "with", "via", "by", "on", "is",
    "are", "that", "this", "from", "failed", "failure", "attempt", "route", "conjecture",
}


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def parse_kv(args: list[str]) -> dict:
    out: dict = {}
    i = 0
    while i < len(args):
        a = args[i]
        if a in ("--require-cross-family", "--open"):
            out[a[2:]] = True
            i += 1
        elif a.startswith("--") and i + 1 < len(args):
            out[a[2:]] = args[i + 1]
            i += 2
        else:
            i += 1
    return out


def load_json_arg(arg: str, label: str) -> tuple[dict | None, str]:
    try:
        # Inline JSON must not be probed as a path: some file systems raise an error for it.
        inline = arg.lstrip().startswith("{")
        raw = arg if inline else Path(arg).read_text(encoding="utf-8")
        obj = json.loads(raw)
        if not isinstance(obj, dict):
            return None, f"{label}: JSON must be an object"
        return obj, ""
    except (OSError, json.JSONDecodeError) as exc:
        return None, f"{label}: invalid JSON ({exc})"


def append_jsonl(path: Path, rec: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def read_jsonl(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return out


def validate_verdict_obj(obj: dict | None, role: str) -> tuple[bool, str]:
    if obj is None:
        return False, f"{role} missing"
    v = str(obj.get("verdict", "")).upper().strip()
    if v not in ("AGREE", "DISAGREE"):
        return False, f"{role} bad verdict '{v}' (must be AGREE|DISAGREE)"
    locs = obj.get("locators") or obj.get("reason_ref")
    if isinstance(locs, list):
        has_loc = any(str(x).strip() for x in locs)
    else:
        has_loc = bool(str(locs or "").strip())
    if not has_loc:
        return False, f"{role} missing structured locator (file:line / declaration / counterexample ref)"
    if not str(obj.get("session_id", "")).strip():
        return False, f"{role} missing session_id for isolation verification"
    return True, ""


def build_queue_entry(tier: str, source: str, mechanism: str, outcome: str,
                      dissent: str | None, action: str, context: dict | None = None) -> dict:
    raw = f"{now()}|{source}|{outcome}|{dissent or ''}".encode("utf-8")
    eid = "eq-" + hashlib.sha256(raw).hexdigest()[:12]
    return {
        "ts": now(),
        "entry_id": eid,
        "tier": tier,
        "source": source,
        "decision": {
            "mechanism": mechanism,
            "outcome": outcome,
            "dissent": dissent,
        },
        "context": context or {"artifact_hashes": [], "round_log_ref": ""},
        "required_human_action": action,
        "status": "open",
    }


def cmd_dual_verdict(kv: dict) -> int:
    subject = kv.get("subject", "").strip()
    trigger = kv.get("trigger", "").strip()
    if not subject or trigger not in VALID_TRIGGERS or not kv.get("ad1"):
        print("[adjudicate-gate] dual-verdict requires --subject S --trigger T1..T7|domain1..5 --ad1 A1.json.")
        return 2
    producer_sid = kv.get("producer-session", "").strip()
    require_cross = bool(kv.get("require-cross-family"))

    ad1, err1 = load_json_arg(kv["ad1"], "AD-1")
    ad2, err2 = (load_json_arg(kv["ad2"], "AD-2") if kv.get("ad2") else (None, "AD-2 missing"))

    reasons: list[str] = []
    ok1, m1 = validate_verdict_obj(ad1, "AD-1")
    ok2, m2 = validate_verdict_obj(ad2, "AD-2")
    if err1:
        reasons.append(err1)
    elif not ok1:
        reasons.append(m1)
    if err2:
        reasons.append(err2)
    elif not ok2:
        reasons.append(m2)

    if ok1 and ok2 and ad1 and ad2:
        s1, s2 = str(ad1["session_id"]).strip(), str(ad2["session_id"]).strip()
        if s1 == s2:
            reasons.append(f"isolation breach: AD-1 and AD-2 share session_id '{s1}'")
        if not producer_sid:
            reasons.append("isolation unverified: --producer-session is missing")
        elif producer_sid in (s1, s2):
            reasons.append(f"isolation breach: adjudicator shares producer session_id '{producer_sid}'")
        if require_cross:
            f1 = str(ad1.get("model_family", "")).strip().lower()
            f2 = str(ad2.get("model_family", "")).strip().lower()
            if not f1 or not f2:
                reasons.append("cross-family check failed: missing model_family (REVIEW_UNAVAILABLE)")
            elif f1 == f2:
                reasons.append(f"cross-family check failed: AD-1 and AD-2 share family '{f1}'")

    v1 = str(ad1.get("verdict", "")).upper().strip() if (ok1 and ad1) else "UNAVAILABLE"
    v2 = str(ad2.get("verdict", "")).upper().strip() if (ok2 and ad2) else "UNAVAILABLE"

    if not reasons and v1 == "AGREE" and v2 == "AGREE":
        outcome = "EXECUTE"
        default_applied = False
        mechanism = "dual-verdict"
        dissent = None
    else:
        outcome = "CONSERVATIVE_DEFAULT"
        default_applied = True
        mechanism = "conservative-default"
        dissent_parts = list(reasons)
        if ok1 and ad1 and v1 == "DISAGREE":
            dissent_parts.append(f"AD-1 DISAGREE: {ad1.get('reason', ad1.get('locators'))}")
        if ok2 and ad2 and v2 == "DISAGREE":
            dissent_parts.append(f"AD-2 DISAGREE: {ad2.get('reason', ad2.get('locators'))}")
        dissent = " | ".join(dissent_parts) if dissent_parts else "verdict mismatch"

    result = {
        "ts": now(),
        "type": "dual_adjudication",
        "subject": subject,
        "trigger": trigger,
        "outcome": outcome,
        "default_applied": default_applied,
        "mechanism": mechanism,
        "verdicts": [
            {"instance": "AD-1", "verdict": v1, "session_id": ad1.get("session_id") if ad1 else None,
             "locators": ad1.get("locators") if ad1 else None},
            {"instance": "AD-2", "verdict": v2, "session_id": ad2.get("session_id") if ad2 else None,
             "locators": ad2.get("locators") if ad2 else None},
        ],
        "dissent": dissent,
    }

    if kv.get("round-log"):
        append_jsonl(Path(kv["round-log"]), result)

    if kv.get("queue") and (default_applied or trigger in ("T1", "T3", "T4")):
        action = "release" if trigger == "T4" else ("review" if (default_applied or trigger in ("T1", "T3")) else "none")
        q_entry = build_queue_entry(
            tier="normal",
            source=trigger,
            mechanism=mechanism,
            outcome=f"{subject} -> {outcome}",
            dissent=dissent,
            action=action,
            context={"artifact_hashes": [], "round_log_ref": kv.get("round-log", "")},
        )
        append_jsonl(Path(kv["queue"]), q_entry)
        result["queue_entry_id"] = q_entry["entry_id"]

    if kv.get("out"):
        out_p = Path(kv["out"])
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if kv.get("format") == "json":
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"[adjudicate-gate] {subject} ({trigger}): {outcome} [AD-1={v1}, AD-2={v2}]")
        if dissent:
            print(f"  dissent: {dissent}")
    return 0 if outcome == "EXECUTE" else 3


def cmd_queue_add(kv: dict) -> int:
    qpath = kv.get("queue", "autopilot/escalation-queue.jsonl")
    tier = kv.get("tier", "normal")
    source = kv.get("source", "")
    mechanism = kv.get("mechanism", "conservative-default")
    outcome = kv.get("outcome", "")
    action = kv.get("action", "review")
    if tier not in QUEUE_TIERS or not source or not outcome or action not in QUEUE_ACTIONS:
        print("[adjudicate-gate] queue-add requires --tier normal|highest --source S --outcome O [--action ...].")
        return 2
    entry = build_queue_entry(tier, source, mechanism, outcome, kv.get("dissent"), action)
    append_jsonl(Path(qpath), entry)
    print(f"[adjudicate-gate] OK: queued {entry['entry_id']} ({tier}, {source}, action={action}).")
    return 0


def reconstruct_queue(records: list[dict]) -> list[dict]:
    by_id: dict[str, dict] = {}
    order: list[str] = []
    for r in records:
        eid = r.get("entry_id")
        if not eid:
            continue
        if r.get("type") == "annotation" and eid in by_id:
            by_id[eid]["status"] = r.get("status", by_id[eid]["status"])
            if r.get("note"):
                by_id[eid]["note"] = r["note"]
        elif eid not in by_id:
            by_id[eid] = dict(r)
            order.append(eid)
    return [by_id[eid] for eid in order]


def cmd_queue_list(kv: dict) -> int:
    qpath = Path(kv.get("queue", "autopilot/escalation-queue.jsonl"))
    entries = reconstruct_queue(read_jsonl(qpath))
    if kv.get("open"):
        entries = [e for e in entries if e.get("status") == "open"]
    if kv.get("format") == "json":
        print(json.dumps({"entries": entries}, ensure_ascii=False, indent=2))
    else:
        print(f"[adjudicate-gate] escalation queue ({len(entries)} item(s)):")
        for e in entries:
            print(f"  {e['entry_id']} [{e['tier']}/{e['status']}] {e['source']} "
                  f"action={e['required_human_action']} — {e['decision'].get('outcome', '')}")
    return 0


def cmd_queue_resolve(kv: dict) -> int:
    qpath = Path(kv.get("queue", "autopilot/escalation-queue.jsonl"))
    eid = kv.get("entry-id", "").strip()
    status = kv.get("status", "").strip()
    if not eid or status not in RESOLVE_STATES:
        print(f"[adjudicate-gate] queue-resolve requires --entry-id ID --status {'|'.join(sorted(RESOLVE_STATES))}.")
        return 2
    entries = reconstruct_queue(read_jsonl(qpath))
    if not any(e.get("entry_id") == eid for e in entries):
        print(f"[adjudicate-gate] entry '{eid}' not found in {qpath}.")
        return 1
    ann = {"ts": now(), "type": "annotation", "entry_id": eid, "status": status}
    if kv.get("note"):
        ann["note"] = kv["note"]
    append_jsonl(qpath, ann)
    print(f"[adjudicate-gate] OK: appended resolution {eid} -> {status}.")
    return 0


MIN_CONTAINMENT_TOKENS = 6
ROUTE_HEADERS = {"route", "routes", "approach", "路线", "失败路线"}


def tokenize(text: str) -> list[str]:
    """Latin words plus Chinese character bigrams (Chinese text has no spaces)."""
    out: list[str] = []
    for tok in re.findall(r"[a-z0-9_]+|[\u3400-\u9fff]+", text.lower()):
        if tok[0] >= "\u3400":
            out.extend(tok[i:i + 2] for i in range(len(tok) - 1))
        elif tok not in STOPWORDS and len(tok) > 1:
            out.append(tok)
    return out


def similarity(a: str, b: str) -> float:
    """Max of Jaccard and containment; containment needs enough tokens to be meaningful."""
    sa, sb = set(tokenize(a)), set(tokenize(b))
    if not sa or not sb:
        return 0.0
    common = len(sa & sb)
    score = common / len(sa | sb)
    smaller = min(len(sa), len(sb))
    if smaller >= MIN_CONTAINMENT_TOKENS:
        score = max(score, common / smaller)
    return score


def _cells(line: str) -> list[str]:
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line.strip())[1:-1]]


def deadend_entries(text: str, name: str) -> list[tuple[str, str]]:
    """One entry per prose line; for tables, the route column or each cell if there is none."""
    lines = text.splitlines()
    out: list[tuple[str, str]] = []
    route_col: int | None = None
    in_table = False
    for idx, raw in enumerate(lines, 1):
        s = raw.strip()
        if not (s.startswith("|") and s.endswith("|") and len(s) > 1):
            in_table, route_col = False, None
            if len(s) >= 12 and not s.startswith("#"):
                out.append((f"{name}:L{idx}", s))
            continue
        cells = _cells(s)
        if cells and all(re.fullmatch(r":?-+:?", c) for c in cells):
            continue
        following = lines[idx].strip() if idx < len(lines) else ""
        if not in_table:
            in_table = True
            heads = _cells(following) if following.startswith("|") else []
            if heads and all(re.fullmatch(r":?-+:?", c) for c in heads):
                route_col = next((i for i, c in enumerate(cells) if c.lower() in ROUTE_HEADERS), None)
                continue
        if route_col is not None and route_col < len(cells):
            chosen = [cells[route_col]]
        else:
            chosen = [c for c in cells if len(c) >= 12]
        out.extend((f"{name}:L{idx}", c) for c in chosen if c)
    return out


def collect_corpus(deadends_path: str, quarantine_dir: str) -> list[tuple[str, str]]:
    corpus: list[tuple[str, str]] = []
    if deadends_path:
        dp = Path(deadends_path)
        if dp.is_file():
            corpus.extend(deadend_entries(dp.read_text(encoding="utf-8", errors="replace"), dp.name))
    if quarantine_dir:
        qd = Path(quarantine_dir)
        if qd.is_dir():
            for fp in sorted(qd.rglob("*")):
                if fp.is_file() and fp.suffix in (".md", ".txt", ".lean", ".py", ".json"):
                    txt = fp.read_text(encoding="utf-8", errors="replace").strip()
                    if txt:
                        corpus.append((str(fp), txt[:2000]))
    return corpus


def closest_entry(text: str, corpus: list[tuple[str, str]]) -> tuple[float, str]:
    best_sim, best_src = 0.0, ""
    for src, ref in corpus:
        sim = similarity(text, ref)
        if sim > best_sim:
            best_sim, best_src = sim, src
    return best_sim, best_src


def cmd_novelty_check(kv: dict) -> int:
    cand = kv.get("candidate", "").strip()
    if not cand and kv.get("candidate-file"):
        cf = Path(kv["candidate-file"])
        if not cf.is_file():
            print(f"[adjudicate-gate] candidate file not found: {cf}")
            return 2
        cand = cf.read_text(encoding="utf-8", errors="replace").strip()
    if not cand:
        print("[adjudicate-gate] novelty-check requires --candidate TEXT or --candidate-file PATH.")
        return 2
    threshold = float(kv.get("threshold", "0.60"))
    for key in ("deadends", "quarantine"):
        if kv.get(key) and not Path(kv[key]).exists():
            print(f"[adjudicate-gate] --{key} path not found: {kv[key]}")
            return 2
    corpus = collect_corpus(kv.get("deadends", ""), kv.get("quarantine", ""))
    best_sim, best_src = closest_entry(cand, corpus)
    novel = best_sim < threshold
    payload = {"novel": novel, "max_similarity": round(best_sim, 3),
               "threshold": threshold, "closest_source": best_src}
    if kv.get("format") == "json":
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        tag = ("NO NEAR-DUPLICATE FOUND (text check only; still review dead ends by hand)"
               if novel else "REJECTED (near-duplicate)")
        print(f"[adjudicate-gate] {tag}: max_similarity={best_sim:.3f} (threshold={threshold})"
              + (f" closest={best_src}" if best_src else ""))
    return 0 if novel else 1


def main() -> int:
    actions = ("dual-verdict", "queue-add", "queue-list", "queue-resolve", "novelty-check")
    if len(sys.argv) < 2 or sys.argv[1] not in actions:
        print(__doc__)
        return 2
    action = sys.argv[1]
    kv = parse_kv(sys.argv[2:])
    if action == "dual-verdict":
        return cmd_dual_verdict(kv)
    if action == "queue-add":
        return cmd_queue_add(kv)
    if action == "queue-list":
        return cmd_queue_list(kv)
    if action == "queue-resolve":
        return cmd_queue_resolve(kv)
    return cmd_novelty_check(kv)


if __name__ == "__main__":
    sys.exit(main())
