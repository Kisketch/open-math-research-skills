#!/usr/bin/env python3
"""budget_enforcer.py — guard-counted four-cap budget ledger (INV-1: enforcement, not alarm).

Usage (run with -I, from the suite root):
  python -I scripts/budget_enforcer.py init <ledger.json> --rounds R --tokens T --seconds S --cost C
  python -I scripts/budget_enforcer.py consume <ledger.json> --rounds r --tokens t --seconds s --cost c
  python -I scripts/budget_enforcer.py check <ledger.json>

consume: adds usage, then enforces. Exit codes: 0 = within budget;
  3 = at/over the 90% switch (summarize + persist + queue next round, NOT a breach);
  4 = cap breached (hard stop).
The prompt reads remaining quota only (via `check`); cap values are agent-read-only
in duty (raise them through charter/human review, never by editing the ledger mid-round).
Unknown actions or options, and negative, NaN or infinite amounts, are refused (exit 2)
without changing the ledger. `init` never overwrites an existing ledger.
"""
import json
import math
import sys
from pathlib import Path

CAPS = ("rounds", "tokens", "seconds", "cost")


def parse_kv(args: list) -> dict:
    """Parse --cap amount pairs; raise ValueError on anything unexpected."""
    out = {}
    if len(args) % 2:
        raise ValueError("options must come in '--cap amount' pairs")
    for opt, raw in zip(args[::2], args[1::2]):
        key = opt[2:] if opt.startswith("--") else ""
        if key not in CAPS or key in out:
            raise ValueError(f"unknown or repeated option '{opt}'")
        value = float(raw)
        if not math.isfinite(value) or value < 0:
            raise ValueError(f"{opt} must be a finite, non-negative number, got '{raw}'")
        out[key] = value
    return out


def load(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        print(f"[budget] ledger not found: {path} — run `init` first.")
        sys.exit(2)
    except json.JSONDecodeError as exc:
        print(f"[budget] ledger is not valid JSON: {exc}")
        sys.exit(2)


def main() -> int:
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    action, ledger_path = sys.argv[1], Path(sys.argv[2])
    if action not in ("init", "consume", "check"):
        print(f"[budget] unknown action '{action}' (use init, consume or check).")
        return 2
    try:
        kv = parse_kv(sys.argv[3:])
    except ValueError as exc:
        print(f"[budget] {exc}")
        return 2
    if (action == "consume" and not kv) or (action == "check" and kv):
        print("[budget] consume needs at least one amount; check takes none.")
        return 2

    if action == "init":
        caps = {k: kv.get(k, 0) for k in CAPS}
        if any(v <= 0 for v in caps.values()):
            print("[budget] init needs positive --rounds/--tokens/--seconds/--cost.")
            return 2
        try:
            with open(ledger_path, "x", encoding="utf-8") as fh:
                fh.write(json.dumps({"caps": caps, "used": {k: 0 for k in CAPS}},
                                    ensure_ascii=False, indent=2) + "\n")
        except FileExistsError:
            print(f"[budget] refusing to overwrite the existing ledger: {ledger_path}")
            return 2
        print(f"[budget] initialized: {caps}")
        return 0

    ledger = load(ledger_path)
    caps, used = ledger["caps"], ledger["used"]
    if action == "consume":
        for k in CAPS:
            used[k] = used.get(k, 0) + kv.get(k, 0)
        ledger_path.write_text(json.dumps(ledger, ensure_ascii=False, indent=2) + "\n",
                               encoding="utf-8")
    breached = [k for k in CAPS if used.get(k, 0) >= caps.get(k, 0) > 0]
    hot = [k for k in CAPS
           if caps.get(k, 0) > 0 and used.get(k, 0) >= 0.9 * caps[k] and k not in breached]
    remaining = {k: max(0.0, caps.get(k, 0) - used.get(k, 0)) for k in CAPS}
    print(f"[budget] used={used} remaining={remaining}")
    if breached:
        print(f"[budget] HARD STOP: cap breached on {breached}. Halt the round now.")
        return 4
    if hot and action == "consume":
        print(f"[budget] 90% SWITCH on {hot}: summarize + persist + queue next round.")
        return 3
    if hot:
        print(f"[budget] warning: {hot} at/over 90%.")
    else:
        print("[budget] OK: within budget.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
