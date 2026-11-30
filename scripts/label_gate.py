#!/usr/bin/env python3
"""label_gate.py — Tier-A label write interception (INV-4: no mode relaxes the ladder).

Usage (run with -I, from the suite root):
  python -I scripts/label_gate.py <label> --evidence <dir> [--l4]

Labels machine_checked / externally_verified / verified_by_computation are granted
only when the evidence directory proves the ladder was actually run:
  machine_checked:      L1 build log + L2 axiom-audit log + L3 --fresh replay log
                        + rg bypass scan with an explicit count of zero, or one
                        EXEMPT line with a distinct locator for every hit.
  externally_verified:  everything above + L4 independent-checker log.
  verified_by_computation: exact-checker certificate + one-line rerun command record.
Anything else (or missing evidence) fails closed to conjectural/unverified.

Evidence convention (files inside --evidence):
  L1.log, L2_axioms.log, L3_fresh.log, rg_scan.log, L4.log, CERTIFICATE + RERUN.txt
rg_scan.log format (any other non-blank line is refused, and so is an empty file):
  exactly one count line:  "0 matches" | "N hits" | "total: N matches"
  if N > 0, N lines:       "EXEMPT: <file>:<line> <reason, at least 10 characters>"
  <file> is a relative path without "..". Different spellings of one location count once
  (./a.lean:1, A.lean:1 and a.lean:01 are all the same location).
L1.log, L2_axioms.log, L3_fresh.log and L4.log must each end with the line "exit code: 0", the
exit status of the command itself. Every other "exit code:" line must also be 0. For example:
  lake build > L1.log 2>&1; echo "exit code: $?" >> L1.log     (not after a pipe such as `| tee`)
Logs that show errors are refused as well, but that text check cannot know every error message.
Every log must be valid UTF-8 without NUL characters; PowerShell's UTF-16 output is refused.
The gate checks these records; it does not run the scan itself.
Exit codes: 0 = label granted; 1 = downgraded (prints the fallback label); 2 = usage error.
"""
import importlib.util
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

TIER_A = {"machine_checked", "externally_verified", "verified_by_computation"}
LOWER_LABELS = {"conjectural", "unverified", "accepted_by_review"}
SCAN_COUNT_PAT = re.compile(r"(?:total:\s*)?([0-9]{1,9})\s+(?:matches|hits)", re.I | re.A)
SCAN_EXEMPT_PAT = re.compile(r"EXEMPT:\s+(\S+):([0-9]{1,9})\s+(\S.{9,})")
ANSI_PAT = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")
CHECKER_PAT = re.compile(r"command not found|not recognized as|no such file or directory|uncaught exception"
                         r"|found a problem|\bnot ok\b|\b0*[1-9][0-9]* (?:errors?|failures?)\b", re.I)
EXIT_PAT = re.compile(r"^[ \t]*exit code:.*$", re.I | re.M)

AXIOM_ALLOW = {"propext", "Classical.choice", "Quot.sound"}
CHEAT_PAT = re.compile(r"sorryAx|native_decide|skipKernelTC|implemented_by|unsafeBuiltin|\baxiom\s+\w+")
ERROR_PAT = re.compile(r"(?:^|\n)\s*(?:[^\n]*:\d+:\d+:\s*error(?:\([^)\n]*\))?:|error(?:\([^)\n]*\))?:|build failed|lake (?:build )?failed|failed with exit)", re.I)
FRESH_NEG_PAT = re.compile(r"\b(?:not|no|without|skip(?:ped)?)\s+(?:--\s*)?fresh\b|\bfresh\s+(?:skipped|disabled|false)\b", re.I)


def read(p: Path) -> str:
    """The log without colour codes, with "\\r" as a line break. Unreadable logs raise GuardError."""
    try:
        text = guard.decode(p.read_bytes(), p.name)
    except OSError as exc:
        raise guard.GuardError(f"cannot read {p.name}: {exc}") from None
    if "\x00" in text:
        raise guard.GuardError(f"{p.name} contains NUL characters (is it UTF-16?); save it as UTF-8")
    return ANSI_PAT.sub("", text).replace("\r\n", "\n").replace("\r", "\n")


def check_exit(name: str, text: str) -> list[str]:
    last = text.rstrip().split("\n")[-1]
    if last != "exit code: 0" or any(x.strip() != "exit code: 0" for x in EXIT_PAT.findall(text)):
        return [f"{name} must end with 'exit code: 0' and show no other exit code"]
    return []


