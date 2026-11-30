#!/usr/bin/env python3
"""claim_gate.py — atomic task-board claim check (INV: mutual exclusion by script, not good faith).

Usage (run with -I, from the suite root):
  python -I scripts/claim_gate.py <task-board.json> claim <entry-id> <claimer>
  python -I scripts/claim_gate.py <task-board.json> release <entry-id> <claimer>

Board format: JSON object {"entries": [{id, status, claimed_by, ...}, ...]}.
An OS file lock on <board>.lock is held from read to write, so concurrent claims
cannot both succeed or overwrite each other. The OS releases it if the process dies;
the lock file itself is kept. Writers that bypass this script are not covered, and
some network file systems do not support these locks.
claim: asserts claimed_by is empty, then sets claimed_by + status=claimed
  via tmp-file + os.replace. On conflict, or if the lock stays busy for
  guard_lib.LOCK_TIMEOUT seconds: refuse with non-zero exit, board untouched.
release: clears the claim only if the caller is the current claimer.
"""
import importlib.util
import sys
from pathlib import Path


def _load_guard():
    """Load guard_lib.py by path: `python -I` keeps scripts/ off sys.path."""
    spec = importlib.util.spec_from_file_location("guard_lib", Path(__file__).resolve().with_name("guard_lib.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


guard = _load_guard()


def load_board(path: Path) -> dict:
    board = guard.read_object(path, "board")
    entries = board.get("entries")
    if not isinstance(entries, list) or not all(isinstance(e, dict) and guard.clean(e.get("id")) for e in entries):
        raise guard.GuardError("the board needs a list of entries that each have an 'id'")
    if len({e["id"] for e in entries}) != len(entries):
        raise guard.GuardError("the board has a duplicate entry id")
    return board


def main() -> int:
    if len(sys.argv) != 5 or sys.argv[2] not in ("claim", "release"):
        print(__doc__)
        return 2
    board_path, action, entry_id, claimer = Path(sys.argv[1]).resolve(), sys.argv[2], sys.argv[3], sys.argv[4]
    if not claimer.strip():
        print("[claim-gate] claimer must not be empty.")
        return 2
    if not board_path.is_file():
        print(f"[claim-gate] board not found: {board_path}")
        return 2
    try:
        with guard.lock_beside(board_path):
            return update_board(board_path, action, entry_id, claimer)
    except guard.LockBusy as exc:
        print(f"[claim-gate] {exc}")
        return 1


def update_board(board_path: Path, action: str, entry_id: str, claimer: str) -> int:
    """Read, check and write the board. The caller must hold the lock."""
    board = load_board(board_path)
    entries = board["entries"]
    entry = next((e for e in entries if e.get("id") == entry_id), None)
    if entry is None:
        print(f"[claim-gate] REFUSED: no entry '{entry_id}' on the board.")
        return 1
    current = entry.get("claimed_by") or ""
    if action == "claim":
        if current:
            print(f"[claim-gate] REFUSED: '{entry_id}' already claimed by '{current}'. Take the next entry.")
            return 1
        entry["claimed_by"] = claimer
        entry["status"] = "claimed"
        guard.write_atomic(board_path, board)
        print(f"[claim-gate] OK: '{entry_id}' claimed by '{claimer}'.")
        return 0
    # release
    if current != claimer:
        print(f"[claim-gate] REFUSED: '{entry_id}' held by '{current}', not '{claimer}'.")
        return 1
    entry["claimed_by"] = ""
    if entry.get("status") == "claimed":
        entry["status"] = "unclaimed"
    guard.write_atomic(board_path, board)
    print(f"[claim-gate] OK: '{entry_id}' released.")
    return 0


if __name__ == "__main__":
    guard.run_main(main, "claim-gate")
