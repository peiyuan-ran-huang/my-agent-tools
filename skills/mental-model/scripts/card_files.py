"""card_files.py: run folder, card location, link check and fingerprint for mental-model (stdlib only).

python -I card_files.py start                                    new run folder; prints the run id
python -I card_files.py links [--inside DIR] [PATH ...]          link check; exit 1 if a link must be left out
python -I card_files.py place --target T --object NAME --run ID [--focus F] [--dir D]
                                                                 project, card directory, existing card, file name
python -I card_files.py print --root R --list L --out M          fingerprint of the paths in L; exit 1 if one fails
python -I card_files.py compare --root R --old M ... --new M ... classify each path (of several, the last holds)
python -I card_files.py lists --old A --new B                    paths added, gone, still marked unread
python -I card_files.py add|remove --list L PATH ...             edit a path list by whole lines

It never opens a file through a link that leads off the C drive, and runs no other program.
Only `start`, `print` (its --out), `add` and `remove` write.
"""
import argparse
import hashlib
import os
import re
import stat
import sys
import time
from pathlib import Path

RUNS = "C:/tmp/mental-model"
COOKIE = b"!<symlink>"
SECRET = re.compile(r"^\.env|\.(pem|key|pfx|p12)$|credential|password|token|cookie|secret|^id_", re.I)


def is_url(text):
    return text.startswith(("http://", "https://"))


def clean(text):
    """Forward slashes, C:/ for /c/, no trailing separator; the drive root keeps its own."""
    out = text.replace("\\", "/")
    if out.startswith("//?/") and not out.upper().startswith("//?/UNC"):
        out = out[4:]
    if re.match(r"^/[a-zA-Z](/|$)", out):
        out = out[1].upper() + ":" + (out[2:] or "/")
    while True:
        cut = re.sub(r"(?<=.)(/\.|/)$", "", out)
        if cut == out:
            break
        out = cut
    if re.match(r"^[a-zA-Z]:$", out):
        out += "/"
    if re.match(r"^[a-zA-Z]:", out):
        out = out[0].upper() + out[1:]
    return out


def on_c(path):
    return path.startswith("C:/")


def normalize(target):
    parts = [p.strip() for p in target.split(" | ")]
    parts = [p if is_url(p) else clean(p) for p in parts if p]
    return " | ".join(sorted(parts, key=str.lower))


def same_target(one, two):
    def key(target):
        return sorted(p if is_url(p) else p.lower() for p in normalize(target).split(" | "))
    return key(one) == key(two)


def link_target(path):
    """None if path is no link; else its target, '' when that cannot be told."""
    try:
        info = os.lstat(path)
    except (FileNotFoundError, NotADirectoryError):
        return None
    except OSError:
        return ""
    if info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT and info.st_reparse_tag & 0x20000000:
        try:
            return os.readlink(path)
        except (OSError, ValueError):  # ValueError: a link of WSL
            return ""
    if info.st_file_attributes & stat.FILE_ATTRIBUTE_SYSTEM and stat.S_ISREG(info.st_mode):
        if SECRET.search(os.path.basename(path)):
            return ""  # never opened, not even for this test
        try:
            with open(path, "rb") as handle:
                if handle.read(len(COOKIE)) == COOKIE:
                    return ""
        except OSError:
            return ""
    return None


def check(path, found=None, depth=0):
    """Walk from the drive root down, so that nothing behind an unchecked link is touched.

    Returns (reason or None, links found); a reason means: leave the path out.
    """
    found = [] if found is None else found
    path = clean(path)
    if not on_c(path):
        return "not an absolute path on C:", found
    if ".." in path.split("/"):
        return "contains '..'", found
    if depth > 8:
        return "too many links", found
    here = "C:"
    rest = path[3:].split("/") if len(path) > 3 else []
    for number, name in enumerate(rest):
        here += "/" + name
        target = link_target(here)
        if target is None:
            continue
        found.append("%s -> %s" % (here, target or "(unknown)"))
        goal = clean(target)
        if not on_c(goal):
            return "link without an absolute target on C:", found
        return check("/".join([goal.rstrip("/")] + rest[number + 1:]), found, depth + 1)
    return None, found


def cmd_start(_):
    os.makedirs(RUNS, exist_ok=True)
    base = time.strftime("%Y%m%d-%H%M%S")
    number = 1
    while True:
        run = base if number == 1 else "%s-%d" % (base, number)
        try:
            os.mkdir(RUNS + "/" + run)
        except FileExistsError:
            number += 1
            continue
        print(run)
        return 0