def check_l2_axioms(l2_text: str) -> list[str]:
    problems: list[str] = []
    if not l2_text.strip():
        return ["L2_axioms.log is empty"]
    if ERROR_PAT.search(l2_text):
        problems.append("L2_axioms.log contains Lean error output")
    if CHEAT_PAT.search(l2_text):
        problems.append("cheat pattern found in L2_axioms.log")
    bracket_lists = re.findall(r"depends on axioms:\s*\[([^\]]*)\]", l2_text, re.I)
    if len(bracket_lists) != len(re.findall(r"depends on axioms:", l2_text, re.I)):
        problems.append("L2_axioms.log has an incomplete axiom list")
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


def location(path: str, line: str) -> str:
    """One spelling per location, or "" if the path is unsafe or the line number is 0."""
    parts = [x for x in path.replace("\\", "/").split("/") if x not in ("", ".")]
    if path[:1] in ("/", "\\") or ":" in path or ".." in parts or not parts or int(line) == 0:
        return ""
    return guard.text_key("/".join(parts)) + f":{int(line)}"


def check_rg_scan(text: str) -> list[str]:
    """Fail closed: one explicit count, and a distinct exemption for every hit."""
    counts: list[int] = []
    exempt: list[str] = []
    for line in (raw.strip() for raw in text.split("\n")):
        if not line:
            continue
        count = SCAN_COUNT_PAT.fullmatch(line)
        exemption = SCAN_EXEMPT_PAT.fullmatch(line)
        if count:
            counts.append(int(count.group(1)))
        elif exemption:
            where = location(exemption.group(1), exemption.group(2))
            if not where:
                return [f"rg_scan.log has an invalid location: {line[:80]!r}"]
            exempt.append(where)
        else:
            return [f"rg_scan.log has an unrecognized line: {line[:80]!r}"]
    if len(counts) != 1:
        return [f"rg_scan.log needs exactly one explicit count line, found {len(counts)}"]
    if len(set(exempt)) != len(exempt) or len(exempt) != counts[0]:
        return [f"rg bypass scan has {counts[0]} hit(s) but {len(set(exempt))} distinct valid exemption(s)"]
    return []


def check_machine(ev: Path) -> list:
    problems = []
    l1, l2, l3, rg = ev / "L1.log", ev / "L2_axioms.log", ev / "L3_fresh.log", ev / "rg_scan.log"
    for f in (l1, l2, l3, rg):
        if not f.is_file():
            problems.append(f"missing {f.name}")
    if problems:
        return problems
    l1_text, l2_text, l3_text = read(l1), read(l2), read(l3)
    for log, text in ((l1, l1_text), (l2, l2_text), (l3, l3_text)):
        problems.extend(check_exit(log.name, text))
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
        if CHECKER_PAT.search(l3_text):
            problems.append("L3_fresh.log shows that the checker failed or did not run")
        if FRESH_NEG_PAT.search(l3_text):
            problems.append("L3_fresh.log indicates --fresh was skipped or disabled")
        elif not re.search(r"--fresh\b|\bfresh\b", l3_text, re.I):
            problems.append("L3 log shows no --fresh replay (acceptance requires --fresh)")

    problems.extend(check_rg_scan(read(rg)))
    return problems


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    label = sys.argv[1]
    options = guard.parse_options(sys.argv[2:], {"evidence"}, {"l4"})
    ev, want_l4 = Path(options.get("evidence", ".")), bool(options.get("l4"))

    if label not in TIER_A | LOWER_LABELS:
        print(f"[label-gate] unknown label '{label}'. Legal: {sorted(TIER_A | LOWER_LABELS)}")
        return 2
    if label in LOWER_LABELS:
        print(f"[label-gate] '{label}' is not Tier-A; no ladder evidence required.")
        return 0

    try:
        return grade(label, ev, want_l4)
    except guard.GuardError as exc:  # unreadable evidence
        print(f"[label-gate] DOWNGRADE to conjectural: {exc}.")
        return 1


def grade(label: str, ev: Path, want_l4: bool) -> int:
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
            problems.extend(check_exit(l4.name, l4_text))
            if ERROR_PAT.search(l4_text) or CHECKER_PAT.search(l4_text) or re.search(r"\b(?:fail(?:ed)?|reject(?:ed)?)\b", l4_text, re.I):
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
    guard.run_main(main, "label-gate")
