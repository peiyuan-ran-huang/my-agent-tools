"""qc QC_SUB_DIR rotation: move the old working directory into a holding area
with a declared recovery window, instead of `rm -rf`.

qc v3.7.0 (retention 7 days). Until v3.6.x
qc wiped `/c/tmp/qc_sub_<id>` with `rm -rf ... && mkdir -p ...` at startup and
after every subagent round. `rules/security.md` § File Safety listed that wipe
as an un-reconciled surface (a hard delete with no recovery window). This
script replaces it.

Usage:
  python qc_sub_rotate.py <id>          rotate C:/tmp/qc_sub_<id>, then recreate it empty
  python qc_sub_rotate.py --selftest    run the fixture legs in a scratch root

  <id> is the session ID from subagent-spec.md § Subagent Working Directory,
  digits and underscores only (e.g. 1791113159_539_8534).
  Test-only options: --root DIR (stands in for C:/tmp), --today YYYY-MM-DD.
  A --today other than the real date is refused (exit 2) unless --root names
  a directory other than C:/tmp.

What one call does, in this order:
  1. Expiry pass over the holding area C:/tmp/_trash-qc-sub/. An entry is
     removed ONLY when all of these hold: it is a directory; its name matches
     trashed-<YYYY-MM-DD>--qc_sub_<id>--<HHMMSS>[-<n>]; it holds the admission
     sentinel `.trashed-by-qc` that this script wrote, parseable, recording
     `admitted: <YYYY-MM-DD>` and `window_days: <N>`; the sentinel date equals
     the name date; and more than N days have passed since admission. The
     window is read from each entry's own sentinel, never from a constant
     here, so shortening WINDOW_DAYS later cannot purge an entry admitted
     under the longer promise (rules/security.md § File Safety, Enforcement).
     A trashed-* name whose sentinel is missing, unparseable or disagrees is
     QUARANTINED: left in place and named in the summary, never purged. So
     is an entry that is a symlink or junction: nothing is ever written or
     deleted through a link, and a link found inside an expiring entry is
     removed as a link, never followed. Read-only files (Git objects, for
     instance) are removed too.
     Anything else in the holding area (another session's hand-moved
     directories, for instance) is untouched and not reported.
  2. If C:/tmp/qc_sub_<id> exists and is non-empty: write the sentinel into
     it, then move it to the holding area under its trashed- name. A name
     collision appends -2, -3, ... (never overwrites). An existing empty
     directory is kept as it is.
  3. Create C:/tmp/qc_sub_<id> if absent.

Exit codes:
  0  the directory is now present and empty (summary line on stdout)
  1  THIS directory could not be cleared: the sentinel write or the move
     failed (a file held open by another process is the usual cause), or the
     working directory or the sentinel path is a link, or the path is not a
     directory, or the directory cannot be listed. None of its files was
     deleted. A sentinel this call wrote
     there is removed again, or, if one was already there, its earlier
     content is written back; the FAILED line says if that removal or
     restoration itself failed.
     A fresh session ID can succeed, so qc retries ONCE with one
     (subagent-spec.md § Subagent Working Directory).
  2  bad arguments
  3  the environment, not this directory, is at fault: the holding area is a
     link, is not a directory, or cannot be created, or an unexpected error
     occurred outside this directory's own checks. A fresh session ID would
     fail the same way (for an unexpected error, most likely would), so qc
     does not retry. The working directory was not deleted.
  An exit 1 or 3 prints one `qc_sub_rotate: FAILED ...` line. Any other exit
  status (an interpreter that fails to start, for instance) has no such line.

The expiry pass never fails the call: an error there is reported in the
summary and the rotation continues. Nothing here deletes a file that did not
first sit in the holding area for its declared window.
"""
import ctypes
import datetime
import os
import pathlib
import re
import shutil
import stat
import sys
import tempfile

WINDOW_DAYS = 7
SENTINEL = ".trashed-by-qc"
HOLD_NAME = "_trash-qc-sub"
RMTREE_CALLBACK = "onexc" if sys.version_info >= (3, 12) else "onerror"
ID_RE = re.compile(r"^[0-9]+(?:_[0-9]+)+$")
ENTRY_RE = re.compile(r"^trashed-(\d{4}-\d{2}-\d{2})--qc_sub_[0-9_]+--\d{6}(?:-\d+)?$")


