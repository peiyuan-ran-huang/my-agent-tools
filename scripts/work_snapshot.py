"""/work snapshot directory: the deterministic steps of commands/work.md.

commands/work.md v2.4.0 (2026-11-12) moved these steps out of its prose: the
concurrent-session ownership scan over C:/tmp/work-snapshots/ (Information
Gathering source 5c), the snapshot path, the post-compact staleness probe for
one staging directory, and snapshot retention. The command keeps the
judgement (matching, the confidence gate, liveness, the tie-break's use, the
tiers) and the output format. The derivation of Triggers A and B, their
residuals and the reasons for each qualifier are kept verbatim in
the local command history (the v2.4.0 entry).

Retention moves, it never deletes (owner ruling 「删除合规」, holding-area
branch, 2026-11-11): rules/security.md § File Safety requires a recovery
window fixed before anything enters a holding area.

Usage:
  python work_snapshot.py scan --session <uuid|unknown>
  python work_snapshot.py new-path
  python work_snapshot.py probe <absolute-directory-path>
  python work_snapshot.py retain
  python work_snapshot.py --selftest

  Test-only options: --root DIR stands in for C:/tmp/work-snapshots (the
  holding area is then <parent of DIR>/_trash-work-snapshots); --now
  YYYYMMDD-HHMMSS fixes the clock. A --now is refused when --root is the
  real directory or sits beside it, since its holding area would then be
  the real one. Every --root must be absolute and on drive C:.

scan (read-only). Lists the directory with os.scandir and classifies the
outcome by what the listing raises:
  succeeded                 the listing completed and some name matched work-*.md
  nothing-matched           the listing completed and no name matched work-*.md
  absent                    FileNotFoundError: the directory does not exist
  failed-after-expanding    the listing raised part-way, or a listed name
                            vanished before its lstat: Trigger B holds
  unreadable                PermissionError: it exists, its contents cannot be read
  undetermined              any other OSError (a file at the path included)
The raw set is every regular, non-link file whose name has the full
work-<YYYYMMDD-HHMMSS>-<nonce>.md shape with a real calendar stamp, with no
time window and before the session filter; the same set retain counts.
Trigger A: the raw set holds at least FLOOR names and its oldest embedded
stamp is strictly newer than now minus 24 hours. Trigger B: the outcome is
failed-after-expanding, or a fresh candidate vanished before it was read.
Either one prints the evidence-base marker once; <oldest stamp> is the
oldest stamp in the raw set, or `none` on an empty raw set. A raw set that
is unknown (unreadable, undetermined) reaches neither trigger and prints the
unreadable marker instead. With --session unknown the read-and-compare half
is skipped and the UUID marker printed (beside the unreadable marker when
the listing fails too); the listing half still runs.
Otherwise: read every raw-set snapshot once (the own-newest lookup below
needs stale ones too), keep names whose stamp is within [now - 24h, now +
5 min] and whose session-id is present and differs from this session,
collapse to each session's newest file (order: stamp, then full filename
ascending), print the 5 newest sessions (cap marker when more), cut each at
the non-evidence marker line or at a heading meaning "in flight / handled
elsewhere", and print its numbered lines. A read refuses a name that is no
longer the regular file the listing saw. The open itself does not follow a
link: on Windows it opens the name's final component as the reparse point
itself (CreateFileW with FILE_FLAG_OPEN_REPARSE_POINT), asks that handle
whether it is a reparse point and refuses it if so, and reads through the
same handle; elsewhere it uses O_NOFOLLOW. If that open cannot be made, the
name is refused; there is no fallback to a plain open. The same open reads
a holding-area sentinel when retention judges an entry's window
(read_sentinel); expire's later re-read of a sentinel it is about to
remove, kept only to restore it, is a plain read by name, unchanged. This
covers the final component only: a directory
above it replaced by a junction is not covered (and not tested), and the
scan's only check of its root is the start's refusal of one that does not
resolve to drive C:. A fresh candidate that changed
during its read, was replaced, or could not be read is skipped and is not
Trigger B; a foreign session whose newest readable snapshot is older than
such a candidate is printed as `withheld:` and gives no evidence, since the
unread file may be that session's newer list.
It also prints the newest snapshot whose session-id equals this session
(own-newest) and, when there is none, up to three snapshot candidates for
the session-topic fallback check.
--session must be `unknown` or a lower-case 8-4-4-4-12 hex UUID: any other
value (a path segment such as the project hash) would make every own
snapshot read as foreign, so it is refused with exit 2.
Exit: 0 an outcome was printed; 2 bad arguments; 3 the selftest failed (the
tooling-unavailable marker is printed).

new-path (read-only). Prints C:/tmp/work-snapshots/work-<stamp>-<nonce>.md
for the local time now, with a 4-character nonce that no existing entry uses.

probe <path> (read-only). For one staging directory named by a post-compact
item, prints exactly one of: absent | empty | nonempty | unreadable | unknown.
The path must be absolute, on C:, without `~`. A link, a non-directory, or
any error other than not-found and permission is `unknown`.

retain. If the raw set holds more than CUT_ABOVE names, the oldest (stamp,
then full filename ascending) leave until FLOOR remain: which ones leave is
the rule of commands/work.md v2.3.6, with one deliberate narrowing (only
regular, non-link files count, as in scan's raw set). They are moved with
os.rename into one new entry directory of the holding area
C:/tmp/_trash-work-snapshots/, named
trashed-<YYYY-MM-DD>--work-snapshots-<HHMMSS>-<nonce>[-<n>], whose admission
sentinel `.trashed-by-work-snapshot` is written before the first move and
records `admitted: <YYYY-MM-DD>` and `window_days: 7`. That holding area is
not inside C:/tmp/work-snapshots/, so no `work-*.md` glob over the snapshot
directory can match an entry. Before that, an expiry pass removes holding-
area entries whose own sentinel's window has run out; an entry that is a
link, is not a directory, has no parseable sentinel, or whose sentinel date
differs from its name date is quarantined: left in place and named. Links
are never followed or moved; names without the stamp are never touched.
Exit: 0 done; 1 some file could not be moved (named); 2 bad arguments; 3 the
holding area is unusable or the selftest failed (nothing was moved). Removals
by the expiry pass, which runs first, stand whatever the exit and are printed.
Not pre-approved in commands/work.md's allowed-tools, by design.

The holding-area functions (expire, admit_files) take the holding area,
sentinel name and entry label as arguments so another command can reuse
them; like the other holding-area scripts, a reuser copies them rather than
importing, so an edit here cannot change what another script deletes.

Every subcommand first runs the selftest silently, in its own scratch
directory under C:/tmp that it removes again (same-run carve-out), and
fails closed (exit 3) if it fails. A leg this machine cannot run (a file
symbolic link needs a right this account may lack) prints NOT RUN with its
reason and is counted apart in the last line, never as a pass or a failure.
"""
import datetime
import errno
import fnmatch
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

