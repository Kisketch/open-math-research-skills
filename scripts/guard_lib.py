#!/usr/bin/env python3
"""guard_lib.py — code shared by the guard scripts. It is not a command.

- Strict input: JSON (a repeated key is an error), text fields, session IDs, task boards and
  command-line options (an empty value is an error). Anything that cannot be read exactly
  raises GuardError, and the caller must refuse it.
- Text comparison for any writing system, used to find repeated ideas and lessons.
- JSON Lines files: records end only at "\\n", a damaged record stops every reader, and
  writers hold an OS lock on the file while they check it and append to it.
- Trace state: the one definition of "done", "stale" and "verified" that
  subagent_dispatch.py, proof_trace.py and auto_research.py all use.
- Budget ledgers: one check, one lock and one atomic update.

`python -I` keeps scripts/ off sys.path, so each script loads this file by path.
"""
import hashlib
import json
import math
import os
import re
import sys
import tempfile
import time
import traceback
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
CLOSED_BOARD_STATUSES = {"done", "proved", "verified", "machine_checked",
                         "externally_verified", "abandoned", "unresolved"}
TRACE_EVENTS = ("trace_start", "trace_step", "trace_done", "trace_skip", "trace_invalidate", "trace_audit")


class GuardError(Exception):
    """The input cannot be trusted or read, so the caller must refuse it."""


class LockBusy(GuardError):
    """Another process kept the lock for LOCK_TIMEOUT seconds."""


# --- Strict input ---------------------------------------------------------

def clean(value) -> str:
    """Stripped text, or "" if the value is not text or has no visible character.

    So null never becomes "None", and invisible characters never count as an answer.
    """
    if not isinstance(value, str) or all(unicodedata.category(c)[0] in "CZ" for c in value):
        return ""
    return value.strip()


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


def _unique_keys(pairs: list) -> dict:
    out = dict(pairs)
    if len(out) != len(pairs):
        raise ValueError("the same key is given more than once")
    return out


def parse_json(text: str, what: str):
    try:
        return json.loads(text, object_pairs_hook=_unique_keys)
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
    """Key for matching names that differ only in case, width, invisible characters or outer spaces."""
    text = unicodedata.normalize("NFKC", str(value))
    return "".join(c for c in text if unicodedata.category(c) != "Cf").strip().casefold()


_MARKS = "*_`~'\"“”‘’.,;:!?。，；：！？、"


def exact_key(text: str) -> str:
    """Text without case, spacing, outer punctuation, or Markdown list, quote and heading marks."""
    t = text_key(text)
    marker = re.compile(r"^(?:[-*+•]\s|\d+[.)、]\s|\[[ x]\]|>|#+\s)\s*")
    while marker.match(t):
        t = marker.sub("", t, count=1)
    return re.sub(r"\s+", "", re.sub(r"\s#+$", "", t)).strip(_MARKS)


# Kana, Han and Hangul are written without (reliable) spaces, so they are split into pairs.
_PAIRED = "\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uac00-\ud7af\U00020000-\U0003ffff"


def tokens(text: str, stopwords=frozenset()) -> set:
    """Words, plus character pairs for Chinese, Japanese and Korean."""
    out: set = set()
    for run in re.findall(f"[{_PAIRED}]+|[^\\W{_PAIRED}]+", text_key(text)):
        if re.match(f"[{_PAIRED}]", run):
            out.update(run[i:i + 2] for i in range(max(1, len(run) - 1)))
        elif len(run) > 1 and run not in stopwords:
            out.add(run)
    return out


def overlap(a: str, b: str, stopwords=frozenset()) -> float:
    """Jaccard similarity of two texts; 1.0 if they are the same text, even without any words."""
    if exact_key(a) and exact_key(a) == exact_key(b):
        return 1.0
    ta, tb = tokens(a, stopwords), tokens(b, stopwords)
    return len(ta & tb) / len(ta | tb) if ta and tb else 0.0


def load_board(path) -> list:
    """The entries of a task board. A board that cannot be read exactly is an error."""
    entries = read_object(path, "task board").get("entries")
    if not isinstance(entries, list):
        raise GuardError("the task board needs an 'entries' list")
    seen: set = set()
    for i, e in enumerate(entries, 1):
        if (not isinstance(e, dict) or not clean(e.get("id")) or e["id"] in seen
                or not all(e.get(k) is None or isinstance(e[k], str) for k in ("claimed_by", "status"))):
            raise GuardError(f"task board entry {i} has a missing, duplicate or wrongly typed "
                             "'id', 'claimed_by' or 'status'")
        seen.add(e["id"])
    return entries


def is_closed(entry: dict) -> bool:
    return clean(entry.get("status")).lower() in CLOSED_BOARD_STATUSES


