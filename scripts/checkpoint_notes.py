"""/checkpoint overflow notes and /pre-compact backups: naming, pruning, retirement.

commands/checkpoint.md v1.6.0 (2026-11-13) moved the naming and the two-stage
pruning of its overflow notes out of its prose (Phase 1.5) into this script,
and commands/pre-compact.md v0.3.0 retires its backups through hold-backups
instead of telling any agent it may delete them. The reasons behind each rule
of the v1.5.10 prose are kept verbatim in the local command history
(the v1.6.0 entry).

Which notes leave is the rule of commands/checkpoint.md v1.5.10, unchanged:
every note whose filename date is more than 30 days old, then, while more
than 20 would remain (a pending note counting), the oldest of the rest in
oldest-modification-time order (the order the v1.5.10 text relied on), equal
times broken by file name. How they leave changed (owner ruling 「删除合规」,
holding-area branch, 2026-11-11; 「3b 安全范围」, one script for both,
2026-11-12): rules/security.md § File Safety requires a recovery window fixed
before anything enters a holding area, and the v1.5.10 stage 2 compared each
`_trash/` name date against the 7 days in force at the pass instead. Now every
admission writes an entry's own record first, and an entry leaves only when
the window that record states has run out.

Usage:
  python checkpoint_notes.py new-path
  python checkpoint_notes.py prune --check [--pending <path>]
  python checkpoint_notes.py prune --apply [--pending <path>]
  python checkpoint_notes.py restore <note name | entry/note name | legacy trashed name>
  python checkpoint_notes.py hold-backups --check
  python checkpoint_notes.py hold-backups --apply
  python checkpoint_notes.py --selftest

  Test-only options: --root DIR stands in for C:/tmp/checkpoint-notes
  (new-path, prune, restore; the holding area is then <parent of
  DIR>/_trash-checkpoint-notes) or for C:/tmp (hold-backups; the holding area
  is then DIR/_trash-pre-compact); --now YYYYMMDD-HHMMSS fixes the clock. A
  --root other than the real directory is refused when its holding area
  would be the real one, with or without --now, and a --now is refused on
  the real directory. Every --root must be absolute and on drive C:. The
  directory a subcommand works on (C:/tmp/checkpoint-notes, or C:/tmp for
  hold-backups, or the --root) is refused, exit 3, when it is a link or lies
  under one, before anything is read.

Notes. A note is a regular, non-link file directly in C:/tmp/checkpoint-notes/
named checkpoint-<YYYY-MM-DD>-<4 letters or digits>.md with a real calendar
date. Nothing else there is counted, moved or removed: a stray name, a name
with an impossible date and a link are named in the output and left (links
and the narrow shape are a deliberate narrowing of the v1.5.10 text, which
was silent on links and globbed the note-name pattern).

new-path (read-only). Prints C:/tmp/checkpoint-notes/checkpoint-<today>-<sfx>.md
with a 4-character suffix that no existing entry uses. Creates nothing.

prune --check (read-only) and prune --apply. One pass:
  1. the holding area C:/tmp/_trash-checkpoint-notes/: an entry is removed
     when the window its own sentinel `.trashed-by-checkpoint-notes` records
     (`admitted:`, `window_days: 7`) has run out, that is when today is more
     than window_days after admitted. An entry that is a link, is not a
     directory, holds a directory, has no parseable sentinel, or whose
     sentinel date differs from its name date is quarantined: named and left.
  2. legacy entries: the v1.5.10 holding area C:/tmp/checkpoint-notes/_trash/
     is adopted where it is and never admits again. An entry named
     trashed-<YYYY-MM-DD>--checkpoint-<YYYY-MM-DD>-<sfx>.md has no record; its
     trashed- date is taken as its admission date and its window is the 7
     days the v1.5.10 rule promised it, so it is removed exactly when that
     text would have removed it (more than 7 days after the date), never
     earlier. Any other name there, a link or a directory is named and left.
  3. selection, as above; --pending <path> names the note this invocation is
     about to write (it must be a note name directly in the note directory);
     it counts toward the 20 unless it already exists.
  4. --apply moves the selected notes with os.rename into one new entry of
     the holding area, trashed-<YYYY-MM-DD>--checkpoint-notes-<HHMMSS>-<sfx>,
     whose sentinel is written before the first move.
  --check prints what --apply would do and `todo: yes` or `todo: no`; the
  command runs --apply only after `todo: yes`. Each mode prints at most one
  `warn:` line, when the pass did not complete (v1.5.10 Phase 1.5 and
  Phase 3): the live count is at or above 20, removals owed by step 1 or 2
  did not happen, or a holding area could not be listed (so its expiry was
  not checked). --check's warn line is the one to print when --apply is
  then not run or is refused; it is printed only when there is something to
  do or a listing failed.
  The holding area is not inside the note directory, so no glob over
  C:/tmp/checkpoint-notes/ can match a held note, and a held note keeps its
  name one level down inside a `trashed-` entry.

restore <name>. Brings one held note back as
C:/tmp/checkpoint-notes/checkpoint-<today>-<fresh suffix>.md and sets its
modification time to now: today's date keeps the age rule from selecting it
and the fresh time keeps the count rule from taking it first, so the next
pass does not return it at once (the v1.5.10 rule: rename with today's date,
then touch). <name> is a note name held in one entry, <entry>/<note name>, or
a legacy trashed- name. Never overwrites; ambiguous names are refused.

hold-backups --check / --apply (for /pre-compact). Considers only regular,
non-link files directly in C:/tmp/ named pre-compact-<YYYYMMDD-HHMMSS>.md or
pre-compact-<YYYYMMDD>.md (the command's own name and its day-level fallback;
the retired PreCompact hook's pre-compact-auto-*.md files never match) whose
frontmatter carries `type: pre-compact-context-backup`. Only a frontmatter
block opened by a
first-line `---` and closed by an unindented `---` within the first 64 KiB
is read, only its unindented `key:` lines are keys, and a repeated `type`,
`status` or `created` key makes the backup stay, so text nested in a block
such as `cleanup: |` is never metadata. One leaves when its `status:` is consumed
or it is older than 24 hours. Age: the `created:` line (ISO 8601; without an
offset it is local time; a date with no time is the end of that day,
23:59:59); when it is missing or unparseable, the name's stamp as local time,
and for the day-level name the end of that day (23:59:59), so
a backup is never admitted earlier than its true age allows; with neither it
leaves only when consumed. "Owning session ended" cannot be observed by a
script: the 24-hour condition stands in for it. Backups in the fallback
directory of commands/pre-compact.md are not considered. Admission is to
C:/tmp/_trash-pre-compact/ with sentinel `.trashed-by-pre-compact` and the
same record and 7-day window; its expiry runs first, as in prune. No reader
of backups globs below C:/tmp/ itself, so no `pre-compact-*.md` pattern can
match a held backup. Not pre-approved, by design (only --check is).
A backup is read as scripts/work_snapshot.py reads a snapshot: the name must
still be the regular file its lstat saw (inode and device compared before
any byte is read), and the open itself does not follow a link: on Windows it
opens the final component as the reparse point itself (CreateFileW with
FILE_FLAG_OPEN_REPARSE_POINT), refuses it if that handle is a reparse point,
and reads through the same handle; elsewhere it uses O_NOFOLLOW; if that
open cannot be made the backup is refused, never read by a plain open. A
refused backup stays, named as unreadable. This covers the final component
only: a directory above it replaced by a junction is not covered (and not
tested). Notes themselves are listed, lstat'd and renamed, never opened.

Exit: 0 done; 1 some file could not be moved or removed, a directory could
not be listed under --apply, restore found nothing or could not proceed, or
new-path found no free name (each named); 2 bad arguments; 3 a holding area
or the working directory is unusable (a link), or the selftest failed
(nothing was moved).

The holding-area functions expire and admit_files are copied, not imported,
from scripts/work_snapshot.py at commit 38e4b5a (2026-11-13), as that script
asks, so an edit there cannot change what this script deletes; would_expire
is this script's read-only predictor of expire, and the selftest checks the
two agree. parse_date, is_reparse_point, is_link, on_c and frontmatter are
copied from the same file; frontmatter reads only this script's sentinels,
and a backup's metadata is read by this script's own stricter backup_meta.
On 2026-11-14 the reparse-aware open (Changed, ReparsePointRefused,
open_no_follow) and the selftest's _tag and _w1_legs were copied from that
file as well, and read_sentinel's read changed with it there and here.

Every subcommand first runs the selftest silently, in its own scratch
directory under C:/tmp that it removes again (same-run carve-out), and fails
closed (exit 3) if it fails. A leg this machine cannot run (a file symbolic
link needs a right this account may lack) prints NOT RUN with its reason and
is counted apart in the last line, never as a pass or a failure.
"""
import datetime
import errno
import io
import os
import pathlib
import re
import secrets
import shutil
import stat
import string
import sys
import tempfile
from typing import Optional

NOTES = pathlib.Path("C:/tmp/checkpoint-notes")
NOTE_HOLD_NAME = "_trash-checkpoint-notes"
NOTE_SENTINEL = ".trashed-by-checkpoint-notes"
NOTE_LABEL = "checkpoint-notes"
LEGACY_NAME = "_trash"
LEGACY_WINDOW_DAYS = 7
BACKUPS = pathlib.Path("C:/tmp")
BACKUP_HOLD_NAME = "_trash-pre-compact"
BACKUP_SENTINEL = ".trashed-by-pre-compact"
BACKUP_LABEL = "pre-compact-backups"
BACKUP_TYPE = "pre-compact-context-backup"
WINDOW_DAYS = 7
AGE_DAYS = 30
CAP = 20
BACKUP_AGE = datetime.timedelta(hours=24)
FM_READ_LIMIT = 65536
STAMP_FMT = "%Y%m%d-%H%M%S"
NOTE_RE = re.compile(r"^checkpoint-(\d{4}-\d{2}-\d{2})-[A-Za-z0-9]{4}\.md$")
LEGACY_RE = re.compile(r"^trashed-(\d{4}-\d{2}-\d{2})--(checkpoint-\d{4}-\d{2}-\d{2}-[A-Za-z0-9]{4}\.md)$")
BACKUP_RE = re.compile(r"^pre-compact-(\d{8}-\d{6}|\d{8})\.md$")


class Changed(OSError):
    """A candidate whose size or mtime moved while it was being read."""


class ReparsePointRefused(Changed):
    """The object the open reached is itself a reparse point (a link put in the
    name's place); it is refused before any byte is read."""


# ---------------------------------------------------------------------------
# The reparse-aware open. Win32
# names and values from Microsoft's CreateFileW, GetFileInformationByHandle,
# BY_HANDLE_FILE_INFORMATION and CloseHandle pages; the handle passes to the
# C runtime through msvcrt.open_osfhandle, after which closing the file closes
# the handle (Microsoft's _open_osfhandle page).
# ---------------------------------------------------------------------------
FILE_FLAG_OPEN_REPARSE_POINT = 0x00200000  # open the reparse point itself, never what it points at
GENERIC_READ = 0x80000000
FILE_SHARE_READ = 0x00000001
FILE_SHARE_WRITE = 0x00000002  # read and write sharing: what a plain open on Windows grants
OPEN_EXISTING = 3
FILE_ATTRIBUTE_REPARSE_POINT = 0x00000400
_WIN32 = []


def _win32():
    """(ctypes, msvcrt, kernel32, BY_HANDLE_FILE_INFORMATION), declared once."""
    if not _WIN32:
        import ctypes
        import msvcrt
        from ctypes import wintypes

        class ByHandleFileInformation(ctypes.Structure):
            _fields_ = [("dwFileAttributes", wintypes.DWORD), ("ftCreationTime", wintypes.FILETIME),
                        ("ftLastAccessTime", wintypes.FILETIME), ("ftLastWriteTime", wintypes.FILETIME),
                        ("dwVolumeSerialNumber", wintypes.DWORD), ("nFileSizeHigh", wintypes.DWORD),
                        ("nFileSizeLow", wintypes.DWORD), ("nNumberOfLinks", wintypes.DWORD),
                        ("nFileIndexHigh", wintypes.DWORD), ("nFileIndexLow", wintypes.DWORD)]
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID,
                                    wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
        k32.CreateFileW.restype = wintypes.HANDLE
        k32.GetFileInformationByHandle.argtypes = [wintypes.HANDLE, ctypes.POINTER(ByHandleFileInformation)]
        k32.GetFileInformationByHandle.restype = wintypes.BOOL
        k32.CloseHandle.argtypes = [wintypes.HANDLE]
        k32.CloseHandle.restype = wintypes.BOOL
        _WIN32.append((ctypes, msvcrt, k32, ByHandleFileInformation))
    return _WIN32[0]


