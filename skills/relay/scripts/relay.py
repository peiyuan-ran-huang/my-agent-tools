"""relay.py: the state files of /relay (stdlib only).  python -I relay.py <command> --root <project root> ...

look                             is there a relay? type, progress, tasks in progress
init --type T                    .relay/ with config.json (preset or empty custom one), contract.md, log.md
archive --to T                   moves the present phase to .relay/archive/, marks the transition in log.md
tasks --file F                   takes over a task list (JSON: list of tasks, or the whole object); --add keeps the old ones
status                           progress, drift between tasks.json and log.md, end of the log, contract
next                             the task in progress, or the next pending one, with a note if it depends on unfinished ones
start|done|block|unblock ID      changes a task's state; done also logs it and keeps a snapshot of contract.md,
                                 an empty one if there is no contract
reopen ID [--reason R]           done -> in_progress, restores the latest contract snapshot, logs it; what
                                 contract.md held before is kept as contract_history/replaced-<time>.md;
                                 latest snapshot empty: restores nothing
amend --reason R                 snapshot of contract.md, log entry
log --kind K --file F            Channel B entry; first line of F = summary, rest = details

Every change of tasks.json is checked before, written in one step and read back; the copy before it stays as
tasks.json.bak. On any error nothing further is written and the exit code is 1.
"""
import argparse
import json
import os
import re
import shutil
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

KINDS = ("note", "phase", "backlog", "amend", "wnf")
STATES = ("pending", "in_progress", "done", "blocked")
TYPES = ("paper", "revision", "analysis", "proposal", "code", "custom")
MAX_TASKS, MAX_LOG, KEEP_LOG = 50, 500, 200
CHANNEL_A = re.compile(r"^### .* -- \[([^\]]+)\] (completed|reopened):")
CHANNEL_B = re.compile(r"^### .* -- \{[a-z]+\}")
PHASE = "## Phase transition:"


class Stop(Exception):
    pass


def relay_dir(root):
    root = Path(root).absolute()
    home = Path.home()
    here = str(root).replace("\\", "/").rstrip("/").lower()
    if here == home.as_posix().lower():
        return home / ".claude" / ".relay"
    if here.endswith("/users/" + home.name.lower()):
        print("WARNING: this looks like the home folder but is not %s; ask the user before anything is created here" % home.as_posix())
    return root / ".relay"


def need(folder):
    if not (folder / "config.json").exists():
        raise Stop("no relay in %s: /relay init" % folder.parent.as_posix())


def load(folder):
    need(folder)
    path = folder / "tasks.json"
    if not path.exists() and not (folder / "tasks.json.bak").exists():
        raise Stop("no task list yet, an earlier init broke off: go on with tasks --file")
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        verify(data)
    except (OSError, ValueError, AttributeError, KeyError, TypeError) as err:
        raise Stop("tasks.json cannot be used (%s). Nothing written; the user restores it from tasks.json.bak, an archive or by hand" % err)
    return data


def verify(data):
    if data.get("schema_version") != 1 or not data.get("tasks"):
        raise ValueError("schema_version must be 1 and tasks not empty")
    ids = [task.get("id") for task in data["tasks"]]
    if any(not isinstance(name, str) or not name.strip() for name in ids) or len(set(ids)) < len(ids):
        raise ValueError("an id is missing, not a text or used twice")
    if any(re.search(r'[\[\]/\\:*?"<>|]', name) for name in ids):
        raise ValueError("an id must not contain [ ] / \\ : * ? \" < > |")
    for task in data["tasks"]:
        if task.get("status") not in STATES or not task.get("title") or not isinstance(task.get("priority"), (int, float)):
            raise ValueError("task %s needs title, priority (number) and status %s" % (task["id"], "|".join(STATES)))
        extra = task.get("progress") or {}
        if not isinstance(extra, dict) or not isinstance(extra.get("sessions") or [], list):
            raise ValueError("task %s: progress is {\"sessions\": [...]}" % task["id"])
    if sum(task["status"] == "in_progress" for task in data["tasks"]) > 1:
        raise ValueError("more than one task in progress")


def save(folder, data):
    try:
        verify(data)
    except ValueError as err:
        raise Stop("not written: %s" % err)
    path, fresh = folder / "tasks.json", folder / "tasks.json.new"
    if path.exists():
        shutil.copyfile(path, folder / "tasks.json.bak")
    fresh.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    os.replace(fresh, path)
    if json.loads(path.read_text(encoding="utf-8")) != data:
        raise Stop("tasks.json 写入验证失败。请手动检查 %s 后重试" % path.as_posix())


