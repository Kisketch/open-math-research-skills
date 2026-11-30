#!/usr/bin/env python3
"""guard_lib.py — code shared by the guard scripts. It is not a command.

- Strict input: JSON, text fields, session IDs and command-line options. Anything that
  cannot be read exactly raises GuardError, and the caller must refuse it.
- JSON Lines files: records end only at "\\n", a damaged record stops every reader, and
  writers hold an OS lock on the file while they check it and append to it.
- Trace state: the one definition of "done", "stale" and "verified" that
  subagent_dispatch.py, proof_trace.py and auto_research.py all use.
- Budget ledgers: one check, one lock and one atomic update.

`python -I` keeps scripts/ off sys.path, so each script loads this file by path.
"""
import json
import math
import os
import re
import sys
import tempfile
import time
import unicodedata
from contextlib import contextmanager
from pathlib import Path

if os.name == "nt":
    import msvcrt
else:
    import fcntl

LOCK_TIMEOUT = 30.0
CAPS = ("rounds", "tokens", "seconds", "cost")
OUTCOMES = ("success", "failure", "partial")
TRACE_EVENTS = ("trace_start", "trace_step", "trace_done", "trace_skip", "trace_invalidate", "trace_audit")


class GuardError(Exception):
    """The input cannot be trusted or read, so the caller must refuse it."""


class LockBusy(GuardError):
    """Another process kept the lock for LOCK_TIMEOUT seconds."""


# --- Strict input ---------------------------------------------------------

def clean(value) -> str:
    """Stripped text, or "" if the value is not text (so null never becomes "None")."""
    return value.strip() if isinstance(value, str) else ""


def is_amount(value) -> bool:
    """True for a finite, non-negative number. Booleans are not numbers here."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    try:
        return math.isfinite(value) and value >= 0
    except OverflowError:  # an integer too large for a float
        return False


def decode(data: bytes, what: str) -> str:
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise GuardError(f"{what} is not valid UTF-8") from None


def parse_json(text: str, what: str):
    try:
        return json.loads(text)
    except (ValueError, RecursionError) as exc:
        raise GuardError(f"{what} is not valid JSON: {str(exc)[:160]}") from None


def read_json(path, what: str):
    try:
        data = Path(path).read_bytes()
    except (OSError, ValueError) as exc:
        raise GuardError(f"cannot read {what}: {exc}") from None
    return parse_json(decode(data, what), what)


def read_object(path, what: str) -> dict:
    obj = read_json(path, what)
    if not isinstance(obj, dict):
        raise GuardError(f"{what} must be a JSON object")
    return obj


def valid_session(value) -> bool:
    """Session IDs are printable ASCII without spaces, so look-alike IDs cannot differ."""
    return isinstance(value, str) and not value.startswith("-") and bool(re.fullmatch(r"[!-~]{1,200}", value))


def session_key(value: str) -> str:
    return value.casefold()


def text_key(value) -> str:
    """Key for matching names that differ only in case, width or surrounding spaces."""
    return unicodedata.normalize("NFKC", str(value)).strip().casefold()


def parse_options(args: list, names: set, flags: set = frozenset()) -> dict:
    """Parse --name VALUE, --name=VALUE and --flag. Anything else is an error.

    A value that starts with "--" must be written as --name=VALUE, so a missing value
    cannot take the next option as its value.
    """
    out: dict = {}
    i = 0
    while i < len(args):
        name, eq, value = args[i][2:].partition("=") if args[i].startswith("--") else ("", "", "")
        if name not in names and name not in flags:
            raise GuardError(f"unknown argument '{args[i]}'")
        if name in out:
            raise GuardError(f"--{name} was given more than once")
        i += 1
        if name in flags:
            if eq:
                raise GuardError(f"--{name} takes no value")
            out[name] = True
            continue
        if not eq:
            if i >= len(args) or args[i].startswith("--"):
                raise GuardError(f"--{name} needs a value")
            value = args[i]
            i += 1
        out[name] = value
    return out


def number(options: dict, name: str, default, kind=int, minimum=0):
    """A numeric option of at least `minimum`; NaN and infinity are refused."""
    raw = options.get(name)
    if raw is None:
        return default
    try:
        value = kind(raw)
    except (ValueError, OverflowError):
        value = None
    if value is None or not is_amount(value) or value < minimum:
        raise GuardError(f"--{name} must be a number of at least {minimum}, got '{raw}'")
    return value


def run_main(main, tag: str) -> None:
    """Run a script's main(); refused input prints one line and exits 2."""
    try:
        code = main()
    except GuardError as exc:
        print(f"[{tag}] {exc}")
        code = 2
    sys.exit(code)