def open_no_follow(p, errors="strict"):
    """A UTF-8 text file object for the file named p, opened without following a
    reparse point in p's final component. On Windows: CreateFileW with
    FILE_FLAG_OPEN_REPARSE_POINT, then GetFileInformationByHandle on that
    handle; a reparse point is refused (ReparsePointRefused), and only then is
    the same handle wrapped for reading, so the object checked is the object
    read. Elsewhere: os.open with O_NOFOLLOW. If this open cannot be made, the
    name is refused (Changed); there is no fallback to a plain open. A name
    that is missing raises FileNotFoundError as a plain open would."""
    if os.name != "nt":
        nofollow = getattr(os, "O_NOFOLLOW", None)
        if nofollow is None:
            raise Changed("no reparse-aware open on this system")
        try:
            fd = os.open(p, os.O_RDONLY | nofollow)
        except OSError as exc:
            if exc.errno == errno.ELOOP:
                raise ReparsePointRefused("is a link")
            raise
    else:
        try:
            ctypes, msvcrt, k32, info_type = _win32()
        except Exception as exc:  # no ctypes, no kernel32, a declaration that failed
            raise Changed("the reparse-aware open is unavailable (%s)" % exc)
        invalid = ctypes.c_void_p(-1).value  # INVALID_HANDLE_VALUE
        h = k32.CreateFileW(os.fspath(p), GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE, None,
                            OPEN_EXISTING, FILE_FLAG_OPEN_REPARSE_POINT, None)
        if h is None or h == invalid:
            raise ctypes.WinError(ctypes.get_last_error())  # 2 and 3 are FileNotFoundError
        try:
            info = info_type()
            if not k32.GetFileInformationByHandle(h, ctypes.byref(info)):
                raise Changed("its attributes could not be read")
            if info.dwFileAttributes & FILE_ATTRIBUTE_REPARSE_POINT:
                raise ReparsePointRefused("is a reparse point")  # nothing of it is read
            fd = msvcrt.open_osfhandle(h, os.O_RDONLY | os.O_NOINHERIT)
        except BaseException:
            k32.CloseHandle(h)  # not handed to a file descriptor: closed here
            raise
    try:
        return io.open(fd, encoding="utf-8", errors=errors)
    except BaseException:
        os.close(fd)  # closes the handle too
        raise


class Hooks:
    """The filesystem calls this script makes outside the copied holding-area
    functions. The selftest replaces single methods to inject failures."""

    def scandir(self, p):
        return os.scandir(p)

    def iterdir(self, p):
        return sorted(pathlib.Path(p).iterdir())

    def lstat(self, p):
        return os.lstat(p)

    def is_link(self, p):
        return is_link(pathlib.Path(p))

    def rename(self, a, b):
        os.rename(a, b)

    def unlink(self, p):
        os.unlink(p)

    def head(self, p):
        before = os.lstat(p)
        if not stat.S_ISREG(before.st_mode) or is_link(pathlib.Path(p)):
            raise Changed("no longer a regular file")
        with open_no_follow(p, errors="replace") as f:  # a link swapped in after the lstat is refused, not followed
            opened = os.fstat(f.fileno())
            if (opened.st_ino, opened.st_dev) != (before.st_ino, before.st_dev):
                raise Changed("replaced before it was opened")  # nothing of it is read
            return f.read(FM_READ_LIMIT)


# ---------------------------------------------------------------------------
# Helpers copied from scripts/work_snapshot.py (38e4b5a) rather than imported.
# ---------------------------------------------------------------------------
def parse_date(s):
    try:
        return datetime.date.fromisoformat(s)
    except ValueError:
        return None


def is_reparse_point(p):
    try:
        st = os.lstat(p)
    except OSError:
        return False
    return bool(getattr(st, "st_file_attributes", 0)
                & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0))


def is_link(p):
    """True for a symlink or a Windows junction; neither is ever followed."""
    if p.is_symlink():
        return True
    is_junction = getattr(p, "is_junction", None)
    return is_junction() if is_junction is not None else is_reparse_point(p)


def on_c(path_text):
    """The path names drive C:, both as written and once resolved."""
    if "~" in path_text:
        return False
    drive = os.path.splitdrive(path_text)[0]
    if drive.upper() != "C:":
        return False
    return os.path.splitdrive(os.path.realpath(path_text))[0].upper() == "C:"


def frontmatter(text):
    lines = text.split("\n")
    got = {}
    if lines and lines[0].strip() == "---":
        for l in lines[1:]:
            if l.strip() == "---":
                break
            if ":" in l:
                k, v = l.split(":", 1)
                got[k.strip()] = v.strip()
    return got


# ---------------------------------------------------------------------------
# This script's own: the stricter reader of a /pre-compact backup's metadata
# (frontmatter above stays as copied; it reads only the sentinels this script
# writes).
# ---------------------------------------------------------------------------
TOP_KEY_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_-]*):(.*)$")
ELIGIBILITY_KEYS = ("type", "status", "created")


def backup_meta(text: str) -> Optional[dict]:
    """The top-level keys of a backup's frontmatter, or None when they cannot
    be trusted: the first line is not `---`, no unindented `---` line closes
    the block within the text read, or a `type`, `status` or `created` key
    appears twice. Indented lines (block-scalar or nested content) are never
    keys, so text such as `  status: consumed` inside `cleanup: |` is inert."""
    lines = text.split("\n")
    if not lines or lines[0].rstrip() != "---":
        return None
    got = {}
    for l in lines[1:]:
        if l.rstrip() == "---":
            return got
        m = TOP_KEY_RE.match(l)
        if m is None:
            continue
        if m.group(1) in got and m.group(1) in ELIGIBILITY_KEYS:
            return None
        got[m.group(1)] = m.group(2).strip()
    return None


# ---------------------------------------------------------------------------
# Holding area: copied from scripts/work_snapshot.py (38e4b5a) rather than
# imported. Unchanged but for this comment and, on 2026-11-14 with the same
# change there, read_sentinel's read, which now goes through open_no_follow.
# ---------------------------------------------------------------------------
def entry_re(label):
    return re.compile(r"^trashed-(\d{4}-\d{2}-\d{2})--%s-\d{6}-[a-z0-9]{4}(?:-\d+)?$" % re.escape(label))


def read_sentinel(d, sentinel, hooks):
    s = d / sentinel
    if hooks.is_link(s):
        return None
    try:
        with open_no_follow(s) as f:  # a link swapped in after is_link: refused, as a link is
            text = f.read()
    except (OSError, ValueError):
        return None
    got = frontmatter("---\n" + text + "\n---")
    adm = parse_date(got.get("admitted", ""))
    win = got.get("window_days", "")
    if adm is None or not re.fullmatch(r"[0-9]{1,6}", win):  # longer: quarantined, never shortened
        return None
    return adm, int(win)


def expire(hold, today, label, sentinel, hooks):
    """Remove entries whose own recorded window has run out. Returns
    (purged, quarantined, errors). Never raises."""
    purged, quarantined, errors = [], [], []
    rx = entry_re(label)
    try:
        if hooks.is_link(hold) or not hold.is_dir():
            return purged, quarantined, errors
        entries = sorted(hold.iterdir())
    except OSError as exc:
        return purged, quarantined, ["holding area: %s" % exc]
    for e in entries:
        if not e.name.startswith("trashed-"):
            continue
        m = rx.match(e.name)
        name_date = parse_date(m.group(1)) if m else None
        linked = hooks.is_link(e)
        sent = read_sentinel(e, sentinel, hooks) if (m and not linked and e.is_dir()) else None
        if m is None or name_date is None or linked or not e.is_dir() or sent is None or sent[0] != name_date:
            quarantined.append(e.name)
            continue
        admitted, window = sent
        if (today - admitted).days <= window:
            continue
        try:
            children = list(e.iterdir())
            if any(c.name != sentinel and not hooks.is_link(c) and c.is_dir() for c in children):
                quarantined.append(e.name + " (holds a directory)")
                continue
            for c in children:
                if c.name != sentinel:
                    if hooks.is_link(e):
                        raise OSError("the entry became a link; nothing more removed from it")
                    c.unlink()  # a file, or a link removed as a link, never followed
            text = (e / sentinel).read_text(encoding="utf-8")
            (e / sentinel).unlink()  # sentinel LAST: a part-way stop is retried next pass
            try:
                e.rmdir()
            except OSError:
                (e / sentinel).write_text(text, encoding="utf-8")
                raise
            purged.append(e.name)
        except OSError as exc:
            errors.append("%s: %s" % (e.name, exc))
    return purged, quarantined, errors


def admit_files(paths, hold, now, label, sentinel, source, hooks):
    """Move files into one new entry of the holding area. Returns (entry name
    or None, moved, gone, failed). The sentinel is written before the first
    move; an entry that received nothing is removed again (same-run
    carve-out: this call wrote it, it holds no user content)."""
    base = "trashed-%s--%s-%s-%s" % (now.date().isoformat(), label, now.strftime("%H%M%S"),
                                      "".join(secrets.choice(string.ascii_lowercase + string.digits) for _ in range(4)))
    entry, n = hold / base, 1
    while os.path.lexists(entry):
        n += 1
        entry = hold / ("%s-%d" % (base, n))
    entry.mkdir()
    (entry / sentinel).write_text("admitted: %s\nwindow_days: %d\nsource: %s\ncount: %d\n"
                                  % (now.date().isoformat(), WINDOW_DAYS, source, len(paths)),
                                  encoding="utf-8")
    moved, gone, failed = [], [], []
    for p in paths:
        try:
            if hooks.is_link(p) or not stat.S_ISREG(hooks.lstat(p).st_mode):
                failed.append("%s: no longer a regular file, not moved" % p.name)
                continue
            hooks.rename(p, entry / p.name)  # os.rename only: never copy-then-delete
            moved.append(p.name)
        except FileNotFoundError:
            gone.append(p.name)
        except OSError as exc:
            failed.append("%s: %s" % (p.name, exc))
    if not moved:
        (entry / sentinel).unlink()
        entry.rmdir()
        return None, moved, gone, failed
    return entry.name, moved, gone, failed


# ---------------------------------------------------------------------------
# This script's own holding-area reading: the read-only predictor of expire,
# the held-entry listing, and the legacy pass.
# ---------------------------------------------------------------------------
def would_expire(hold: pathlib.Path, today: datetime.date, label: str, sentinel: str, hooks) -> tuple:
    """What expire would do, without doing it: (purged, quarantined, errors)."""
    purged, quarantined, errors = [], [], []
    rx = entry_re(label)
    try:
        if hooks.is_link(hold) or not hold.is_dir():
            return purged, quarantined, errors
        entries = hooks.iterdir(hold)
    except OSError as exc:
        return purged, quarantined, ["holding area: %s" % exc]
    for e in entries:
        if not e.name.startswith("trashed-"):
            continue
        m = rx.match(e.name)
        name_date = parse_date(m.group(1)) if m else None
        linked = hooks.is_link(e)
        sent = read_sentinel(e, sentinel, hooks) if (m and not linked and e.is_dir()) else None
        if m is None or name_date is None or linked or not e.is_dir() or sent is None or sent[0] != name_date:
            quarantined.append(e.name)
            continue
        admitted, window = sent
        if (today - admitted).days <= window:
            continue
        try:
            children = list(e.iterdir())
        except OSError as exc:
            errors.append("%s: %s" % (e.name, exc))
            continue
        if any(c.name != sentinel and not hooks.is_link(c) and c.is_dir() for c in children):
            quarantined.append(e.name + " (holds a directory)")
            continue
        purged.append(e.name)
    return purged, quarantined, errors