def parse_date(s):
    try:
        return datetime.date.fromisoformat(s)
    except ValueError:
        return None


def is_reparse_point(p):
    """Fallback for a Python without Path.is_junction (before 3.12): ANY
    reparse point counts as a link, not only a junction. The over-match is
    deliberate: at every call site a link means quarantine, rc 1, or removing
    the link alone (an error that leaves the entry in place if it is not a
    directory), never following it, so a wider match errs away from deletion."""
    try:
        st = os.lstat(p)
    except OSError:
        return False
    return bool(getattr(st, "st_file_attributes", 0)
                & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0))


def is_link(p):
    """True for a symlink or a Windows junction. Neither is ever followed:
    a link's target never entered the holding area, so nothing here may write
    or delete through one."""
    if p.is_symlink():
        return True
    is_junction = getattr(p, "is_junction", None)
    return is_junction() if is_junction is not None else is_reparse_point(p)


def read_sentinel(d):
    s = d / SENTINEL
    if is_link(s):
        return None
    try:
        text = s.read_text(encoding="utf-8")
    except (OSError, ValueError):  # ValueError covers UnicodeDecodeError
        return None
    got = {}
    for line in text.splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            got[k.strip()] = v.strip()
    adm = parse_date(got.get("admitted", ""))
    win = got.get("window_days", "")
    if adm is None or not re.fullmatch(r"[0-9]+", win):
        return None
    return adm, int(win)


def delete_read_only(path):
    """Delete one read-only file, empty folder or link (Windows; never follows).
    The attribute is not cleared first: all hard links of a file share it, and a
    local `git clone` hard-links its objects with the repository it came from."""
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    ptr, dword = ctypes.c_void_p, ctypes.c_uint32
    k32.CreateFileW.argtypes = [ctypes.c_wchar_p, dword, dword, ptr, dword, dword, ptr]
    k32.CreateFileW.restype = ptr
    k32.GetFinalPathNameByHandleW.argtypes = [ptr, ctypes.c_wchar_p, dword, dword]
    k32.SetFileInformationByHandle.argtypes = [ptr, ctypes.c_int, ptr, dword]
    k32.CloseHandle.argtypes = [ptr]
    # DELETE access, all sharing, OPEN_EXISTING, BACKUP_SEMANTICS | OPEN_REPARSE_POINT
    h = k32.CreateFileW(str(path), 0x00010000, 7, None, 3, 0x02200000, None)
    err = ctypes.get_last_error()
    if h != ptr(-1).value:
        # What was really opened: a folder on the way may have become a link meanwhile.
        real = ctypes.create_unicode_buffer(32768)
        k32.GetFinalPathNameByHandleW(h, real, len(real), 0)
        if os.path.normcase(real.value) != os.path.normcase("\\\\?\\" + os.path.abspath(path)):
            k32.CloseHandle(h)
            raise OSError("not deleted, reached through a link: %s" % path)
        # FileDispositionInfoEx: DELETE | POSIX_SEMANTICS | IGNORE_READONLY_ATTRIBUTE
        flags = dword(0x13)
        done = k32.SetFileInformationByHandle(h, 21, ctypes.byref(flags), ctypes.sizeof(flags))
        err = ctypes.get_last_error()
        k32.CloseHandle(h)
        if done:
            return
    raise OSError(None, ctypes.FormatError(err).strip(), str(path), err)


def retry_read_only(func, path, _exc):
    """Error callback of shutil.rmtree: tries again a deletion refused with "access
    denied" (WinError 5), as Windows does for read-only files; raises any other error."""
    if func not in (os.unlink, os.rmdir) or getattr(sys.exc_info()[1], "winerror", None) != 5:
        raise
    delete_read_only(path)


def unlink(path):
    try:
        path.unlink()
    except OSError as exc:
        retry_read_only(os.unlink, path, exc)


