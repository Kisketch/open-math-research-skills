#!/usr/bin/env python3
"""event_append.py — the ONLY legal write path for events.jsonl (D3 discipline).

Usage (run with -I to isolate from workspace modules):
  python -I event_append.py <events.jsonl> <event_type> <actor> <ref> <summary> [--provenance P]

Validates the nine fixed enums, refuses synonyms, appends one JSON object per line.
Failures abort with non-zero exit and never write silently.

The nine enums (sole schema home: math-research-desk references/board-and-ledger.md):
  proposed | computed | proved | refuted | modified | literature | verified | review | abandoned
"""
import json
import sys
from pathlib import Path

VALID_ENUMS = {
    "proposed", "computed", "proved", "refuted", "modified",
    "literature", "verified", "review", "abandoned",
}

# Common free-form verbs mapped to rejection hints (never silently remapped).
SYNONYM_HINTS = {
    "found": "use proposed|computed — state what was produced",
    "discovered": "use proposed|computed — state what was produced",
    "derived": "use computed|proved — state the evidence",
    "finished": "use computed|proved|verified — state the outcome",
    "tried": "no try-events; log computed on output or abandoned with a lesson",
    "failed": "use abandoned with a one-line lesson (D9)",
    "done": "use computed|proved|verified — state the outcome",
}


def main() -> int:
    if len(sys.argv) < 6:
        print(__doc__)
        return 2
    path = Path(sys.argv[1])
    event_type, actor, ref, summary = sys.argv[2:6]
    provenance = ""
    if "--provenance" in sys.argv:
        i = sys.argv.index("--provenance")
        provenance = sys.argv[i + 1] if i + 1 < len(sys.argv) else ""

    lowered = event_type.strip().lower()
    if lowered in SYNONYM_HINTS:
        print(f"[event-append] REJECTED synonym verb '{event_type}': {SYNONYM_HINTS[lowered]}")
        return 1
    if event_type not in VALID_ENUMS:
        print(f"[event-append] REJECTED unknown event_type '{event_type}'. "
              f"Legal: {sorted(VALID_ENUMS)}")
        return 1
    if event_type == "abandoned" and len(summary.strip()) < 10:
        print("[event-append] REJECTED: abandoned events must carry a one-line lesson (D9).")
        return 1

    import datetime
    record = {
        "ts": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "event_type": event_type,
        "actor": actor,
        "ref": ref,
        "summary": summary,
        "provenance": provenance,
    }
    line = json.dumps(record, ensure_ascii=False)
    try:
        with open(path, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except OSError as exc:
        print(f"[event-append] WRITE FAILED ({exc}); nothing appended.")
        return 1
    print(f"[event-append] OK: {event_type} ref={ref}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