def held_entries(hold: pathlib.Path, label: str, sentinel: str, hooks) -> list:
    """Entries of the holding area that carry this script's label and a
    parseable sentinel matching the name date: [(entry path)]."""
    out = []
    rx = entry_re(label)
    try:
        if hooks.is_link(hold) or not hold.is_dir():
            return out
        entries = sorted(hold.iterdir())
    except OSError:
        return out
    for e in entries:
        m = rx.match(e.name)
        if not m or hooks.is_link(e) or not e.is_dir():
            continue
        sent = read_sentinel(e, sentinel, hooks)
        if sent is None or sent[0] != parse_date(m.group(1)):
            continue
        out.append(e)
    return out


def count_entries(d: pathlib.Path, hooks) -> Optional[int]:
    """Number of entries directly in d (0 when absent), or None when unreadable."""
    try:
        if not os.path.lexists(d):
            return 0
        if hooks.is_link(d) or not d.is_dir():
            return None
        return sum(1 for _ in d.iterdir())
    except OSError:
        return None


def legacy_scan(legacy: pathlib.Path, today: datetime.date, hooks) -> tuple:
    """The v1.5.10 `_trash/`: (due [paths], kept [names], left [names], error).
    due: shaped entries more than LEGACY_WINDOW_DAYS after their trashed- date;
    kept: shaped entries still inside it; left: anything else, never touched."""
    due, kept, left = [], [], []
    try:
        if not os.path.lexists(legacy):
            return due, kept, left, None
        if hooks.is_link(legacy) or not legacy.is_dir():
            return due, kept, ["%s (a link or not a directory)" % legacy.name], None
        entries = hooks.iterdir(legacy)
    except OSError as exc:
        return due, kept, left, "legacy holding area: %s" % exc
    for e in entries:
        m = LEGACY_RE.match(e.name)
        d = parse_date(m.group(1)) if m else None
        inner = note_date(m.group(2)) if m else None
        try:
            regular = (not hooks.is_link(e)) and stat.S_ISREG(hooks.lstat(e).st_mode)
        except OSError:
            regular = False
        if d is None or inner is None or not regular:
            left.append(e.name)
        elif (today - d).days > LEGACY_WINDOW_DAYS:
            due.append(e)
        else:
            kept.append(e.name)
    return due, kept, left, None


# ---------------------------------------------------------------------------
# Live notes.
# ---------------------------------------------------------------------------
def note_date(name: str) -> Optional[datetime.date]:
    m = NOTE_RE.match(name)
    return parse_date(m.group(1)) if m else None


def list_notes(root: pathlib.Path, hooks) -> tuple:
    """(error or None, notes [(mtime_ns, name, date)], strays [names]).
    error is set when no complete listing was obtained."""
    notes, strays = [], []
    try:
        it = hooks.scandir(root)
    except FileNotFoundError:
        return None, notes, strays
    except OSError as exc:
        return "listing failed: %s" % exc, notes, strays
    names = []
    try:
        with it:
            for e in it:
                names.append(e.name)
    except OSError as exc:
        return "listing failed part-way: %s" % exc, notes, strays
    for n in sorted(names):
        if n == LEGACY_NAME:
            continue
        d = note_date(n)
        p = root / n
        try:
            st = hooks.lstat(p)
        except FileNotFoundError:
            continue
        except OSError as exc:
            return "listing failed: %s: %s" % (n, exc), notes, strays
        if d is None or hooks.is_link(p) or not stat.S_ISREG(st.st_mode):
            strays.append(n)
            continue
        notes.append((st.st_mtime_ns, n, d))
    notes.sort(key=lambda t: (t[0], t[1]))
    return None, notes, strays


def select(notes: list, pending: int, today: datetime.date) -> list:
    """The v1.5.10 rule: names to leave, age rule first, then the count rule."""
    aged = [n for (_, n, d) in notes if (today - d).days > AGE_DAYS]
    rest = [n for (_, n, d) in notes if (today - d).days <= AGE_DAYS]  # already oldest-mtime-first
    over = len(rest) + pending - CAP
    return aged + (rest[:over] if over > 0 else [])


def new_path(root: pathlib.Path, now: datetime.datetime, nonce=None) -> pathlib.Path:
    for _ in range(50):
        nn = nonce() if nonce else "".join(secrets.choice(string.ascii_lowercase + string.digits) for _ in range(4))
        p = root / ("checkpoint-%s-%s.md" % (now.date().isoformat(), nn))
        if not os.path.lexists(p):
            return p
    raise OSError("no free suffix")


def _names(xs: list) -> str:
    return (" (" + ", ".join(xs) + ")") if xs else ""


def prune(root: pathlib.Path, now: datetime.datetime, pending_path: Optional[pathlib.Path],
          apply: bool, hooks) -> tuple:
    """Returns (rc, output lines)."""
    hold = root.parent / NOTE_HOLD_NAME
    legacy = root / LEGACY_NAME
    today = now.date()
    out = []
    hold_bad = hooks.is_link(hold) or (os.path.lexists(hold) and not hold.is_dir())
    err, notes, strays = list_notes(root, hooks)
    pending = 0
    if pending_path is not None and not os.path.lexists(pending_path):
        pending = 1
    selected = [] if err else select(notes, pending, today)
    h_purge, h_quar, h_err = would_expire(hold, today, NOTE_LABEL, NOTE_SENTINEL, hooks) if not hold_bad else ([], [], [])
    l_due, _, l_left, l_err = legacy_scan(legacy, today, hooks)
    held_n, legacy_n = count_entries(hold, hooks), count_entries(legacy, hooks)
    live_n = None if err else len(notes) + pending
    todo = bool(selected or h_purge or l_due)

    def held_text(h, l):
        return "holding area=%s, legacy _trash/=%s" % ("unknown" if h is None else h, "unknown" if l is None else l)

    def warn_line(live, removal_owed, h, l, scan_failed=False):
        parts = []
        if live is None:
            parts.append("live note count unknown (%s)" % err)
        elif live >= CAP:
            parts.append("live notes=%d (at or above the cap of %d)" % (live, CAP))
        if removal_owed:
            parts.append("%s (expired entries not removed)" % held_text(h, l))
        if scan_failed:
            parts.append("%s (a holding area could not be listed, so its expiry was not checked)" % held_text(h, l))
        return ("warn: prune did not complete; " + "; ".join(parts)) if parts else None

    if hold_bad:
        out.append("prune: FAILED, the holding area %s is a link or not a directory; nothing was moved or removed"
                   % hold.as_posix())
        w = warn_line(live_n, bool(l_due), held_n, legacy_n) or \
            "warn: prune did not complete; the holding area is unusable"
        out.append(w)
        return 3, out
    if not apply:
        out.append("prune --check: live notes=%s (pending %d); %s"
                   % ("unknown" if live_n is None else live_n, pending, held_text(held_n, legacy_n)))
        out.append("prune --check: would admit=%d%s" % (len(selected), _names(selected)))
        out.append("prune --check: would remove=%d%s" % (len(h_purge) + len(l_due),
                                                         _names(h_purge + [p.name for p in l_due])))
        if h_quar or l_left or strays:
            out.append("prune --check: left untouched: quarantined=%d%s; legacy unrecognised=%d%s; strays=%d%s"
                       % (len(h_quar), _names(h_quar), len(l_left), _names(l_left), len(strays), _names(strays)))
        if err or l_err or h_err:
            out.append("prune --check: errors: " + "; ".join(x for x in (err, l_err) if x) +
                       ("; " if (err or l_err) and h_err else "") + "; ".join(h_err))
        out.append("todo: %s" % ("yes" if todo else "no"))
        if todo or err or l_err or h_err:
            live_if_not = None if err else len(notes) + pending
            w = warn_line(live_if_not, bool(h_purge or l_due), held_n, legacy_n, bool(l_err or h_err))
            if w:
                out.append(w)
        return 0, out
    # --apply
    purged, quar, h_errs = expire(hold, today, NOTE_LABEL, NOTE_SENTINEL, hooks)
    l_removed, l_errs = [], []
    for p in l_due:
        try:
            if hooks.is_link(p) or not stat.S_ISREG(hooks.lstat(p).st_mode):
                l_errs.append("%s: no longer a regular file, not removed" % p.name)
                continue
            hooks.unlink(p)
            l_removed.append(p.name)
        except FileNotFoundError:
            l_removed.append(p.name + " (already gone)")
        except OSError as exc:
            l_errs.append("%s: %s" % (p.name, exc))
    entry, moved, gone, failed = None, [], [], []
    if selected:
        try:
            hold.mkdir(parents=True, exist_ok=True)
            entry, moved, gone, failed = admit_files([root / n for n in selected], hold, now, NOTE_LABEL,
                                                     NOTE_SENTINEL, root.as_posix(), hooks)
        except OSError as exc:
            failed = ["the holding area %s cannot be used (%s); nothing was moved" % (hold.as_posix(), exc)]
    err2, notes2, _ = list_notes(root, hooks)
    pend2 = 1 if (pending_path is not None and not os.path.lexists(pending_path)) else 0
    live_after = None if err2 else len(notes2) + pend2
    held_after, legacy_after = count_entries(hold, hooks), count_entries(legacy, hooks)
    out.append("prune --apply: moved=%d into %s (window %d days)%s"
               % (len(moved), (hold / entry).as_posix() if entry else "none", WINDOW_DAYS, _names(moved)))
    if gone:
        out.append("prune --apply: already gone (not an error): " + ", ".join(gone))
    out.append("prune --apply: removed (window run out)=%d%s" % (len(purged) + len(l_removed),
                                                                 _names(purged + l_removed)))
    if quar or l_left or strays:
        out.append("prune --apply: left untouched: quarantined=%d%s; legacy unrecognised=%d%s; strays=%d%s"
                   % (len(quar), _names(quar), len(l_left), _names(l_left), len(strays), _names(strays)))
    if l_err:
        l_errs.append(l_err)
    if failed or h_errs or l_errs:
        out.append("prune --apply: NOT done: " + "; ".join(failed + h_errs + l_errs))
    out.append("prune --apply: live notes=%s (pending %d); %s"
               % ("unknown" if live_after is None else live_after, pend2, held_text(held_after, legacy_after)))
    complete = not (failed or h_errs or l_errs or err or err2)
    if not complete:
        parts = []
        if live_after is None:
            parts.append("live note count unknown (%s)" % (err2 or err))
        elif live_after >= CAP:
            parts.append("live notes=%d (at or above the cap of %d)" % (live_after, CAP))
        if h_errs or l_errs:
            parts.append("%s (expired entries not removed)" % held_text(held_after, legacy_after))
        if parts:
            out.append("warn: prune did not complete; " + "; ".join(parts))
    return (1 if (failed or h_errs or l_errs or err or err2) else 0), out


def restore(root: pathlib.Path, now: datetime.datetime, name: str, hooks) -> tuple:
    hold = root.parent / NOTE_HOLD_NAME
    legacy = root / LEGACY_NAME
    cands = []
    if "/" in name:
        ent, _, inner = name.partition("/")
        if not entry_re(NOTE_LABEL).match(ent) or not NOTE_RE.match(inner):
            return 2, ["restore: refused, %r is not <entry>/<note name>" % name]
        for e in held_entries(hold, NOTE_LABEL, NOTE_SENTINEL, hooks):
            if e.name == ent and NOTE_RE.match(inner):
                cands.append(e / inner)
    elif LEGACY_RE.match(name):
        if not hooks.is_link(legacy) and legacy.is_dir():
            cands.append(legacy / name)
    elif NOTE_RE.match(name):
        for e in held_entries(hold, NOTE_LABEL, NOTE_SENTINEL, hooks):
            cands.append(e / name)
        if not hooks.is_link(legacy) and legacy.is_dir():
            try:
                fs = hooks.iterdir(legacy)
            except OSError as exc:
                return 1, ["restore: the legacy holding area could not be listed (%s); nothing restored" % exc]
            for f in fs:
                m = LEGACY_RE.match(f.name)
                if m and m.group(2) == name:
                    cands.append(f)
    else:
        return 2, ["restore: refused, %r is not a note name, <entry>/<note name> or a legacy trashed- name" % name]
    found = []
    for c in cands:
        try:
            if not hooks.is_link(c) and stat.S_ISREG(hooks.lstat(c).st_mode):
                found.append(c)
        except OSError:
            pass
    if not found:
        return 1, ["restore: %s is not held" % name]
    if len(found) > 1:
        return 2, ["restore: refused, %s is held more than once; name one: %s"
                   % (name, ", ".join("%s/%s" % (f.parent.name, f.name) for f in found))]
    src = found[0]
    try:
        root.mkdir(parents=True, exist_ok=True)
        target = new_path(root, now)
    except OSError as exc:
        return 1, ["restore: the note directory %s cannot be used (%s); nothing restored" % (root.as_posix(), exc)]
    if os.path.lexists(target):
        return 1, ["restore: %s appeared meanwhile; nothing restored" % target.name]
    try:
        hooks.rename(src, target)
    except OSError as exc:
        return 1, ["restore: %s could not be moved (%s); nothing restored" % (src.as_posix(), exc)]
    t = now.timestamp()
    try:
        os.utime(target, (t, t))
    except OSError as exc:
        return 1, ["restore: %s -> %s, but its modification time could not be set to now (%s); the next pass may "
                   "select it again" % (src.as_posix(), target.as_posix(), exc)]
    return 0,["restore: %s -> %s (modification time set to now)" % (src.as_posix(), target.as_posix())]