ROOT = pathlib.Path("C:/tmp/work-snapshots")
HOLD_NAME = "_trash-work-snapshots"
SENTINEL = ".trashed-by-work-snapshot"
ENTRY_LABEL = "work-snapshots"
WINDOW_DAYS = 7
CUT_ABOVE = 40
FLOOR = 20
FRESH = datetime.timedelta(hours=24)
SKEW = datetime.timedelta(minutes=5)
CAP = 5
STAMP_FMT = "%Y%m%d-%H%M%S"
NAME_RE = re.compile(r"^work-(\d{8}-\d{6})-[A-Za-z0-9]{4}\.md$")
NONEVIDENCE = "<!-- non-evidence: handled-elsewhere -->"
FALLBACK_WORDS = ("in flight", "handled elsewhere", "他处处理", "not numbered", "不编号")
ITEM_RE = re.compile(r"^\s*\d+\.\s")
SESSION_RE = re.compile(r"unknown|[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")

M_CAP = "[ownership scan capped: %d fresh foreign sessions, 5 examined]"
M_EB = "[ownership scan limited: evidence base reaches back only to %s, not a full 24h]"
M_UUID = "[ownership scan limited: session UUID undeterminable]"
M_UNR = "[ownership scan limited: snapshot directory unreadable]"
M_TOOL = "[ownership scan limited: tooling unavailable]"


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
    """The filesystem calls the scan and retention make. The selftest replaces
    single methods to inject failures; nothing else does."""

    def scandir(self, p):
        return os.scandir(p)

    def lstat(self, p):
        return os.lstat(p)

    def is_link(self, p):
        return is_link(pathlib.Path(p))

    def read(self, p):
        before = os.lstat(p)
        if not stat.S_ISREG(before.st_mode) or is_link(pathlib.Path(p)):
            raise Changed("no longer a regular file")
        with open_no_follow(p) as f:  # a link swapped in after the lstat is refused, not followed
            opened = os.fstat(f.fileno())
            if (opened.st_ino, opened.st_dev) != (before.st_ino, before.st_dev):
                raise Changed("replaced before it was opened")  # nothing of it is read
            text = f.read()
        after = os.lstat(p)
        if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
            raise Changed("changed during read")
        return text

    def rename(self, a, b):
        os.rename(a, b)


# ---------------------------------------------------------------------------
# Helpers copied from scripts/sync_repo_trash.py rather than imported.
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


def stamp_of(name):
    """The embedded stamp as a datetime, or None (wrong shape, impossible date)."""
    m = NAME_RE.match(name)
    if not m:
        return None
    try:
        return datetime.datetime.strptime(m.group(1), STAMP_FMT)
    except ValueError:
        return None


# ---------------------------------------------------------------------------
# The raw set: one definition, used by scan and retain alike.
# ---------------------------------------------------------------------------
def list_raw(root, hooks):
    """(outcome, raw, row2) where raw is [(stamp, name)] ascending by (stamp,
    name), or None when no listing was obtained; row2 is True when the
    outcome is failed-after-expanding."""
    try:
        it = hooks.scandir(root)
    except FileNotFoundError:
        return "absent", [], False
    except PermissionError:
        return "unreadable", None, False
    except OSError:
        return "undetermined", None, False
    names, broke = [], False
    try:
        with it:
            for e in it:
                names.append(e.name)
    except OSError:
        broke = True
    raw, globbed, vanished = [], False, False
    for n in names:
        if not fnmatch.fnmatchcase(n, "work-*.md"):
            continue
        globbed = True
        st = stamp_of(n)
        if st is None:
            continue
        p = root / n
        try:
            mode = hooks.lstat(p).st_mode
        except FileNotFoundError:
            vanished = True
            continue
        except OSError:
            broke = True
            continue
        if hooks.is_link(p) or not stat.S_ISREG(mode):
            continue
        raw.append((st, n))
    raw.sort()
    if broke or vanished:
        return "failed-after-expanding", raw, True
    return ("succeeded" if globbed else "nothing-matched"), raw, False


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


def numbered_part(text):
    """Lines of the snapshot body before the non-evidence marker line or a
    heading meaning "in flight / handled elsewhere": tier headings and
    numbered items only."""
    lines = text.split("\n")
    body = lines
    if lines and lines[0].strip() == "---":
        try:
            end = next(i for i, l in enumerate(lines[1:], 1) if l.strip() == "---")
            body = lines[end + 1:]
        except StopIteration:
            body = []
    out = []
    for l in body:
        s = l.strip()
        if s == NONEVIDENCE:
            break
        if s.startswith("#") and ("⏸" in s or any(w in s.lower() for w in FALLBACK_WORDS)):
            break
        if s.startswith("#") or ITEM_RE.match(l):
            out.append(l.rstrip())
    return out


def scan(root, session, now, hooks):
    """Returns the list of output lines."""
    out = []
    outcome, raw, row2 = list_raw(root, hooks)
    out.append("outcome: %s" % outcome)
    markers = []
    known = session != "unknown"
    if raw is None:
        out.append("raw-count: unknown")
        if not known:
            markers.append(M_UUID)
        markers.append(M_UNR)
        out += ["marker: " + m for m in markers]
        return out
    out.append("raw-count: %d (retention moves the oldest when more than %d, down to %d)"
               % (len(raw), CUT_ABOVE, FLOOR))
    oldest = raw[0][0].strftime(STAMP_FMT) if raw else "none"
    boundary = now - FRESH
    trig_a = len(raw) >= FLOOR and raw[0][0] > boundary
    trig_b = row2
    texts, unread = {}, []
    if known:
        for st, n in reversed(raw):
            fresh = boundary <= st <= now + SKEW
            try:
                texts[n] = hooks.read(root / n)
            except FileNotFoundError:
                if fresh:
                    trig_b = True
            except (OSError, UnicodeDecodeError):
                if fresh:
                    unread.append((st, n))
    else:
        markers.append(M_UUID)
    if trig_a or trig_b:
        markers.append(M_EB % oldest)
    foreign = {}
    own, unattributed = None, []
    for st, n in reversed(raw):
        if n not in texts:
            continue
        fm = frontmatter(texts[n])
        sid = fm.get("session-id", "")
        if known and sid == session:
            own = own or n
        elif not sid:
            unattributed.append((n, fm.get("session-topic", "")))
        if known and sid and sid != session and boundary <= st <= now + SKEW:
            if sid not in foreign:
                foreign[sid] = (st, n)
    withheld, newest_unread = [], max(unread) if unread else None
    if newest_unread:  # an unread fresh file may be any session's newer list
        for sid in [s for s, sn in foreign.items() if sn < newest_unread]:
            withheld.append((sid, foreign.pop(sid), newest_unread[1]))
    sessions = sorted(foreign.items(), key=lambda kv: kv[1], reverse=True)
    if len(sessions) > CAP:
        markers.append(M_CAP % len(sessions))
    out += ["marker: " + m for m in markers]
    if not known:
        topic_pool = []
        for st, n in reversed(raw[-3:]):
            try:
                topic_pool.append((n, frontmatter(hooks.read(root / n)).get("session-topic", "")))
            except (OSError, UnicodeDecodeError):
                topic_pool.append((n, "(unreadable)"))
        out.append("own-newest: undeterminable (session UUID unknown)")
        for n, t in topic_pool:
            out.append("topic-candidate: %s | session-topic: %s" % ((root / n).as_posix(), t))
        return out
    out.append("foreign-sessions: %d fresh, %d examined" % (len(sessions), min(len(sessions), CAP)))
    for sid, (st, n), unread_name in withheld:
        out.append("withheld: %s | file: %s | a newer fresh snapshot (%s) could not be read and may be "
                   "this session's newer list; not evidence" % (sid, (root / n).as_posix(), unread_name))
    for sid, (st, n) in sessions[:CAP]:
        fm = frontmatter(texts[n])
        keeps = "this session keeps the number" if session < sid else "the foreign session keeps the number"
        out.append("foreign: %s | session-topic: %s | file: %s | if a match is mutual: %s"
                   % (sid, fm.get("session-topic", ""), (root / n).as_posix(), keeps))
        out += ["  " + l for l in numbered_part(texts[n])]
    out.append("own-newest: %s" % ((root / own).as_posix() if own else "none"))
    if own is None:
        for n, t in unattributed[:3]:
            out.append("topic-candidate: %s | session-topic: %s" % ((root / n).as_posix(), t))
    return out