def expire(hold, today):
    purged, quarantined, errors = [], [], []
    if is_link(hold):
        errors.append("holding area %s is a link; expiry skipped" % hold)
        return purged, quarantined, errors
    if not hold.is_dir():
        return purged, quarantined, errors
    for e in sorted(hold.iterdir()):
        if not e.name.startswith("trashed-"):
            continue
        m = ENTRY_RE.match(e.name)
        name_date = parse_date(m.group(1)) if m else None
        linked = is_link(e)
        sent = read_sentinel(e) if (m and not linked and e.is_dir()) else None
        if m is None or name_date is None or linked or not e.is_dir() or sent is None or sent[0] != name_date:
            quarantined.append(e.name)
            continue
        admitted, window = sent
        if (today - admitted).days > window:
            # Sentinel LAST: if a file held open by another process stops the
            # removal part-way (WinError 32 has been observed on these dirs), the
            # remnant still carries its sentinel and the next pass retries it,
            # instead of becoming a sentinel-less remnant quarantined for good.
            # The same holds when the final rmdir fails: the sentinel is put back.
            try:
                for child in e.iterdir():
                    if child.name == SENTINEL:
                        continue
                    if child.is_symlink():
                        child.unlink()   # removes the link, never its target
                    elif is_link(child):
                        os.rmdir(child)  # a junction: rmdir removes only the link
                    elif child.is_dir():
                        shutil.rmtree(child, **{RMTREE_CALLBACK: retry_read_only})
                    else:
                        unlink(child)
                sentinel_text = (e / SENTINEL).read_text(encoding="utf-8")
                unlink(e / SENTINEL)
                try:
                    e.rmdir()
                except OSError:
                    (e / SENTINEL).write_text(sentinel_text, encoding="utf-8")
                    raise
                purged.append(e.name)
            except OSError as exc:
                errors.append("%s: %s" % (e.name, exc))
    return purged, quarantined, errors


def rotate(root, sid, today, now_hms):
    sub = root / ("qc_sub_" + sid)
    hold = root / HOLD_NAME
    if is_link(sub):
        print("qc_sub_rotate: FAILED, the working directory %s is a link; nothing was followed or deleted "
              "-- use a fresh session ID" % sub)
        return 1
    if is_link(hold):
        print("qc_sub_rotate: FAILED, the holding area %s is a link; nothing was followed or deleted "
              "-- a fresh session ID would fail the same way, do not retry" % hold)
        return 3
    try:
        hold.mkdir(parents=True, exist_ok=True)
    except OSError as exc:  # a FILE at the holding-area path raises FileExistsError here
        print("qc_sub_rotate: FAILED, the holding area %s cannot be used (%s); nothing was deleted "
              "-- a fresh session ID would fail the same way, do not retry" % (hold, exc))
        return 3
    try:
        purged, quarantined, errors = expire(hold, today)
    except Exception as exc:  # the expiry pass never fails the call
        purged, quarantined, errors = [], [], ["expiry pass: %s" % exc]
    moved = ""
    try:  # a fault in THIS directory is exit 1: a fresh session ID can still succeed
        nonempty = sub.is_dir() and any(sub.iterdir())
    except OSError as exc:
        print("qc_sub_rotate: FAILED, cannot list the working directory %s (%s); nothing was deleted "
              "-- use a fresh session ID" % (sub, exc))
        return 1
    if nonempty:
        if is_link(sub / SENTINEL):
            print("qc_sub_rotate: FAILED, %s is a link; nothing was written through it -- use a fresh session ID"
                  % (sub / SENTINEL))
            return 1
        base = "trashed-%s--qc_sub_%s--%s" % (today.isoformat(), sid, now_hms)
        dest, n = hold / base, 1
        while dest.exists():
            n += 1
            dest = hold / ("%s-%d" % (base, n))
        sentinel = sub / SENTINEL
        prior, touched = None, False
        try:
            if sentinel.exists():
                prior = sentinel.read_bytes()
            touched = True  # set before the write: a write that fails part-way still leaves a file
            sentinel.write_text(
                "admitted: %s\nwindow_days: %d\nsource: qc_sub_%s\n" % (today.isoformat(), WINDOW_DAYS, sid),
                encoding="utf-8")
            # os.rename, never shutil.move: on a failed rename shutil.move falls
            # back to copy-then-rmtree, which half-deletes the source when a
            # file in it is held open -- the very case exit 1 is for.
            os.rename(sub, dest)
        except OSError as exc:
            # Leave the abandoned directory as it was found: a sentinel left
            # behind would claim an admission that never happened.
            undo = "nothing was written"
            if touched:
                try:
                    if prior is None:
                        sentinel.unlink(missing_ok=True)
                        undo = "no sentinel was left behind"
                    else:
                        sentinel.write_bytes(prior)
                        undo = "the sentinel file it found there was restored"
                except OSError as undo_exc:
                    undo = ("the sentinel it wrote could NOT be removed (%s)" % undo_exc if prior is None else
                            "the sentinel file it found there could NOT be restored and may be damaged (%s)" % undo_exc)
            print("qc_sub_rotate: FAILED to move %s (%s); none of its files was deleted, %s "
                  "-- use a fresh session ID" % (sub, exc, undo))
            return 1
        moved = dest.name
    elif sub.exists() and not sub.is_dir():
        print("qc_sub_rotate: FAILED, %s exists and is not a directory -- use a fresh session ID" % sub)
        return 1
    sub.mkdir(parents=True, exist_ok=True)
    print("qc_sub_rotate: dir=%s moved=%s purged=%d quarantined=%d%s%s" % (
        sub.as_posix(), moved or "none", len(purged), len(quarantined),
        (" (" + ", ".join(quarantined) + ")") if quarantined else "",
        (" expiry-errors=" + "; ".join(errors)) if errors else ""))
    return 0


