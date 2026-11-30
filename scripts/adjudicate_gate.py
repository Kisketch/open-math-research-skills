#!/usr/bin/env python3
"""adjudicate_gate.py — dual adversarial adjudication, escalation queue, and novelty gate.

Enforces full-auto-spec.md §4.1(a), §4.4, §4.5(6), and §5:
- dual-verdict: isolated AD-1 (advocate) vs AD-2 (adversary); fail-closed to CONSERVATIVE_DEFAULT
  on missing AD-2 or --producer-session, session/family contamination, missing locators,
  or any DISAGREE. Session IDs and locators must be text, and null never counts. IDs are
  printable ASCII without spaces and are compared without case. They are self-reported; the
  gate only checks that they differ.
- queue-add / queue-list / queue-resolve: append-only autopilot/escalation-queue.jsonl writer.
  A queue with a damaged record, a repeated entry, or an annotation that does not follow its
  entry is an error (exit 2), because skipping it could hide an entry.
- novelty-check: text-similarity screen against deadends.md & conjectures/bold/. It compares
  headings, lines, paragraphs and table cells (the route column if there is one), never a
  whole file; Chinese, Japanese and Korean use character pairs. Containment counts only
  between texts of similar length. An exact repeat of one of these always matches, however
  short, and so does one of the parts of a heading or line separated by ":", "|" or a dash.
  Case, spacing, outer punctuation and Markdown marks are ignored. It can miss reworded
  routes, so "novel" never replaces a manual dead-end review.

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
import importlib.util
import json
import re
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

VALID_TRIGGERS = {"T1", "T2", "T3", "T4", "T5", "T6", "T7", "domain1", "domain2", "domain3", "domain4", "domain5"}
QUEUE_TIERS = {"normal", "highest"}
QUEUE_ACTIONS = {"none", "review", "release", "approve-guard-change"}
OPTIONS = {
    "dual-verdict": {"subject", "trigger", "ad1", "ad2", "producer-session", "queue", "round-log", "out", "format"},
    "queue-add": {"queue", "tier", "source", "mechanism", "outcome", "action", "dissent"},
    "queue-list": {"queue", "format"},
    "queue-resolve": {"queue", "entry-id", "status", "note"},
    "novelty-check": {"candidate", "candidate-file", "deadends", "quarantine", "threshold", "format"},
}
FLAGS = {"dual-verdict": {"require-cross-family"}, "queue-list": {"open"}}
RESOLVE_STATES = {"annotated:approved", "annotated:rejected", "resolved"}

STOPWORDS = {
    "the", "a", "an", "of", "to", "in", "for", "and", "or", "with", "via", "by", "on", "is",
    "are", "that", "this", "from", "failed", "failure", "attempt", "route", "conjecture",
}


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def load_json_arg(arg: str, label: str) -> tuple[dict | None, str]:
    try:
        # Inline JSON must not be probed as a path: some file systems raise an error for it.
        obj = guard.parse_json(arg, label) if arg.lstrip().startswith("{") else guard.read_json(arg, label)
    except guard.GuardError as exc:
        return None, str(exc)
    return (obj, "") if isinstance(obj, dict) else (None, f"{label}: JSON must be an object")


def append_jsonl(path: Path, rec: dict) -> None:
    guard.append_records(path, [rec], str(path))


def read_jsonl(path: Path) -> list[dict]:
    recs = guard.read_records(path, f"queue {path}")
    seen: set[str] = set()
    for i, r in enumerate(recs, 1):
        eid = r.get("entry_id")
        if r.get("type") == "annotation":
            ok = guard.clean(eid) and eid in seen and guard.clean(r.get("status")) and isinstance(r.get("note", ""), str)
        else:
            ok = (guard.clean(eid) and eid not in seen and isinstance(r.get("decision"), dict) and all(
                isinstance(r.get(k), str) for k in ("tier", "status", "source", "required_human_action")))
        if not ok:
            raise guard.GuardError(f"queue {path}: record {i} is out of order or repeated, or has a missing or "
                                   "wrongly typed field")
        seen.add(eid)
    return recs


def validate_verdict_obj(obj: dict | None, role: str) -> tuple[bool, str]:
    if obj is None:
        return False, f"{role} missing"
    v = guard.clean(obj.get("verdict")).upper()
    if v not in ("AGREE", "DISAGREE"):
        return False, f"{role} bad verdict {obj.get('verdict')!r} (must be AGREE|DISAGREE)"
    locs = obj.get("locators") or obj.get("reason_ref")
    if not guard.clean(locs) and not (isinstance(locs, list) and locs and all(guard.clean(x) for x in locs)):
        return False, f"{role} missing structured locator (file:line / declaration / counterexample ref)"
    if not guard.valid_session(obj.get("session_id")):
        return False, f"{role} has no valid session_id for isolation verification (printable ASCII, no spaces)"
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
        s1, s2 = guard.session_key(ad1["session_id"]), guard.session_key(ad2["session_id"])
        if s1 == s2:
            reasons.append(f"isolation breach: AD-1 and AD-2 share session_id '{s1}'")
        if not producer_sid:
            reasons.append("isolation unverified: --producer-session is missing")
        elif not guard.valid_session(producer_sid):
            reasons.append("isolation unverified: --producer-session is not a valid session ID")
        elif guard.session_key(producer_sid) in (s1, s2):
            reasons.append(f"isolation breach: adjudicator shares producer session_id '{producer_sid}'")
        if require_cross:
            f1, f2 = (guard.text_key(guard.clean(ad.get("model_family"))) for ad in (ad1, ad2))
            if not f1 or not f2:
                reasons.append("cross-family check failed: missing model_family (REVIEW_UNAVAILABLE)")
            elif f1 == f2:
                reasons.append(f"cross-family check failed: AD-1 and AD-2 share family '{f1}'")

    v1 = guard.clean(ad1.get("verdict")).upper() if (ok1 and ad1) else "UNAVAILABLE"
    v2 = guard.clean(ad2.get("verdict")).upper() if (ok2 and ad2) else "UNAVAILABLE"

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
# Containment in a much longer text means little, because a few shared common words would
# look like a match. So up to 2 times the length any containment counts, up to 4 times only
# near-total containment does, and beyond that none does.
MAX_LENGTH_RATIO, MAX_LENGTH_RATIO_IF_FULL, FULL_CONTAINMENT = 2, 4, 0.9
MIN_TEXT = 12  # shorter text only counts when it is an exact repeat
ROUTE_HEADERS = {"route", "routes", "approach", "路线", "失败路线"}
ROUTE_WORDS, REASON_WORDS = ("route", "approach", "路线"), ("reason", "why", "cause", "原因", "理由", "步骤")


def similarity(a: str, b: str) -> float:
    """Max of Jaccard and containment; containment needs enough tokens and similar lengths."""
    sa, sb = guard.tokens(a, STOPWORDS), guard.tokens(b, STOPWORDS)
    if not sa or not sb:
        return 0.0
    common = len(sa & sb)
    score = common / len(sa | sb)
    smaller = min(len(sa), len(sb))
    contained, ratio = common / smaller, max(len(sa), len(sb)) / smaller
    if smaller >= MIN_CONTAINMENT_TOKENS and ratio <= (
            MAX_LENGTH_RATIO_IF_FULL if contained >= FULL_CONTAINMENT else MAX_LENGTH_RATIO):
        score = max(score, contained)
    return score


DIVIDER = re.compile(r"\s*:?-+:?\s*")


def _cells(line: str) -> list[str]:
    """Table cells, with or without outer pipes."""
    parts = [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line.strip())]
    return parts[1 if parts[0] == "" else 0:-1 if parts[-1] == "" else None]


def _is_divider(line: str) -> bool:
    cells = _cells(line) if "|" in line else []
    return bool(cells) and all(DIVIDER.fullmatch(c) for c in cells)


def _route_column(heads: list[str]) -> int | None:
    heads = [guard.text_key(h) for h in heads]
    exact = [i for i, h in enumerate(heads) if h in ROUTE_HEADERS]
    similar = [i for i, h in enumerate(heads) if any(w in h for w in ROUTE_WORDS)
               and not any(w in h for w in REASON_WORDS)]
    return (exact or similar or [None])[0]


def text_entries(text: str, name: str) -> list[tuple[str, str]]:
    """(source, text) for each heading, line, paragraph and table cell, and for parts of lines.

    closest_entry() uses text shorter than MIN_TEXT only for exact repeats. Parts of lines,
    and cells outside a table's route column, are marked as exact-only by a NUL prefix.
    """
    lines = text.replace("\r\n", "\n").split("\n")
    out: list[tuple[str, str]] = []
    paragraph: list[str] = []
    start = 0
    route_col: int | None = None
    in_table = False

    def end_paragraph() -> None:
        if len(paragraph) > 1:
            out.append((f"{name}:L{start}", " ".join(paragraph)))
        paragraph.clear()

    for idx, raw in enumerate(lines, 1):
        s = raw.strip()
        src = f"{name}:L{idx}"
        following = lines[idx] if idx < len(lines) else ""
        if _is_divider(s):
            continue
        outer = s.startswith("|") and s.endswith("|") and len(s) > 1
        if not in_table and "|" in s and _is_divider(following):
            end_paragraph()
            in_table, route_col = True, _route_column(_cells(s))
            continue
        if outer or (in_table and "|" in s):
            end_paragraph()
            in_table = True
            cells = _cells(s)
            for i, c in enumerate(cells):
                if c:
                    use = route_col is None or route_col >= len(cells) or i == route_col
                    out.append((src, c if use else "\0" + c))
            continue
        in_table, route_col = False, None
        if not s:
            end_paragraph()
            continue
        out.append((src, s))
        parts = re.split(r"\s*[:：|]\s*|\s+-+\s+|\s*[–—]+\s*", s)
        # A heading such as "D3: route" records the route after a label, so keep the rest whole too.
        out.extend((src, "\0" + p) for p in {*parts, *re.split(r"[:：–—]|\s-\s", s, maxsplit=1)[1:]}
                   if p and p != s)
        if s.startswith("#"):
            end_paragraph()
            continue
        if not paragraph or re.match(r"(?:[-*+•>]|\d+[.)、])\s", s):
            end_paragraph()
            start = idx
        paragraph.append(s)
    end_paragraph()
    return out


def collect_corpus(deadends_path: str, quarantine_dir: str) -> list[tuple[str, str]]:
    corpus: list[tuple[str, str]] = []
    files: list[tuple[str, Path]] = []
    if deadends_path:
        files.append((Path(deadends_path).name, Path(deadends_path)))
    if quarantine_dir:
        if not Path(quarantine_dir).is_dir():
            raise guard.GuardError(f"--quarantine directory not found: {quarantine_dir}")
        files += [(str(fp), fp) for fp in sorted(Path(quarantine_dir).rglob("*"))
                  if fp.is_file() and fp.suffix in (".md", ".txt", ".lean", ".py", ".json")]
    for name, fp in files:
        try:
            corpus.extend(text_entries(guard.decode(fp.read_bytes(), str(fp)), name))
        except OSError as exc:
            raise guard.GuardError(f"cannot read {fp}: {exc}") from None
    return corpus


def closest_entry(text: str, corpus: list[tuple[str, str]]) -> tuple[float, str]:
    best_sim, best_src = 0.0, ""
    key = guard.exact_key(text)
    for src, ref in corpus:
        exact_only = ref.startswith("\0")
        ref = ref.lstrip("\0")
        if key and guard.exact_key(ref) == key:
            return 1.0, src
        if exact_only or len(ref) < MIN_TEXT:
            continue
        sim = similarity(text, ref)
        if sim > best_sim:
            best_sim, best_src = sim, src
    return best_sim, best_src


def cmd_novelty_check(kv: dict) -> int:
    cand = kv.get("candidate", "").strip()
    if not cand and kv.get("candidate-file"):
        try:
            cand = guard.decode(Path(kv["candidate-file"]).read_bytes(), "candidate file").strip()
        except OSError as exc:
            raise guard.GuardError(f"cannot read the candidate file: {exc}") from None
    if not cand:
        print("[adjudicate-gate] novelty-check requires --candidate TEXT or --candidate-file PATH.")
        return 2
    threshold = guard.number(kv, "threshold", 0.60, float)
    if not 0 < threshold <= 1:
        raise guard.GuardError("--threshold must be above 0 and at most 1")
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
    if len(sys.argv) < 2 or sys.argv[1] not in OPTIONS:
        print(__doc__)
        return 2
    action = sys.argv[1]
    kv = guard.parse_options(sys.argv[2:], OPTIONS[action], FLAGS.get(action, set()))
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
    guard.run_main(main, "adjudicate-gate")
