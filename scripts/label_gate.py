#!/usr/bin/env python3
"""label_gate.py — Tier-A label write interception (INV-4: no mode relaxes the ladder).

Usage (run with -I, from the suite root):
  python -I scripts/label_gate.py <label> --evidence <dir> [--l4]

Labels machine_checked / externally_verified / verified_by_computation are granted
only when the evidence directory proves the ladder was actually run:
  machine_checked:      L1 build log + L2 axiom-audit log + L3 --fresh replay log
                        + rg bypass scan showing zero hits (or documented exemptions).
  externally_verified:  everything above + L4 independent-checker log.
  verified_by_computation: exact-checker certificate + one-line rerun command record.
Anything else (or missing evidence) fails closed to conjectural/unverified.

Evidence convention (files inside --evidence):
  L1.log, L2_axioms.log, L3_fresh.log, rg_scan.log, L4.log, CERTIFICATE + RERUN.txt
Exit codes: 0 = label granted; 1 = downgraded (prints the fallback label); 2 = usage error.
"""
import re
import sys
from pathlib import Path

TIER_A = {"machine_checked", "externally_verified", "verified_by_computation"}

AXIOM_ALLOW = {"propext", "Classical.choice", "Quot.sound"}
CHEAT_PAT = re.compile(r"sorryAx|native_decide|skipKernelTC|implemented_by|unsafeBuiltin|\baxiom\s+\w+")
ERROR_PAT = re.compile(r"(?:^|\n)\s*(?:[^\n]*:\d+:\d+:\s*error:|error:|build failed|lake (?:build )?failed|failed with exit)", re.I)
FRESH_NEG_PAT = re.compile(r"\b(?:not|no|without|skip(?:ped)?)\s+(?:--\s*)?fresh\b|\bfresh\s+(?:skipped|disabled|false)\b", re.I)


def read(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def check_l2_axioms(l2_text: str) -> list[str]:
    problems: list[str] = []
    if not l2_text.strip():
        return ["L2_axioms.log is empty"]
    if ERROR_PAT.search(l2_text):
        problems.append("L2_axioms.log contains Lean error output")
    if CHEAT_PAT.search(l2_text):
        problems.append("cheat pattern found in L2_axioms.log")
    bracket_lists = re.findall(r"depends on axioms:\s*\[([^\]]*)\]", l2_text, re.I)
    disallowed: set[str] = set()
    for block in bracket_lists:
        for tok in block.split(","):
            name = tok.strip()
            if name and name not in AXIOM_ALLOW:
                disallowed.add(name)
    tokens = set(re.findall(r"[A-Za-z0-9_.']+", l2_text))
    suspicious = {a for a in tokens if ("Ax" in a or "sorry" in a.lower() or "native" in a.lower())} - AXIOM_ALLOW
    disallowed |= suspicious
    if disallowed:
        problems.append(f"non-whitelisted axioms present in L2_axioms.log: {sorted(disallowed)}")
    has_marker = bool(bracket_lists) or ("does not depend on any axioms" in l2_text.lower()) or bool(tokens & AXIOM_ALLOW)
    if not has_marker:
        problems.append("L2_axioms.log missing recognizable axiom audit output")
    return problems


def check_machine(ev: Path) -> list:
    problems = []
    l1, l2, l3, rg = ev / "L1.log", ev / "L2_axioms.log", ev / "L3_fresh.log", ev / "rg_scan.log"
    for f in (l1, l2, l3, rg):
        if not f.is_file():
            problems.append(f"missing {f.name}")
    if problems:
        return problems
    l1_text, l2_text, l3_text = read(l1), read(l2), read(l3)
    if not l1_text.strip():
        problems.append("L1.log is empty")
    elif ERROR_PAT.search(l1_text):
        problems.append("L1.log shows build/compilation error")
    if CHEAT_PAT.search(l1_text):
        problems.append("cheat pattern found in L1.log")

    problems.extend(check_l2_axioms(l2_text))

    if not l3_text.strip():
        problems.append("L3_fresh.log is empty")
    else:
        if ERROR_PAT.search(l3_text):
            problems.append("L3_fresh.log shows replay error")
        if FRESH_NEG_PAT.search(l3_text):
            problems.append("L3_fresh.log indicates --fresh was skipped or disabled")
        elif not re.search(r"--fresh\b|\bfresh\b", l3_text, re.I):
            problems.append("L3 log shows no --fresh replay (acceptance requires --fresh)")

    rg_text = read(rg).strip()
    if rg_text and not re.search(r"0\s+(matches|hits)|no matches|exit 1|\bclean\b", rg_text, re.I):
        if "exemption" not in rg_text.lower():
            problems.append("rg bypass scan not zero and no documented exemption")
    return problems


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    label = sys.argv[1]
    ev = Path(".")
    want_l4 = False
    if "--evidence" in sys.argv:
        ev = Path(sys.argv[sys.argv.index("--evidence") + 1])
    if "--l4" in sys.argv:
        want_l4 = True

    if label not in TIER_A:
        print(f"[label-gate] '{label}' is not Tier-A; no ladder evidence required.")
        return 0

    if label == "verified_by_computation":
        missing = [n for n in ("CERTIFICATE", "RERUN.txt") if not (ev / n).is_file()]
        if missing:
            print(f"[label-gate] DOWNGRADE to conjectural: missing {missing}.")
            return 1
        cert = read(ev / "CERTIFICATE").strip()
        rerun = read(ev / "RERUN.txt").strip()
        if not cert or not rerun:
            print("[label-gate] DOWNGRADE to conjectural: CERTIFICATE or RERUN.txt is empty.")
            return 1
        print("[label-gate] GRANTED verified_by_computation.")
        return 0

    problems = check_machine(ev)
    if want_l4 or label == "externally_verified":
        l4 = ev / "L4.log"
        if not l4.is_file():
            problems.append("missing L4.log (independent checker)")
        else:
            l4_text = read(l4)
            if ERROR_PAT.search(l4_text) or re.search(r"\b(?:fail(?:ed)?|reject(?:ed)?)\b", l4_text, re.I):
                problems.append("L4.log shows failure/rejection")
            elif not re.search(r"\bpass(?:ed)?\b|\bok\b", l4_text, re.I):
                problems.append("L4.log shows no pass")
    if problems:
        fallback = "unverified" if label == "machine_checked" else "conjectural"
        print(f"[label-gate] DOWNGRADE to {fallback}:")
        for p in problems:
            print(f"  - {p}")
        return 1
    print(f"[label-gate] GRANTED {label}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