# ---------------------------------------------------------------------------
# /pre-compact backups.
# ---------------------------------------------------------------------------
DATE_ONLY_RE = re.compile(r"\d{4}-?\d{2}-?\d{2}")


def local(dt: datetime.datetime) -> datetime.datetime:
    """An aware datetime: a naive one is read as local time."""
    return dt.astimezone() if dt.tzinfo is None else dt


def backup_basis(name: str, fm: dict) -> Optional[datetime.datetime]:
    raw = fm.get("created", "").strip().strip('"').strip("'")
    if raw:
        try:
            got = datetime.datetime.fromisoformat(raw)
            if DATE_ONLY_RE.fullmatch(raw):
                got = got.replace(hour=23, minute=59, second=59)
            return local(got)
        except ValueError:
            pass
    m = BACKUP_RE.match(name)
    stamp = m.group(1) if m else ""
    try:
        if len(stamp) == 15:
            return local(datetime.datetime.strptime(stamp, STAMP_FMT))
        if len(stamp) == 8:
            day = datetime.datetime.strptime(stamp, "%Y%m%d")
            return local(day.replace(hour=23, minute=59, second=59))
    except ValueError:
        pass
    return None


def scan_backups(root: pathlib.Path, now: datetime.datetime, hooks) -> tuple:
    """(error or None, leave [(name, reason)], stay [(name, reason)])."""
    leave, stay = [], []
    try:
        it = hooks.scandir(root)
        with it:
            names = sorted(e.name for e in it)
    except FileNotFoundError:
        return None, leave, stay
    except OSError as exc:
        return "listing failed: %s" % exc, leave, stay
    nowa = local(now)
    for n in names:
        if not BACKUP_RE.match(n):
            continue
        p = root / n
        try:
            if hooks.is_link(p) or not stat.S_ISREG(hooks.lstat(p).st_mode):
                stay.append((n, "a link or not a regular file"))
                continue
            fm = backup_meta(hooks.head(p))
        except OSError as exc:
            stay.append((n, "unreadable: %s" % exc))
            continue
        if fm is None:
            stay.append((n, "frontmatter not closed, or a type, status or created key repeated"))
            continue
        if fm.get("type", "").strip().strip('"').strip("'") != BACKUP_TYPE:
            stay.append((n, "no `type: %s`" % BACKUP_TYPE))
            continue
        status = fm.get("status", "").strip().strip('"').strip("'")
        if status == "consumed":
            leave.append((n, "consumed"))
            continue
        basis = backup_basis(n, fm)
        if basis is None:
            stay.append((n, "age unknown"))
        elif nowa - basis > BACKUP_AGE:
            leave.append((n, "older than 24 hours"))
        else:
            stay.append((n, "active, not older than 24 hours"))
    return None, leave, stay


def hold_backups(root: pathlib.Path, now: datetime.datetime, apply: bool, hooks) -> tuple:
    hold = root / BACKUP_HOLD_NAME
    today = now.date()
    if hooks.is_link(hold) or (os.path.lexists(hold) and not hold.is_dir()):
        return 3, ["hold-backups: FAILED, the holding area %s is a link or not a directory; nothing was moved or removed"
                   % hold.as_posix()]
    err, leave, stay = scan_backups(root, now, hooks)
    names = [n for n, _ in leave]
    if not apply:
        purge, quar, h_err = would_expire(hold, today, BACKUP_LABEL, BACKUP_SENTINEL, hooks)
        out = ["hold-backups --check: backups=%d; holding area=%s" % (len(leave) + len(stay),
                                                                     count_entries(hold, hooks))]
        out.append("hold-backups --check: would admit=%d%s" % (len(leave), _names(["%s: %s" % x for x in leave])))
        out.append("hold-backups --check: would remove=%d%s" % (len(purge), _names(purge)))
        if stay:
            out.append("hold-backups --check: stay=%d%s" % (len(stay), _names(["%s: %s" % x for x in stay])))
        if quar or err or h_err:
            out.append("hold-backups --check: quarantined=%d%s%s" % (
                len(quar), _names(quar), ("; errors: " + "; ".join([e for e in [err] if e] + h_err))
                if (err or h_err) else ""))
        out.append("todo: %s" % ("yes" if (leave or purge) else "no"))
        return 0, out
    purged, quar, h_errs = expire(hold, today, BACKUP_LABEL, BACKUP_SENTINEL, hooks)
    entry, moved, gone, failed = None, [], [], []
    if names:
        try:
            hold.mkdir(parents=True, exist_ok=True)
            entry, moved, gone, failed = admit_files([root / n for n in names], hold, now, BACKUP_LABEL,
                                                     BACKUP_SENTINEL, root.as_posix(), hooks)
        except OSError as exc:
            failed = ["the holding area %s cannot be used (%s); nothing was moved" % (hold.as_posix(), exc)]
    out = ["hold-backups --apply: moved=%d into %s (window %d days)%s"
           % (len(moved), (hold / entry).as_posix() if entry else "none", WINDOW_DAYS, _names(moved))]
    if gone:
        out.append("hold-backups --apply: already gone (not an error): " + ", ".join(gone))
    out.append("hold-backups --apply: removed (window run out)=%d%s" % (len(purged), _names(purged)))
    if quar:
        out.append("hold-backups --apply: quarantined=%d%s" % (len(quar), _names(quar)))
    if failed or h_errs or err:
        out.append("hold-backups --apply: NOT done: " + "; ".join(failed + h_errs + ([err] if err else [])))
    return (1 if (failed or h_errs or err) else 0), out


# ---------------------------------------------------------------------------
# Selftest: the step-3 fixtures of the v1.6.0 change (C01-C17, P01-P13, see
# the local command history), each with its settled expectation, plus
# the holding-area legs of scripts/work_snapshot.py's selftest that apply.
# ---------------------------------------------------------------------------
NOW = datetime.datetime(2026, 11, 13, 12, 0, 0)


def selftest(quiet: bool = False) -> int:
    fails, not_run = [], []

    def check(name, cond):
        if not quiet:
            print(("PASS " if cond else "FAIL ") + name)
        if not cond:
            fails.append(name)

    def skip(name, reason):
        """A leg this machine cannot run: counted apart, never a pass or a failure."""
        if not quiet:
            print("NOT RUN %s: %s" % (name, reason))
        not_run.append(name)

    scratch = None
    try:
        scratch = tempfile.mkdtemp(prefix="checkpoint-notes-selftest-", dir="C:/tmp")
        _legs(pathlib.Path(scratch), check, skip)
    except Exception as exc:  # no scratch directory, or a crashing leg: a failed selftest
        check("selftest raised %r" % exc, False)
    finally:
        if scratch is not None:
            shutil.rmtree(scratch, ignore_errors=True)  # this run's own scratch; a link is removed as a link
    if scratch is not None and os.path.lexists(scratch):
        check("the selftest's scratch root (and every link or tag in it) is removed", False)
    if not quiet:
        print("selftest: %d failed, %d not run" % (len(fails), len(not_run)))
    return 1 if fails else 0


class Inject(Hooks):
    def __init__(self, links=(), rename_exc=None, unlink_exc=None, list_exc=None, iterdir_exc=None):
        self.links, self.rename_exc = set(links), rename_exc or {}
        self.unlink_exc, self.list_exc = unlink_exc or {}, list_exc
        self.iterdir_exc = iterdir_exc or {}

    def is_link(self, p):
        return pathlib.Path(p).name in self.links or Hooks.is_link(self, p)

    def scandir(self, p):
        if self.list_exc is not None:
            raise self.list_exc
        return Hooks.scandir(self, p)

    def iterdir(self, p):
        exc = self.iterdir_exc.get(pathlib.Path(p).name)
        if exc is not None:
            raise exc
        return Hooks.iterdir(self, p)

    def rename(self, a, b):
        exc = self.rename_exc.get(pathlib.Path(a).name)
        if exc is not None:
            raise exc
        Hooks.rename(self, a, b)

    def unlink(self, p):
        exc = self.unlink_exc.get(pathlib.Path(p).name)
        if exc is not None:
            raise exc
        Hooks.unlink(self, p)


# ---------------------------------------------------------------------------
# Reparse points made by the selftest, inside its own scratch root only.
# ---------------------------------------------------------------------------
TEST_TAG = 0x00001234  # a third-party tag (no Microsoft bit), which takes the GUID buffer form
TEST_GUID = b"\x4e\x0c\x1a\x6f\x7d\x1b\x4b\x4b\x9b\x7e\x0c\x0f\xfe\xe0\xb3\xe7"
FSCTL_SET_REPARSE_POINT = 0x000900A4
FSCTL_DELETE_REPARSE_POINT = 0x000900AC
GENERIC_WRITE = 0x40000000
FILE_FLAG_BACKUP_SEMANTICS = 0x02000000


def _tag(path, on):
    """Give the regular file at path the selftest's third-party reparse tag, or
    take it away again (DeviceIoControl with FSCTL_SET_REPARSE_POINT or
    FSCTL_DELETE_REPARSE_POINT and a REPARSE_GUID_DATA_BUFFER: tag, data
    length, reserved, GUID, data). None when done, else the reason. No
    privilege is needed for a third-party tag on a file the caller may write."""
    if os.name != "nt":
        return "not Windows"
    try:
        ctypes, _msvcrt, k32, _info = _win32()
        from ctypes import wintypes
        dio = k32.DeviceIoControl
        dio.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPVOID, wintypes.DWORD, wintypes.LPVOID,
                        wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), wintypes.LPVOID]
        dio.restype = wintypes.BOOL
    except Exception as exc:
        return "no ctypes: %s" % exc
    data = b"W1-SELFTEST" if on else b""  # a delete names the tag and GUID with no data
    raw = TEST_TAG.to_bytes(4, "little") + len(data).to_bytes(2, "little") + b"\0\0" + TEST_GUID + data
    buf = ctypes.create_string_buffer(raw, len(raw))
    h = k32.CreateFileW(os.fspath(path), GENERIC_WRITE, 0, None, OPEN_EXISTING,
                        FILE_FLAG_OPEN_REPARSE_POINT | FILE_FLAG_BACKUP_SEMANTICS, None)
    if h is None or h == ctypes.c_void_p(-1).value:
        return "open for writing failed, error %d" % ctypes.get_last_error()
    try:
        got = wintypes.DWORD()
        if not dio(h, FSCTL_SET_REPARSE_POINT if on else FSCTL_DELETE_REPARSE_POINT, buf, len(raw), None, 0,
                   ctypes.byref(got), None):
            return "DeviceIoControl failed, error %d" % ctypes.get_last_error()
    finally:
        k32.CloseHandle(h)
    return None


