#!/usr/bin/env python3
"""frontier.py — numeric frontier computation (hand-editing frontier.json is forbidden).

Usage (run with -I, from the suite root):
  python -I scripts/frontier.py <task-board.json> [--out frontier.json]

Reads entry statuses and prints the resolved fraction + inter-run delta:
  resolved = done (+ proved entries); open = unclaimed/claimed/ready_for_review;
  parked = abandoned (carries its D9 lesson, still counts as open, reported separately).
Contradiction check: the same id marked both resolved and impossible raises
a red flag and exits 1 (freeze, do not proceed).
With --out: writes {"resolved_fraction", "counts", "delta_vs_previous"} atomically.
"""
import json
import os
import sys
import tempfile
from pathlib import Path

DONE = {"done", "proved", "verified", "machine_checked", "externally_verified"}
OPEN = {"unclaimed", "claimed", "ready_for_review", ""}
PARKED = {"abandoned", "unresolved"}


def load(path: Path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        print(f"[frontier] board not found: {path}")
        sys.exit(2)
    except json.JSONDecodeError as exc:
        print(f"[frontier] board is not valid JSON: {exc}")
        sys.exit(2)
    if isinstance(data, dict) and "entries" in data:
        return data["entries"]
    if isinstance(data, list):
        return data
    print("[frontier] board must be {entries:[...]} or a bare list.")
    sys.exit(2)


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    board_path = Path(sys.argv[1])
    out = None
    if "--out" in sys.argv:
        out = Path(sys.argv[sys.argv.index("--out") + 1])
    entries = load(board_path)

    seen, dupes = set(), set()
    for e in entries:
        eid = e.get("id")
        if eid in seen:
            dupes.add(eid)
        seen.add(eid)
    contradictions = sorted(dupes)
    n_done = sum(1 for e in entries if str(e.get("status", "")).lower() in DONE)
    n_parked = sum(1 for e in entries if str(e.get("status", "")).lower() in PARKED)
    n_open = len(entries) - n_done - n_parked
    frac = (n_done / len(entries)) if entries else 0.0

    prev_frac = None
    if out and out.is_file():
        try:
            prev_frac = json.loads(out.read_text(encoding="utf-8")).get("resolved_fraction")
        except (json.JSONDecodeError, OSError):
            prev_frac = None
    delta = (frac - prev_frac) if isinstance(prev_frac, (int, float)) else None

    report = {
        "total": len(entries),
        "resolved": n_done,
        "open": n_open,
        "parked_unresolved": n_parked,
        "resolved_fraction": round(frac, 4),
        "delta_vs_previous": round(delta, 4) if delta is not None else None,
        "contradictions": contradictions,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if contradictions:
        print("[frontier] RED FLAG: duplicate ids (realized vs impossible?) — freeze, do not proceed.")
        return 1
    if out:
        fd, tmp = tempfile.mkstemp(dir=str(out.parent), suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(report, f, ensure_ascii=False, indent=2)
                f.write("\n")
            os.replace(tmp, out)
        except BaseException:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise
        print(f"[frontier] wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
