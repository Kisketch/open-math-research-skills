#!/usr/bin/env python3
"""pattern_triage.py — mechanical Breakthrough-Pattern matcher & Explore/Audit scaffold gate.

Parses notes/breakthrough-patterns.md directly (Pattern 1–12), maps obstruction
signals to structurally distinct breakthrough patterns, generates Claude-style
Explore+Falsification+CoVe scaffolds, and rejects shallow/duplicate routes.

Subcommands (run with python -I from suite root):
  match          --blocker TEXT [--patterns PATH] [--failed P1,P2] [--top N] [--format text|json]
  scaffold       --task T --statement TEXT --blocker TEXT [--patterns PATH] [--out S.json]
  check-scaffold --input S.json [--require-audit] [--max-overlap 0.55] [--format text|json]

Exit codes: 0 = ok/valid; 1 = scaffold rejected (shallow/duplicate); 2 = usage/file error.
"""
import importlib.util
import json
import re
import sys
from pathlib import Path


def _load_guard():
    """Load guard_lib.py by path: `python -I` keeps scripts/ off sys.path."""
    spec = importlib.util.spec_from_file_location("guard_lib", Path(__file__).resolve().with_name("guard_lib.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


guard = _load_guard()

DEFAULT_PATTERNS = Path(__file__).resolve().parent.parent / "notes" / "breakthrough-patterns.md"

# Signal keyword weights per Pattern ID (mirrors §1 quick-reference table + §2 pre-flight signals)
SIGNAL_MAP: dict[str, tuple[str, ...]] = {
    "Pattern 1": (
        "indistinguishable", "invariant", "blind spot", "equivalent", "equivalence",
        "companion", "mutant", "trace", "dual", "isomorphic", "represent", "battlefield",
    ),
    "Pattern 2": (
        "exponential loss", "diverge", "averaging", "entropy", "cardinality", "measure",
        "logarithmic average", "probability", "distribution", "random variable", "shannon", "pfr",
    ),
    "Pattern 3": (
        "polynomial", "exponential wall", "finite field", "rank", "slice rank", "degree",
        "algebraize", "incidence", "partitioning", "nonlinear", "dimension", "nullstellensatz",
    ),
    "Pattern 4": (
        "near-optimal", "magic function", "one step short", "interpolat", "modular form",
        "sign matrix", "interlacing", "symmetric", "conditional proof", "eigenvalue", "spectral",
    ),
    "Pattern 5": (
        "counterexample configuration", "sticky", "overlap", "slab", "epsilon", "structure wall",
        "mass budget", "sieve", "scale induction", "structure theorem", "convex", "kakeya",
    ),
    "Pattern 6": (
        "astronomical", "clique", "coloring", "sat", "drat", "certificate", "ilp", "lp",
        "symmetry breaking", "automorphism", "cube-and-conquer", "finitize", "formalize",
    ),
    "Pattern 7": (
        "neighboring discipline", "translate", "translation", "relax", "recover", "robust",
        "perturbation", "decoupling", "quantum", "dnf", "sparsification", "correspondence",
    ),
    "Pattern 8": (
        "intermediate statement", "missing input", "uniformity", "average to pointwise",
        "pointwise", "entropy decrease", "energy increment", "weak version", "moment",
    ),
    "Pattern 9": (
        "construction", "extremal", "record", "unbroken", "fitness", "evolve", "evolution",
        "sat anomaly", "fourier", "data feedback", "program search", "kissing",
    ),
    "Pattern 10": (
        "cheap", "elementary", "coupling", "two frameworks", "Bridge", "bridge", "heavy machinery",
        "threshold", "weight decay", "sampling", "expectation", "difficulty misjudgment",
    ),
    "Pattern 11": (
        "modular", "blueprint", "dependency graph", "crowdsourc", "five-line", "mathlib",
        "deep definition", "synchronized formalization", "implication graph", "large problem space",
    ),
    "Pattern 12": (
        "ai-involved", "ai claim", "unchecked", "status label", "readability reconstruction",
        "retraction", "partial formalization", "s1", "s2", "s3", "human-ai",
    ),
}

STOPWORDS = {
    "the", "a", "an", "of", "to", "in", "for", "and", "or", "with", "via", "by", "on", "is",
    "are", "that", "this", "from", "using", "use", "into", "prove", "proof", "route", "method",
}


OPTIONS = {
    "match": {"blocker", "patterns", "failed", "top", "format"},
    "scaffold": {"task", "statement", "blocker", "patterns", "failed", "out", "format"},
    "check-scaffold": {"input", "max-overlap", "format"},
}
FLAGS = {"match": {"no-cheap-priority"}, "check-scaffold": {"require-audit"}}


def parse_patterns(path: Path) -> list[dict]:
    if not path.is_file():
        print(f"[pattern-triage] patterns file not found: {path}")
        sys.exit(2)
    text = path.read_text(encoding="utf-8")
    sections = re.split(r"(?m)^### (Pattern \d+):\s*(.+)$", text)
    patterns: list[dict] = []
    for i in range(1, len(sections), 3):
        pid = sections[i].strip()
        title = sections[i + 1].strip()
        body = sections[i + 2]
        obs = _extract_bold_block(body, "Obstacle type")
        move = _extract_bold_block(body, "Breakthrough move")
        signals = _extract_list_section(body, "When it applies")
        steps = _extract_list_section(body, "Operational steps")
        failures = _extract_list_section(body, "Failure modes and countermeasures")
        checklist = _extract_list_section(body, "Executable checklist")
        patterns.append({
            "id": pid,
            "title": title,
            "obstacle_type": obs,
            "breakthrough_move": move,
            "signals": signals,
            "operational_steps": steps,
            "failure_modes": failures,
            "checklist": checklist,
        })
    return patterns


def _extract_bold_block(body: str, label: str) -> str:
    m = re.search(rf"\*\*{re.escape(label)}\*\*:\s*(.+?)(?:\n\s*\n|\Z)", body, re.S)
    return re.sub(r"\s+", " ", m.group(1)).strip() if m else ""


def _extract_list_section(body: str, prefix: str) -> list[str]:
    m = re.search(rf"\*\*{re.escape(prefix)}[^*]*\*\*\s*\n(.*?)(?:\n\*\*|\n---|\Z)", body, re.S)
    if not m:
        return []
    items = []
    for line in m.group(1).splitlines():
        s = line.strip()
        if s.startswith(("- ", "- [ ] ", "* ")) or re.match(r"^\d+\.\s+", s):
            items.append(re.sub(r"^(?:-\s*\[\s*\]\s*|[-*]\s+|\d+\.\s+)", "", s))
    return items


def tokenize(text: str) -> set[str]:
    toks = set(re.findall(r"[a-z0-9_]+|[\u4e00-\u9fff]{2,}", text.lower()))
    return {t for t in toks if t not in STOPWORDS and len(t) > 1}


def score_pattern(pattern: dict, blocker: str, failed: set[str], prefer_cheap: bool) -> tuple[float, list[str]]:
    pid = pattern["id"]
    b_low = blocker.lower()
    b_toks = tokenize(blocker)
    hits: list[str] = []
    score = 0.0
    for kw in SIGNAL_MAP.get(pid, ()):
        if kw in b_low:
            score += 2.0
            hits.append(kw)
    corpus = " ".join([pattern["title"], pattern["obstacle_type"], pattern["breakthrough_move"],
                       " ".join(pattern["signals"])])
    c_toks = tokenize(corpus)
    overlap = sorted(b_toks & c_toks)
    score += 0.6 * len(overlap)
    for tok in overlap:
        if tok not in hits:
            hits.append(tok)
    if prefer_cheap and pid == "Pattern 10" and pid not in failed:
        # §0.2 global strategy: cheap-clever routes enjoy priority when heavy machinery is unproved.
        score += 1.25
        if "cheap-clever-priority" not in hits:
            hits.append("cheap-clever-priority")
    if pid in failed:
        score -= 100.0
    return round(score, 2), hits[:8]


def rank_patterns(patterns: list[dict], blocker: str, failed: set[str], prefer_cheap: bool) -> list[dict]:
    ranked = []
    for p in patterns:
        sc, hits = score_pattern(p, blocker, failed, prefer_cheap)
        ranked.append({**p, "score": sc, "matched_signals": hits, "excluded": p["id"] in failed})
    ranked.sort(key=lambda x: (-x["score"], int(x["id"].split()[-1])))
    return ranked


def cmd_match(kv: dict) -> int:
    blocker = kv.get("blocker", "").strip()
    if not blocker:
        print("[pattern-triage] match requires --blocker TEXT.")
        return 2
    ppath = Path(kv["patterns"]) if kv.get("patterns") else DEFAULT_PATTERNS
    patterns = parse_patterns(ppath)
    failed = {x.strip() for x in kv.get("failed", "").split(",") if x.strip()}
    top_n = max(1, int(kv.get("top", "3")))
    prefer_cheap = not bool(kv.get("no-cheap-priority"))
    ranked = rank_patterns(patterns, blocker, failed, prefer_cheap)
    chosen = [r for r in ranked if not r["excluded"]][:top_n]
    payload = {"blocker": blocker, "failed": sorted(failed), "matches": chosen}
    if kv.get("format") == "json":
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"[pattern-triage] top {len(chosen)} pattern(s) for blocker: {blocker}")
        for idx, m in enumerate(chosen, 1):
            print(f"  {idx}. {m['id']}: {m['title']} (score={m['score']}, signals={m['matched_signals']})")
            if m["operational_steps"]:
                print(f"     first-step: {m['operational_steps'][0]}")
    return 0


def cmd_scaffold(kv: dict) -> int:
    task = kv.get("task", "").strip()
    statement = kv.get("statement", "").strip()
    blocker = kv.get("blocker", "").strip()
    if not task or not statement or not blocker:
        print("[pattern-triage] scaffold requires --task T --statement TEXT --blocker TEXT.")
        return 2
    ppath = Path(kv["patterns"]) if kv.get("patterns") else DEFAULT_PATTERNS
    patterns = parse_patterns(ppath)
    failed = {x.strip() for x in kv.get("failed", "").split(",") if x.strip()}
    ranked = [r for r in rank_patterns(patterns, blocker, failed, True) if not r["excluded"]]
    picks = ranked[:3]
    lanes = ["prove", "search", "bold"]
    routes = []
    for idx, p in enumerate(picks):
        routes.append({
            "route_id": f"R{idx + 1}",
            "pattern_id": p["id"],
            "pattern_title": p["title"],
            "lane": lanes[idx] if idx < len(lanes) else "bold",
            "unconventional": idx == len(picks) - 1,
            "core_idea": "",
            "blocking_lemma": "",
            "falsification_test": "",
            "predicted_failure_mode": p["failure_modes"][0] if p["failure_modes"] else "",
            "operational_steps_hint": p["operational_steps"][:3],
            "checklist": p["checklist"],
        })
    scaffold = {
        "task": task,
        "statement": statement,
        "step_back_obstacle": blocker,
        "falsification_first": {
            "degenerate_cases_checked": ["n=0", "n=1", "boundary_equality"],
            "tested_range": "",
            "counterexample_cmd": "",
            "outcome": "pending",
        },
        "subgoal_tree": [
            {"id": "G1_hardest_lemma", "depends_on": [], "statement": "", "status": "open"},
        ],
        "routes": routes,
        "cove_audit": [
            {"question": "", "independent_check_cmd": "", "blind_answer": "", "consistent": None},
            {"question": "", "independent_check_cmd": "", "blind_answer": "", "consistent": None},
            {"question": "", "independent_check_cmd": "", "blind_answer": "", "consistent": None},
        ],
    }
    if kv.get("out"):
        out_p = Path(kv["out"])
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(scaffold, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"[pattern-triage] OK: scaffold written to {out_p}.")
    else:
        print(json.dumps(scaffold, ensure_ascii=False, indent=2))
    return 0


def jaccard(a: str, b: str) -> float:
    ta, tb = tokenize(a), tokenize(b)
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


def validate_scaffold(data: dict, require_audit: bool, max_overlap: float) -> list[str]:
    errors: list[str] = []
    if len(guard.clean(data.get("step_back_obstacle"))) < 15:
        errors.append("step_back_obstacle is missing or too vague (<15 chars)")

    ff = data.get("falsification_first") or {}
    if not isinstance(ff, dict) or ff.get("outcome") != "no_counterexample_in_range":
        errors.append("falsification_first outcome must be 'no_counterexample_in_range' "
                      "(pending, unknown and counterexample results are refused)")
    elif not guard.clean(ff.get("tested_range")):
        errors.append("falsification_first missing tested_range (D9 requires explicit scope)")

    routes = data.get("routes") or []
    if not isinstance(routes, list) or not all(isinstance(r, dict) for r in routes):
        return errors + ["routes must be a list of objects"]
    if len(routes) < 3:
        errors.append(f"Explore requires >=3 candidate routes, found {len(routes)}")
    if not any(bool(r.get("unconventional")) or r.get("lane") == "bold" for r in routes):
        errors.append("Explore requires >=1 unconventional or bold-lane route")

    seen_patterns: set[str] = set()
    ideas: list[tuple[str, str]] = []
    for idx, r in enumerate(routes, 1):
        rid = r.get("route_id", f"R{idx}")
        pid = guard.clean(r.get("pattern_id"))
        if not pid:
            errors.append(f"{rid}: missing pattern_id")
        elif pid in seen_patterns:
            errors.append(f"{rid}: duplicate pattern_id '{pid}' — routes must be structurally orthogonal")
        seen_patterns.add(pid)
        for field in ("core_idea", "blocking_lemma", "failure_mode", "falsification_test"):
            alt = "predicted_failure_mode" if field == "failure_mode" else field
            val = guard.clean(r.get(field) or r.get(alt))
            if len(val) < 8:
                errors.append(f"{rid}: missing or trivial {field}")
        idea = guard.clean(r.get("core_idea"))
        if idea:
            ideas.append((rid, idea))

    for i in range(len(ideas)):
        for j in range(i + 1, len(ideas)):
            sim = jaccard(ideas[i][1], ideas[j][1])
            if sim >= max_overlap:
                errors.append(
                    f"routes {ideas[i][0]} and {ideas[j][0]} overlap too closely (jaccard={sim:.2f} >= {max_overlap})"
                )

    if require_audit:
        audit = data.get("cove_audit") or []
        if not isinstance(audit, list) or not all(isinstance(q, dict) for q in audit):
            return errors + ["cove_audit must be a list of objects"]
        if not isinstance(data.get("conclusion", ""), str):
            errors.append("conclusion must be text")
        concl = guard.clean(data.get("conclusion")).lower()
        if len(audit) < 3:
            errors.append(f"CoVe audit requires >=3 independent questions, found {len(audit)}")
        for k, q in enumerate(audit, 1):
            qtext = guard.clean(q.get("question"))
            if len(qtext) < 12:
                errors.append(f"CoVe Q{k}: question missing or too short")
            if concl and len(concl) >= 20 and concl in qtext.lower():
                errors.append(f"CoVe Q{k}: question leaks conclusion text (violates blind check)")
            if not guard.clean(q.get("independent_check_cmd") or q.get("independent_check")):
                errors.append(f"CoVe Q{k}: missing independent_check / command")
            if not guard.clean(q.get("blind_answer")):
                errors.append(f"CoVe Q{k}: missing blind_answer")
            if q.get("consistent") is not True:
                errors.append(f"CoVe Q{k}: consistent must be true (false or unanswered is refused)")
    return errors


def cmd_check_scaffold(kv: dict) -> int:
    if not kv.get("input"):
        print("[pattern-triage] check-scaffold requires --input S.json.")
        return 2
    data = guard.read_object(kv["input"], "scaffold")
    max_overlap = guard.number(kv, "max-overlap", 0.55, float)
    if not 0 < max_overlap <= 1:
        raise guard.GuardError("--max-overlap must be above 0 and at most 1")
    errors = validate_scaffold(data, bool(kv.get("require-audit")), max_overlap)
    payload = {"ok": not errors, "errors": errors}
    if kv.get("format") == "json":
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        if errors:
            print(f"[pattern-triage] REJECTED shallow/invalid scaffold ({len(errors)} issue(s)):")
            for e in errors:
                print(f"  - {e}")
        else:
            print("[pattern-triage] OK: scaffold passes orthogonality, falsification, and audit checks.")
    return 0 if not errors else 1


def main() -> int:
    if len(sys.argv) < 2 or sys.argv[1] not in OPTIONS:
        print(__doc__)
        return 2
    action = sys.argv[1]
    kv = guard.parse_options(sys.argv[2:], OPTIONS[action], FLAGS.get(action, set()))
    if action == "match":
        return cmd_match(kv)
    if action == "scaffold":
        return cmd_scaffold(kv)
    return cmd_check_scaffold(kv)


if __name__ == "__main__":
    guard.run_main(main, "pattern-triage")