def cmd_links(args):
    out = 0
    inside = [p for given in args.inside for p in given.split(" | ") if not is_url(p)]
    for path in [p for given in args.paths for p in given.split(" | ") if not is_url(p)] + inside:
        reason, found = check(path)
        for line in found:
            print("LINK " + line)
        print("%s %s%s" % ("LEAVE OUT" if reason else "ok", clean(path), "  (%s)" % reason if reason else ""))
        out += bool(reason)
    todo = [clean(p) for p in inside if not check(p)[0] and not os.path.isfile(clean(p))]
    while todo:
        folder = todo.pop()
        try:
            entries = sorted(os.scandir(folder), key=lambda entry: entry.name)
        except OSError as err:
            print("CANNOT LIST %s  (%s)" % (folder, err.strerror))
            out += 1
            continue
        for entry in entries:
            path = folder.rstrip("/") + "/" + entry.name
            if link_target(path) is not None:
                reason, found = check(path)
                own = "%s -> %s" % (path, link_target(path) or "(unknown)")  # found[0] would name an outer link
                print("%s %s%s" % ("LEAVE OUT" if reason else "ok to follow", own, "  (%s)" % reason if reason else ""))
                out += bool(reason)
            elif entry.is_dir(follow_symlinks=False):
                todo.append(path)
    return 1 if out else 0


def slug(text, run):
    text = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:64].strip("-")
    return text or "card-" + run


def frontmatter(path):
    try:
        lines = Path(path).read_text(encoding="utf-8-sig").splitlines()
    except (OSError, UnicodeDecodeError):
        return {}
    if not lines or lines[0] != "---":
        return {}
    keys = {}
    for line in lines[1:]:
        if line == "---":
            break
        hit = re.match(r"^([a-z-]+):\s*(.*)$", line)
        if hit:
            keys[hit.group(1)] = hit.group(2).strip()
    return keys if "mental-model-card" in keys else {}


def plain(value):
    value = value.strip()
    return value[1:-1] if len(value) > 1 and value[0] == value[-1] == '"' else value


def cmd_place(args):
    target = normalize(args.target)
    files = [p for p in target.split(" | ") if not is_url(p)]
    for path in files:
        reason, _ = check(path)
        if reason:
            print("STOP: %s (%s)" % (path, reason))
            return 1
    home = clean(os.path.expanduser("~"))
    project = None
    if files:
        top = clean(os.path.commonpath(files)) if len(files) > 1 else files[0]
        folder = top if os.path.isdir(top) else clean(os.path.dirname(top))
        while True:
            if folder.lower() != home.lower() and any(not check(mark)[0] and os.path.exists(mark) for mark in (folder.rstrip("/") + "/" + n for n in ("CLAUDE.md", "AGENTS.md", ".git"))):
                project = folder
                break
            above = clean(os.path.dirname(folder))
            if above == folder:
                break
            folder = above
    inside = any((p + "/").lower().startswith((home + "/.claude/").lower()) for p in files)
    default = home + "/mental-models"
    where = clean(args.dir) if args.dir else default if inside or not project else project.rstrip("/") + "/docs/mental-models"
    print("target: " + target)
    print("project: " + (project or "none"))
    reason, _ = check(where)
    if reason:
        print("STOP: %s (%s)" % (where, reason))
        return 1
    print("card-dir: " + where + ("  (target inside ~/.claude)" if inside and not args.dir else ""))
    cards = {}
    if os.path.isdir(where):
        for entry in sorted(os.scandir(where), key=lambda item: item.name):
            if entry.name.lower().endswith(".md"):
                cards[entry.name.lower()] = (entry.name, {} if check(where + "/" + entry.name)[0] else frontmatter(entry.path))
    for name, keys in cards.values():
        focus = keys.get("focus", "none")
        focus = "" if focus == "none" else plain(focus)  # a focus that reads none stands in quotes
        if keys and same_target(plain(keys.get("target", "")), target) and focus.lower() == (args.focus or "").lower():
            print("existing card: %s/%s" % (where, name))
            return 0
    print("existing card: none")
    tail = "--" + slug(args.focus, args.run) if args.focus else ""
    stem = args.object
    above = os.path.dirname(files[0]) if files else ""
    while (slug(stem, args.run) + tail + ".md").lower() in cards:
        name = os.path.basename(above)
        if not name:
            print("STOP: the name %s is taken by another card; choose another --object" % (slug(stem, args.run) + tail))
            return 1
        stem = name + "-" + stem
        above = os.path.dirname(above)
    print("new card: %s/%s%s.md" % (where, slug(stem, args.run), tail))
    return 0


def read_list(path):
    lines = Path(path).read_text(encoding="utf-8-sig").split("\n")  # splitlines would cut a name at U+2028
    return [line for line in lines if line.strip()]


def write_list(path, lines):
    Path(path).write_text("".join(line + "\n" for line in lines), encoding="utf-8", newline="\n")