def selftest():
    fails = []

    def check(name, cond):
        if not cond:
            fails.append(name)

    with tempfile.TemporaryDirectory() as t:
        root = pathlib.Path(t)
        hold = root / HOLD_NAME
        hold.mkdir()
        today = datetime.date(2026, 10, 20)

        def entry(name, sentinel):
            d = hold / name
            d.mkdir()
            (d / "x.txt").write_text("x", encoding="utf-8")
            if sentinel is not None:
                (d / SENTINEL).write_text(sentinel, encoding="utf-8")
            return d

        old = entry("trashed-2026-10-01--qc_sub_1_2_3--010101", "admitted: 2026-10-01\nwindow_days: 7\n")
        edge = entry("trashed-2026-10-13--qc_sub_1_2_3--010101", "admitted: 2026-10-13\nwindow_days: 7\n")
        longwin = entry("trashed-2026-10-01--qc_sub_1_2_4--010101", "admitted: 2026-10-01\nwindow_days: 30\n")
        nosent = entry("trashed-2026-10-01--qc_sub_1_2_5--010101", None)
        mismatch = entry("trashed-2026-10-01--qc_sub_1_2_6--010101", "admitted: 2026-10-15\nwindow_days: 7\n")
        badname = entry("trashed-2026-10-01--qc_sub_1_2_7", "admitted: 2026-10-01\nwindow_days: 7\n")
        foreign = entry("qc_sub_9_9_9", None)

        sid = "5_6_7"
        sub = root / ("qc_sub_" + sid)
        sub.mkdir()
        (sub / "packet.md").write_text("p", encoding="utf-8")
        rc = rotate(root, sid, today, "120000")
        check("rc0", rc == 0)
        check("expired entry purged", not old.exists())
        check("entry at exactly the window kept", edge.exists())
        check("entry's own longer window honoured", longwin.exists())
        check("no-sentinel entry quarantined, kept", nosent.exists())
        check("date-mismatch entry quarantined, kept", mismatch.exists())
        check("bad-name entry quarantined, kept", badname.exists())
        check("foreign entry untouched", foreign.exists())
        moved = hold / ("trashed-2026-10-20--qc_sub_%s--120000" % sid)
        check("dir moved under its trashed- name", (moved / "packet.md").exists())
        check("moved dir carries a parseable sentinel", read_sentinel(moved) == (today, WINDOW_DAYS))
        check("dir recreated empty", sub.is_dir() and not any(sub.iterdir()))

        (sub / "packet.md").write_text("p2", encoding="utf-8")
        rc = rotate(root, sid, today, "120000")
        check("collision rc0", rc == 0)
        check("collision gets -2, first move intact",
              (hold / ("trashed-2026-10-20--qc_sub_%s--120000-2" % sid) / "packet.md").exists()
              and (moved / "packet.md").read_text(encoding="utf-8") == "p")

        rc = rotate(root, sid, today, "130000")
        check("empty dir is not moved", not (hold / ("trashed-2026-10-20--qc_sub_%s--130000" % sid)).exists() and rc == 0)

        sid2 = "8_8_8"
        (root / ("qc_sub_" + sid2)).write_text("not a dir", encoding="utf-8")
        check("non-directory at the path -> rc1, left in place",
              rotate(root, sid2, today, "140000") == 1 and (root / ("qc_sub_" + sid2)).is_file())

        rc = rotate(root, "3_3_3", datetime.date(2026, 11, 30), "150000")
        check("later pass purges what has now aged out", rc == 0 and not edge.exists() and not longwin.exists())
        check("quarantined entries still never purged", nosent.exists() and mismatch.exists() and badname.exists())

        held = entry("trashed-2026-10-02--qc_sub_4_4_4--010101", "admitted: 2026-10-02\nwindow_days: 7\n")
        if sys.platform == "win32":  # an open handle blocks deletion only on Windows
            fh = open(held / "x.txt", "rb")
            try:
                rotate(root, "3_3_3", datetime.date(2026, 11, 30), "160000")
                check("blocked purge keeps its sentinel for the next pass",
                      held.exists() and read_sentinel(held) == (datetime.date(2026, 10, 2), 7))
            finally:
                fh.close()
        rotate(root, "3_3_3", datetime.date(2026, 11, 30), "170000")
        check("the retried pass purges it once unblocked", not held.exists())

        if sys.platform == "win32":
            sid3 = "6_6_6"
            busy = root / ("qc_sub_" + sid3)
            busy.mkdir()
            (busy / "gpt_out.txt").write_text("partial", encoding="utf-8")
            fh = open(busy / "gpt_out.txt", "rb")
            try:
                rc = rotate(root, sid3, today, "180000")
            finally:
                fh.close()
            check("held-open file -> rc1, source intact, nothing admitted",
                  rc == 1 and (busy / "gpt_out.txt").read_text(encoding="utf-8") == "partial"
                  and not list(hold.glob("trashed-*--qc_sub_%s--*" % sid3)))
            check("failed move leaves no sentinel in the abandoned directory",
                  not (busy / SENTINEL).exists())

            sid5 = "6_6_7"
            busy2 = root / ("qc_sub_" + sid5)
            busy2.mkdir()
            (busy2 / SENTINEL).write_text("old", encoding="utf-8")
            (busy2 / "gpt_out.txt").write_text("partial", encoding="utf-8")
            fh = open(busy2 / "gpt_out.txt", "rb")
            try:
                rc = rotate(root, sid5, today, "181000")
            finally:
                fh.close()
            check("failed move puts back a sentinel file that was already there",
                  rc == 1 and (busy2 / SENTINEL).exists()
                  and (busy2 / SENTINEL).read_text(encoding="utf-8") == "old")

        late = datetime.date(2026, 12, 31)
        bad_utf8 = entry("trashed-2026-10-03--qc_sub_7_7_1--010101", None)
        (bad_utf8 / SENTINEL).write_bytes(b"admitted: 2026-10-03\nwindow_days: 7\n\xff\xfe\n")
        bad_win = entry("trashed-2026-10-03--qc_sub_7_7_2--010101", "admitted: 2026-10-03\nwindow_days: ²\n")
        try:
            q = expire(hold, late)[1]
            ok = bad_utf8.name in q and bad_win.name in q
        except Exception:
            ok = False
        check("undecodable or non-ASCII-digit sentinel -> quarantined by the expiry pass itself", ok)
        rc = rotate(root, "3_3_3", late, "190000")
        check("... and rotation still rc0 with both kept", rc == 0 and bad_utf8.exists() and bad_win.exists())

        if sys.platform == "win32":  # the attribute blocks deletion only on Windows
            ro = entry("trashed-2026-10-03--qc_sub_7_7_8--010101", "admitted: 2026-10-03\nwindow_days: 7\n")
            (ro / "d").mkdir()
            shared = root / "shared.txt"
            shared.write_text("s", encoding="utf-8")
            os.link(shared, ro / "d" / "hard")
            (ro / "d" / "own.txt").write_text("o", encoding="utf-8")
            for p in (ro / "x.txt", ro / "d" / "own.txt", shared, ro / "d", ro / SENTINEL):
                os.chmod(p, stat.S_IREAD)
            fh = open(ro / "d" / "own.txt", "rb")
            try:
                rotate(root, "3_3_3", late, "191000")
                check("read-only file held open -> entry and sentinel kept for the next pass",
                      (ro / "d" / "own.txt").exists() and read_sentinel(ro) == (datetime.date(2026, 10, 3), 7))
                refused = None
                try:
                    delete_read_only(ro / "d" / "own.txt")
                except OSError as exc:
                    refused = exc
                check("a deletion that Windows refuses is raised, with its file name",
                      isinstance(refused, OSError) and str(refused.filename).endswith("own.txt"))
            finally:
                fh.close()
            rotate(root, "3_3_3", late, "192000")
            check("expired entry with read-only files, folder and sentinel purged", not ro.exists())
            check("a hard link elsewhere keeps its content and its read-only attribute",
                  shared.read_text(encoding="utf-8") == "s"
                  and os.lstat(shared).st_file_attributes & stat.FILE_ATTRIBUTE_READONLY)
            os.chmod(shared, stat.S_IWRITE)

        rmfail = entry("trashed-2026-10-03--qc_sub_7_7_3--010101", "admitted: 2026-10-03\nwindow_days: 7\n")
        real_rmdir = pathlib.Path.rmdir

        def failing_rmdir(self):
            if self.name == rmfail.name:
                raise OSError("injected rmdir failure")
            return real_rmdir(self)

        pathlib.Path.rmdir = failing_rmdir
        try:
            rotate(root, "3_3_3", late, "200000")
        finally:
            pathlib.Path.rmdir = real_rmdir
        check("failed final rmdir puts the sentinel back for the next pass",
              rmfail.exists() and read_sentinel(rmfail) == (datetime.date(2026, 10, 3), 7))
        rotate(root, "3_3_3", late, "210000")
        check("the retried pass purges it", not rmfail.exists())

        if sys.platform == "win32":
            import _winapi
            outside = root / "outside"
            outside.mkdir()
            (outside / "valuable.txt").write_text("v", encoding="utf-8")
            (outside / SENTINEL).write_text("admitted: 2026-10-03\nwindow_days: 7\n", encoding="utf-8")
            junc = hold / "trashed-2026-10-03--qc_sub_7_7_4--010101"
            _winapi.CreateJunction(str(outside), str(junc))
            rc = rotate(root, "3_3_3", late, "220000")
            check("aged junction entry is quarantined, its target untouched",
                  rc == 0 and junc.exists() and (outside / "valuable.txt").exists()
                  and (outside / SENTINEL).exists())
            through = ""
            try:
                delete_read_only(junc / "valuable.txt")
            except OSError as exc:
                through = str(exc)
            check("nothing is deleted through a folder that is a link",
                  "through a link" in through and (outside / "valuable.txt").exists())
            os.rmdir(junc)

            # An aged junction entry on a Python without Path.is_junction (before
            # 3.12), so the reparse-point fallback is exercised and not dead code
            # here. Its own target, so a failure cannot damage the legs below.
            outside2 = root / "outside2"
            outside2.mkdir()
            (outside2 / "valuable.txt").write_text("v", encoding="utf-8")
            (outside2 / SENTINEL).write_text("admitted: 2026-10-03\nwindow_days: 7\n", encoding="utf-8")
            junc2 = hold / "trashed-2026-10-03--qc_sub_7_7_7--010101"
            _winapi.CreateJunction(str(outside2), str(junc2))
            had = "is_junction" in vars(pathlib.Path)
            saved = vars(pathlib.Path).get("is_junction")
            pathlib.Path.is_junction = None
            try:
                fb_link = is_link(junc2)
                rc = rotate(root, "3_3_3", late, "221000")
            finally:
                if had:
                    pathlib.Path.is_junction = saved
                else:
                    del pathlib.Path.is_junction
            check("without Path.is_junction an aged junction entry is still quarantined, its target untouched",
                  fb_link and rc == 0 and os.path.lexists(junc2)
                  and (outside2 / "valuable.txt").exists() and (outside2 / SENTINEL).exists())
            check("the reparse-point fallback does not call a plain directory a link",
                  not is_reparse_point(outside2))
            if os.path.lexists(junc2):  # gone only if the leg above failed; report, do not crash
                os.rmdir(junc2)

            inner = entry("trashed-2026-10-03--qc_sub_7_7_5--010101", "admitted: 2026-10-03\nwindow_days: 7\n")
            _winapi.CreateJunction(str(outside), str(inner / "link"))
            rotate(root, "3_3_3", late, "230000")
            check("junction inside an expiring entry is removed as a link, target untouched",
                  not inner.exists() and (outside / "valuable.txt").exists())

            sid4 = "7_7_6"
            _winapi.CreateJunction(str(outside), str(root / ("qc_sub_" + sid4)))
            (outside / SENTINEL).unlink()
            rc = rotate(root, sid4, today, "235900")
            check("linked working directory -> rc1, no sentinel written through it, nothing moved",
                  rc == 1 and not (outside / SENTINEL).exists() and (root / ("qc_sub_" + sid4)).exists()
                  and not list(hold.glob("trashed-*--qc_sub_%s--*" % sid4)))
            os.rmdir(root / ("qc_sub_" + sid4))

        check("--today without a test root is refused",
              main(["--today", "2099-01-01", "1_2_3"]) == 2)

        # Environmental faults: a fresh session ID would fail the same way, so
        # these must exit 3 (no retry), never 1 and never a traceback. A fresh
        # root inside the same scratch directory, so no second one is created.
        root = root / "envroot"
        root.mkdir()
        (root / HOLD_NAME).write_text("not a dir", encoding="utf-8")
        sub = root / "qc_sub_1_1_1"
        sub.mkdir()
        (sub / "packet.md").write_text("p", encoding="utf-8")
        try:  # rotate, not main: main's catch-all would mask a missing guard here
            rc = rotate(root, "1_1_1", datetime.date(2026, 10, 20), "120000")
        except Exception:
            rc = None
        check("holding area that is a file -> rc3, both left as they were",
              rc == 3 and (root / HOLD_NAME).read_text(encoding="utf-8") == "not a dir"
              and (sub / "packet.md").read_text(encoding="utf-8") == "p" and not (sub / SENTINEL).exists())

        g = globals()
        real_rotate = g["rotate"]

        def boom(*a):
            raise RuntimeError("injected")

        g["rotate"] = boom
        try:
            rc = main(["--root", str(root), "1_1_1"])
        except Exception:
            rc = None
        finally:
            g["rotate"] = real_rotate
        check("unexpected error -> rc3, not a traceback", rc == 3)

        if sys.platform == "win32":
            import _winapi
            (root / HOLD_NAME).unlink()
            elsewhere = root / "elsewhere"
            elsewhere.mkdir()
            _winapi.CreateJunction(str(elsewhere), str(root / HOLD_NAME))
            rc = rotate(root, "1_1_1", datetime.date(2026, 10, 20), "120000")
            check("holding area that is a link -> rc3, nothing moved through it",
                  rc == 3 and (sub / "packet.md").exists() and not any(elsewhere.iterdir()))
            os.rmdir(root / HOLD_NAME)

        # A failed move whose rollback ALSO fails must say which rollback
        # failed: removing a sentinel it wrote, or restoring one it found.
        import contextlib
        import io
        roll = root / "rollroot"
        roll.mkdir()
        real_rename, real_unlink, real_wb = os.rename, pathlib.Path.unlink, pathlib.Path.write_bytes

        def no_rename(*a):
            raise OSError("injected rename failure")

        def no_sentinel_unlink(self, *a, **k):
            if self.name == SENTINEL:
                raise OSError("injected unlink failure")
            return real_unlink(self, *a, **k)

        def no_write_bytes(self, *a, **k):
            raise OSError("injected restore failure")

        for sid6, prior_text, want in (("2_2_1", None, "could NOT be removed"),
                                       ("2_2_2", "old", "could NOT be restored")):
            d = roll / ("qc_sub_" + sid6)
            d.mkdir()
            (d / "packet.md").write_text("p", encoding="utf-8")
            if prior_text is not None:
                (d / SENTINEL).write_text(prior_text, encoding="utf-8")
            out = io.StringIO()
            os.rename = no_rename
            pathlib.Path.unlink = no_sentinel_unlink
            pathlib.Path.write_bytes = no_write_bytes
            try:
                with contextlib.redirect_stdout(out):
                    rc = rotate(roll, sid6, datetime.date(2026, 10, 20), "120000")
            finally:
                os.rename, pathlib.Path.unlink, pathlib.Path.write_bytes = real_rename, real_unlink, real_wb
            check("failed rollback is named (%s)" % want,
                  rc == 1 and want in out.getvalue() and (d / "packet.md").exists())

        # A fault confined to THIS directory is exit 1, not exit 3: a fresh
        # session ID in the same environment must still succeed.
        real_iterdir = pathlib.Path.iterdir

        def deny_listing(self):
            if self.name == "qc_sub_2_2_3":
                raise PermissionError(13, "injected listing failure")
            return real_iterdir(self)

        (roll / "qc_sub_2_2_3").mkdir()
        pathlib.Path.iterdir = deny_listing
        rc_this = rc_fresh = None
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                rc_this = rotate(roll, "2_2_3", datetime.date(2026, 10, 20), "120000")
                rc_fresh = rotate(roll, "2_2_4", datetime.date(2026, 10, 20), "120000")
        except Exception:
            pass  # an escaping error is itself the failure this leg reports
        finally:
            pathlib.Path.iterdir = real_iterdir
        check("unlistable working directory -> rc1, a fresh ID still rc0", rc_this == 1 and rc_fresh == 0)

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc_bad = main(["--bogus"])
    check("unknown option -> rc2 and the usage is printed", rc_bad == 2 and buf.getvalue().startswith("Usage:"))

    print("qc_sub_rotate selftest: %d legs failed%s" % (len(fails), (": " + "; ".join(fails)) if fails else ""))
    return 1 if fails else 0


