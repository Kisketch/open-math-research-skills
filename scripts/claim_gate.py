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
  LOCK_TIMEOUT seconds: refuse with non-zero exit, board untouched.
release: clears the claim only if the caller is the current claimer.
"""
import json
import os
import sys
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path

if os.name == "nt":
    import msvcrt
else:
    import fcntl

LOCK_TIMEOUT = 30.0


def load_board(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        print(f"[claim-gate] board not found: {path}")
        sys.exit(2)
    except json.JSONDecodeError as exc:
        print(f"[claim-gate] board is not valid JSON: {exc}")
        sys.exit(2)


def atomic_write(path: Path, board: dict) -> None:
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(board, f, ensure_ascii=False, indent=2)
            f.write("\n")
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _try_lock(fh) -> bool:
    try:
        if os.name == "nt":
            fh.seek(0)
            msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except (BlockingIOError, PermissionError):
        return False


@contextmanager
def board_lock(board: Path):
    """Yield True while holding the cross-process lock, or False on timeout."""
    with open(board.with_name(board.name + ".lock"), "a+b") as fh:
        deadline = time.monotonic() + LOCK_TIMEOUT
        held = _try_lock(fh)
        while not held and time.monotonic() < deadline:
            time.sleep(0.02)
            held = _try_lock(fh)
        try:
            yield held
        finally:
            if held and os.name == "nt":
                fh.seek(0)
                msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
            # On POSIX, closing the file releases the lock.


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
    with board_lock(board_path) as held:
        if not held:
            print(f"[claim-gate] REFUSED: the board lock stayed busy for {LOCK_TIMEOUT:.0f}s.")
            return 1
        return update_board(board_path, action, entry_id, claimer)


def update_board(board_path: Path, action: str, entry_id: str, claimer: str) -> int:
    """Read, check and write the board. The caller must hold the lock."""
    board = load_board(board_path)
    entries = board.get("entries", [])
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
        atomic_write(board_path, board)
        print(f"[claim-gate] OK: '{entry_id}' claimed by '{claimer}'.")
        return 0
    # release
    if current != claimer:
        print(f"[claim-gate] REFUSED: '{entry_id}' held by '{current}', not '{claimer}'.")
        return 1
    entry["claimed_by"] = ""
    if entry.get("status") == "claimed":
        entry["status"] = "unclaimed"
    atomic_write(board_path, board)
    print(f"[claim-gate] OK: '{entry_id}' released.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