def find(data, task_id, *states):
    task = next((t for t in data["tasks"] if t["id"] == task_id), None)
    if not task:
        raise Stop("no task %s" % task_id)
    if task["status"] not in states:
        raise Stop("%s is %s, not %s" % (task_id, task["status"], " or ".join(states)))
    return task


def active(data):
    return next((t for t in data["tasks"] if t["status"] == "in_progress"), None)


def append(folder, text):
    path = folder / "log.md"
    with open(path, "a", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    if len(lines) > MAX_LOG:
        store = folder / time.strftime("log_archive_%Y%m%d.md")
        with open(store, "a", encoding="utf-8", newline="\n") as handle:
            handle.writelines(lines[:-KEEP_LOG])
        path.write_text("".join(lines[-KEEP_LOG:]), encoding="utf-8", newline="\n")
        print("log.md had %d lines: all but the last %d moved to %s" % (len(lines), KEEP_LOG, store.name))


def today():
    return time.strftime("%Y-%m-%d")


def progress(data):
    tasks = data["tasks"]
    print("%d/%d done, %d blocked" % (sum(t["status"] == "done" for t in tasks), len(tasks), sum(t["status"] == "blocked" for t in tasks)))
    for task in tasks:
        print("  %-11s %s  P%s  %s" % (task["status"], task["id"], task["priority"], task["title"]))


def snapshots(folder, name, end=""):
    """of the amends; with end="-done" those taken when the task was done. Exact name: on Windows a glob takes T1 for t1.
    A file put there by hand whose name holds no possible time is left alone"""
    exact = re.compile("%s-20[0-9]{6}T[0-9]{6}%s[.]md" % (re.escape(name), end))
    return [path for path in (folder / "contract_history").glob("*.md") if exact.fullmatch(path.name) and possible(stamp(path))]


def possible(moment):
    try:
        return bool(datetime.strptime(moment, "%Y%m%dT%H%M%S"))
    except ValueError:
        return False


def stamp(path):
    return re.search(r"\d{8}T\d{6}(?=(-done)?$)", path.stem).group()


def keep(folder, name, end=""):
    """copies contract.md to contract_history, with a time later than all the earlier ones: none is overwritten"""
    source, store = folder / "contract.md", folder / "contract_history"
    text = b"" if end and not source.exists() else source.read_bytes()
    store.mkdir(exist_ok=True)
    last = max(map(stamp, snapshots(folder, name) + snapshots(folder, name, "-done")), default="")
    now = time.strftime("%Y%m%dT%H%M%S")
    while True:
        if now <= last:
            now = (datetime.strptime(last, "%Y%m%dT%H%M%S") + timedelta(seconds=1)).strftime("%Y%m%dT%H%M%S")
        copy = store / ("%s-%s%s.md" % (name, now, end))
        try:
            with open(copy, "xb") as handle:
                handle.write(text)
            return copy
        except FileExistsError:  # another session, or an id that differs only in case
            last = now


def has_contract(folder):
    return (folder / "contract.md").exists() and (folder / "contract.md").read_bytes().strip() != b""


def look(folder, args):
    if not (folder / "config.json").exists():
        print("no relay in " + folder.as_posix())
        return
    kind = json.loads((folder / "config.json").read_text(encoding="utf-8-sig")).get("type", "?")
    print("%s: type %s" % (folder.as_posix(), kind))
    if not (folder / "tasks.json").exists() and not (folder / "tasks.json.bak").exists():
        print("no task list yet, an earlier init broke off: go on with its steps 2 and 3, without init again")
        return
    data = load(folder)
    progress(data)
    print("in progress: %d" % sum(t["status"] == "in_progress" for t in data["tasks"]))


def init(folder, args):
    if not folder.parent.is_dir():
        raise Stop("no such folder: %s" % folder.parent.as_posix())
    if (folder / "config.json").exists():
        raise Stop("a relay exists: archive it first")
    orphans = [name for name in ("tasks.json", "tasks.json.bak", "contract.md") if (folder / name).exists()]
    if orphans:
        raise Stop("%s without config.json in %s: ask the user what it is" % (", ".join(orphans), folder.as_posix()))
    if args.type == "custom":
        config = {"type": "custom", "name": "", "reviewers": [], "evaluation_dimensions": {}, "defense_lines": [], "task_structure": "", "templates": {}}
    else:
        config = json.loads((Path(__file__).resolve().parent.parent / "configs" / (args.type + ".json")).read_text(encoding="utf-8"))
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "config.json").write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    for name in ("contract.md", "log.md"):
        (folder / name).touch()
    print("created %s; next: tasks" % folder.as_posix())
    if (folder.parent / ".git").exists():
        print("git repository: offer to add .relay/ to .gitignore")


