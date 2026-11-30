#!/usr/bin/env python3
"""worktree_state.py — what really changed in a worker's git worktree. It is not a command.

The worker controls the worktree, so its index, config, attributes, exclude files, replace
refs and file times are not trusted:
- The base is a full commit ID. Its objects are read through a new, empty git directory, and
  every commit and tree is checked against its own hash here.
- The current commit must be the base, or at most MAX_COMMITS ordinary commits on top of it.
  Merge commits and unfinished merges are refused: merging such a branch later could undo
  other work without any file here looking changed.
- Every file on disk is read and compared with the base. No filter, hook or other command
  from the worktree's git config runs.
- The current commit and the index are compared with the base as well. They can only add
  changes to the list, never hide them.
- Only .gitignore files count as ignore rules, and a new or changed .gitignore is itself
  reported as a change.

Refused: submodules anywhere, sparse checkouts, repositories without a commit, unsafe names
in trees or the index, files over MAX_FILE_BYTES, and trees or worktrees with over MAX_PATHS
paths. Files that git rewrites with a filter (such as Git LFS) look changed.

Not checked: files ignored by the .gitignore rules, and uncommitted changes to the executable
bit. A UTF-8 text file without NUL may also differ from the base by having every line end in
CRLF instead of LF (so a normal Windows checkout passes). Any other difference is a change.

The check sees each file at one moment, so stop the worker first. A file that is swapped for
a link, FIFO or other file while it is being opened is refused, but parent directories that
are swapped during the check may not be noticed.
"""
import hashlib
import os
import re
import stat
import subprocess
import tempfile
from pathlib import Path

GIT_TIMEOUT = 300
MAX_COMMITS = 200
MAX_FILE_BYTES = 256 * 1024 * 1024
MAX_PATHS = 500_000
LINK, GITLINK, TREE = "120000", "160000", "40000"


class WorktreeError(Exception):
    """The worktree cannot be checked, so the caller must refuse it."""


def _git(args: list, cwd=None, data: bytes = b"", isolated: bool = True, index: str = "",
         allowed: tuple = (0,)) -> bytes:
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    env.update(GIT_NO_REPLACE_OBJECTS="1", GIT_NO_LAZY_FETCH="1", GIT_OPTIONAL_LOCKS="0",
               GIT_TERMINAL_PROMPT="0")
    if isolated:
        env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
    if index:
        env["GIT_INDEX_FILE"] = index
    cmd = ["git", "--no-pager", "-c", "core.fsmonitor=false", "-c", f"core.hooksPath={os.devnull}",
           "-c", f"core.excludesFile={os.devnull}", "-c", f"core.attributesFile={os.devnull}",
           "-c", "protocol.allow=never", *args]
    try:
        r = subprocess.run(cmd, cwd=cwd, env=env, input=data, capture_output=True, timeout=GIT_TIMEOUT)
    except (OSError, subprocess.SubprocessError, ValueError) as exc:
        raise WorktreeError(f"git could not run: {exc}") from None
    if r.returncode not in allowed:
        raise WorktreeError(f"git {' '.join(args[-3:])} failed: {r.stderr.decode('utf-8', 'replace').strip()[:200]}")
    return r.stdout


def _blob_id(algo: str, data: bytes) -> str:
    return hashlib.new(algo, b"blob %d\0" % len(data) + data).hexdigest()


def _lf(data: bytes) -> bytes:
    """Text with LF line ends, if it is UTF-8 text without NUL whose lines all end in CRLF; else unchanged."""
    if b"\r\n" not in data or b"\0" in data or data.count(b"\n") != data.count(b"\r\n"):
        return data
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        return data
    return data.replace(b"\r\n", b"\n")


def _mode(raw: bytes) -> str:
    """The mode git uses for a tree entry: old trees may have 040000 or 100664."""
    try:
        value = int(raw, 8)
    except ValueError:
        raise WorktreeError(f"unknown file mode {raw!r}") from None
    if stat.S_ISREG(value):
        return "100755" if value & 0o100 else "100644"
    return f"{value:o}"