def cmd_print(args):
    rows, bad = [], []
    for item in read_list(args.list):
        if is_url(item):
            rows.append((item, "-", time.strftime("%Y-%m-%d"), "-"))
            continue
        full = clean(item) if re.match(r"^(/|[A-Za-z]:)", item) else clean(args.root).rstrip("/") + "/" + item
        reason, _ = check(full)
        try:
            if reason:
                raise OSError(0, reason)
            info = os.stat(full)
            digest = hashlib.sha256()
            with open(full, "rb") as handle:
                for block in iter(lambda: handle.read(1 << 20), b""):
                    digest.update(block)
            stamp = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(info.st_mtime))
            rows.append((item, str(info.st_size), stamp, digest.hexdigest()[:16]))
        except OSError as err:
            rows.append((item, "", "", ""))
            bad.append("BAD %s  (%s)" % (item, err.strerror))
    os.makedirs(os.path.dirname(clean(args.out)), exist_ok=True)
    write_list(args.out, ["# path\tbytes\tmtime\tsha256_16"] + ["\t".join(row) for row in rows])
    for line in bad:
        print(line)
    print("%d paths, %d failed -> %s" % (len(rows), len(bad), clean(args.out)))
    return 1 if bad else 0


def manifest(names):
    rows = {}
    for name in names:
        for line in read_list(name):
            if not line.startswith("# path\t"):
                cells = line.split("\t")
                rows[cells[0]] = cells + [""] * (4 - len(cells))
    return rows


def show(groups):
    for name, items in groups.items():
        print("%s: %d" % (name, len(items)))
        if name != "unchanged":
            for item in items:
                print("  " + item)


def cmd_compare(args):
    old, new = manifest(args.old), manifest(args.new)
    groups = {k: [] for k in ("unchanged", "changed", "removed", "unreadable", "unverifiable", "only in new", "not in new")}
    for path, row in old.items():
        now = new.get(path)
        full = clean(path) if re.match(r"^(/|[A-Za-z]:)", path) else clean(args.root).rstrip("/") + "/" + path
        if row[1] == "-":
            kind = "unverifiable"
        elif check(full)[0]:
            kind = "unreadable"
        elif not os.path.lexists(full):
            kind = "removed"
        elif now is None:
            kind = "not in new"
        elif not now[3]:
            kind = "unreadable"
        else:
            kind = "unchanged" if now[3] == row[3] else "changed"
        groups[kind].append(path)
    groups["only in new"] = [path for path in new if path not in old]
    show(groups)
    return 0 if len(groups["unchanged"]) == len(old) == len(new) else 1


def cmd_lists(args):
    old = {line.split("\t")[0]: "\tunread" in line for line in read_list(args.old)}
    new = [line.split("\t")[0] for line in read_list(args.new)]
    there = set(new)
    groups = {"new": [p for p in new if p not in old], "gone": [p + ("  (was marked unread)" if old[p] else "") for p in old if p not in there],
              "still marked unread": [p for p in new if old.get(p)]}
    show(groups)
    return 1 if any(groups.values()) else 0


def cmd_edit(args):
    lines = read_list(args.list) if os.path.exists(args.list) else []
    if args.command == "add":
        lines += [p for p in dict.fromkeys(args.paths) if p not in lines]
    else:
        missing = [p for p in args.paths if p not in lines]
        for path in missing:
            print("NOT IN LIST " + path)
        lines = [line for line in lines if line not in args.paths]
    write_list(args.list, lines)
    print("%d paths in %s" % (len(lines), clean(args.list)))
    return 1 if args.command == "remove" and missing else 0


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    subs = parser.add_subparsers(dest="command", required=True)
    subs.add_parser("start").set_defaults(run_it=cmd_start)
    sub = subs.add_parser("links")
    sub.add_argument("paths", nargs="*")
    sub.add_argument("--inside", action="append", default=[])
    sub.set_defaults(run_it=cmd_links)
    sub = subs.add_parser("place")
    for name in ("--target", "--object", "--run"):
        sub.add_argument(name, required=True)
    sub.add_argument("--focus")
    sub.add_argument("--dir")
    sub.set_defaults(run_it=cmd_place)
    sub = subs.add_parser("print")
    for name in ("--root", "--list", "--out"):
        sub.add_argument(name, required=True)
    sub.set_defaults(run_it=cmd_print)
    sub = subs.add_parser("compare")
    sub.add_argument("--root", required=True)
    sub.add_argument("--old", nargs="+", required=True)
    sub.add_argument("--new", nargs="+", required=True)
    sub.set_defaults(run_it=cmd_compare)
    sub = subs.add_parser("lists")
    sub.add_argument("--old", required=True)
    sub.add_argument("--new", required=True)
    sub.set_defaults(run_it=cmd_lists)
    for name in ("add", "remove"):
        sub = subs.add_parser(name)
        sub.add_argument("--list", required=True)
        sub.add_argument("paths", nargs="+")
        sub.set_defaults(run_it=cmd_edit)
    args = parser.parse_args()
    if args.command == "links" and not args.paths and not args.inside:
        parser.error("links needs a path")
    files = [RUNS] if args.command == "start" else []
    for key in ("list", "out", "old", "new"):
        given = getattr(args, key, None) or []
        files += [given] if isinstance(given, str) else given
    for name in files:
        reason, _ = check(name)
        if reason:
            print("STOP: %s (%s)" % (name, reason))
            return 1
    try:
        return args.run_it(args)
    except (OSError, UnicodeDecodeError) as err:
        print("STOP: %s" % err)
        return 1


if __name__ == "__main__":
    sys.exit(main())