def archive(folder, args):
    data = load(folder)
    old = json.loads((folder / "config.json").read_text(encoding="utf-8-sig")).get("type", "custom")
    base = folder / "archive" / ("%s_%s" % (old, time.strftime("%Y%m%d")))
    store = next((p for p in [base] + [base.with_name("%s_%d" % (base.name, n)) for n in range(2, 10)] if not p.exists()), None)
    if store is None:
        raise Stop("%s_9 exists: clean up the archive first" % base.name)
    store.mkdir(parents=True)
    for item in [folder / n for n in ("contract_history", "review.md", "contract.md", "tasks.json.bak", "tasks.json", "config.json")] + sorted(folder.glob("log_archive_*.md")):
        if item.exists():
            shutil.move(item, store / item.name)
    ids = [t["id"] for t in data["tasks"]]
    span = ids[0] if len(ids) == 1 else ids[0] + "-" + ids[-1]
    done = sum(t["status"] == "done" for t in data["tasks"])
    append(folder, "\n%s %s -> %s, %s\nArchived logs: .relay/archive/%s/\nArchived tasks: %s (%d/%d done)\n" % (PHASE, old, args.to, today(), store.name, span, done, len(ids)))
    print("archived to %s; log.md stays" % store.as_posix())


def tasks(folder, args):
    need(folder)
    given = json.loads(Path(args.file).read_text(encoding="utf-8-sig"))
    fresh = given["tasks"] if isinstance(given, dict) else given
    if not fresh:
        raise Stop("not written: the list is empty")
    if (folder / "tasks.json").exists() and not args.add:
        raise Stop("tasks.json exists: --add to add tasks")
    data = load(folder) if args.add else {"schema_version": 1, "tasks": []}
    data["tasks"] += [{"status": "pending", **task} for task in fresh]
    if len(data["tasks"]) > MAX_TASKS:
        raise Stop("not written: %d tasks, the limit is %d: split the project" % (len(data["tasks"]), MAX_TASKS))
    save(folder, data)
    progress(data)


def drift(folder, data):
    lines = []  # oldest first: a split can move entries from before the phase mark into a new log_archive
    for path in sorted(folder.glob("log_archive_*.md")) + [folder / "log.md"]:
        lines += path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    marks = [n for n, line in enumerate(lines) if line.startswith(PHASE)]
    lines = lines[marks[-1] + 1:] if marks else lines
    hits = {CHANNEL_A.match(line).group(1) for line in lines if not CHANNEL_B.match(line) and CHANNEL_A.match(line)}
    known = [t["id"] for t in data["tasks"]]
    done = {t["id"] for t in data["tasks"] if t["status"] == "done"}
    ahead = [i for i in known if i in hits and i not in done]
    behind = [i for i in known if i in done and i not in hits]
    if ahead:
        print("⚠️ 检测到状态漂移：以下任务在 log.md 标记为 completed，但 tasks.json 仍为非 done 状态：%s。建议人工核对后手动修正 tasks.json。（若该任务近期被 reopen 至 in_progress，此为预期行为。）" % ", ".join(ahead))
    if behind:
        print("ℹ️ 以下 done 任务在 log.md 缺失完成记录：%s。（次要提示，不阻塞）" % ", ".join(behind))


def status(folder, args):
    data = load(folder)
    progress(data)
    drift(folder, data)
    log = (folder / "log.md").read_text(encoding="utf-8").splitlines() if (folder / "log.md").exists() else []
    print("--- end of log.md\n" + "\n".join(log[-30:]))
    task = active(data)
    if task:
        contract = folder / "contract.md"
        print("--- contract of %s" % task["id"])
        print(contract.read_text(encoding="utf-8") if contract.exists() else "(contract.md is missing)")
        if snapshots(folder, "contract-" + task["id"]):
            print("amends: %d" % len(snapshots(folder, "contract-" + task["id"])))


def order(task):
    return task["priority"], [int(number) for number in re.findall(r"\d+", task["id"])], task["id"]


def next_task(folder, args):
    data = load(folder)
    task = active(data)
    if task:
        print("IN PROGRESS %s  %s\n--- contract" % (task["id"], task["title"]))
        print((folder / "contract.md").read_text(encoding="utf-8"))
        return
    waiting = sorted((t for t in data["tasks"] if t["status"] == "pending"), key=order)
    if not waiting:
        progress(data)
        print("NO PENDING TASK")
        return
    print("NEXT " + json.dumps(waiting[0], ensure_ascii=False))
    needs = waiting[0].get("depends_on") or []
    states = {t["id"]: t["status"] for t in data["tasks"]}
    still = ["%s (%s)" % (name, states.get(name, "no such task")) for name in map(str, needs if isinstance(needs, list) else [needs]) if states.get(name) != "done"]
    if still:
        print("NOTE: %s depends on what is not done: %s" % (waiting[0]["id"], ", ".join(still)))
    print("config: " + json.dumps(json.loads((folder / "config.json").read_text(encoding="utf-8-sig")), ensure_ascii=False))


