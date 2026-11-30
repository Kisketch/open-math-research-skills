#!/usr/bin/env python3
"""prefix_freeze.py — prefix-freeze sentinel (mechanized CP2, zero deps, vendor-neutral).

Why it exists: silent drift of the system prefix kills prompt-cache hit rate
(caches match on prefix), and drift is usually accidental (a date or round-state
slipped in). This script turns "the prefix has not drifted" into a checkable fact.
Works for any vendor (OpenAI / Anthropic / Gemini): all caches match on prefix;
this tool only checks the file literally.

Usage (run with -I to isolate from workspace modules):
  python -I prefix_freeze.py freeze <prefix.txt>   # first freeze; writes <prefix.txt>.lock
  python -I prefix_freeze.py check  <prefix.txt>   # verify; exit 0=clean 1=drifted 2=unfrozen/error

Lock file content: SHA256 (hex) + line-count snapshot.
"""
import hashlib
import sys
from pathlib import Path

USAGE = "usage: python -I prefix_freeze.py {freeze|check} <prefix-file>"


def digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def read_lock(lock: Path) -> tuple[str, str]:
    lines = [l.strip() for l in lock.read_text(encoding="utf-8").splitlines() if l.strip()]
    sha = lines[0] if lines else ""
    lines_field = next((l for l in lines if l.startswith("lines=")), "")
    return sha, lines_field


def main() -> int:
    if len(sys.argv) != 3 or sys.argv[1] not in {"freeze", "check"}:
        print(__doc__)
        print(USAGE)
        return 2
    mode, target = sys.argv[1], Path(sys.argv[2])
    if not target.is_file():
        print(f"[prefix-freeze] target file not found: {target}")
        return 2
    text = target.read_text(encoding="utf-8")
    lock = target.with_suffix(target.suffix + ".lock")
    now_sha, now_lines = digest(text), f"lines={len(text.splitlines())}"

    if mode == "freeze":
        if lock.is_file():
            old_sha, _ = read_lock(lock)
            if old_sha == now_sha:
                print(f"[prefix-freeze] OK: content identical to last freeze, lock unchanged ({now_sha[:12]}...)")
                return 0
            print("[prefix-freeze] NOTE: overwriting existing lock (content changed). "
                  "If unintentional, roll back first, then freeze.")
        lock.write_text(f"{now_sha}\n{now_lines}\n", encoding="utf-8")
        print(f"[prefix-freeze] frozen {target.name} -> {lock.name} ({now_sha[:12]}...)")
        return 0

    # mode == "check"
    if not lock.is_file():
        print("[prefix-freeze] not frozen: run freeze first. An unfrozen prefix has no drift detection.")
        return 2
    old_sha, old_lines = read_lock(lock)
    if old_sha == now_sha:
        print(f"[prefix-freeze] OK: prefix has not drifted ({now_sha[:12]}...) — cache prefix intact")
        return 0
    print(f"[prefix-freeze] DRIFT! current {now_sha[:12]}... != recorded {old_sha[:12]}...")
    if old_lines and old_lines != now_lines:
        print(f"[prefix-freeze] line count changed: {old_lines} -> {now_lines}")
    print("[prefix-freeze] action: intentional change -> re-freeze; accidental change -> roll back. "
          "Prefix drift zeroes the cache hit rate.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