def parse_options(args: list, names: set, flags: set = frozenset()) -> dict:
    """Parse --name VALUE, --name=VALUE and --flag. Anything else is an error, even an empty value
    (an unset shell variable must not turn a check off).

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
        if not clean(value):
            raise GuardError(f"--{name} must not be empty")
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
    """Run a script's main(). Refused input and unexpected errors print one line and exit 2."""
    for stream in (sys.stdout, sys.stderr):  # printing a strange file name must not fail
        stream.reconfigure(errors="backslashreplace")
    try:
        code = main()
    except GuardError as exc:
        print(f"[{tag}] {exc}")
        code = 2
    except Exception as exc:
        where = traceback.extract_tb(exc.__traceback__)[-1]
        print(f"[{tag}] unexpected {type(exc).__name__}: {exc} ({Path(where.filename).name}:{where.lineno})")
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


def _is_current(path: Path, fd: int) -> bool:
    """Is this still the file at `path`? (Windows does not allow replacing a file that is open like this.)"""
    if os.name == "nt":
        return True
    try:
        return os.path.samestat(os.stat(path), os.fstat(fd))
    except FileNotFoundError:
        return False


@contextmanager
def locked(path: Path):
    """Open `path` (creating it) and yield the raw file while holding an OS lock on it.

    If the file was replaced while waiting (as editors do), the new file is opened and
    locked instead. The OS releases the lock if the process dies. Programs that do not use
    this function are not stopped, and some network file systems do not support these locks.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    deadline = time.monotonic() + LOCK_TIMEOUT
    while True:
        fh = open(path, "a+b", buffering=0)
        try:
            while not _try_lock(fh.fileno()):
                if time.monotonic() >= deadline:
                    raise LockBusy(f"REFUSED: {path} stayed locked for {LOCK_TIMEOUT:.0f}s; nothing was changed")
                time.sleep(0.02)
            if _is_current(path, fh.fileno()):
                break
            if time.monotonic() >= deadline:
                raise LockBusy(f"REFUSED: {path} kept being replaced for {LOCK_TIMEOUT:.0f}s; nothing was changed")
        except BaseException:
            fh.close()
            raise
        fh.close()  # this also releases the lock
    with fh:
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
    """Replace a JSON file in one step, keeping its permissions and following symlinks."""
    real = os.path.realpath(path)
    data = (json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8", "backslashreplace")
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(real), suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        if os.path.exists(real):
            os.chmod(tmp, os.stat(real).st_mode & 0o7777)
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
                       "auditor_node", "auditor_session", "auditor_done_id", "node_hash"))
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
    """scope -> {state, done (its last submission), version, verified, producers}, by first appearance.

    states: UNFINISHED, DONE-SUCCESS, STALE, FAILED, PARTIAL or SKIPPED.
    - Every submission has its own version: its done_id, or else a hash of the record and how
      many times this scope has been submitted. So redoing a scope always changes its version.
    - DONE-SUCCESS becomes STALE when a dependency it used is no longer current in exactly
      that version, when a dependency it used as verified no longer is, or when the caller
      lists the scope in `changed` (its files or its DAG node differ from the submission).
    - verified: DONE-SUCCESS, with a PASSED audit of exactly this submission. The audit must
      come from a session that never submitted this scope. The audit's own submission must be
      the same one and must not be in `changed`, and its other dependencies must be current.
    - A FAILED audit of the current submission re-opens the scope, whatever came before it.
    """
    states: dict = {}
    facts: list = []  # (scope, submission, None) or (scope, audited submission, passed audit)
    for r in recs:
        if r["task"] != task:
            continue
        scope, event = r["scope"], r["event"]
        s = states.setdefault(scope, {"state": "UNFINISHED", "done": None, "version": "", "verified": False,
                                      "producers": set(), "count": 0, "auditors": set()})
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
                s["auditors"].add(r.get("auditor_node"))
            continue
        s["done"] = None
        if event in ("trace_start", "trace_step"):
            s["state"] = "UNFINISHED"
        elif event == "trace_invalidate":
            s["state"] = "FAILED"
        elif event == "trace_skip":
            s["state"] = "SKIPPED"
        else:
            s["count"] += 1
            s["state"] = {"success": "DONE-SUCCESS", "partial": "PARTIAL", "failure": "FAILED"}[r["outcome"]]
            if valid_session(r.get("session_id")):
                s["producers"].add(session_key(r["session_id"]))
            if s["state"] == "DONE-SUCCESS":
                s["done"] = r
                digest = hashlib.sha256(json.dumps(r, sort_keys=True).encode("ascii")).hexdigest()
                s["version"] = r.get("done_id") or f"rec-{digest[:32]}-{s['count']}"
                facts.append((scope, r, None))

    current: set = set()
    verified: set = set()

    def up_to_date(done: dict, ignore=()) -> bool:
        return (all(d in ignore or (d in current and states[d]["version"] == version)
                    for d, version in done.get("dep_done_ids", {}).items())
                and all(d in ignore or d in verified for d in done.get("verified_deps", [])))

    def holds(scope: str, audit) -> bool:
        if audit is None:
            return scope not in changed and up_to_date(states[scope]["done"])
        auditor = audit.get("auditor_node")
        done = states.get(auditor, {}).get("done")
        return (scope in current and auditor not in changed and done is not None and bool(done.get("done_id"))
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
            ledger["used"][k] += value  # not rounded, or many small amounts would be lost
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