# ---------------------------------------------------------------------------
# Holding area (reusable: hold, sentinel and label are arguments).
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


def retain(root, now, hooks):
    """Returns (rc, output lines)."""
    hold = root.parent / HOLD_NAME
    out = []
    if hooks.is_link(hold) or (os.path.lexists(hold) and not hold.is_dir()):
        return 3, ["retain: FAILED, the holding area %s is a link or not a directory; nothing was moved or removed"
                   % hold.as_posix()]
    purged, quarantined, errors = expire(hold, now.date(), ENTRY_LABEL, SENTINEL, hooks)
    tail = "removed (window run out)=%d%s quarantined=%d%s%s" % (
        len(purged), (" (" + ", ".join(purged) + ")") if purged else "",
        len(quarantined), (" (" + ", ".join(quarantined) + ")") if quarantined else "",
        (" expiry-errors=" + "; ".join(errors)) if errors else "")
    outcome, raw, _ = list_raw(root, hooks)
    if raw is None or outcome == "absent":
        return 0, ["retain: listing %s; nothing moved; %s" % (outcome, tail)]
    if len(raw) <= CUT_ABOVE:
        return 0, ["retain: %d snapshots (not more than %d); nothing moved; left=%d; %s"
                   % (len(raw), CUT_ABOVE, len(raw), tail)]
    leave = [root / n for _, n in raw[:len(raw) - FLOOR]]
    try:
        hold.mkdir(parents=True, exist_ok=True)
        entry, moved, gone, failed = admit_files(leave, hold, now, ENTRY_LABEL, SENTINEL,
                                                 root.as_posix(), hooks)
    except OSError as exc:
        return 3, ["retain: FAILED, the holding area %s cannot be used (%s); nothing was moved; %s"
                   % (hold.as_posix(), exc, tail)]
    left = len(raw) - len(moved) - len(gone)
    out.append("retain: %d snapshots (more than %d); moved=%d into %s (window %d days)%s"
               % (len(raw), CUT_ABOVE, len(moved), (hold / entry).as_posix() if entry else "none",
                  WINDOW_DAYS, (": " + ", ".join(moved)) if moved else ""))
    if gone:
        out.append("retain: already gone (not an error): " + ", ".join(gone))
    if failed:
        out.append("retain: NOT moved: " + "; ".join(failed))
    out.append("retain: left=%d; %s" % (left, tail))
    return (1 if failed else 0), out


def new_path(root, now, hooks, nonce=None):
    stamp = now.strftime(STAMP_FMT)
    for _ in range(50):
        nn = nonce() if nonce else "".join(secrets.choice(string.ascii_lowercase + string.digits) for _ in range(4))
        p = root / ("work-%s-%s.md" % (stamp, nn))
        if not os.path.lexists(p):
            return p
    raise OSError("no free nonce")


def probe(path_text, hooks):
    p = pathlib.Path(path_text)
    try:
        hooks.lstat(p)
    except FileNotFoundError:
        return "absent"
    except OSError:
        return "unknown"
    if hooks.is_link(p) or not p.is_dir():
        return "unknown"
    try:
        it = hooks.scandir(p)
    except PermissionError:
        return "unreadable"
    except OSError:
        return "unknown"
    try:
        with it:
            for _ in it:
                return "nonempty"
    except OSError:
        return "unknown"
    return "empty"


# ---------------------------------------------------------------------------
# Selftest: the fixtures of the v2.4.0 change (in the local command history),
# each with its settled expectation.
# ---------------------------------------------------------------------------
NOW = datetime.datetime(2026, 11, 12, 12, 0, 0)
S = "5555aaaa-0000-4000-8000-000000000005"


B1 = "1111aaaa-0000-4000-8000-000000000001"
B2 = "2222aaaa-0000-4000-8000-000000000002"
B3 = "3333aaaa-0000-4000-8000-000000000003"
B4 = "4444aaaa-0000-4000-8000-000000000004"
B6 = "6666aaaa-0000-4000-8000-000000000006"
B7 = "7777aaaa-0000-4000-8000-000000000007"
B8 = "8888aaaa-0000-4000-8000-000000000008"
B9 = "9999aaaa-0000-4000-8000-000000000009"


def selftest(quiet=False):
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
        scratch = tempfile.mkdtemp(prefix="work-snapshot-selftest-", dir="C:/tmp")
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