def change(folder, args):
    data = load(folder)
    came, goes = {"start": (("pending",), "in_progress"), "done": (("in_progress",), "done"),
                  "block": (("pending", "in_progress"), "blocked"), "unblock": (("blocked",), "pending")}[args.command]
    task = find(data, args.id, *came)
    if goes == "in_progress" and active(data):
        raise Stop("%s is in progress: finish it first" % active(data)["id"])
    if args.command == "done":
        print("snapshot " + keep(folder, "contract-" + args.id, "-done").name + ("" if has_contract(folder) else ": empty, contract.md is missing or empty"))
    task["status"] = goes
    save(folder, data)
    if args.command == "done":
        count = len((task.get("progress") or {}).get("sessions") or [])
        append(folder, "\n### %s -- [%s] completed: %s%s\n" % (today(), task["id"], task["title"], " (%d sessions)" % count if count else ""))
    progress(data)


def reopen(folder, args):
    data = load(folder)
    task = find(data, args.id, "done")
    if active(data):
        raise Stop("%s is in progress: finish it first" % active(data)["id"])
    old = max(snapshots(folder, "contract-" + args.id) + snapshots(folder, "contract-" + args.id, "-done"), key=stamp, default=None)
    bare = old and not old.read_bytes().strip()
    replaced = None
    if old and not bare and has_contract(folder):
        replaced = keep(folder, "replaced")
    task["status"] = "in_progress"
    save(folder, data)
    if bare and old.stem.endswith("-done"):
        print("%s was finished without a contract (%s is empty): nothing restored, what contract.md holds may belong to another task" % (args.id, old.name))
    elif old and not bare:
        shutil.copyfile(old, folder / "contract.md")
        print("contract.md restored from " + old.name)
        if replaced:
            print("what it held before: contract_history/" + replaced.name)
        if not old.stem.endswith("-done"):
            print("NOTE: no snapshot was taken when %s was done; this one is from before its last amend. The amended contract may be what contract.md held before: compare, and ask the user which one is to stand" % args.id)
    else:
        print("no snapshot with a contract for %s: contract.md holds whatever was left there last" % args.id)
    append(folder, "\n### %s -- [%s] reopened: %s\n" % (today(), args.id, args.reason or ""))
    progress(data)


def amend(folder, args):
    task = active(load(folder))
    if not task:
        raise Stop("no task in progress: use log for a general note")
    copy = keep(folder, "contract-" + task["id"])
    append(folder, "\n### %s -- {amend} [%s]: %s\n" % (today(), task["id"], args.reason))
    print("snapshot %s; now edit %s" % (copy.name, (folder / "contract.md").as_posix()))
    if len(snapshots(folder, "contract-" + task["id"])) >= 50:
        print("50 snapshots or more for this task: suggest a clean-up by hand")


def log(folder, args):
    need(folder)
    text = Path(args.file).read_text(encoding="utf-8-sig").strip()
    if not text:
        raise Stop("empty entry")
    append(folder, "\n### %s -- {%s} %s\n" % (today(), args.kind, text))
    print("logged as {%s}" % args.kind)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    subs = parser.add_subparsers(dest="command", required=True)
    plan = {"look": (look, ()), "init": (init, ("--type",)), "archive": (archive, ("--to",)), "tasks": (tasks, ("--file",)),
            "status": (status, ()), "next": (next_task, ()), "start": (change, ("id",)), "done": (change, ("id",)),
            "block": (change, ("id",)), "unblock": (change, ("id",)), "reopen": (reopen, ("id",)), "amend": (amend, ("--reason",)),
            "log": (log, ("--kind", "--file"))}
    for name, (action, names) in plan.items():
        sub = subs.add_parser(name)
        sub.add_argument("--root", default=".")
        for arg in names:
            extra = {"choices": TYPES} if arg in ("--type", "--to") else {"choices": KINDS} if arg == "--kind" else {}
            sub.add_argument(arg, **extra, **({"required": True} if arg.startswith("--") else {}))
        if name == "reopen":
            sub.add_argument("--reason")
        if name == "tasks":
            sub.add_argument("--add", action="store_true")
        sub.set_defaults(action=action)
    args = parser.parse_args()
    try:
        args.action(relay_dir(args.root), args)
    except (Stop, OSError, ValueError, AttributeError, KeyError, TypeError) as err:
        print("STOP: %s" % err)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