def main(argv):
    if argv == ["--selftest"]:
        return selftest()
    root = pathlib.Path("C:/tmp")
    # Read once: a second read straddling local midnight would differ from the
    # first and turn a plain call into a refused clock override (exit 2).
    real_today = datetime.date.today()
    today = real_today
    args = list(argv)
    try:
        while args and args[0].startswith("--"):
            opt = args.pop(0)
            if opt == "--root":
                root = pathlib.Path(args.pop(0))
            elif opt == "--today":
                today = datetime.date.fromisoformat(args.pop(0))
            else:
                raise ValueError(opt)
    except (IndexError, ValueError):
        paras = __doc__.split("\n\n")
        u = next(i for i, p in enumerate(paras) if p.startswith("Usage:"))
        print("\n\n".join(paras[u:u + 2]))
        return 2
    if today != real_today and (
            os.path.normcase(os.path.realpath(root)) == os.path.normcase(os.path.realpath("C:/tmp"))):
        # A clock override against the production holding area would purge
        # entries whose real window has not elapsed.
        print("qc_sub_rotate: --today needs --root pointing at a test root, not C:/tmp")
        return 2
    if len(args) != 1 or not ID_RE.match(args[0]):
        print("qc_sub_rotate: expected one session ID of digits and underscores, got %r" % (args,))
        return 2
    try:
        return rotate(root, args[0], today, datetime.datetime.now().strftime("%H%M%S"))
    except Exception as exc:  # an uncaught traceback would exit 1 and read as "retry with a fresh ID"
        print("qc_sub_rotate: FAILED, unexpected error (%s: %s); the working directory was not deleted "
              "-- a fresh session ID would likely fail the same way, do not retry" % (type(exc).__name__, exc))
        return 3


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