def _legs(base, check, skip):
    counter = [0]

    def fresh_root():
        counter[0] += 1
        r = base / ("c%02d" % counter[0]) / "work-snapshots"
        r.mkdir(parents=True)
        return r

    def snap(root, name, session=None, body=None, topic=None):
        fm = ["---", "command: /work snapshot", "session-topic: %s" % (topic or "topic-%s" % (session or "none"))]
        if session:
            fm.append("session-id: %s" % session)
        fm += ["created: 2026-11-12T00:00:00", "note: snapshot, not reality", "---"]
        if body is None:
            body = "### 🟢 Doable\n1. item one of %s\n2. item two of %s\n" % (session, session)
        (root / name).write_text("\n".join(fm) + "\n" + body, encoding="utf-8")

    def t(h=0, m=0, s=0):
        return (NOW - datetime.timedelta(hours=h, minutes=m, seconds=s)).strftime(STAMP_FMT)

    def run_scan(root, hooks=None, session=S):
        return scan(root, session, NOW, hooks or Hooks())

    def markers(out):
        return [l[len("marker: "):] for l in out if l.startswith("marker: ")]

    def files(out):
        return [l.split(" | file: ")[1].split(" | ")[0].rsplit("/", 1)[1] for l in out if l.startswith("foreign: ")]

    def line(out, key):
        return next((l for l in out if l.startswith(key)), "")

    class Listing(list):
        """A listing in a chosen order, usable like os.scandir's iterator."""
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    class Inject(Hooks):
        def __init__(self, vanish_stat=(), vanish_read=(), changed=(), unreadable=(), links=(),
                     list_exc=None, rename_exc=None):
            self.vs, self.vr, self.ch, self.ur, self.ln = set(vanish_stat), set(vanish_read), set(changed), set(unreadable), set(links)
            self.list_exc, self.rename_exc = list_exc, rename_exc
            self.reverse = False

        def scandir(self, p):
            if self.list_exc is not None:
                raise self.list_exc
            if self.reverse:
                return Listing(sorted(os.scandir(p), key=lambda e: e.name, reverse=True))
            return os.scandir(p)

        def lstat(self, p):
            if pathlib.Path(p).name in self.vs:
                raise FileNotFoundError(p)
            return os.lstat(p)

        def is_link(self, p):
            return pathlib.Path(p).name in self.ln or is_link(pathlib.Path(p))

        def read(self, p):
            n = pathlib.Path(p).name
            if n in self.vr:
                raise FileNotFoundError(p)
            if n in self.ch:
                raise Changed("changed during read")
            if n in self.ur:
                raise PermissionError(p)
            return Hooks.read(self, p)

        def rename(self, a, b):
            if self.rename_exc and pathlib.Path(a).name in self.rename_exc:
                raise self.rename_exc[pathlib.Path(a).name]
            os.rename(a, b)

    # F01 ordinary success; marker line and what follows it are not eligible
    r = fresh_root()
    snap(r, "work-20261112-100000-a1b2.md", S)
    snap(r, "work-20261112-090000-c3d4.md", B1, body=(
        "### 🟢 Doable\n1. refresh the index of B1\n2. rebuild the cache of B1\n\n"
        "### ⏸️ In flight / handled elsewhere — NOT numbered\n%s\n"
        "- [would-be 🟡] [in-flight] [elsewhere: %s] migrate the store of B1\n\nCompleted: x. Incomplete: y.\n"
        % (NONEVIDENCE, B2)))
    (r / "notes.txt").write_text("x", encoding="utf-8")
    o = run_scan(r)
    check("F01 outcome succeeded, no marker", o[0] == "outcome: succeeded" and markers(o) == [])
    check("F01 B1 read; items 1 and 2 only", files(o) == ["work-20261112-090000-c3d4.md"]
          and any(l.strip() == "1. refresh the index of B1" for l in o)
          and any(l.strip() == "2. rebuild the cache of B1" for l in o)
          and not any("migrate the store" in l for l in o))
    check("F01 own-newest is this session's file", line(o, "own-newest:").endswith("work-20261112-100000-a1b2.md"))
    rc, ro = retain(r, NOW, Hooks())
    check("F01 retention: 2 snapshots, nothing moved", rc == 0 and "nothing moved" in ro[0] and len(list(r.glob("work-*.md"))) == 2)

    # F02 listing fails after expanding, some names survive
    r = fresh_root()
    snap(r, "work-20261112-110000-aaaa.md", S)
    snap(r, "work-20261112-100000-bbbb.md", B1)
    snap(r, "work-20261112-070000-cccc.md", B2)
    o = run_scan(r, Inject(vanish_stat={"work-20261112-070000-cccc.md"}))
    check("F02 failed-after-expanding, Trigger B with the oldest surviving stamp",
          o[0] == "outcome: failed-after-expanding" and markers(o) == [M_EB % "20261112-100000"])
    check("F02 B1 read", files(o) == ["work-20261112-100000-bbbb.md"])

    # F03 every matched name vanished: empty raw set renders `none`
    r = fresh_root()
    snap(r, "work-20261112-100000-bbbb.md", B1)
    o = run_scan(r, Inject(vanish_stat={"work-20261112-100000-bbbb.md"}))
    check("F03 failed-after-expanding, marker renders none",
          o[0] == "outcome: failed-after-expanding" and markers(o) == [M_EB % "none"] and files(o) == [])

    # F04, F05 readable, nothing matched; F06 absent: all silent
    r = fresh_root()
    (r / "notes.txt").write_text("x", encoding="utf-8")
    (r / "readme.txt").write_text("x", encoding="utf-8")
    o = run_scan(r)
    check("F04 nothing-matched, silent", o[0] == "outcome: nothing-matched" and markers(o) == [])
    o = run_scan(fresh_root())
    check("F05 empty directory, silent", o[0] == "outcome: nothing-matched" and markers(o) == [])
    o = run_scan(base / "no-such-dir" / "work-snapshots")
    check("F06 absent, silent", o[0] == "outcome: absent" and markers(o) == [])

    # F07 unreadable; F08 undetermined; F27 a file at the path (undetermined)
    o = run_scan(fresh_root(), Inject(list_exc=PermissionError("denied")))
    check("F07 unreadable marker only", o[0] == "outcome: unreadable" and markers(o) == [M_UNR])
    o = run_scan(fresh_root(), Inject(list_exc=OSError(5, "I/O error")))
    check("F08 undetermined gives the unreadable marker", o[0] == "outcome: undetermined" and markers(o) == [M_UNR])
    fpath = base / "f27-work-snapshots"
    fpath.write_text("x", encoding="utf-8")
    o = run_scan(fpath)
    check("F27 a file at the path: undetermined, unreadable marker",
          o[0] == "outcome: undetermined" and markers(o) == [M_UNR])
    o = run_scan(fresh_root(), Inject(list_exc=PermissionError("denied")), session="unknown")
    check("unknown UUID and an unreadable directory: both markers", markers(o) == [M_UUID, M_UNR])
    o = run_scan(fresh_root(), Inject(list_exc=OSError(5, "I/O error")), session="unknown")
    check("unknown UUID and an undetermined listing: both markers", markers(o) == [M_UUID, M_UNR])

    # F10 Trigger A, both halves; F11 count half fails; F12 age half fails
    def fill(r, n_s, n_b, oldest_name, newest_b):
        """n_s + n_b fresh snapshots: the oldest and newest B1 names given."""
        snap(r, oldest_name, B1)
        for i in range(n_s):
            snap(r, "work-%s-s%03d.md" % (t(h=2 + i), i), S)
        for i in range(n_b - 2):
            snap(r, "work-%s-b%03d.md" % (t(h=3 + i, m=30), i), B1)
        snap(r, newest_b, B1)

    r = fresh_root()
    fill(r, 10, 12, "work-20261111-130000-q001.md", "work-20261112-110000-q022.md")
    o = run_scan(r)
    check("F10 22 fresh: Trigger A marker with the oldest stamp",
          line(o, "raw-count:").startswith("raw-count: 22") and markers(o) == [M_EB % "20261111-130000"])
    check("F10 only B1's newest printed", files(o) == ["work-20261112-110000-q022.md"])
    r = fresh_root()
    fill(r, 9, 10, "work-20261111-130000-r001.md", "work-20261112-110000-r019.md")
    o = run_scan(r)
    check("F11 19: no marker", line(o, "raw-count:").startswith("raw-count: 19") and markers(o) == [])
    snap(r, "work-20261112-115500-r020.md", S)
    o = run_scan(r)
    check("F11b exactly 20 (the floor): Trigger A fires",
          line(o, "raw-count:").startswith("raw-count: 20") and markers(o) == [M_EB % "20261111-130000"])
    rev = Inject()
    rev.reverse = True
    o = run_scan(r, rev)
    check("F11c a listing in reverse name order gives the same oldest stamp and newest file",
          markers(o) == [M_EB % "20261111-130000"] and files(o) == ["work-20261112-110000-r019.md"])
    r = fresh_root()
    fill(r, 12, 12, "work-20261111-140000-s900.md", "work-20261112-110000-s025.md")
    snap(r, "work-20261111-060000-s001.md", B2)
    o = run_scan(r)
    check("F12 25 with an oldest past the boundary: no marker; stale B2 not printed",
          line(o, "raw-count:").startswith("raw-count: 25") and markers(o) == []
          and files(o) == ["work-20261112-110000-s025.md"])

    # F13 future-dated counted but not fresh; month 13 rejected
    r = fresh_root()
    snap(r, "work-20261112-110000-f001.md", S)
    snap(r, "work-20261112-100000-f002.md", B1)
    snap(r, "work-20990101-000000-zzzz.md", B7)
    snap(r, "work-20261301-000000-yyyy.md", B8)
    o = run_scan(r)
    check("F13 raw set 3 (future counted, month 13 rejected); only B1 printed",
          line(o, "raw-count:").startswith("raw-count: 3") and markers(o) == []
          and files(o) == ["work-20261112-100000-f002.md"])

    # F14 a candidate vanishes after a successful listing
    r = fresh_root()
    snap(r, "work-20261112-110000-v001.md", S)
    snap(r, "work-20261112-100000-v002.md", B1)
    snap(r, "work-20261112-090000-v003.md", B2)
    o = run_scan(r, Inject(vanish_read={"work-20261112-090000-v003.md"}))
    check("F14 Trigger B; the oldest stamp is the vanished candidate's; B1 printed",
          o[0] == "outcome: succeeded" and markers(o) == [M_EB % "20261112-090000"]
          and files(o) == ["work-20261112-100000-v002.md"])
    # changed during read, or unreadable: skipped, not Trigger B
    o = run_scan(r, Inject(changed={"work-20261112-090000-v003.md"}))
    check("changed candidate skipped, no marker", markers(o) == [] and files(o) == ["work-20261112-100000-v002.md"])
    o = run_scan(r, Inject(unreadable={"work-20261112-090000-v003.md"}))
    check("unreadable candidate skipped, no marker", markers(o) == [] and files(o) == ["work-20261112-100000-v002.md"])
    # a newer fresh snapshot that cannot be read withholds every older foreign list
    r = fresh_root()
    snap(r, "work-20261112-110000-k000.md", S)
    snap(r, "work-20261112-100000-k001.md", B1)
    snap(r, "work-20261112-080000-k002.md", B1)
    snap(r, "work-20261112-090000-k003.md", B2)
    snap(r, "work-20261112-105000-k004.md", B9)
    for inj, label in ((Inject(unreadable={"work-20261112-100000-k001.md"}), "unreadable"),
                       (Inject(changed={"work-20261112-100000-k001.md"}), "changed")):
        o = run_scan(r, inj)
        wl = [l for l in o if l.startswith("withheld: ")]
        check("newest %s: older lists withheld, the newer one kept, no marker" % label,
              markers(o) == [] and files(o) == ["work-20261112-105000-k004.md"] and len(wl) == 2
              and any(B1 in l and "k002" in l for l in wl) and any(B2 in l and "k003" in l for l in wl))
    # a name replaced between its lstat and its open is refused before any of it is read
    real_fstat = os.fstat

    def other_object(fd):
        s_ = real_fstat(fd)
        return os.stat_result((s_.st_mode, s_.st_ino + 1) + tuple(s_)[2:])
    os.fstat = other_object
    try:
        Hooks().read(r / "work-20261112-090000-k003.md")
        refused = False
    except Changed:
        refused = True
    finally:
        os.fstat = real_fstat
    check("read: an object replaced before its open is refused", refused)
    check("read: an unchanged regular file reads", "item one of" in Hooks().read(r / "work-20261112-090000-k003.md"))
    _w1_legs(base, check, skip, Hooks().read, "read")

    # F15 equal stamps within one session: full filename ascending, newest = last
    r = fresh_root()
    snap(r, "work-20261112-110000-e001.md", S)
    snap(r, "work-20261112-100000-aaaa.md", B1, body="### 🟡 Next\n1. tune the parser of B1\n")
    snap(r, "work-20261112-100000-bbbb.md", B1, body="### 🟡 Next\n1. port the parser of B1\n")
    o = run_scan(r)
    check("F15 bbbb printed, aaaa not", files(o) == ["work-20261112-100000-bbbb.md"]
          and any("port the parser" in l for l in o) and not any("tune the parser" in l for l in o))

    # F16 seven fresh foreign sessions: cap marker, five newest read
    r = fresh_root()
    snap(r, "work-20261112-115000-m000.md", S)
    for i, s_ in enumerate([B1, B2, B3, B4, B6, B7, B8]):
        snap(r, "work-20261112-%02d0000-m%03d.md" % (11 - i, i + 1), s_)
    o = run_scan(r)
    check("F16 cap marker for 7, five newest printed",
          markers(o) == [M_CAP % 7]
          and files(o) == ["work-20261112-110000-m001.md", "work-20261112-100000-m002.md",
                           "work-20261112-090000-m003.md", "work-20261112-080000-m004.md",
                           "work-20261112-070000-m005.md"])

    # F17 several snapshots of one foreign session: only the newest
    r = fresh_root()
    snap(r, "work-20261112-110000-p000.md", S)
    for nm in ("work-20261112-100000-p001.md", "work-20261112-060000-p002.md", "work-20261112-020000-p003.md"):
        snap(r, nm, B1)
    o = run_scan(r)
    check("F17 only p001 printed", files(o) == ["work-20261112-100000-p001.md"])

    # F18 handled-elsewhere heading without the marker line
    r = fresh_root()
    snap(r, "work-20261112-100000-h001.md", B1, body=(
        "### 🟢 Doable\n1. index the corpus of B1\n\n### ⏸️ In flight / handled elsewhere — NOT numbered\n"
        "- [would-be 🟢] [in-flight] [elsewhere: TaskList] compress the logs of B1\n"
        "2. rotate the archive of B1\n"))
    o = run_scan(r)
    check("F18 fallback heading cuts the rest", any(l.strip() == "1. index the corpus of B1" for l in o)
          and not any("compress the logs" in l or "rotate the archive" in l for l in o))
    # F18b the marker line under a heading the fallback does not recognise
    r = fresh_root()
    snap(r, "work-20261112-100000-h002.md", B1, body=(
        "### 🟢 Doable\n1. index the corpus of B1\n\n### Autres\n%s\n2. rotate the archive of B1\n" % NONEVIDENCE))
    o = run_scan(r)
    check("F18b the marker line alone cuts the rest", any(l.strip() == "1. index the corpus of B1" for l in o)
          and not any("rotate the archive" in l for l in o))

    # F19 the 24-hour boundary, inclusive
    r = fresh_root()
    snap(r, "work-20261111-115959-t001.md", B1)
    snap(r, "work-20261111-120000-t002.md", B2)
    snap(r, "work-20261111-120001-t003.md", B7)
    snap(r, "work-20261112-110000-t004.md", S)
    o = run_scan(r)
    check("F19 t001 stale; t002 (at the boundary) and t003 printed",
          files(o) == ["work-20261111-120001-t003.md", "work-20261111-120000-t002.md"])
    # Trigger A (i) is strict: an oldest stamp exactly at the boundary does not fire
    r = fresh_root()
    fill(r, 10, 12, "work-20261111-120000-w001.md", "work-20261112-110000-w022.md")
    check("Trigger A (i) strict at the boundary", markers(run_scan(r)) == [])
    r = fresh_root()
    fill(r, 10, 12, "work-20261111-120001-w001.md", "work-20261112-110000-w022.md")
    check("Trigger A fires one second inside", markers(run_scan(r)) == [M_EB % "20261111-120001"])

    # F20 the mutual-match tie-break
    r = fresh_root()
    snap(r, "work-20261112-110000-u000.md", S, body="### 🟡 Next\n1. rotate the keys of project K\n2. archive the logs of project L\n")
    snap(r, "work-20261112-100000-u001.md", B1, body="### 🟡 Next\n1. rotate the keys of project K\n")
    snap(r, "work-20261112-090000-u002.md", B9, body="### 🟡 Next\n1. archive the logs of project L\n")
    o = run_scan(r)
    fl = [l for l in o if l.startswith("foreign: ")]
    check("F20 B1 keeps K; this session keeps L",
          len(fl) == 2 and B1 in fl[0] and fl[0].endswith("the foreign session keeps the number")
          and B9 in fl[1] and fl[1].endswith("this session keeps the number"))
    check("F20 own-newest u000", line(o, "own-newest:").endswith("work-20261112-110000-u000.md"))

    # F21 UUID undeterminable: UUID marker, listing half still runs, no reads
    r = fresh_root()
    for i in range(11):
        snap(r, "work-%s-x%03d.md" % (t(h=1 + i), i), B1)
    for i in range(10):
        snap(r, "work-%s-y%03d.md" % (t(h=1 + i, m=30), i), B2)
    snap(r, "work-20261111-130000-x999.md", B1)
    o = run_scan(r, session="unknown")
    check("F21 UUID marker and Trigger A marker, no foreign block",
          markers(o) == [M_UUID, M_EB % "20261111-130000"] and files(o) == []
          and line(o, "own-newest:").startswith("own-newest: undeterminable"))

    # F22 a snapshot with no session-id is not foreign
    r = fresh_root()
    snap(r, "work-20261112-110000-n001.md", S)
    snap(r, "work-20261112-100000-n002.md", None)
    o = run_scan(r)
    check("F22 n002 not read; own-newest n001", files(o) == []
          and line(o, "own-newest:").endswith("work-20261112-110000-n001.md"))
    r = fresh_root()
    snap(r, "work-20261112-100000-n002.md", None, topic="topic-unattributed")
    o = run_scan(r)
    check("no own snapshot: the unattributed one is a topic candidate",
          line(o, "own-newest:") == "own-newest: none"
          and line(o, "topic-candidate:").endswith("session-topic: topic-unattributed"))

    # F23 to F26 retention
    def ret_fill(r, n, start_h=1):
        names = []
        for i in range(n):
            nm = "work-%s-r%03d.md" % (t(h=start_h + i), i)
            snap(r, nm, S if i % 2 else B1)
            names.append(nm)
        (r / "work-notes.md").write_text("stray", encoding="utf-8")
        snap(r, "work-20261301-000000-yyyy.md", B8)
        return names

    r = fresh_root()
    ret_fill(r, 40)
    rc, ro = retain(r, NOW, Hooks())
    check("F23 40: nothing moved", rc == 0 and "nothing moved" in ro[0]
          and len(list(r.glob("work-*.md"))) == 42 and not (r.parent / HOLD_NAME).exists())

    r = fresh_root()
    names = ret_fill(r, 40)
    snap(r, "work-20261110-000000-x041.md", B2)
    rc, ro = retain(r, NOW, Hooks())
    hold = r.parent / HOLD_NAME
    entries = list(hold.iterdir()) if hold.exists() else []
    left = sorted(p.name for p in r.glob("work-*.md"))
    expect_left = sorted(names[:20] + ["work-notes.md", "work-20261301-000000-yyyy.md"])
    check("F24 41: 21 oldest moved into one holding-area entry, 20 left, stray and month 13 untouched",
          rc == 0 and left == expect_left and len(entries) == 1
          and sorted(p.name for p in entries[0].iterdir() if p.name != SENTINEL)
          == sorted(names[20:] + ["work-20261110-000000-x041.md"]))
    check("F24 sentinel records admission and the 7-day window",
          read_sentinel(entries[0], SENTINEL, Hooks()) == (NOW.date(), 7))
    check("F24 entry name matches its own expiry pattern", entry_re(ENTRY_LABEL).match(entries[0].name) is not None)
    check("F24 holding area is outside the snapshot directory, so work-*.md cannot match an entry",
          hold.parent == r.parent and not list(r.glob("**/" + SENTINEL)))
    check("F24 report names what moved and what is left", "moved=21" in ro[0] and "left=20" in ro[-1])

    r = fresh_root()
    for i in range(54):
        h = 24 * 2 + 54 - i
        if i in (34, 35):
            continue
        snap(r, "work-%s-q%03d.md" % (t(h=h), i), S if i % 2 else B1)
    kk = t(h=24 * 2 + 54 - 34, m=30)  # between the 34th and 37th oldest q names
    kk1, kk2 = "work-%s-kk01.md" % kk, "work-%s-kk02.md" % kk
    snap(r, kk2, B1)
    snap(r, kk1, S)
    snap(r, "work-20990101-000000-zzzz.md", B7)
    (r / "work-notes.md").write_text("stray", encoding="utf-8")
    raw = list_raw(r, Hooks())[1] or []
    order = [n for _, n in raw]
    kpos = (order.index(kk1), order.index(kk2))
    rc, ro = retain(r, NOW, Hooks())
    left = set(p.name for p in r.glob("work-*.md"))
    check("F25 fixture places the tie at the 35th/36th oldest of 55", kpos == (34, 35) and len(raw) == 55)
    check("F25 55: 35 moved, 20 left; future name stays; kk01 leaves, kk02 stays",
          rc == 0 and len(left) == 21 and "work-20990101-000000-zzzz.md" in left
          and kk2 in left and kk1 not in left and "work-notes.md" in left)

    r = fresh_root()
    names = ret_fill(r, 40)
    snap(r, "work-20261110-000000-x041.md", B2)
    (r / "work-20261101-000000-dir1.md").mkdir()
    snap(r, "work-20261101-000000-lnk1.md", B2)
    inj = Inject(links={"work-20261101-000000-lnk1.md"})
    o = scan(r, S, NOW, inj)
    check("F26 directory and link outside the raw set", line(o, "raw-count:").startswith("raw-count: 41"))
    rc, ro = retain(r, NOW, inj)
    check("F26 retention leaves the directory and the link in place",
          rc == 0 and (r / "work-20261101-000000-dir1.md").is_dir() and (r / "work-20261101-000000-lnk1.md").exists()
          and "moved=21" in ro[0])

    # retention: a file that vanished before its move, a move that fails
    r = fresh_root()
    names = ret_fill(r, 42)
    rc, ro = retain(r, NOW, Inject(rename_exc={names[-1]: FileNotFoundError("gone"),
                                               names[-2]: PermissionError("locked")}))
    check("vanished file reported as gone, a failed move named, rc 1",
          rc == 1 and any("already gone" in l and names[-1] in l for l in ro)
          and any("NOT moved" in l and names[-2] in l for l in ro) and (r / names[-2]).exists())
    r = fresh_root()
    names = ret_fill(r, 41)
    rc, ro = retain(r, NOW, Inject(rename_exc={n: PermissionError("locked") for n in names}))
    hold = r.parent / HOLD_NAME
    check("nothing moved: the empty entry is removed again", rc == 1 and hold.is_dir() and not list(hold.iterdir()))
    r = fresh_root()
    ret_fill(r, 41)
    (r.parent / HOLD_NAME).write_text("x", encoding="utf-8")
    rc, ro = retain(r, NOW, Hooks())
    check("holding area not a directory: rc 3, nothing moved", rc == 3 and len(list(r.glob("work-*.md"))) == 43)

    # expiry pass: own recorded window, quarantine, foreign entries untouched
    r = fresh_root()
    hold = r.parent / HOLD_NAME
    hold.mkdir()

    def hentry(name, sentinel_text):
        d = hold / name
        d.mkdir()
        (d / "work-20261001-000000-aaaa.md").write_text("x", encoding="utf-8")
        if sentinel_text is not None:
            (d / SENTINEL).write_text(sentinel_text, encoding="utf-8")
        return d

    old = hentry("trashed-2026-11-01--work-snapshots-100000-ab12", "admitted: 2026-11-01\nwindow_days: 7\n")
    young = hentry("trashed-2026-11-08--work-snapshots-100000-cd34", "admitted: 2026-11-08\nwindow_days: 7\n")
    edge = hentry("trashed-2026-11-05--work-snapshots-100000-ee55", "admitted: 2026-11-05\nwindow_days: 7\n")
    longw = hentry("trashed-2026-11-01--work-snapshots-100000-ef56", "admitted: 2026-11-01\nwindow_days: 30\n")
    nosent = hentry("trashed-2026-11-01--work-snapshots-100000-gh78", None)
    mism = hentry("trashed-2026-11-01--work-snapshots-100000-ij90", "admitted: 2026-11-02\nwindow_days: 7\n")
    other = hentry("trashed-2026-11-01--qc_sub_1_2--100000", "admitted: 2026-11-01\nwindow_days: 7\n")
    plain = hentry("not-ours", None)
    rc, ro = retain(r, NOW, Hooks())
    check("expiry: past its window removed", not old.exists())
    check("expiry: inside its window kept, also on day 7", young.exists() and edge.exists())
    check("expiry: a longer recorded window honoured", longw.exists())
    check("expiry: no sentinel or a date mismatch quarantined and kept",
          nosent.exists() and mism.exists() and "quarantined=3" in ro[0])
    check("expiry: another label's entry and a non-trashed entry kept", other.exists() and plain.exists())

    # an entry that turns into a link mid-pass is not emptied; an oversized window is quarantined
    class FlipLink(Hooks):
        def __init__(self, name):
            self.name, self.seen = name, 0

        def is_link(self, p):
            if pathlib.Path(p).name == self.name:
                self.seen += 1
                return self.seen > 1
            return Hooks.is_link(self, p)
    r = fresh_root()
    hold = r.parent / HOLD_NAME
    hold.mkdir()
    fl = hentry("trashed-2026-11-01--work-snapshots-100000-fl01", "admitted: 2026-11-01\nwindow_days: 7\n")
    big = hentry("trashed-2026-11-01--work-snapshots-100000-bg01", "admitted: 2026-11-01\nwindow_days: %s\n" % ("9" * 5000))
    purged, quar, errs = expire(hold, NOW.date(), ENTRY_LABEL, SENTINEL, FlipLink(fl.name))
    check("expiry: an entry that becomes a link is not emptied",
          not purged and len(errs) == 1 and (fl / "work-20261001-000000-aaaa.md").exists())
    check("expiry: a 5,000-digit window is quarantined, not raised", quar == [big.name] and big.exists())

    # new-path: shape, a free nonce
    r = fresh_root()
    snap(r, "work-%s-aaaa.md" % NOW.strftime(STAMP_FMT), S)
    seq = iter(["aaaa", "bb12"])
    p = new_path(r, NOW, Hooks(), nonce=lambda: next(seq))
    check("new-path skips a used nonce and has the stamp shape",
          p.name == "work-20261112-120000-bb12.md" and stamp_of(p.name) == NOW and not p.exists())

    # probe
    r = fresh_root()
    check("probe absent", probe((r / "gone").as_posix(), Hooks()) == "absent")
    (r / "e").mkdir()
    check("probe empty", probe((r / "e").as_posix(), Hooks()) == "empty")
    (r / "n" / "sub").mkdir(parents=True)
    check("probe nonempty (subdirectories only)", probe((r / "n").as_posix(), Hooks()) == "nonempty")
    check("probe unreadable", probe((r / "e").as_posix(), Inject(list_exc=PermissionError("x"))) == "unreadable")
    check("probe other error unknown", probe((r / "e").as_posix(), Inject(list_exc=OSError(5, "io"))) == "unknown")
    (r / "f").write_text("x", encoding="utf-8")
    check("probe a file is unknown", probe((r / "f").as_posix(), Hooks()) == "unknown")
    check("probe a link is unknown", probe((r / "e").as_posix(), Inject(links={"e"})) == "unknown")
    check("path guard: relative and ~ refused, C: accepted",
          not on_c("tmp/x") and not on_c("~/.claude/x") and on_c(r.as_posix()))

    # argument handling and the fail-closed default
    import contextlib
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = main(["work_snapshot.py", "scan", "--session", S], _selftest=lambda quiet=False: 1)
    check("F09 selftest failure: scan prints the tooling marker and exits 3",
          rc == 3 and ("marker: " + M_TOOL) in buf.getvalue())
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = main(["work_snapshot.py", "scan", "--session", S, "--now", "20261112-120000"],
                  _selftest=lambda quiet=False: 0)
    check("--now refused on the real directory", rc == 2)
    for argv, name in (
            (["work_snapshot.py", "retain", "--root", "C:/tmp/work-snapshots-review-sibling", "--now", "20990101-000000"],
             "--now refused beside the real directory (the real holding area), before anything runs"),
            (["work_snapshot.py", "retain", "--root", "C:work-review-fixture"], "a drive-relative --root refused"),
            (["work_snapshot.py", "scan", "--session", S, "--root", "tmp/x"], "a relative --root refused")):
        reached = []
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            # the stub fails: with a guard missing, main stops at exit 3 before any filesystem work
            rc = main(argv, _selftest=lambda quiet=False: reached.append(1) or 1)
        check(name, rc == 2 and not reached)
    real_mkdtemp = tempfile.mkdtemp

    def no_scratch(*a, **k):
        raise OSError(28, "No space left on device")
    tempfile.mkdtemp = no_scratch
    try:
        inner = selftest(quiet=True)
    finally:
        tempfile.mkdtemp = real_mkdtemp
    check("no scratch directory: the selftest fails instead of raising", inner == 1)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = main(["work_snapshot.py", "frobnicate"], _selftest=lambda quiet=False: 0)
    check("unknown subcommand: rc 2 and usage", rc == 2 and "Usage:" in buf.getvalue())
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = main(["work_snapshot.py", "scan"], _selftest=lambda quiet=False: 0)
    check("scan without --session: rc 2", rc == 2)
    for value, name in (("0123456789abcdef", "--session a 16-hex project hash refused, before anything runs"),
                        (S.upper(), "--session an upper-case UUID refused, before anything runs"),
                        (S + "x", "--session a UUID with a trailing character refused, before anything runs")):
        reached = []
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = main(["work_snapshot.py", "scan", "--session", value],
                      _selftest=lambda quiet=False: reached.append(1) or 1)
        check(name, rc == 2 and not reached)
    reached = []
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = main(["work_snapshot.py", "scan", "--session", "unknown"],
                  _selftest=lambda quiet=False: reached.append(1) or 1)
    check("--session unknown passes the guard (reaches the selftest stub)", rc == 3 and reached == [1])