# --- Locks and files ------------------------------------------------------

# Windows locks are mandatory, so lock a byte far past the data instead of the data itself.
_LOCK_OFFSET = 0x7FFFFFF0


def _try_lock(fd: int) -> bool:
    try:
        if os.name == "nt":
            os.lseek(fd, _LOCK_OFFSET, os.SEEK_SET)
            msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
        else:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except (BlockingIOError, PermissionError):
        return False


@contextmanager
def locked(path: Path):
    """Open `path` (creating it) and yield the raw file while holding an OS lock on it.

    The OS releases the lock if the process dies. Programs that do not use this
    function are not stopped, and some network file systems do not support these locks.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a+b", buffering=0) as fh:
        deadline = time.monotonic() + LOCK_TIMEOUT
        while not _try_lock(fh.fileno()):
            if time.monotonic() >= deadline:
                raise LockBusy(f"REFUSED: {path} stayed locked for {LOCK_TIMEOUT:.0f}s; nothing was changed")
            time.sleep(0.02)
        try:
            yield fh
        finally:
            if os.name == "nt":
                os.lseek(fh.fileno(), _LOCK_OFFSET, os.SEEK_SET)
                msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
            # On POSIX, closing the file releases the lock.


def lock_beside(path: Path):
    """Lock `<path>.lock`, for files that are replaced as a whole. The lock file is kept."""
    real = Path(os.path.realpath(path))
    return locked(real.with_name(real.name + ".lock"))


def write_atomic(path: Path, obj) -> None:
    """Replace a JSON file in one step, following symlinks to the real file."""
    real = os.path.realpath(path)
    data = (json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8", "backslashreplace")
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(real), suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        os.replace(tmp, real)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


# --- JSON Lines -----------------------------------------------------------

def encode_record(rec: dict) -> bytes:
    """One line. Other programs may treat these three characters as line breaks, so escape them."""
    text = json.dumps(rec, ensure_ascii=False)
    for ch in ("\x85", " ", " "):
        text = text.replace(ch, f"\\u{ord(ch):04x}")
    return text.encode("utf-8", "backslashreplace") + b"\n"


def parse_records(data: bytes, what: str) -> list:
    """Every record, split only at "\\n". A damaged record raises: skipping it could hide a failure."""
    out = []
    for i, line in enumerate(decode(data, what).split("\n"), 1):
        line = line.strip(" \t\r")
        if not line:
            continue
        rec = parse_json(line, f"{what} line {i} (repair it by hand; it was not skipped)")
        if not isinstance(rec, dict):
            raise GuardError(f"{what} line {i} must be a JSON object (repair it by hand; it was not skipped)")
        out.append(rec)
    return out


def read_records(path: Path, what: str) -> list:
    try:
        data = Path(path).read_bytes()
    except FileNotFoundError:
        return []
    except OSError as exc:
        raise GuardError(f"cannot read {what}: {exc}") from None
    try:
        return parse_records(data, what)
    except GuardError as first:
        # A writer may have been halfway through a record, so wait for it and read again.
        try:
            with locked(Path(path)) as fh:
                data = read_all(fh)
        except OSError:
            raise first from None
        return parse_records(data, what)


def read_all(fh) -> bytes:
    fh.seek(0)
    return fh.readall()


def append_locked(fh, recs: list) -> None:
    """Append records to a file from locked(): all of them, or none if writing fails."""
    size = fh.seek(0, os.SEEK_END)
    data = b"".join(encode_record(r) for r in recs)
    if size:
        fh.seek(size - 1)
        if fh.read(1) != b"\n":
            data = b"\n" + data
    try:
        view = memoryview(data)
        while view:
            view = view[fh.write(view):]
        os.fsync(fh.fileno())
    except BaseException:
        fh.truncate(size)
        raise


def append_records(path: Path, recs: list, what: str, check=None) -> None:
    """Lock the file, refuse it if any existing record is damaged, then append."""
    with locked(Path(path)) as fh:
        existing = parse_records(read_all(fh), what)
        if check:
            check(existing)
        append_locked(fh, recs)


# --- Trace state ----------------------------------------------------------

def check_trace(recs: list) -> list:
    """Refuse trace records whose meaning is unclear, then return them unchanged."""
    def ids(value, kinds) -> bool:
        return isinstance(value, kinds) and all(isinstance(x, str) for x in value)

    for i, r in enumerate(recs, 1):
        ok = (clean(r.get("task")) and clean(r.get("scope")) and r.get("event") in TRACE_EVENTS
              and (r["event"] != "trace_done" or r.get("outcome") in OUTCOMES)
              and (r["event"] != "trace_audit" or r.get("verdict") in ("PASSED", "FAILED"))
              and ids(r.get("dep_done_ids", {}), dict) and ids(list(r.get("dep_done_ids", {}).values()), list)
              and ids(r.get("verified_deps", []), list) and ids(r.get("audited", []), list)
              and all(isinstance(r.get(k, ""), str) for k in
                      ("done_id", "session_id", "lesson", "reason", "assumption", "because", "role",
                       "auditor_node", "auditor_session", "auditor_done_id"))
              and isinstance(r.get("round", "-"), (str, int)) and isinstance(r.get("content", {}), dict))
        if not ok:
            raise GuardError(f"trace record {i} has a missing, unknown or wrongly typed field "
                             "(repair it by hand; it was not skipped)")
    return recs


def load_trace(path) -> list:
    return check_trace(read_records(Path(path), f"trace {path}"))


def append_trace(path, recs: list) -> None:
    append_records(Path(path), check_trace(recs), f"trace {path}", check_trace)


def scope_states(task: str, recs: list, changed: frozenset = frozenset()) -> dict:
    """scope -> {state, done (its last submission), verified, producers}, in order of first appearance.

    states: UNFINISHED, DONE-SUCCESS, STALE, FAILED, PARTIAL or SKIPPED.
    - DONE-SUCCESS becomes STALE when a dependency it used is no longer current in exactly
      that version, when a dependency it used as verified no longer is, or when the caller
      lists the scope in `changed` (its files differ from the submission).
    - verified: DONE-SUCCESS, with a PASSED audit of exactly this submission. The audit must
      come from a session that never submitted this scope, and the audit's own submission and
      its other dependencies must still be current.
    - A FAILED audit of the current submission re-opens the scope, whatever came before it.
    """
    states: dict = {}
    facts: list = []  # (scope, submission, None) or (scope, audited submission, passed audit)
    for r in recs:
        if r["task"] != task:
            continue
        scope, event = r["scope"], r["event"]
        s = states.setdefault(scope, {"state": "UNFINISHED", "done": None, "verified": False, "producers": set()})
        if event == "trace_audit":
            done = s["done"]
            if s["state"] != "DONE-SUCCESS" or not done.get("done_id") or r.get("done_id") != done["done_id"]:
                continue  # about another version
            auditor = r.get("auditor_session")
            if r["verdict"] == "FAILED":
                s.update(state="FAILED", done=None)
            elif (valid_session(done.get("session_id")) and valid_session(auditor)
                  and session_key(auditor) not in s["producers"]):
                facts.append((scope, done, r))
            continue
        s["done"] = None
        if event in ("trace_start", "trace_step"):
            s["state"] = "UNFINISHED"
        elif event == "trace_invalidate":
            s["state"] = "FAILED"
        elif event == "trace_skip":
            s["state"] = "SKIPPED"
        else:
            s["state"] = {"success": "DONE-SUCCESS", "partial": "PARTIAL", "failure": "FAILED"}[r["outcome"]]
            if valid_session(r.get("session_id")):
                s["producers"].add(session_key(r["session_id"]))
            if s["state"] == "DONE-SUCCESS":
                s["done"] = r
                facts.append((scope, r, None))

    current: set = set()
    verified: set = set()

    def up_to_date(done: dict, ignore=()) -> bool:
        return (all(d in ignore or (d in current and states[d]["done"].get("done_id", "") == version)
                    for d, version in done.get("dep_done_ids", {}).items())
                and all(d in ignore or d in verified for d in done.get("verified_deps", [])))

    def holds(scope: str, audit) -> bool:
        if audit is None:
            return scope not in changed and up_to_date(states[scope]["done"])
        done = states.get(audit.get("auditor_node"), {}).get("done")
        return (scope in current and done is not None and bool(done.get("done_id"))
                and done["done_id"] == audit.get("auditor_done_id")
                and up_to_date(done, done.get("audited", [])))

    # Start from nothing and add facts until none is left to add, so a cycle never counts.
    # Records are in time order, so one pass normally settles everything; reversing what is
    # left each time keeps other orders fast too.
    open_facts = [(s, audit) for s, done, audit in facts if states[s]["done"] is done]
    progress = True
    while progress:
        progress, waiting = False, []
        for scope, audit in open_facts:
            if holds(scope, audit):
                (current if audit is None else verified).add(scope)
                progress = True
            else:
                waiting.append((scope, audit))
        open_facts = waiting[::-1]
    for scope, s in states.items():
        if s["state"] == "DONE-SUCCESS" and scope not in current:
            s["state"] = "STALE"
        s["verified"] = scope in verified
    return states


# --- Budget ledgers -------------------------------------------------------

def check_ledger(ledger, what: str) -> dict:
    """All four caps must be positive, and all four used amounts non-negative."""
    ok = isinstance(ledger, dict) and all(isinstance(ledger.get(k), dict) for k in ("caps", "used"))
    if not ok or not all(is_amount(ledger["caps"].get(k)) and ledger["caps"][k] > 0
                         and is_amount(ledger["used"].get(k)) for k in CAPS):
        raise GuardError(f"{what} is invalid: it needs 'caps' (positive) and 'used' (non-negative) "
                         f"with finite numbers for {', '.join(CAPS)}")
    return ledger


def load_ledger(path) -> dict:
    what = f"budget ledger {path}"
    if not Path(path).is_file():
        raise GuardError(f"{what} not found; run `budget_enforcer.py init` first")
    return check_ledger(read_json(path, what), what)


def charge_ledger(path, amounts: dict) -> dict:
    """Add usage under a lock, with an atomic write, and return the new ledger."""
    load_ledger(path)  # refuse a missing or invalid ledger before creating a lock file
    with lock_beside(Path(path)):
        ledger = load_ledger(path)
        for k, value in amounts.items():
            ledger["used"][k] = round(ledger["used"][k] + value, 6)
        check_ledger(ledger, f"budget ledger {path} after this update")
        write_atomic(Path(path), ledger)
    return ledger


def budget_state(ledger: dict) -> tuple:
    """("ok" | "hot" | "breached", the caps concerned)."""
    caps, used = ledger["caps"], ledger["used"]
    breached = [k for k in CAPS if used[k] >= caps[k]]
    if breached:
        return "breached", breached
    hot = [k for k in CAPS if used[k] >= 0.9 * caps[k]]
    return ("hot", hot) if hot else ("ok", [])