def _w1_legs(base, check, skip, read_one, label):
    """The W1 legs, the same word for word in scripts/work_snapshot.py and
    scripts/checkpoint_notes.py (copied, not imported). read_one
    is the hooks method under test (work_snapshot: Hooks.read, checkpoint_notes:
    Hooks.head); label names it in the leg names."""
    d = base / "w1"
    d.mkdir()
    target = d / "target.md"
    target.write_text("TARGET-BYTES of the link\n", encoding="utf-8")
    body = "\ufeff---\nline1\r\nline2\rline3\x1aafter ctrl-z\n\u00e9\u4e2d\n"
    plain = d / "plain.md"
    plain.write_bytes(body.encode("utf-8"))

    # (c) an ordinary regular file reads the same text as a plain open gives
    with io.open(plain, encoding="utf-8") as f:
        want = f.read()
    with open_no_follow(plain) as f:
        got = f.read()
    check("W1 (c) open_no_follow reads an ordinary file exactly as a plain open does", got == want)
    check("W1 (c) %s reads an ordinary file as before" % label, read_one(plain) == want)
    try:
        os.unlink(plain)  # refused while any handle on it is open (no delete sharing)
        released = not os.path.lexists(plain)
    except OSError:
        released = False
    check("W1 (c) the handle is closed after a read (the file can be removed at once)", released)

    # fail closed: no reparse-aware open means no read, never a plain open
    other = d / "other.md"
    other.write_text("x\n", encoding="utf-8")
    real_win32 = globals()["_win32"]

    def broken_win32():
        raise OSError("kernel32 unavailable (selftest)")
    globals()["_win32"] = broken_win32
    try:
        try:
            open_no_follow(other).close()
            how = "opened"
        except ReparsePointRefused:
            how = "reparse"
        except Changed:
            how = "refused"
        try:
            read_one(other)
            how2 = "read"
        except Changed:
            how2 = "refused"
    finally:
        globals()["_win32"] = real_win32
    if os.name == "nt":
        check("W1 fail closed: with the Win32 open unavailable the helper refuses, no plain open", how == "refused")
        check("W1 fail closed: %s refuses the name too" % label, how2 == "refused")
    else:
        skip("W1 fail closed (Win32 branch)", "not Windows")
    try:
        open_no_follow(d / "gone.md")
        gone = "opened"
    except FileNotFoundError:
        gone = "not found"
    except OSError as exc:
        gone = repr(exc)
    check("W1 a missing name raises FileNotFoundError, as a plain open does", gone == "not found")

    # (a2) a real reparse point, made here: a third-party tag on a scratch file that holds bytes of its own.
    # It shows that the open asks for the reparse point itself and that the helper refuses one by the
    # attribute of the opened handle. It does not exercise following a link put in a name's place: only
    # (a1) does, and (a1) needs the right to create a file symbolic link.
    def attempt(call):
        """('returned', text) | ('refused-reparse', None) | ('refused-other', exception class name)."""
        try:
            return "returned", call()
        except ReparsePointRefused:
            return "refused-reparse", None
        except OSError as exc:
            return "refused-other", type(exc).__name__

    def read_direct(p):
        with open_no_follow(p) as f:
            return f.read()

    def leaked(res):
        return res[0] == "returned" and "TAGGED-OWN-BYTES" in res[1]

    tagged = d / "tagged.md"
    tagged.write_text("TAGGED-OWN-BYTES\n", encoding="utf-8")
    real_is_link = globals()["is_link"]
    armed = []

    def tag_after_lstat(p):
        seen = real_is_link(p)
        if pathlib.Path(p).name == tagged.name and not armed:
            armed.append(_tag(tagged, True))  # the read's lstat and link check have run, its open has not
        return seen
    globals()["is_link"] = tag_after_lstat
    try:
        seam = attempt(lambda: read_one(tagged))
    finally:
        globals()["is_link"] = real_is_link
    try:
        if not armed:
            check("W1 (a2) the seam between the lstat and the open is reached", False)
        elif armed[0] is not None:
            skip("W1 (a2) a file that becomes a reparse point after its lstat is refused by the open", armed[0])
        else:
            check("W1 (a2) a file that becomes a reparse point after its lstat (same file, so the inode check "
                  "passes) is refused by %s for being a reparse point" % label, seam[0] == "refused-reparse")
            direct = attempt(lambda: read_direct(tagged))
            check("W1 (a2) open_no_follow called directly refuses it for being a reparse point",
                  direct[0] == "refused-reparse")
            check("W1 (a2) none of the tagged file's own bytes is returned", not leaked(seam) and not leaked(direct))
            # further leg: the tag in place from the start. is_link does not see a third-party tag and the
            # lstat shows a regular file, so of the checks only the open's can refuse it. Before Python 3.12
            # is_link falls back to every reparse point, sees the tag and refuses it first: not run there.
            if is_link(tagged):
                skip("W1 (a2, further) a file tagged from the start is refused by the open",
                     "this Python's is_link reports any reparse point, so its check refuses the file first")
            else:
                further = attempt(lambda: read_one(tagged))
                check("W1 (a2, further) a file tagged from the start passes is_link and the lstat check "
                      "and is refused by the open", stat.S_ISREG(os.lstat(tagged).st_mode)
                      and further[0] == "refused-reparse" and not leaked(further))
    finally:
        if armed and armed[0] is None:
            check("W1 (a2) the selftest's tag is removed again", _tag(tagged, False) is None)

    if armed == [None]:
        # the sentinel read: a sentinel that is a reparse point reads as no sentinel (its entry is quarantined)
        ent = d / "entry"
        ent.mkdir()
        (ent / ".sentinel").write_text("admitted: 2026-11-01\nwindow_days: 7\n", encoding="utf-8")
        plain_ok = read_sentinel(ent, ".sentinel", Hooks()) == (datetime.date(2026, 11, 1), 7)
        why = _tag(ent / ".sentinel", True)
        try:
            tagged_none = why is None and read_sentinel(ent, ".sentinel", Hooks()) is None
        finally:
            if why is None:
                _tag(ent / ".sentinel", False)
        check("W1 read_sentinel: an ordinary sentinel reads; one that is a reparse point reads as none",
              plain_ok and tagged_none)

    # (a1) a file symbolic link to a file in the scratch root: refused, the target never read. This is the
    # only leg that exercises following a link put in a name's place; without the right to create a file
    # symbolic link it is NOT RUN, counted apart, and that property is then not exercised.
    link = d / "link.md"
    try:
        os.symlink(target, link)
    except (OSError, NotImplementedError) as exc:
        skip("W1 (a1) a file symbolic link is refused by the open itself, its target unread",
             "no right to create a symbolic link here (%s)" % exc)
        return
    try:
        try:
            with open_no_follow(link) as f:
                res = "read: %r" % f.read()[:20]
        except ReparsePointRefused:
            res = "reparse"
        except OSError as exc:
            res = repr(exc)
        check("W1 (a1) open_no_follow refuses a file symbolic link, no byte of its target read", res == "reparse")
        # the same link put in a regular file's place after the lstat
        victim = d / "victim.md"
        victim.write_text("VICTIM-BYTES\n", encoding="utf-8")
        real_is_link = globals()["is_link"]
        done = []

        def swap_after_lstat(p):
            if pathlib.Path(p).name == victim.name and not done:
                os.unlink(victim)
                os.symlink(target, victim)
                done.append(1)
                return False  # as the check would have seen it a moment before
            return real_is_link(p)
        globals()["is_link"] = swap_after_lstat
        try:
            try:
                out = read_one(victim)
                how = "read: %r" % out[:20]
            except ReparsePointRefused:
                how = "reparse"
            except OSError as exc:
                how = repr(exc)
        finally:
            globals()["is_link"] = real_is_link
        check("W1 (a1) a symbolic link swapped in after the lstat is refused by the open, target unread",
              done == [1] and how == "reparse")
        # a sentinel swapped for a link to a file that reads as a valid sentinel, after is_link
        ent = d / "entry-link"
        ent.mkdir()
        fake = d / "fake-sentinel"
        fake.write_text("admitted: 2026-11-01\nwindow_days: 7\n", encoding="utf-8")
        (ent / ".sentinel").write_text("admitted: 2026-11-01\nwindow_days: 7\n", encoding="utf-8")
        flipped = []

        class SwapSentinel(Hooks):
            def is_link(self, p):
                if pathlib.Path(p).name == ".sentinel" and not flipped:
                    os.unlink(ent / ".sentinel")
                    os.symlink(fake, ent / ".sentinel")
                    flipped.append(1)
                    return False
                return Hooks.is_link(self, p)
        check("W1 (a1) read_sentinel: a sentinel swapped for a link after its check reads as none",
              read_sentinel(ent, ".sentinel", SwapSentinel()) is None and flipped == [1])
    finally:
        for p in (link, d / "victim.md", d / "entry-link" / ".sentinel"):
            if os.path.islink(p):
                os.unlink(p)  # removes the link, never its target