def _safe(path: str) -> str:
    """The path, if it is a plain relative path that stays inside the worktree."""
    parts = path.split("/")
    if any(x in ("", ".", "..") or x.lower() == ".git" for x in parts) or (
            os.name == "nt" and re.search(r"[\\:]", path)):
        raise WorktreeError(f"unsafe path {path!r} in a tree or the index")
    return path


def _is_junction(path: str) -> bool:
    """Windows directory junctions (os.path.isjunction needs Python 3.12)."""
    try:
        return getattr(os.lstat(path), "st_reparse_tag", 0) == 0xA0000003  # IO_REPARSE_TAG_MOUNT_POINT
    except OSError:
        return False


class _Inspector:
    """Compares one worktree with one commit. Use inspect() below."""

    def __init__(self, root: Path, base: str, scratch: Path):
        self.root = root
        top = self._ask("--show-toplevel")
        if not top or not os.path.samefile(top, root):
            raise WorktreeError(f"{root} is not the top level of a git worktree")
        self.head = self._ask("--verify", "--quiet", "HEAD^{commit}")
        self.base = base or self.head
        if not all(re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", x) for x in (self.head, self.base)):
            raise WorktreeError("the base must be the full ID of a commit (40 or 64 hex digits)")
        self.algo = "sha1" if len(self.base) == 40 else "sha256"
        if len(self.head) != len(self.base):
            raise WorktreeError("the base and the worktree use different object formats")
        self.gitdir = scratch / "git"
        new = ["init", "-q", "--bare", "--template="]
        _git([*new, *(["--object-format=sha256"] if self.algo == "sha256" else []), str(self.gitdir)])
        objects = self._path("objects")
        if "\n" in objects or objects.startswith('"'):
            raise WorktreeError("the git object path cannot be used safely")
        info = self.gitdir / "objects" / "info"
        info.mkdir(parents=True, exist_ok=True)
        (info / "alternates").write_bytes(os.fsencode(Path(objects).as_posix()) + b"\n")
        self._dirs: dict = {"": True}
        if os.path.lexists(self._path("MERGE_HEAD", real=False)):
            raise WorktreeError("the worktree has an unfinished merge; finish or abort it (merges are not supported)")

    def _ask(self, *args: str) -> str:
        """Ask the worktree's own git for a path or the current commit; this runs no hooks or filters."""
        out = os.fsdecode(_git(["rev-parse", *args], cwd=self.root, isolated=False))
        return out[:-1] if out.endswith("\n") else out

    def _path(self, name: str, real: bool = True) -> str:
        path = os.path.join(self.root, self._ask("--git-path", name))
        return os.path.realpath(path) if real else path

    def _clean(self, args: list, **kw) -> bytes:
        """Run git with the new, empty git directory, so none of the worktree's config applies."""
        return _git([f"--git-dir={self.gitdir}", f"--work-tree={self.root}", *args], cwd=self.root, **kw)

    # --- committed trees and the index ---

    def _objects(self, ids: list, kind: bytes) -> dict:
        out = self._clean(["cat-file", "--batch"], data="".join(f"{i}\n" for i in ids).encode())
        found, pos = {}, 0
        for oid in ids:
            end = out.find(b"\n", pos)
            head = out[pos:end].split(b" ") if end >= 0 else []
            if len(head) != 3 or head[0] != oid.encode() or head[1] != kind or not head[2].isdigit():
                raise WorktreeError(f"cannot read {kind.decode()} {oid}")
            data = out[end + 1:end + 1 + int(head[2])]
            pos = end + 2 + int(head[2])
            if hashlib.new(self.algo, kind + b" %d\0" % len(data) + data).hexdigest() != oid:
                raise WorktreeError(f"{kind.decode()} {oid} does not match its own hash")
            found[oid] = data
        return found

    def _commit(self, commit: str) -> tuple:
        """(tree ID, list of parent IDs)."""
        m = re.match(rb"tree ([0-9a-f]+)\n((?:parent [0-9a-f]+\n)*)", self._objects([commit], b"commit")[commit])
        if not m:
            raise WorktreeError(f"commit {commit} has no tree")
        return m.group(1).decode(), m.group(2).decode().split()[1::2]

    def check_history(self) -> None:
        """Refuse unless head is the base, or a short chain of ordinary commits on top of it."""
        commit = self.head
        for _ in range(MAX_COMMITS + 1):
            if commit == self.base:
                return
            parents = self._commit(commit)[1]
            if len(parents) != 1:
                break
            commit = parents[0]
        raise WorktreeError(f"the current commit must be the base, or at most {MAX_COMMITS} ordinary commits "
                            "on top of it (no merge commits); rebase onto the base and submit again")

    def tree(self, commit: str) -> dict:
        """path -> (mode, object ID) for every file and link in the commit."""
        size = len(commit) // 2
        files: dict = {}
        level = [("", self._commit(commit)[0])]
        while level:
            trees = self._objects(list(dict.fromkeys(oid for _, oid in level)), b"tree")
            below = []
            for prefix, oid in level:
                data, pos = trees[oid], 0
                while pos < len(data):
                    nul = data.index(b"\0", pos)
                    mode, _, name = data[pos:nul].partition(b" ")
                    child = data[nul + 1:nul + 1 + size].hex()
                    pos = nul + 1 + size
                    if b"/" in name:
                        raise WorktreeError(f"unsafe name in tree {oid}")
                    path = prefix + _safe(os.fsdecode(name))
                    if _mode(mode) == TREE:
                        below.append((path + "/", child))
                    else:
                        files[path] = (_mode(mode), child)
                    if len(files) + len(below) > MAX_PATHS:
                        raise WorktreeError(f"commit {commit} has too many paths (over {MAX_PATHS})")
            level = below
        return files

    def index(self) -> dict:
        """path -> (mode, object ID) from the index; unmerged entries never match the base."""
        path = self._path("index")
        entries: dict = {}
        if not os.path.exists(path):
            return entries
        for item in self._clean(["ls-files", "-s", "-z"], index=path).split(b"\0"):
            if item:
                meta, _, name = item.partition(b"\t")
                mode, oid, stage = meta.decode().split(" ")
                entries[_safe(os.fsdecode(name))] = (mode, oid) if stage == "0" else ("unmerged", oid)
        return entries

    # --- files on disk ---

    def _real_dir(self, rel: str) -> bool:
        """True if rel and all of its parents are real directories, not links."""
        if rel not in self._dirs:
            full = os.path.join(self.root, rel)
            self._dirs[rel] = (self._real_dir(rel.rpartition("/")[0]) and os.path.isdir(full)
                               and not os.path.islink(full) and not _is_junction(full))
        return self._dirs[rel]

    def read(self, rel: str):
        """("file" | "link", data), ("other", b"") for a directory or special file, or None if missing."""
        if not self._real_dir(rel.rpartition("/")[0]):
            return None
        full = os.path.join(self.root, rel)
        try:
            st = os.lstat(full)
            if stat.S_ISLNK(st.st_mode):
                return "link", os.fsencode(os.readlink(full))
            if not stat.S_ISREG(st.st_mode):
                return "other", b""
            # If the file is swapped now, this must not follow a link or wait for a FIFO.
            fd = os.open(full, os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
                         | getattr(os, "O_NONBLOCK", 0))
            with open(fd, "rb") as f:
                now = os.fstat(fd)
                if not stat.S_ISREG(now.st_mode) or (os.name != "nt" and not os.path.samestat(st, now)):
                    raise WorktreeError(f"'{rel}' changed during the check; stop the worker and try again")
                data = f.read(MAX_FILE_BYTES + 1) if now.st_size <= MAX_FILE_BYTES else None
            if data is None or len(data) > MAX_FILE_BYTES:
                raise WorktreeError(f"'{rel}' is too large to check (over {MAX_FILE_BYTES} bytes)")
            return "file", data
        except (FileNotFoundError, NotADirectoryError):
            return None
        except OSError as exc:
            raise WorktreeError(f"cannot read '{rel}': {exc}") from None

    def _ignored(self, paths: list) -> set:
        """Which paths the .gitignore files on disk ignore. "./" keeps names like ":(top)x" literal."""
        if not paths:
            return set()
        data = b"".join(b"./" + os.fsencode(p) + b"\0" for p in paths)
        out = self._clean(["check-ignore", "--no-index", "-z", "--stdin"], data=data, allowed=(0, 1))
        return {os.fsdecode(p[2:]) for p in out.split(b"\0") if p}

    def walk(self, tracked: set) -> set:
        """Every file, link or special file on disk that is not ignored, or is in `tracked`."""
        found: set = set()
        level = [""]
        while level:
            entries: list = []
            for folder in level:
                try:
                    with os.scandir(os.path.join(self.root, folder)) as it:
                        for e in it:
                            rel = f"{folder}/{e.name}" if folder else e.name
                            if rel == ".git":
                                continue
                            entries.append((rel, e.is_dir(follow_symlinks=False) and not _is_junction(e.path)))
                except OSError as exc:
                    raise WorktreeError(f"cannot list '{folder or '.'}': {exc}") from None
            ignored = self._ignored([rel for rel, _ in entries])
            level = []
            for rel, is_dir in entries:
                if is_dir:
                    if rel not in ignored:
                        level.append(rel)
                elif rel not in ignored or rel in tracked or rel.rpartition("/")[2].lower() == ".gitignore":
                    found.add(rel)
            if len(found) + len(level) > MAX_PATHS:
                raise WorktreeError(f"the worktree has too many paths (over {MAX_PATHS})")
        return found

    def same(self, entry: tuple, found) -> bool:
        """Does the file on disk match this base entry? (Executable bits are not compared.)"""
        mode, oid = entry
        kind, data = found or ("missing", b"")
        if mode == LINK:
            # Git for Windows may check a link out as a text file.
            return (kind == "link" or (kind == "file" and os.name == "nt")) and _blob_id(self.algo, data) == oid
        return kind == "file" and oid in (_blob_id(self.algo, data), _blob_id(self.algo, _lf(data)))

    def run(self) -> "Snapshot":
        self.check_history()
        base = self.tree(self.base)
        head = base if self.head == self.base else self.tree(self.head)
        index = self.index()
        links = sorted(p for entries in (base, head, index) for p, (mode, _) in entries.items() if mode == GITLINK)
        if links:
            raise WorktreeError(f"repositories with submodules are not supported (found '{links[0]}')")
        changed = {p for other in (head, index) for p in base.keys() | other.keys() if base.get(p) != other.get(p)}
        digests: dict = {}
        # The recorded files are those that git would keep: the index plus anything not ignored.
        visible = self.walk(set(index)) | index.keys()
        for rel in visible | base.keys() | head.keys():
            found = self.read(rel)
            if rel in base:
                if not self.same(base[rel], found):
                    changed.add(rel)
            elif found is not None:
                changed.add(rel)
            if found is not None and rel in visible:
                digests[rel] = f"{found[0]}:{hashlib.sha256(_lf(found[1])).hexdigest()}"
        return Snapshot(self.root, self.head, changed, digests)


class Snapshot:
    """head: the current commit. changed: paths that differ from the base on disk, in the index or in head."""

    def __init__(self, root: Path, head: str, changed: set, digests: dict):
        self.root, self.head, self.changed, self.digests = root, head, changed, digests
        self._ids: dict = {}

    def files(self, scope: str) -> list:
        return sorted(p for p in self.digests if p == scope or p.startswith(scope + "/"))

    def content_id(self, scope: str) -> str:
        """Hash of the name and content of every tracked or non-ignored file in scope."""
        if scope not in self._ids:
            h = hashlib.sha256()
            for path in self.files(scope):
                h.update(os.fsencode(path) + b"\0" + self.digests[path].encode() + b"\n")
            self._ids[scope] = "sha256:" + h.hexdigest()
        return self._ids[scope]


def inspect(worktree, base: str = "") -> Snapshot:
    """Compare a worktree with the commit `base` (a full ID; default: its current commit)."""
    root = Path(worktree)
    if not root.is_dir():
        raise WorktreeError(f"worktree not found: {worktree}")
    root = Path(os.path.realpath(root))
    try:
        with tempfile.TemporaryDirectory(prefix="guard-git-") as scratch:
            return _Inspector(root, base.lower() if base else "", Path(scratch)).run()
    except (OSError, ValueError, MemoryError, RecursionError) as exc:
        raise WorktreeError(f"cannot inspect the worktree: {type(exc).__name__}: {exc}") from None