def usage():
    paras = __doc__.split("\n\n")
    u = next(i for i, p in enumerate(paras) if p.startswith("Usage:"))
    return "\n\n".join(paras[u:u + 2])


def main(argv, _selftest=None):
    run_selftest = _selftest or selftest
    args = argv[1:]
    if args == ["--selftest"]:
        return selftest()
    root, now_s, pos, session = ROOT, None, [], None
    while args:
        a = args.pop(0)
        if a in ("--root", "--now", "--session"):
            if not args:
                print("work_snapshot: %s needs a value" % a)
                return 2
            v = args.pop(0)
            if a == "--root":
                root = pathlib.Path(v)
            elif a == "--now":
                now_s = v
            else:
                session = v
        else:
            pos.append(a)
    if not pos or pos[0] not in ("scan", "new-path", "probe", "retain") \
            or len(pos) != (2 if pos[0] == "probe" else 1):
        print("work_snapshot: expected one subcommand (probe takes one path)")
        print(usage())
        return 2
    sub = pos[0]
    if sub == "scan" and not session:
        print("work_snapshot: scan needs --session <uuid|unknown>")
        return 2
    if session is not None and not SESSION_RE.fullmatch(session):
        print("work_snapshot: refused, --session must be `unknown` or a lower-case 8-4-4-4-12 hex UUID")
        return 2
    if not on_c(root.as_posix()) or not os.path.isabs(root.as_posix()):
        print("work_snapshot: refused, --root must be an absolute path on C: without ~")
        return 2
    now = datetime.datetime.now().replace(microsecond=0)
    if now_s is not None:
        try:
            now = datetime.datetime.strptime(now_s, STAMP_FMT)
        except ValueError:
            print("work_snapshot: bad --now %r" % now_s)
            return 2
        def same(a, b):
            return os.path.normcase(os.path.realpath(a)) == os.path.normcase(os.path.realpath(b))
        if same(root, ROOT) or same(root.parent / HOLD_NAME, ROOT.parent / HOLD_NAME):
            print("work_snapshot: --now needs a --root that is not %s and not beside it "
                  "(its holding area would be the real one)" % ROOT.as_posix())
            return 2
    if run_selftest(quiet=True) != 0:
        print("work_snapshot: selftest FAILED; run --selftest to see which leg")
        if sub == "scan":
            print("marker: " + M_TOOL)
        return 3
    hooks = Hooks()
    if sub == "scan":
        print("\n".join(scan(root, session, now, hooks)))
        return 0
    if sub == "new-path":
        print(new_path(root, now, hooks).as_posix())
        return 0
    if sub == "probe":
        if not on_c(pos[1]) or not os.path.isabs(pos[1]):
            print("work_snapshot: refused, the probe path must be absolute, on C:, without ~")
            return 2
        print(probe(pos[1], hooks))
        return 0
    rc, out = retain(root, now, hooks)
    print("\n".join(out))
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv))