def _legs(base: pathlib.Path, check, skip) -> None:
    counter = [0]

    def fresh():
        counter[0] += 1
        r = base / ("c%02d" % counter[0]) / "checkpoint-notes"
        r.mkdir(parents=True)
        return r

    def at(day, hour=12):
        return datetime.datetime.combine(day, datetime.time(hour)).timestamp()

    def note(root, name, mtime=None):
        p = root / name
        p.write_text("## x\nsynthetic\n", encoding="utf-8")
        if mtime is None:
            mtime = at(note_date(name))
        os.utime(p, (mtime, mtime))
        return p

    def spread(root, k, a, b, tag="r"):
        a, b = datetime.date.fromisoformat(a), datetime.date.fromisoformat(b)
        span = (b - a).days
        names = []
        for i in range(k):
            d = a + datetime.timedelta(days=(span * i) // max(k - 1, 1))
            n = "checkpoint-%s-%s%03d.md" % (d.isoformat(), tag, i)
            note(root, n, at(d) + i)  # distinct mtimes, in filename-date order
            names.append(n)
        return names

    def legacy(root, name):
        d = root / LEGACY_NAME
        d.mkdir(exist_ok=True)
        (d / name).write_text("x", encoding="utf-8")
        return d / name

    def run(root, apply, hooks=None, pending=None, now=NOW):
        return prune(root, now, root / pending if pending else None, apply, hooks or Hooks())

    def live(root):
        return sorted(n for n in os.listdir(root) if NOTE_RE.match(n))

    def held(root):
        hold = root.parent / NOTE_HOLD_NAME
        if not hold.is_dir():
            return []
        return sorted(f.name for e in hold.iterdir() for f in e.iterdir() if f.name != NOTE_SENTINEL)

    def line(out, prefix):
        return next((l for l in out if l.startswith(prefix)), "")

    # C01 steady state: nothing to do, no warn, no holding area created
    r = fresh()
    spread(r, 5, "2026-11-01", "2026-11-05")
    rc, oc = run(r, False)
    check("C01 --check: todo no, no warn", rc == 0 and "todo: no" in oc and not line(oc, "warn:"))
    rc, oa = run(r, True)
    check("C01 --apply: nothing moved, no holding area, no warn",
          rc == 0 and len(live(r)) == 5 and not (r.parent / NOTE_HOLD_NAME).exists() and not line(oa, "warn:"))

    # C02 exactly 20: nothing selected, no warn (the prune completed)
    r = fresh()
    spread(r, 20, "2026-10-20", "2026-11-08")
    rc, oc = run(r, False)
    check("C02 exactly 20: todo no, no warn", "todo: no" in oc and not line(oc, "warn:"))

    # C03 20 + pending: the oldest leaves
    r = fresh()
    names = spread(r, 20, "2026-10-20", "2026-11-08")
    rc, oc = run(r, False, pending="checkpoint-2026-11-13-pend.md")
    check("C03 --check: would admit the 2026-10-20 note, live 21 counted",
          "would admit=1 (%s)" % names[0] in line(oc, "prune --check: would admit") and "live notes=21" in oc[0])
    rc, oa = run(r, True, pending="checkpoint-2026-11-13-pend.md")
    check("C03 --apply: oldest moved, 19 live + pending, no warn",
          rc == 0 and held(r) == [names[0]] and len(live(r)) == 19 and not line(oa, "warn:"))

    # C04 21: the oldest by mtime leaves; C15 restore of it
    r = fresh()
    names = spread(r, 21, "2026-10-20", "2026-11-09")
    rc, oa = run(r, True)
    check("C04 21: the oldest leaves, 20 remain, no warn",
          rc == 0 and held(r) == [names[0]] and len(live(r)) == 20 and not line(oa, "warn:"))
    hold = r.parent / NOTE_HOLD_NAME
    entry = next(hold.iterdir())
    sent = (entry / NOTE_SENTINEL).read_text(encoding="utf-8")
    check("admission record written first and states the 7-day window",
          "admitted: 2026-11-13" in sent and "window_days: 7" in sent and entry.name.startswith(
              "trashed-2026-11-13--checkpoint-notes-120000-"))
    rc, ro = restore(r, NOW, names[0], Hooks())
    restored = [n for n in live(r) if n.startswith("checkpoint-2026-11-13-")]
    check("C15 restore: today's date, fresh suffix, modification time now",
          rc == 0 and len(restored) == 1 and os.path.getmtime(r / restored[0]) == NOW.timestamp()
          and held(r) == [])
    rc, oa = run(r, True, now=NOW + datetime.timedelta(minutes=1))
    check("C15 the next pass takes the oldest other note, not the restored one",
          (r / restored[0]).exists() and held(r) == [names[1]])
    rc, ro = restore(r, NOW, names[0], Hooks())
    check("restore of a name no longer held: rc 1", rc == 1)

    # C05 well above: the 10 oldest leave
    r = fresh()
    names = spread(r, 30, "2026-10-16", "2026-11-12")
    rc, oa = run(r, True)
    check("C05 30: the 10 oldest leave", held(r) == sorted(names[:10]) and len(live(r)) == 20)

    # C06 the age rule and its boundary
    r = fresh()
    for n in ("checkpoint-2026-10-01-old1.md", "checkpoint-2026-10-10-old2.md",
              "checkpoint-2026-10-13-old3.md", "checkpoint-2026-10-14-edge.md"):
        note(r, n)
    spread(r, 5, "2026-11-01", "2026-11-05")
    rc, oc = run(r, False)
    rc, oa = run(r, True)
    check("C06 age: 31 days and more leave, 30 days stays; no warn",
          held(r) == ["checkpoint-2026-10-01-old1.md", "checkpoint-2026-10-10-old2.md",
                      "checkpoint-2026-10-13-old3.md"] and (r / "checkpoint-2026-10-14-edge.md").exists()
          and not line(oc, "warn:") and not line(oa, "warn:"))

    # C07 age, then count over the rest
    r = fresh()
    note(r, "checkpoint-2026-10-01-old1.md")
    note(r, "checkpoint-2026-10-02-old2.md")
    names = spread(r, 21, "2026-10-20", "2026-11-09")
    rc, oa = run(r, True)
    check("C07 two by age, then the oldest of the rest", held(r) == sorted(
        ["checkpoint-2026-10-01-old1.md", "checkpoint-2026-10-02-old2.md", names[0]]) and len(live(r)) == 20)

    # C08 / C09 same filename date
    for tie, want, label in ((False, "checkpoint-2026-10-20-bbbb.md", "C08 distinct mtimes: the older mtime leaves"),
                             (True, "checkpoint-2026-10-20-aaaa.md", "C09 equal mtimes: file name breaks the tie")):
        r = fresh()
        d = datetime.date(2026, 10, 20)
        note(r, "checkpoint-2026-10-20-aaaa.md", at(d) if tie else at(d + datetime.timedelta(days=1)))
        note(r, "checkpoint-2026-10-20-bbbb.md", at(d))
        spread(r, 19, "2026-10-22", "2026-11-09")
        rc, oa = run(r, True)
        check(label, held(r) == [want])

    # C10 the count rule reads modification time, not the filename date
    r = fresh()
    note(r, "checkpoint-2026-11-10-zzzz.md", at(datetime.date(2026, 10, 15)))
    spread(r, 20, "2026-10-20", "2026-11-08")
    rc, oa = run(r, True)
    check("C10 the oldest mtime leaves although its filename date is recent",
          held(r) == ["checkpoint-2026-11-10-zzzz.md"])

    # C11 strays are neither counted nor moved
    r = fresh()
    spread(r, 20, "2026-10-20", "2026-11-08")
    for n in ("notes.txt", "dround-ledger-2026-09-19.md", "checkpoint-draft.md", "checkpoint-2026-13-45-badd.md"):
        (r / n).write_text("x", encoding="utf-8")
        old_t = at(datetime.date(2026, 10, 1))
        os.utime(r / n, (old_t, old_t))
    rc, oc = run(r, False)
    rc, oa = run(r, True)
    check("C11 strays not counted, not moved, named",
          "todo: no" in oc and held(r) == [] and all((r / n).exists() for n in ("notes.txt", "checkpoint-draft.md",
                                                                                  "checkpoint-2026-13-45-badd.md"))
          and "strays=4" in line(oc, "prune --check: left untouched"))

    # C12 a link is neither counted nor moved
    r = fresh()
    spread(r, 20, "2026-10-20", "2026-11-08")
    note(r, "checkpoint-2026-10-05-lnkk.md")
    hk = Inject(links={"checkpoint-2026-10-05-lnkk.md"})
    rc, oc = run(r, False, hk)
    rc, oa = run(r, True, hk)
    check("C12 a link not counted, not moved", "todo: no" in oc and held(r) == []
          and (r / "checkpoint-2026-10-05-lnkk.md").exists())

    # C13 legacy entries: adopted where they are, 7-day window from their trashed- date
    r = fresh()
    spread(r, 5, "2026-11-01", "2026-11-05")
    a6 = legacy(r, "trashed-2026-11-07--checkpoint-2026-10-01-a6aa.md")
    a7 = legacy(r, "trashed-2026-11-06--checkpoint-2026-10-01-a7aa.md")
    a8 = legacy(r, "trashed-2026-11-05--checkpoint-2026-10-01-a8aa.md")
    st = legacy(r, "stray-no-prefix.md")
    bad = legacy(r, "trashed-2026-11-01--notes.md")
    rc, oc = run(r, False)
    check("C13 --check: would remove only the 8-day entry; unrecognised named",
          "would remove=1 (trashed-2026-11-05--checkpoint-2026-10-01-a8aa.md)" in line(oc, "prune --check: would remove")
          and "legacy unrecognised=2" in line(oc, "prune --check: left untouched") and "todo: yes" in oc)
    rc, oa = run(r, True)
    check("C13 --apply: 8 days removed; 6 and 7 days kept; no-prefix and wrong-shape left",
          rc == 0 and not a8.exists() and a7.exists() and a6.exists() and st.exists() and bad.exists())
    check("C13 legacy never admits: no new entry in _trash/", sorted(os.listdir(r / LEGACY_NAME)) == sorted(
        [a6.name, a7.name, st.name, bad.name]))
    rc, oa = run(r, True, now=NOW + datetime.timedelta(days=1))
    check("C13 next day: the 7-day entry goes on day 8, never earlier", not a7.exists() and a6.exists())

    # C14 a pass that selects nothing still expires
    r = fresh()
    spread(r, 5, "2026-11-01", "2026-11-05")
    a9 = legacy(r, "trashed-2026-11-04--checkpoint-2026-10-02-a9aa.md")
    rc, oc = run(r, False)
    check("C14 --check: todo yes on a pass that selects nothing; warn names the held count",
          "todo: yes" in oc and "would admit=0" in line(oc, "prune --check: would admit")
          and "legacy _trash/=1 (expired entries not removed)" in line(oc, "warn:"))
    rc, oa = run(r, True)
    check("C14 --apply: the 9-day entry removed, no warn", rc == 0 and not a9.exists() and not line(oa, "warn:"))

    # C16 21 with the prune refused: --check carries both warn conditions
    r = fresh()
    names = spread(r, 21, "2026-10-20", "2026-11-09")
    legacy(r, "trashed-2026-11-01--checkpoint-2026-10-01-r1aa.md")
    rc, oc = run(r, False)
    w = line(oc, "warn:")
    check("C16 --check warn: live 21 at or above the cap and the held count",
          "live notes=21 (at or above the cap of 20)" in w and "legacy _trash/=1 (expired entries not removed)" in w)
    hk = Inject(rename_exc={names[0]: PermissionError("refused")},
                unlink_exc={"trashed-2026-11-01--checkpoint-2026-10-01-r1aa.md": PermissionError("refused")})
    rc, oa = run(r, True, hk)
    w = line(oa, "warn:")
    check("C16 --apply part-way: rc 1, both conditions warned from a fresh listing",
          rc == 1 and "live notes=21" in w and "legacy _trash/=1" in w and held(r) == [] and len(live(r)) == 21)

    # C17 nothing selected, removal refused: only the held condition
    r = fresh()
    spread(r, 5, "2026-11-01", "2026-11-05")
    legacy(r, "trashed-2026-11-04--checkpoint-2026-10-02-a9aa.md")
    rc, oc = run(r, False)
    w = line(oc, "warn:")
    check("C17 --check warn: held count only (live 5 below the cap)",
          "legacy _trash/=1" in w and "live notes" not in w)
    rc, oa = run(r, True, Inject(unlink_exc={"trashed-2026-11-04--checkpoint-2026-10-02-a9aa.md": OSError(13, "x")}))
    w = line(oa, "warn:")
    check("C17 --apply removal refused: rc 1, warn names the held count", rc == 1 and "legacy _trash/=1" in w
          and "live notes" not in w)

    # a part-way stop of stage 1: the moved stay held, the rest stay live, rc 1
    r = fresh()
    names = spread(r, 23, "2026-10-20", "2026-11-11")
    rc, oa = run(r, True, Inject(rename_exc={names[1]: PermissionError("locked")}))
    check("part-way stop: two moved, one named not moved, rc 1, warn on live 21",
          rc == 1 and held(r) == sorted([names[0], names[2]]) and (r / names[1]).exists()
          and "live notes=21" in line(oa, "warn:"))
    # nothing moved: the empty entry is removed again (same-run carve-out)
    r = fresh()
    names = spread(r, 21, "2026-10-20", "2026-11-09")
    rc, oa = run(r, True, Inject(rename_exc={names[0]: PermissionError("locked")}))
    hold = r.parent / NOTE_HOLD_NAME
    check("nothing moved: the empty entry is removed again", rc == 1 and hold.is_dir() and not list(hold.iterdir()))
    # holding area unusable
    r = fresh()
    spread(r, 21, "2026-10-20", "2026-11-09")
    (r.parent / NOTE_HOLD_NAME).write_text("x", encoding="utf-8")
    rc, oa = run(r, True)
    check("holding area not a directory: rc 3, nothing moved, warn", rc == 3 and len(live(r)) == 21
          and line(oa, "warn:"))
    # listing failure: no number, a warn
    r = fresh()
    rc, oc = run(r, False, Inject(list_exc=PermissionError("denied")))
    check("listing failure: live count unknown in the warn", "live note count unknown" in line(oc, "warn:"))
    # absent note directory: steady state
    r = fresh()
    r.rmdir()
    rc, oc = run(r, False)
    check("absent note directory: live 0, todo no", "live notes=0" in oc[0] and "todo: no" in oc)

    # holding-area expiry: own recorded window, quarantine, check predicts apply
    r = fresh()
    hold = r.parent / NOTE_HOLD_NAME
    hold.mkdir()

    def hentry(name, sentinel_text):
        d = hold / name
        d.mkdir()
        (d / "checkpoint-2026-10-01-aaaa.md").write_text("x", encoding="utf-8")
        if sentinel_text is not None:
            (d / NOTE_SENTINEL).write_text(sentinel_text, encoding="utf-8")
        return d
    old = hentry("trashed-2026-11-05--checkpoint-notes-100000-ab12", "admitted: 2026-11-05\nwindow_days: 7\n")
    edge = hentry("trashed-2026-11-06--checkpoint-notes-100000-ee55", "admitted: 2026-11-06\nwindow_days: 7\n")
    longw = hentry("trashed-2026-11-01--checkpoint-notes-100000-ef56", "admitted: 2026-11-01\nwindow_days: 30\n")
    nosent = hentry("trashed-2026-11-01--checkpoint-notes-100000-gh78", None)
    mism = hentry("trashed-2026-11-01--checkpoint-notes-100000-ij90", "admitted: 2026-11-02\nwindow_days: 7\n")
    plain = hentry("not-ours", None)
    pred = would_expire(hold, NOW.date(), NOTE_LABEL, NOTE_SENTINEL, Hooks())
    got = expire(hold, NOW.date(), NOTE_LABEL, NOTE_SENTINEL, Hooks())
    check("expiry: 8 days after admission removed; day 7 kept; a longer window honoured",
          not old.exists() and edge.exists() and longw.exists())
    check("expiry: no sentinel or a date mismatch quarantined and kept; a non-trashed entry kept",
          nosent.exists() and mism.exists() and plain.exists() and len(got[1]) == 2)
    check("would_expire predicts expire", pred[0] == got[0] and pred[1] == got[1])

    class FlipLink(Hooks):
        def __init__(self, name):
            self.name, self.seen = name, 0

        def is_link(self, p):
            if pathlib.Path(p).name == self.name:
                self.seen += 1
                return self.seen > 1
            return Hooks.is_link(self, p)
    r = fresh()
    hold = r.parent / NOTE_HOLD_NAME
    hold.mkdir()
    fl = hentry("trashed-2026-11-01--checkpoint-notes-100000-fl01", "admitted: 2026-11-01\nwindow_days: 7\n")
    big = hentry("trashed-2026-11-01--checkpoint-notes-100000-bg01", "admitted: 2026-11-01\nwindow_days: %s\n" % ("9" * 5000))
    purged, quar, errs = expire(hold, NOW.date(), NOTE_LABEL, NOTE_SENTINEL, FlipLink(fl.name))
    check("expiry: an entry that becomes a link is not emptied",
          not purged and len(errs) == 1 and (fl / "checkpoint-2026-10-01-aaaa.md").exists())
    check("expiry: a 5,000-digit window is quarantined, not raised", quar == [big.name] and big.exists())

    # --check predicts --apply over every C fixture shape above: re-run a mixed case
    r = fresh()
    note(r, "checkpoint-2026-10-01-old1.md")
    names = spread(r, 21, "2026-10-20", "2026-11-09")
    legacy(r, "trashed-2026-11-01--checkpoint-2026-10-01-q1aa.md")
    legacy(r, "trashed-2026-11-10--checkpoint-2026-10-01-q2aa.md")
    hold = r.parent / NOTE_HOLD_NAME
    hold.mkdir()
    hentry("trashed-2026-11-01--checkpoint-notes-100000-mx01", "admitted: 2026-11-01\nwindow_days: 7\n")
    rc, oc = run(r, False)
    rc, oa = run(r, True)
    want_admit = sorted(["checkpoint-2026-10-01-old1.md", names[0]])
    check("--check predicts --apply: admitted and removed sets agree",
          ("would admit=2 (%s)" % ", ".join(["checkpoint-2026-10-01-old1.md", names[0]])) in oc[1]
          and held(r) == want_admit
          and "would remove=2 (trashed-2026-11-01--checkpoint-notes-100000-mx01, "
              "trashed-2026-11-01--checkpoint-2026-10-01-q1aa.md)" in oc[2]
          and "removed (window run out)=2" in line(oa, "prune --apply: removed"))

    # restore forms
    r = fresh()
    lg = legacy(r, "trashed-2026-11-12--checkpoint-2026-10-05-m5bq.md")
    rc, ro = restore(r, NOW, "checkpoint-2026-10-05-m5bq.md", Hooks())
    check("restore from the legacy _trash/ by note name", rc == 0 and not lg.exists() and len(live(r)) == 1)
    r = fresh()
    hold = r.parent / NOTE_HOLD_NAME
    hold.mkdir()
    twice = "checkpoint-2026-10-01-aaaa.md"
    src = hentry("trashed-2026-11-10--checkpoint-notes-100000-tw01", "admitted: 2026-11-10\nwindow_days: 7\n")
    other = hentry("trashed-2026-11-11--checkpoint-notes-100000-tw02", "admitted: 2026-11-11\nwindow_days: 7\n")
    rc, ro = restore(r, NOW, twice, Hooks())
    check("restore of a name held twice: refused, both named", rc == 2 and other.name in ro[0] and src.name in ro[0])
    rc, ro = restore(r, NOW, "%s/%s" % (other.name, twice), Hooks())
    check("restore <entry>/<name> picks that one", rc == 0 and not (other / twice).exists()
          and (src / twice).exists() and len(live(r)) == 1)
    rc, ro = restore(r, NOW, "../evil.md", Hooks())
    check("restore of a non-note name refused", rc == 2)
    r = fresh()
    lg = legacy(r, "trashed-2026-11-12--checkpoint-2026-10-05-lk01.md")
    rc, ro = restore(r, NOW, lg.name, Inject(links={LEGACY_NAME}))
    check("restore by trashed- name through a linked _trash/ finds nothing", rc == 1 and lg.exists() and not live(r))
    rc, ro = restore(r, NOW, lg.name, Inject(rename_exc={lg.name: PermissionError("locked")}))
    check("restore whose move is refused: rc 1, a message, the note still held",
          rc == 1 and "nothing restored" in ro[0] and lg.exists() and not live(r))
    rc, ro = restore(r, NOW, "checkpoint-2026-10-05-lk01.md", Inject(iterdir_exc={LEGACY_NAME: PermissionError("denied")}))
    check("restore with the legacy holding area unlistable: rc 1, a named failure, the note still held",
          rc == 1 and "could not be listed" in ro[0] and lg.exists())

    # restore into a note directory that cannot be used
    r = fresh()
    note(r, "checkpoint-2026-09-01-zz03.md")
    run(r, True)
    os.rmdir(r)
    r.write_text("x", encoding="utf-8")
    rc, ro = restore(r, NOW, "checkpoint-2026-09-01-zz03.md", Hooks())
    check("restore whose note directory is a file: rc 1, a named failure, the note still held",
          rc == 1 and "cannot be used" in ro[0] and held(r) == ["checkpoint-2026-09-01-zz03.md"])

    # listing failures of the two holding areas reach the exit status and the warn line
    r = fresh()
    spread(r, 5, "2026-11-01", "2026-11-10")
    legacy(r, "trashed-2026-11-12--checkpoint-2026-10-01-zz04.md")
    lx = Inject(iterdir_exc={LEGACY_NAME: PermissionError("denied")})
    rc, oc = run(r, False, lx)
    check("--check with the legacy holding area unlistable: todo no, and a warn line naming it",
          rc == 0 and "todo: no" in oc and "could not be listed" in line(oc, "warn:"))
    rc, oa = run(r, True, lx)
    check("--apply with the legacy holding area unlistable: rc 1, NOT done names it, a warn line",
          rc == 1 and "legacy holding area" in line(oa, "prune --apply: NOT done") and line(oa, "warn:"))
    (r.parent / NOTE_HOLD_NAME).mkdir()
    rc, oc = run(r, False, Inject(iterdir_exc={NOTE_HOLD_NAME: PermissionError("denied")}))
    check("--check with the holding area unlistable: todo no, and a warn line naming it",
          rc == 0 and "todo: no" in oc and "could not be listed" in line(oc, "warn:"))

    # new-path
    r = fresh()
    note(r, "checkpoint-2026-11-13-aaaa.md")
    seq = iter(["aaaa", "bb12"])
    p = new_path(r, NOW, nonce=lambda: next(seq))
    check("new-path skips a used suffix, today's date, creates nothing",
          p.name == "checkpoint-2026-11-13-bb12.md" and not p.exists())

    # /pre-compact backups P01-P13
    counter[0] += 1
    t = base / ("c%02d" % counter[0]) / "tmp"
    t.mkdir(parents=True)
    nowa = local(NOW)

    def bk(name, typed=True, created=None, status="active", raw_created=None):
        fm = ["---"]
        if typed:
            fm.append("type: %s" % BACKUP_TYPE)
        if raw_created is not None:
            fm.append("created: %s" % raw_created)
        elif created is not None:
            fm.append("created: %s" % (nowa - created).isoformat())
        fm += ["session_topic: \"synthetic\"", "status: %s" % status, "---", "", "# Pre-Compact Context Backup", ""]
        (t / name).write_text("\n".join(fm), encoding="utf-8")
    H = datetime.timedelta(hours=1)
    bk("pre-compact-20261113-090000.md", created=3 * H, status="consumed")          # P01
    bk("pre-compact-20261113-080000.md", created=4 * H)                             # P02
    bk("pre-compact-20261111-080000.md", created=52 * H)                            # P03
    bk("pre-compact-20261112-120000.md", created=24 * H)                            # P04
    bk("pre-compact-auto-20261101-000000.md", created=300 * H, status="consumed")   # P05
    bk("pre-compact-20261101-000000.md", typed=False, created=300 * H, status="consumed")  # P06
    bk("pre-compact-20261110.md")                                                   # P07
    bk("pre-compact-20261112.md")                                                   # P08
    bk("pre-compact-20261110-070000.md", raw_created="yesterday-ish")               # P09
    bk("pre-compact-20261113-110000.md", status="consumed")                         # P10
    bk("pre-compact-20261101-010000.md", created=300 * H, status="consumed")        # P11 (a link, by injection)
    bk("pre-compact-notes.md", created=300 * H, status="consumed")                  # P12
    bk("pre-compact-20261113-100000.md", created=2 * H, status='"consumed"')        # P13
    hk = Inject(links={"pre-compact-20261101-010000.md"})
    want = sorted(["pre-compact-20261113-090000.md", "pre-compact-20261111-080000.md", "pre-compact-20261110.md",
                   "pre-compact-20261110-070000.md", "pre-compact-20261113-110000.md", "pre-compact-20261113-100000.md"])
    err, leave, stay = scan_backups(t, NOW, hk)
    check("P01-P13 hold-backups selects exactly P01 P03 P07 P09 P10 P13", sorted(n for n, _ in leave) == want)
    check("P05 the hook's file and P12 a foreign name are never considered",
          all(n not in [x for x, _ in leave + stay] for n in ("pre-compact-auto-20261101-000000.md",
                                                               "pre-compact-notes.md")))
    check("P04 exactly 24 hours stays; P08 end of day stays; P06 untyped and P11 link stay",
          {"pre-compact-20261112-120000.md", "pre-compact-20261112.md", "pre-compact-20261101-000000.md",
           "pre-compact-20261101-010000.md"} <= set(n for n, _ in stay))
    rc, oc = hold_backups(t, NOW, False, hk)
    check("hold-backups --check is read-only and says todo yes",
          rc == 0 and "todo: yes" in oc and not (t / BACKUP_HOLD_NAME).exists())
    rc, oa = hold_backups(t, NOW, True, hk)
    hb = t / BACKUP_HOLD_NAME
    ents = list(hb.iterdir())
    moved = sorted(f.name for f in ents[0].iterdir() if f.name != BACKUP_SENTINEL) if ents else []
    check("hold-backups --apply admits the six with a 7-day record; the rest stay",
          rc == 0 and len(ents) == 1 and moved == want and "window_days: 7" in (ents[0] / BACKUP_SENTINEL).read_text(
              encoding="utf-8") and (t / "pre-compact-auto-20261101-000000.md").exists()
          and (t / "pre-compact-20261113-080000.md").exists())
    later = NOW + datetime.timedelta(days=8)
    rc, oc = hold_backups(t, later, False, hk)
    rc, oa = hold_backups(t, later, True, hk)
    check("hold-backups: entry removed 8 days after admission, never the hook's file",
          not ents[0].exists() and (t / "pre-compact-auto-20261101-000000.md").exists()
          and "would remove=1" in line(oc, "hold-backups --check: would remove"))
    rc, oa = hold_backups(t, later, True, Inject(list_exc=PermissionError("denied")))
    check("hold-backups --apply with the listing refused: rc 1, NOT done named",
          rc == 1 and line(oa, "hold-backups --apply: NOT done"))

    # backup metadata: only closed, top-level, unrepeated keys count
    counter[0] += 1
    t2 = base / ("c%02d" % counter[0]) / "tmp"
    t2.mkdir(parents=True)
    fresh_created = "created: %s" % (nowa - 2 * H).isoformat()
    for name, body in (
            ("pre-compact-20261113-100001.md",  # the command's own template shape, consumed: leaves
             ["---", "type: %s" % BACKUP_TYPE, fresh_created, 'session_topic: "x"', "status: consumed",
              "cleanup: |", "  Temporary context backup. Do not delete it.", "---", "", "# B"]),
            ("pre-compact-20261113-100002.md",  # active, nested 'status: consumed' in the block scalar: stays
             ["---", "type: %s" % BACKUP_TYPE, fresh_created, "status: active", "cleanup: |",
              "  status: consumed", "---", "", "# B"]),
            ("pre-compact-20261113-100003.md",  # frontmatter never closed, only the body says consumed: stays
             ["---", "type: %s" % BACKUP_TYPE, fresh_created, "", "# B", "status: consumed"]),
            ("pre-compact-20261113-100004.md",  # status repeated: stays
             ["---", "type: %s" % BACKUP_TYPE, fresh_created, "status: active", "status: consumed", "---"]),
            ("pre-compact-20261113-100005.md",  # the type only inside a block scalar: stays
             ["---", "notes: |", "  type: %s" % BACKUP_TYPE, fresh_created, "status: consumed", "---"])):
        (t2 / name).write_text("\n".join(body), encoding="utf-8")
    err, leave, stay = scan_backups(t2, NOW, Hooks())
    check("backup metadata: the template shape consumed leaves; nested, unclosed, repeated and nested-type stay",
          [n for n, _ in leave] == ["pre-compact-20261113-100001.md"] and len(stay) == 4)

    # a date-only created: is the end of that day, like the day-level name
    counter[0] += 1
    t3 = base / ("c%02d" % counter[0]) / "tmp"
    t3.mkdir(parents=True)
    for name, day in (("pre-compact-20261113.md", "2026-11-13"), ("pre-compact-20261113-000000.md", "20261113")):
        (t3 / name).write_text("\n".join(
            ["---", "type: %s" % BACKUP_TYPE, "created: %s" % day, "status: active", "---", "", "# B"]), encoding="utf-8")
    err, leave, stay = scan_backups(t3, datetime.datetime(2026, 11, 14, 0, 30, 0), Hooks())
    check("backup metadata: a date-only created, extended or basic form, stays at 00:30 the next day",
          not leave and sorted(n for n, _ in stay) == ["pre-compact-20261113-000000.md", "pre-compact-20261113.md"])

    # the backup read (W1): an object replaced between the lstat and the open is refused before any of it is read
    bfile = t3 / "pre-compact-20261113.md"
    real_fstat = os.fstat

    def other_object(fd):
        s_ = real_fstat(fd)
        return os.stat_result((s_.st_mode, s_.st_ino + 1) + tuple(s_)[2:])
    os.fstat = other_object
    try:
        try:
            Hooks().head(bfile)
            refused = False
        except Changed:
            refused = True
    finally:
        os.fstat = real_fstat
    check("head: an object replaced before its open is refused", refused)
    check("head: an unchanged backup reads its frontmatter as before",
          backup_meta(Hooks().head(bfile)) == {"type": BACKUP_TYPE, "created": "2026-11-13", "status": "active"})
    # a backup that is a reparse point stays, as an unreadable one does, and nothing of it is read
    tb = t3 / "pre-compact-20261101-000000.md"
    tb.write_text("\n".join(["---", "type: %s" % BACKUP_TYPE, "created: 2026-11-01T00:00:00",
                             "status: consumed", "---", "", "# B"]), encoding="utf-8")
    why = _tag(tb, True)
    if why is not None:
        skip("head: a backup that is a reparse point stays, unread", why)
    else:
        try:
            # before Python 3.12 is_link reports any reparse point, so the link check refuses it first
            why_stays = "a link or not a regular file" if is_link(tb) else "unreadable: is a reparse point"
            err, leave, stay = scan_backups(t3, NOW, Hooks())
        finally:
            check("head: the selftest's tag on the backup is removed again", _tag(tb, False) is None)
        check("head: a backup that is a reparse point stays as unreadable and is not admitted",
              err is None and tb.name not in [n for n, _ in leave] and (tb.name, why_stays) in stay)
    _w1_legs(base, check, skip, Hooks().head, "head")

    # argument handling and the fail-closed default
    import contextlib
    S = "checkpoint_notes.py"
    for argv, name in (
            ([S, "prune", "--check", "--apply"], "prune --check with --apply refused"),
            ([S, "prune"], "prune without a mode refused"),
            ([S, "prune", "--check", "extra"], "prune with an extra word refused"),
            ([S, "prune", "--check", "--pending", "C:/elsewhere/checkpoint-2026-11-13-abcd.md"],
             "--pending outside the note directory refused"),
            ([S, "prune", "--check", "--pending", "C:/tmp/checkpoint-notes/notes.md"], "--pending not a note name refused"),
            ([S, "hold-backups", "--check", "--pending", "x"], "--pending on hold-backups refused"),
            ([S, "new-path", "--apply"], "new-path with a mode refused"),
            ([S, "restore"], "restore without a name refused"),
            ([S, "prune", "--check", "--root", "tmp/x"], "a relative --root refused"),
            ([S, "prune", "--check", "--root", "C:checkpoint-review"], "a drive-relative --root refused"),
            ([S, "prune", "--check", "--now", "20261113-120000"], "--now on the real directory refused"),
            ([S, "prune", "--apply", "--root", "C:/tmp/checkpoint-notes-sibling", "--now", "20990101-000000"],
             "--now beside the real directory (the real holding area) refused"),
            ([S, "hold-backups", "--apply", "--root", "C:/tmp", "--now", "20990101-000000"],
             "--now on the real backup directory refused"),
            ([S, "prune", "--apply", "--root", "C:/tmp/checkpoint-notes-sibling"],
             "a --root beside the real directory (the real holding area) refused without --now too"),
            ([S, "restore", "checkpoint-2026-11-01-abcd.md", "--root", "C:/tmp/checkpoint-notes-sibling"],
             "restore with a --root sharing the real holding area refused"),
            ([S, "frobnicate"], "unknown subcommand refused")):
        reached = []
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            # the stub fails: with a guard missing, main stops at exit 3 before any filesystem work
            rc = main(argv, _selftest=lambda quiet=False: reached.append(1) or 1)
        check(name, rc == 2 and not reached)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = main([S, "new-path"], _selftest=lambda quiet=False: 1)
    check("selftest failure: a subcommand exits 3", rc == 3 and "selftest FAILED" in buf.getvalue())

    # a note directory that is a junction is refused before anything is read
    import _winapi
    counter[0] += 1
    jbase = base / ("c%02d" % counter[0])
    elsewhere = jbase / "elsewhere"
    elsewhere.mkdir(parents=True)
    note(elsewhere, "checkpoint-2026-09-01-jj01.md")
    jroot = jbase / "checkpoint-notes"
    _winapi.CreateJunction(str(elsewhere), str(jroot))
    reached = []
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            rc = main([S, "prune", "--apply", "--root", jroot.as_posix()],
                      _selftest=lambda quiet=False: reached.append(1) or 0)
    finally:
        os.rmdir(jroot)  # removes the junction only; its target stays
    check("a junction note directory: exit 3 before the selftest, the target's note untouched",
          rc == 3 and not reached and "is a link" in buf.getvalue()
          and (elsewhere / "checkpoint-2026-09-01-jj01.md").exists())
    # the default directory resolving off C: (only a link can do that) is the link refusal, not a --root one
    real_on_c = globals()["on_c"]
    globals()["on_c"] = lambda p: False if p == NOTES.as_posix() else real_on_c(p)
    reached = []
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            rc = main([S, "prune", "--check"], _selftest=lambda quiet=False: reached.append(1) or 0)
    finally:
        globals()["on_c"] = real_on_c
    check("the default note directory resolving off C: exits 3 as a link, before the selftest",
          rc == 3 and not reached and "is a link" in buf.getvalue() and "--root" not in buf.getvalue())
    real_mkdtemp = tempfile.mkdtemp

    def no_scratch(*a, **k):
        raise OSError(28, "No space left on device")
    tempfile.mkdtemp = no_scratch
    try:
        inner = selftest(quiet=True)
    finally:
        tempfile.mkdtemp = real_mkdtemp
    check("no scratch directory: the selftest fails instead of raising", inner == 1)


def usage() -> str:
    paras = (__doc__ or "").split("\n\n")
    u = next(i for i, p in enumerate(paras) if p.startswith("Usage:"))
    return "\n\n".join(paras[u:u + 2])


def main(argv: list, _selftest=None) -> int:
    run_selftest = _selftest or selftest
    args = argv[1:]
    if args == ["--selftest"]:
        return selftest()
    root, now_s, pending_s, pos, modes = None, None, None, [], []
    while args:
        a = args.pop(0)
        if a in ("--root", "--now", "--pending"):
            if not args:
                print("checkpoint_notes: %s needs a value" % a)
                return 2
            v = args.pop(0)
            if a == "--root":
                root = pathlib.Path(v)
            elif a == "--now":
                now_s = v
            else:
                pending_s = v
        elif a in ("--check", "--apply"):
            modes.append(a)
        else:
            pos.append(a)
    sub = pos[0] if pos else None
    want_pos = {"new-path": 1, "prune": 1, "restore": 2, "hold-backups": 1}
    if sub not in want_pos or len(pos) != want_pos[sub]:
        print("checkpoint_notes: expected one subcommand (restore takes one name)")
        print(usage())
        return 2
    if sub in ("prune", "hold-backups"):
        if len(modes) != 1:
            print("checkpoint_notes: %s needs exactly one of --check, --apply" % sub)
            return 2
    elif modes:
        print("checkpoint_notes: %s takes no --check or --apply" % sub)
        return 2
    if pending_s is not None and sub != "prune":
        print("checkpoint_notes: --pending belongs to prune")
        return 2
    real = BACKUPS if sub == "hold-backups" else NOTES
    if root is None and not on_c(real.as_posix()):
        print("checkpoint_notes: refused, %s is a link or lies under one; nothing was read or moved" % real.as_posix())
        return 3
    root = root if root is not None else real
    if not os.path.isabs(root.as_posix()) or not on_c(root.as_posix()):
        print("checkpoint_notes: refused, --root must be an absolute path on C: without ~")
        return 2
    pending = None
    if pending_s is not None:
        pending = pathlib.Path(pending_s)
        same_dir = os.path.normcase(os.path.realpath(pending.parent)) == os.path.normcase(os.path.realpath(root))
        if not os.path.isabs(pending_s) or not on_c(pending_s) or not same_dir or not NOTE_RE.match(pending.name) \
                or note_date(pending.name) is None:
            print("checkpoint_notes: refused, --pending must be a note name directly in %s" % root.as_posix())
            return 2
    def same(a, b):
        return os.path.normcase(os.path.realpath(a)) == os.path.normcase(os.path.realpath(b))

    def hold_of(r):
        return r / BACKUP_HOLD_NAME if sub == "hold-backups" else r.parent / NOTE_HOLD_NAME
    is_real = same(root, real)
    if not is_real and same(hold_of(root), hold_of(real)):
        print("checkpoint_notes: refused, a --root other than %s must not share its holding area %s"
              % (real.as_posix(), hold_of(real).as_posix()))
        return 2
    now = datetime.datetime.now().replace(microsecond=0)
    if now_s is not None:
        try:
            now = datetime.datetime.strptime(now_s, STAMP_FMT)
        except ValueError:
            print("checkpoint_notes: bad --now %r" % now_s)
            return 2
        if is_real:
            print("checkpoint_notes: --now needs a --root whose directory and holding area are not the real ones")
            return 2
    if os.path.normcase(os.path.realpath(root)) != os.path.normcase(os.path.abspath(root)):
        print("checkpoint_notes: refused, %s is a link or lies under one; nothing was read or moved" % root.as_posix())
        return 3
    if run_selftest(quiet=True) != 0:
        print("checkpoint_notes: selftest FAILED; run --selftest to see which leg")
        return 3
    hooks = Hooks()
    if sub == "new-path":
        try:
            print(new_path(root, now).as_posix())
        except OSError as exc:
            print("checkpoint_notes: new-path found no free name (%s)" % exc)
            return 1
        return 0
    if sub == "restore":
        rc, out = restore(root, now, pos[1], hooks)
    elif sub == "prune":
        rc, out = prune(root, now, pending, modes[0] == "--apply", hooks)
    else:
        rc, out = hold_backups(root, now, modes[0] == "--apply", hooks)
    print("\n".join(out))
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv))
