"""The fixed steps of an /orchestrate run. Python 3.12 or later, standard library, needs herdr.

RUN is the run folder, wN a worker's number (its full name works too). Free text stands in single quotes: in double
quotes the shell expands it.

Orchestrator
  new "<project folder>" --address "<this session's name [ref]>" [--mode M] < <file with the user's request>
                                      make the run folder with ledger.md and common.md
  find <project folder>               the runs of this project, newest activity first
  status RUN [--events N]             digest of the ledger, live state of the workers, lock, watch
  log RUN '<event>' [--row wN key=value ...] [--item '<text>'] [--settle '#N'] [--ruling '<text>']
                                      one line in the event log, with the clock's time; may also change a worker's row
                                      (keys: pane brief state commits verdict), open an item that waits for the user and
                                      print its number, settle items that stood there before the call, by their numbers
                                      ('#14 #15') or one by words of it, and record a ruling of the user. With
                                      state=dispatched it first compacts an idle worker of 200,000 tokens or more
                                      (Bash timeout 310000), unless --no-compact.
                                      Each option once per call, only --item as often as there are items
      [--compacting '<words>']        the user has stopped or narrowed the compacting of workers;
                                      'not stopped or narrowed' lets it run by itself again
      [--last-number N]               once, in a run begun before 0.2.7: the highest number that it has used towards the
                                      user, 0 if none; its items are numbered from there on
  start RUN wN [--model sonnet] [--effort L] [--codex] [--replaces wM]
                                      open a pane, start the worker, log it, show the end of its pane
  watch RUN                           run in the background: ends only when a worker needs a look, and says why (at a dialog,
                                      exited, idle for ten minutes without a report, 12 hours of work without one); types
                                      /compact into a worker of 200,000 tokens or more that waits for an answer or for its
                                      own background work
  compact RUN wN                      type /compact into an idle worker of any size, wait for the end, log it
  type RUN wN <file>                  Codex worker only: type the one line that names its brief or note; sets its row
  close RUN wN [--user '<their words>']
                                      close the worker's pane if nothing speaks against it; --user: the user said to close
                                      it although it is at a dialog, does not answer or has not reported
  claim RUN "<address>" [--done]      take a run over in a new session; --done once every worker has been told
  copies RUN                          the copies of the repository that `copy` has made: size, changes, commits of their own
Worker and orchestrator
  copy RUN [wN]                       the one copy of the repository for trials, without wN the orchestrator's: makes it at
                                      the first call (what is committed, sharing the project's objects), later fetches and
                                      shows its state
Commit lock (worker and orchestrator)
  lock take RUN wN [--wait MINUTES]   prints taken, held by <owner>, timeout or an error
  lock release RUN wN
  lock show RUN
  lock clear RUN [wN]                 remove the lock of this worker, which has exited; without wN one that has no owner
Worker
  note RUN wN '<text>'                leave a milestone where the orchestrator can look it up; wakes nobody
"""
import argparse
import datetime as dt
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import time
from pathlib import Path

VERSION = "0.2.7"
RUNS = Path(os.environ.get("ORCH_RUNS", "C:/tmp/orch-runs"))
SCRATCH = Path(os.environ.get("ORCH_SCRATCH", "C:/tmp"))
PROJECTS = Path(os.environ.get("ORCH_PROJECTS", Path.home() / ".claude" / "projects"))
SKILL = Path(__file__).resolve().parent.parent
EFFORT = {"": "medium", "sonnet": "high"}          # the owner's rulings; SKILL.md Phase 3 step 3
CODEX = {"model": "gpt-6.2-sol", "effort": "high"}
CAP = 4
NO_WATCH = "NO WATCH RUNS: the run's orchestrator has to start `watch` with run_in_background"
PATIENCE = float(os.environ.get("ORCH_PATIENCE", 1))  # minutes a worker must stand idle before the watch types /compact
AWAITS = re.compile(r"\s*[*·✢✶✻✽]\s+Waiting for [1-9]\d* background agents? to finish\s*$")  # as in herdr's rules for Claude
SPINNER = re.compile(r"\s*[*·✢✶✻✽]\s+\S")  # the last such line says what the session is doing
COMPACT_FROM = 200_000  # tokens; the owner's ruling of 2026-12-26, for an automatic compaction at 400,000
OVER = {"accepted", "stopped", "rejected", "closed"}
ACTIVE = {"starting", "dispatched", "rework", "stopping"}  # the states in which a worker owes a report
PAUSED = {"waiting", "blocked", "failed", "ready"}  # it has reported and is not over
COLUMNS = ["worker", "pane", "brief", "state", "last event (UTC)", "commits", "verdict"]
KEYS = {"pane", "brief", "state", "commits", "verdict"}  # what `log --row` may change
ITEM = re.compile(r"- \[.\] #(\d+) ")  # an item for the user, with its number
LAST = "Last number for the user"  # field of the ledger: a number closed or changed by hand is not given again
NO_NUMBERS = ("NO NUMBERS YET: this run is older than the numbering of the items for the user. Its orchestrator first writes the number "
              "of an open item that the user already knows by one into its line, `- [ ] #12 <the rest>`; then gives `--last-number N` "
              "once, with any `log`: the highest number that the run has used towards the user, answered questions included, 0 if none; then logs each other open "
              "item that still waits for the user again with --item, and settles its old line by its words")
FREE = "not stopped or narrowed"  # the header line under which the script compacts by itself
SIZES: dict = {}  # transcript -> (its time and length, tokens), so that the watch reads it again only after a change


def now() -> str:
    return dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def one_line(text: str) -> str:
    """Free text as one line of the ledger. Spaces stay as they are: a path may hold two in a row."""
    return re.sub(r"\s*[\r\n]+\s*", " ", text.strip())


def call(*cmd: str, timeout: int = 60) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)


def git(root: str, *args: str) -> str:
    """What a git command prints; the end if it fails, since no output would read as `nothing there`."""
    done = call("git", "-C", root, "--no-optional-locks", *args)
    if done.returncode:
        sys.exit(f"git {args[0]} failed in {root}: {done.stderr.strip()[:300]}")
    return done.stdout.rstrip()


# ---------------------------------------------------------------- herdr

def herdr(*args: str, timeout: int = 60) -> dict:
    """Result of a herdr command, or {'error': code, 'message': text}."""
    exe = os.environ.get("ORCH_HERDR") or shutil.which("herdr")
    if not exe:
        return {"error": "herdr_missing", "message": "herdr is not on the PATH"}
    cmd = [sys.executable, exe] if exe.endswith(".py") else [exe]
    try:
        done = call(*cmd, *args, timeout=timeout)
    except (subprocess.TimeoutExpired, OSError) as e:
        return {"error": "timeout", "message": f"herdr {' '.join(args[:2])} gave no answer in {timeout} s: {type(e).__name__}"}
    try:
        answer = json.loads(done.stdout or done.stderr)
    except ValueError:
        return {"error": f"rc {done.returncode}", "message": (done.stdout + done.stderr).strip()[:400]}
    if "error" in answer:
        return {"error": answer["error"].get("code", "error"), "message": answer["error"].get("message", "")}
    return answer.get("result", {})


def read_pane(target: str, lines: int = 20) -> list[str]:
    """The last non-empty lines of a pane, cut to a readable width."""
    exe = os.environ.get("ORCH_HERDR") or shutil.which("herdr") or "herdr"
    cmd = [sys.executable, exe] if exe.endswith(".py") else [exe]
    # A hundred more, since a new or just compacted session has a gap of empty lines above its input line. More than one
    # screen herdr reads only from an idle agent (`agent_not_idle`): then take what is visible.
    for source in (["recent-unwrapped", "--lines", str(lines + 100)], ["visible"]):
        try:
            done = call(*cmd, "agent", "read", target, "--source", *source)
        except (subprocess.TimeoutExpired, OSError):
            return []
        if done.returncode == 0 and not done.stdout.startswith('{"error"'):
            return [cut(x.rstrip(), 240) for x in done.stdout.splitlines() if x.strip(" ─\t")][-lines:]
    return []


def awaits_agents(agent: dict) -> bool:
    """Whether a worker's turn has ended and it waits for background subagents, which herdr calls `working`; looked up once."""
    if "awaits" not in agent:
        lines = read_pane(agent["name"], 80) if {agent["agent_status"], agent["pane_says"]} == {"working"} else []
        last = next((x for x in reversed(lines) if SPINNER.match(x)), "")
        agent["awaits"] = AWAITS.match(last) is not None and not any("esc to interrupt" in x for x in lines)
    return agent["awaits"]


def stands(agent: dict) -> bool:
    """Whether no turn runs and no dialog is open."""
    return {agent["agent_status"], agent["pane_says"]} <= {"idle", "done"} or awaits_agents(agent)


def agents() -> dict[str, dict] | None:
    """Agents by name and by pane id; None if herdr does not answer. A dialog that only the pane list sees counts."""
    listed, panes = herdr("agent", "list", timeout=30), herdr("pane", "list", timeout=30)  # both within the watch's heartbeat
    if "error" in listed or "error" in panes:
        return None
    seen = {p["pane_id"]: p.get("agent_status") for p in panes.get("panes", [])}
    found = {}
    for a in listed.get("agents", []):
        a = dict(a)
        if seen.get(a["pane_id"]) == "blocked":
            a["agent_status"] = "blocked"
        a["pane_says"], a["name"] = seen.get(a["pane_id"]), a.get("name") or a["pane_id"]
        found[a["pane_id"]] = found[a["name"]] = a
    for pane, state in seen.items():  # an agent that only the pane list sees: its pane is not empty either
        if state not in (None, "unknown"):
            found.setdefault(pane, {"pane_id": pane, "name": pane, "agent_status": state, "pane_says": state})
    return found


def find(live: dict, led: "Ledger", worker: str) -> dict | None:
    """This worker's agent. If herdr no longer lists its name, whatever still runs in its recorded pane counts as the worker."""
    r = led.row(worker)
    return live.get(worker) or (live.get(r["pane"].strip("`")) if r else None)


def settled(worker: str) -> dict[str, dict] | None:
    """agents(), once this worker's turn has ended, or after a minute: its report arrives before that end."""
    for _ in range(20):
        live = agents()
        agent = (live or {}).get(worker)
        if not agent or agent["agent_status"] != "working" or awaits_agents(agent):
            break
        time.sleep(3)
    return live


def footer(target: str) -> str:
    """The line of a Claude pane that names the permission mode; a list of running subagents may stand below it."""
    return next((x.strip().lower() for x in reversed(read_pane(target, 40)) if x.strip().startswith(("⏵⏵", "⏸"))), "")


def in_background(agent: dict) -> bool:
    """Claude Code's footer offers 'to manage' while a background command or subagent of the session runs; a narrow pane cuts it."""
    return awaits_agents(agent) or "to manage" in footer(agent["name"])


def input_line(target: str, mark: str = "❯") -> str | None:
    """What stands typed in the input line of a pane; '' for an empty one or a dim hint, None if there is none. Codex marks it with ›."""
    exe = os.environ.get("ORCH_HERDR") or shutil.which("herdr") or "herdr"
    cmd = [sys.executable, exe] if exe.endswith(".py") else [exe]
    try:
        done = call(*cmd, "agent", "read", target, "--source", "visible", "--format", "ansi")
    except (subprocess.TimeoutExpired, OSError):
        return None
    line = next((x for x in reversed(done.stdout.splitlines()) if re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", x).lstrip().startswith(mark)), None)
    if done.returncode or line is None:
        return None
    runs, dim, inverse = [], False, False
    for code, text in re.findall(r"(\x1b\[[0-9;?]*[A-Za-z])?([^\x1b]*)", line[line.index(mark) + 1:]):
        # The switches of this escape sequence, without a colour's numbers; an empty one is a reset.
        parts = re.sub(r"[34]8;(2;\d+;\d+;\d+|5;\d+)", "", code[2:-1]).split(";") if code.endswith("m") else []
        if code == "\x1b[m" or "0" in parts:
            dim = inverse = False
        dim, inverse = dim and "22" not in parts, inverse and "27" not in parts
        dim, inverse = dim or "2" in parts, inverse or "7" in parts
        if text.strip("\xa0 \t\r"):
            runs.append((dim, inverse, text))
    # The cursor stands on a hint's first letter, which then is inverse and not dim.
    return "".join(x for i, (dim, inv, x) in enumerate(runs)
                   if not dim and not (inv and len(x) == 1 and i + 1 < len(runs) and runs[i + 1][0])).strip("\xa0 \t\r")


def context_of(agent: dict) -> int:
    """Tokens that a Claude session's last request held, by its transcript; 0 just after a compaction, -1 if unknown."""
    name = (agent.get("agent_session") or {}).get("value") or ""
    path = next(iter(PROJECTS.glob(f"*/{name}.jsonl")), None) if re.fullmatch(r"[0-9a-f-]{36}", name) else None
    if not path:
        return -1
    try:
        now_at = (path.stat().st_mtime_ns, path.stat().st_size)
        if SIZES.get(path, ("",))[0] != now_at:
            SIZES[path] = (now_at, last_size(path))
    except OSError:  # it has just been moved, or another process holds it
        return -1
    return SIZES[path][1]


def last_size(path: Path) -> int:
    with open(path, "rb") as f:
        f.seek(max(0, path.stat().st_size - 4_000_000))
        lines = f.read().splitlines()
    for line in reversed(lines):
        if b'"usage"' in line or b"compact_boundary" in line:
            try:
                o = json.loads(line)
            except ValueError:
                continue
            use = (o.get("message") or {}).get("usage") or {}
            if o.get("subtype") == "compact_boundary":
                return 0
            if use and not o.get("isSidechain"):
                return sum(use.get(k) or 0 for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
    return -1


# ---------------------------------------------------------------- ledger

class Ledger:
    def __init__(self, run: str):
        self.run = Path(run).resolve()
        self.path = self.run / "ledger.md"
        if not self.path.is_file():
            sys.exit(f"no ledger.md in {run}")
        self.read()

    def read(self) -> None:
        raw = self.path.read_bytes().decode("utf-8", "surrogateescape")
        self.crlf = "\r\n" in raw[:4000]
        self.lines = raw.replace("\r\n", "\n").split("\n")

    def write(self) -> None:
        text = ("\r\n" if self.crlf else "\n").join(self.lines)
        temp = self.run / f"ledger.{os.getpid()}.tmp"
        temp.write_bytes(text.encode("utf-8", "surrogateescape"))
        for turn in range(20):  # about ten seconds: well below the age at which Locked takes a lock for abandoned
            try:
                os.replace(temp, self.path)
                return
            except PermissionError:
                time.sleep(0.05 * (turn + 1))
        sys.exit(f"could not replace {self.path}; the new text is in {temp}")

    def section(self, title: str) -> tuple[int, int]:
        """First line after the heading and the line after the section; (-1, -1) if absent."""
        for i in range(len(self.lines) - 1, -1, -1):  # the last one, since the quoted request may hold headings too
            if self.lines[i].startswith("## " + title):
                j = next((k for k in range(i + 1, len(self.lines)) if self.lines[k].startswith("## ")), len(self.lines))
                return i + 1, j
        return -1, -1

    def field(self, name: str) -> str:
        for x in self.lines[:60]:
            if x.startswith("- " + name):
                return x.split(": ", 1)[1].strip() if ": " in x else ""
        return ""

    def set_field(self, name: str, value: str) -> None:
        for i, x in enumerate(self.lines[:60]):
            if x.startswith("- " + name):
                self.lines[i] = x.split(":", 1)[0] + ": " + value
                return
        first = next((i for i, x in enumerate(self.lines) if x.startswith("- ")), len(self.lines))  # an older ledger lacks it
        self.lines.insert(first, f"- {name}: {value}")

    def rows(self) -> list[dict]:
        a, b = self.section("Workers")
        out = []
        for i in range(max(a, 0), max(b, 0)):
            if self.lines[i].startswith("|"):
                cells = [c.strip() for c in re.split(r"(?<!\\)\|", self.lines[i].strip())[1:-1]]
                if len(cells) >= 4 and cells[0].lower() != "worker" and not set(cells[0]) <= {"-", ":", " "}:
                    out.append(dict(zip(COLUMNS, cells + [""] * 7)) | {"line": i})
        return out

    def row(self, worker: str) -> dict | None:
        return next((r for r in self.rows() if r["worker"].strip("`") == worker), None)

    def set_row(self, worker: str, **new: str) -> None:
        r = self.row(worker) or {c: "" for c in COLUMNS} | {"worker": worker}
        r.update({k: v.replace("|", "\\|").replace("\n", " ") for k, v in new.items()})
        r["last event (UTC)"] = now()
        text = "| " + " | ".join(r[c] for c in COLUMNS) + " |"
        if "line" in r:
            self.lines[r["line"]] = text
            return
        a, b = self.section("Workers")
        table = [i for i in range(a, b) if self.lines[i].startswith("|")]
        self.lines.insert(table[-1] + 1 if table else a, text)

    def events(self) -> list[str]:
        a, b = self.section("Event log")
        return [x for x in self.lines[max(a, 0):max(b, 0)] if x.startswith("- ")]

    def log(self, text: str) -> None:
        a, b = self.section("Event log")
        if a < 0:
            sys.exit("the ledger has no section 'Event log'")
        while b > a and not self.lines[b - 1].strip():
            b -= 1
        self.lines.insert(b, f"- {now()} " + one_line(text))

    def last_number(self, said: str = "") -> int | None:
        """The highest number of an item for the user; None in a run begun before 0.2.7 that has not said where it stands."""
        if not (n := re.match(r"#?(\d+)", said or self.field(LAST))):
            return None
        i, j = self.section("Items for the user")
        return max(int(n[1]), *(int(m[1]) for x in self.lines[max(i, 0):max(j, 0)] if (m := ITEM.match(x))), 0)

    def has(self, mark: str) -> bool:
        return any(re.search(re.escape(mark) + r"(?!\w)", x) for x in self.events())


class Locked:
    """One writer of the ledger at a time. Nothing slow, such as a call of herdr, happens while it is held.

    The file stays open meanwhile: Windows then lets nobody remove it, however old it looks, before this process has ended.
    """

    def __init__(self, run: str):
        self.path = Path(run) / "ledger.lock"

    def __enter__(self):
        for _ in range(200):
            try:
                self.file = os.open(self.path, os.O_CREAT | os.O_EXCL)
                return self
            except (FileExistsError, PermissionError) as e:
                why = e
                try:
                    if time.time() - self.path.stat().st_mtime > 30:
                        self.path.unlink()
                except OSError:
                    pass
                time.sleep(0.05)
        sys.exit(f"{why}: another command may be writing the ledger, or nothing may be written here")

    def __exit__(self, *_):
        os.close(self.file)
        self.path.unlink(missing_ok=True)


def prefix(run: Path) -> str:
    """Start of the names of this run's workers: fits herdr's [a-z][a-z0-9_-]{0,31} up to w99."""
    slug = run.parent.name
    slug = ("p" + slug if slug[:1].isdigit() else slug)[:22].rstrip("-")
    return f"{slug}-{run.name[-4:]}-"


def full(run: str, worker: str) -> str:
    start = prefix(Path(run).resolve())
    name = start + worker if re.fullmatch(r"w\d+", worker) else worker
    if not re.fullmatch(start + r"w\d+", name):
        sys.exit(f"'{worker}' is no name of this run: give wN")
    return name


def state_of(row: dict) -> str:
    return row["state"].strip("`* ").split(" ")[0].lower()


def is_codex(led: Ledger, worker: str) -> bool:
    return led.has(f"worker kind {worker}: codex")


def pane_open(led: Ledger, worker: str) -> bool:
    return not led.has(f"pane closed: {worker}")


# ---------------------------------------------------------------- the watch's record

def watch_file(run: Path) -> dict:
    try:
        return json.loads((run / "watch.json").read_text("utf-8"))
    except (OSError, ValueError):
        return {}


def watch_owner(run: Path, unread: str = "") -> str:
    """The id of the watch in charge, or `claimed`. Apart from the record, or a watch that is just writing that would undo a takeover."""
    try:
        return (run / "watch.owner").read_text("utf-8")
    except OSError:
        return unread


def watch_runs(run: Path) -> bool:
    return time.time() - watch_file(run).get("beat", 0) < 100 and watch_owner(run) != "claimed"


def remind(led: Ledger) -> None:
    if any(state_of(r) in ACTIVE | {"waiting", "blocked"} for r in led.rows()) and not watch_runs(led.run):
        print(NO_WATCH)


# ---------------------------------------------------------------- commands

LEDGER = """# Orchestrator ledger: {name} — run {run}

- Started (UTC): {time}
- Skill version: {version}
- Orchestrator address: {address}
- Permission mode (workers must match): {mode}
- Project root: {root}
- Skill folder (re-read SKILL.md from here after any compaction): {skill}
- Baseline commit: {commit}
- Compacting workers: {free}
- Last number for the user: 0
- Baseline status (`git --no-optional-locks status --porcelain`): {status}

## User request (verbatim)

{request}

## Plan

Status: pending approval

| wave | unit | worker | write scope | depends on | model / effort | done check |
|---|---|---|---|---|---|---|

## Workers

| worker | pane | brief | state | last event (UTC) | commits | verdict |
|---|---|---|---|---|---|---|

## Acceptance evidence

## Event log (append-only, oldest first)

- {time} run opened

## Items for the user

## Rulings in force
"""

COMMON = """# What every worker of run {run} needs to know

- Project root: {root}
- Baseline commit: {commit}
- Run folder, `RUN` in the worker contract: {folder}
- Plan approved by the user (UTC): <time; without it no worker starts>

## The user's request (verbatim)

{request}

## Project rules that apply

<the constitution's sections by name: reservations, commit messages, shared files, red lines, language, who may promote or approve>

## The other units

<one line each: who owns what>
"""


def own_mode() -> tuple[str, str]:
    """Permission mode that this session's footer names ('' if none), and the footer."""
    foot = footer(herdr("pane", "current").get("pane", {}).get("pane_id", "?"))
    for words, mode in (("auto mode on", "auto"), ("accept edits on", "acceptEdits"),
                        ("bypass permissions on", "bypassPermissions"), ("plan mode on", "plan")):
        if words in foot:
            return mode, foot
    return "", foot


def refuse_mode(mode: str) -> None:
    if mode in ("bypassPermissions", "plan"):
        sys.exit(f"this session is in {mode}: it would hold every worker's message. "
                 "Ask the user to restart it in a prompting mode such as auto")


def need_herdr() -> None:
    if os.environ.get("HERDR_ENV") != "1":
        sys.exit("HERDR_ENV is not 1: the herdr route is unavailable")
    if "error" in herdr("pane", "current"):
        sys.exit("herdr does not answer: the herdr route is unavailable")


def cmd_new(a) -> None:
    if not a.address.strip():
        sys.exit("--address is empty: it is the first line of ListAgents")
    need_herdr()
    if not os.path.abspath(a.project).upper().startswith("C:"):
        sys.exit("the project is not on the C drive")
    start = Path(a.project)
    while not start.is_dir() and start != start.parent:
        start = start.parent
    top = call("git", "-C", str(start), "rev-parse", "--show-toplevel")
    if top.returncode:
        sys.exit(f"no git repository at {a.project}: ask the user for the project path")
    root = top.stdout.strip()
    mode = a.mode or own_mode()[0]
    if not mode:
        sys.exit("this session's footer names no permission mode: ask the user, then pass --mode")
    refuse_mode(mode)
    request = sys.stdin.read()
    if not request.strip():
        sys.exit("the user's request is expected on standard input")
    commit, status = git(root, "rev-parse", "HEAD"), git(root, "status", "--porcelain")
    slug = re.sub(r"[^a-z0-9-]", "-", Path(root).name.lower()).lstrip("-") or "proj"
    while True:
        tag = secrets.token_hex(2)
        if not [*RUNS.glob(f"*/*-{tag}"), *SCRATCH.glob(f"*-{tag}-*")]:  # nor what an older run has left: reports, a copy
            break
    run = RUNS / slug / f"{dt.datetime.now(dt.UTC):%Y%m%d-%H%M%S}-{tag}"
    (run / "briefs").mkdir(parents=True)
    fill = dict(name=Path(root).name, run=run.name, time=now(), version=VERSION, address=a.address, mode=mode, root=root,
                skill=SKILL.as_posix(), commit=commit, folder=run.as_posix(), request=request, free=FREE,
                status="\n\n```\n" + status + "\n```\n" if status else "clean")
    (run / "ledger.md").write_text(LEDGER.format(**fill), "utf-8", newline="\n")
    (run / "common.md").write_text(COMMON.format(**fill), "utf-8", newline="\n")
    print(f"RUN {run.as_posix()}\nmode {mode}; workers {prefix(run)}w1, w2, ...\nbaseline {commit[:12]}, "
          + (f"{len(status.splitlines())} paths already changed:\n{status[:1500]}" if status else "clean"))


def cmd_find(a) -> None:
    root = os.path.normcase(os.path.abspath(a.project))
    found = []
    for path in RUNS.glob("*/*/ledger.md"):
        led = Ledger(str(path.parent))
        if os.path.normcase(os.path.abspath(led.field("Project root") or "?")) == root:
            ev = led.events()
            last = max([x[2:22] for x in ev if re.match(r"- 20\d\d-", x)] or [""])
            final = max((i for i, x in enumerate(ev) if "final report given" in x), default=-1)
            rows = [r for r in led.rows() if state_of(r) not in OVER | {"planned"}]
            after = any("stop lifted:" in x or rows and ("sent:" in x or "subscribed:" in x or "wait armed:" in x)
                        for x in ev[final + 1:])
            old = [x[:150] for x in ev if "final report" in x.lower()][-1:] if not led.field("Skill version") else []
            found.append((last, path.parent, "ended" if final >= 0 and not after else "open", len(rows), old))
    for last, run, word, n, old in sorted(found, reverse=True):
        print(f"{word}  {run.as_posix()}  last event {last}, {n} rows not over")
        for x in old:
            print("      no version line, so judge yourself; last mention of a final report:", x)
    if not found:
        print("no run of this project")


def cut(x: str, n: int = 200) -> str:
    return x if len(x) <= n else x[:n] + " …"


def cmd_status(a) -> None:
    led = Ledger(a.run)
    for f in ("Skill version", "Orchestrator address", "Permission mode", "Project root", "Compacting workers"):
        print(f"{f}: {cut(led.field(f), 300) or '-'}")
    print(who_compacts(led))
    print(NO_NUMBERS if led.last_number() is None else f"{LAST}: {led.last_number()}")
    if not led.field("Skill version"):
        print("THIS RUN BEGAN BEFORE VERSION 0.2.0: read references/recovery.md § Resume, last paragraph")
    p, q = led.section("Plan")
    print("Plan " + next((cut(x, 300) for x in led.lines[p:q] if x.startswith("Status:")), "without status"))
    ev = led.events()
    stop = [x for x in ev if "stop requested:" in x or "stop lifted:" in x]
    if not led.field("Skill version"):  # a stop could then stand there in other words
        stop = stop or [x for x in ev if re.search(r"\bstop", x, re.I) and "wait " not in x][-1:]
    if stop:
        print("STOP, judge by its words:", cut(stop[-1]))
    live, over = agents(), 0
    if live is None:
        print("herdr does not answer")
    for r in led.rows():
        w, s = r["worker"].strip("`"), state_of(r)
        opened = bool(r["pane"].strip("` -")) and pane_open(led, w)
        if s in OVER and not opened:
            over += 1
            continue
        agent = find(live or {}, led, w)
        size = context_of(agent) if agent else 0
        note = led.run / "status" / f"{w}.log"
        note = (note.read_text("utf-8").strip().splitlines() if note.is_file() else []) or [""]
        print(f"  {w}  pane {r['pane'] or '-'}  {cut(r['brief'], 60)}  {cut(r['state'], 40)}  since {r['last event (UTC)'][:20]}"
              f"  herdr: {agent['agent_status'] if agent else 'not found'}"
              + (f", {size // 1000}k tokens" if size > 0 else "")
              + (f"  note: {cut(note[-1], 160)}" if note[-1] else "")
              + ("  CODEX: read references/codex-workers.md first" if is_codex(led, w) else ""))
    print(f"  {over} more rows are over, with their panes closed")
    print("lock:", lock_owner(led.run) or "free", "| watch:", "runs" if watch_runs(led.run) else "does not run")
    for title, keep in (("Items for the user", lambda x: x.startswith("- ") and not x.lower().startswith("- [x]")), ("Rulings in force", lambda x: x.startswith("- "))):
        i, j = led.section(title)
        hits = [x for x in led.lines[max(i, 0):max(j, 0)] if keep(x)]
        print(f"{title} (ledger lines {i + 1} to {j}): {len(hits)}" + (", the newest 12" if len(hits) > 12 else ""))
        for x in hits[-12:]:
            print("  " + cut(x.strip()))
    print(f"last of {len(ev)} events:")
    for x in ev[max(0, len(ev) - max(0, a.events)):]:
        print("  " + cut(x[2:], 260))
    remind(led)


def compact_first(run: str, w: str) -> None:
    """Before new work goes to a worker with a large context. Whatever speaks against it is no reason to hold the work back."""
    led = Ledger(run)
    r = led.row(w)
    if not r or "pane" in r["state"] or is_codex(led, w) or not by_itself(led):
        return
    agent = (agents() or {}).get(w)
    if not agent or context_of(agent) < COMPACT_FROM:
        return
    agent = (settled(w) or {}).get(w)
    no = against_compacting(led, r, agent)
    print("not compacted: " + "; ".join(no) if no else type_compact(run, agent, context_of(agent), wait=True))


class Each(argparse.Action):
    """An option that may stand several times in a call, but not empty."""

    def __call__(self, parser, a, value, option=None):
        if not value.strip():
            sys.exit(f"nothing done: {option} is empty")
        setattr(a, self.dest, [*getattr(a, self.dest), value])


class Once(argparse.Action):
    """An option that would be lost if it stood twice in a call or came empty out of a failed `$(cat …)`."""

    def __call__(self, parser, a, value, option=None):
        if getattr(a, self.dest) or not "".join(value).strip():
            sys.exit(f"nothing done: {option} is empty or stands twice; give it once per call")
        setattr(a, self.dest, value)


def cmd_log(a) -> None:
    worker, pairs = "", {}
    if not a.event.strip():
        sys.exit("nothing logged: the event is empty")
    if a.row:
        worker, pairs = full(a.run, a.row[0]), dict(x.split("=", 1) for x in a.row[1:] if "=" in x)
        if not pairs or set(pairs) - KEYS or len(pairs) != len(a.row) - 1:
            sys.exit("--row wants wN and then key=value with the keys pane brief state commits verdict")
        word = state_of({"state": pairs.get("state", "planned")})
        if word not in ACTIVE | PAUSED | OVER | {"planned"}:
            sys.exit(f"nothing logged: '{word}' is no row state; they are planned, " + ", ".join(sorted(ACTIVE | PAUSED | OVER)))
    if pairs.get("state") == "dispatched" and not a.no_compact and not a.compacting:
        compact_first(a.run, worker)
    with Locked(a.run):
        led = Ledger(a.run)
        if a.compacting:
            led.set_field("Compacting workers", one_line(a.compacting))
        last = led.last_number()
        if a.last_number:
            reached = led.last_number() or led.last_number("0")
            if not a.last_number.isdecimal() or int(a.last_number) < reached:
                sys.exit(f"nothing logged: --last-number wants a number, not below the {reached} that the run has reached")
            last = int(a.last_number)
            led.set_field(LAST, str(last))
        over, opened = [], []
        if a.settle:
            i, j = led.section("Items for the user")
            waiting = [k for k in range(max(i, 0), max(j, 0)) if led.lines[k].startswith("- [ ]")]
            if re.fullmatch(r"#\d+([\s,，、]+#\d+)*", a.settle.strip()):
                wanted = set(map(int, re.findall(r"\d+", a.settle)))
                hits = [k for k in waiting if (m := ITEM.match(led.lines[k])) and int(m[1]) in wanted]
                found = [int(ITEM.match(led.lines[k])[1]) for k in hits]
                if sorted(found) != sorted(wanted):  # one is missing, or stands there twice
                    sys.exit(f"nothing logged: of {a.settle}, the open items are: " + (", ".join(f"#{n}" for n in found) or "none"))
            elif not re.search(r"[^\W\d_]", a.settle):  # digits alone also stand in times and paths of other items
                sys.exit("nothing logged: each number for --settle wants its #, as in '#14 #15'")
            else:
                hits = [k for k in waiting if one_line(a.settle).lower() in led.lines[k].lower()]
                if len(hits) != 1:
                    sys.exit(f"nothing logged: {len(hits)} open items hold '{a.settle}'")
            for k in hits:
                over.append(led.lines[k][6:])
                led.lines[k] = "- [x]" + led.lines[k][5:] + f" (settled {now()}: {one_line(a.event)})"
        for title, texts in (("Items for the user", a.item), ("Rulings in force", [a.ruling] if a.ruling else [])):
            for text in texts:
                i, j = led.section(title)
                if i < 0:
                    sys.exit(f"the ledger has no section '{title}'")
                while j > i and not led.lines[j - 1].strip():
                    j -= 1
                line = f"{now()} " + one_line(text)
                if title == "Items for the user":
                    if last is not None:
                        last += 1
                        line = f"#{last} {line}"
                        led.set_field(LAST, str(last))
                    opened.append(line)
                    line = "[ ] " + line
                led.lines.insert(j, "- " + line)
        if pairs:
            led.set_row(worker, **pairs)
        led.log(a.event)
        led.write()
    print("logged", now(), *([who_compacts(led)] if a.compacting else []))
    for word, items in (("settled:", over), ("for the user:", opened)):
        for x in items:
            print(word, cut(x, 100))
    if opened and last is None:
        print(NO_NUMBERS)
    remind(led)


def run_panes(led: Ledger) -> list[str]:
    return [r["pane"].strip("`") for r in led.rows() if r["pane"].strip("` -") and pane_open(led, r["worker"].strip("`"))]


def choose_pane(led: Ledger) -> list[str]:
    """Arguments of `herdr pane split`: the run's panes form one column, right of the orchestrator's."""
    mine = run_panes(led)
    for pane in reversed(mine):
        layout = herdr("pane", "layout", "--pane", pane).get("layout")
        if layout:
            rects = [(p["rect"]["height"], p["rect"]["y"], p["pane_id"]) for p in layout["panes"] if p["pane_id"] in mine]
            if rects:
                return ["--pane", max(rects)[2], "--direction", "down"]
    return ["--current", "--direction", "right"]


def one_column(led: Ledger, pane: str) -> bool:
    """Whether the run's open panes stand one above another. A pane that is gone does not count."""
    there = {p["pane_id"]: (p["rect"]["x"], p["rect"]["width"])
             for p in herdr("pane", "layout", "--pane", pane).get("layout", {}).get("panes", [])}
    mine = run_panes(led)
    return not there or (len({there[p] for p in mine if p in there}) < 2
                         and not any("layout" in herdr("pane", "layout", "--pane", p) for p in mine if p not in there))


def cmd_start(a) -> None:
    worker, old = full(a.run, a.worker), full(a.run, a.replaces) if a.replaces else ""
    model = a.model or (CODEX["model"] if a.codex else "")
    effort = a.effort or (CODEX["effort"] if a.codex else EFFORT.get(model, EFFORT[""]))
    contract = (SKILL / "references" / "worker-contract.md").as_posix()
    if not all(re.fullmatch(r"[A-Za-z0-9._][A-Za-z0-9._-]*", x) for x in (model or "opus", effort)) or " " in contract:
        sys.exit("model, effort and the skill folder's path must hold no space or sign: herdr would split the argument")
    if a.codex:
        typable((SKILL / "references" / "worker-contract-codex.md").as_posix(), Path(a.run).resolve().as_posix())
    live = agents()
    if live is None:
        sys.exit("herdr does not answer")
    common = Path(a.run) / "common.md"
    if not common.is_file() or "<time; without it" in common.read_text("utf-8", "replace"):
        sys.exit("common.md does not give the time of the user's approval: a worker would only report `blocked`")
    with Locked(a.run):
        led = Ledger(a.run)
        mode, root = led.field("Permission mode").split(" ")[0].strip("`"), led.field("Project root")
        if mode in ("bypassPermissions", "plan", ""):
            sys.exit(f"the ledger's permission mode is '{mode}': no worker is started in it")
        p, q = led.section("Plan")
        status = next((m.group(1) for x in led.lines[max(p, 0):max(q, 0)] if (m := re.match(r"\W*Status\W*(\w.*)", x))), "")
        if status.lower().startswith("pending") or not re.search(r"\bapproved\b.*\d", status, re.I):
            sys.exit("the plan's Status records no approval by the user: `Status: approved <time>`")
        if re.search(rf"\bpending:.*\b{worker.rsplit('-', 1)[1]}\b", status, re.I):
            sys.exit(f"the plan's Status names {worker} as pending: its unit was changed and waits for the user's go")
        known = led.row(worker)
        if known and state_of(known) not in ("planned", "starting"):
            sys.exit(f"{worker} is already in the ledger as {known['state']}: take the next unused number")
        if known and known["pane"].strip("` -"):
            sys.exit(f"{worker} already has pane {known['pane']}: look at it first")
        if known and state_of(known) == "starting" and time.time() - row_time(known) < 120:
            sys.exit(f"{worker} is being started by another call: wait for its end")
        if old and (not led.row(old) or find(live, led, old)):
            sys.exit(f"{old} still lives: it has to exit before it is replaced" if led.row(old) else f"{old} is not in the ledger")
        busy = [w for r in led.rows() if (w := r["worker"].strip("`")) not in (worker, old)
                and (state_of(r) not in OVER | {"planned"} or w in live or pane_open(led, w) and find(live, led, w))]
        if len(busy) >= CAP:
            sys.exit(f"{len(busy)} workers live or are not over yet ({', '.join(busy)}): {CAP} at a time is the hard cap")
        led.set_row(worker, state="starting", brief=f"{worker}-b1")
        led.log(f"starting: {worker}" + (f", replaces {old}" if old else ""))
        led.write()
    split = herdr("pane", "split", *choose_pane(led), "--cwd", root, "--no-focus")
    pane = split.get("pane", {}).get("pane_id")
    if not pane:
        with Locked(a.run):
            led = Ledger(a.run)
            led.set_row(worker, state="planned")
            led.log(f"start failed: {worker}, no pane")
            led.write()
        sys.exit(f"pane split failed, nothing was started: {split}")
    with Locked(a.run):
        led = Ledger(a.run)
        led.set_row(worker, pane=pane)
        if old:
            gone = led.row(old)
            count = re.search(r"rework count: \d+", gone["verdict"])
            led.set_row(old, state="closed", verdict=(gone["verdict"] + f"; replaced by {worker}").lstrip("; "))
            led.set_row(worker, verdict=count.group(0) if count else "")
        led.log(f"worker kind {worker}: codex" if a.codex else f"pane of {worker}: {pane}")
        led.write()
    if a.codex:
        extra = ["-m", model, "-c", f"model_reasoning_effort={effort}", "--no-alt-screen"]
    else:
        extra = ["--name", f"{worker}-{pane}", "--permission-mode", mode, "--effort", effort]
        extra += (["--model", model] if model else []) + ["--append-system-prompt-file", contract]
    got = herdr("agent", "start", worker, "--kind", "codex" if a.codex else "claude", "--pane", pane,
                "--timeout", "120000", "--", *extra, timeout=130)
    now_there = (agents() or {}).get(worker, {})
    said = got.get("error") or now_there.get("agent_status") or "not found"
    dialog = now_there.get("agent_status") == "blocked" or got.get("error") == "agent_not_ready"
    failed = "error" in got and not dialog
    crooked = not led.has("panes in no column") and not one_column(led, pane)
    with Locked(a.run):
        led = Ledger(a.run)
        if crooked:
            led.log("panes in no column")
        led.log(f"{'start failed' if failed else 'started'}: {worker} (contract {VERSION}), "
                f"{' '.join(extra if a.codex else extra[:-1])}; herdr says {said}")
        led.write()
    print("\n".join(read_pane(worker, 14) or read_pane(pane, 14)))
    print(f"---\n{worker} in pane {pane}: {said} {got.get('message', '')}")
    if crooked:
        print("THE RUN'S PANES FORM NO COLUMN: tell the user, this once; never move, swap or resize a pane")
    if failed:
        sys.exit("START FAILED or not confirmed: read the pane before anything else")
    if dialog:
        print("AT A DIALOG: it is the user's to answer; the watch says when the worker is past it")
    elif not a.codex:
        print(f"address for SendMessage: {worker}-{pane}")


def newest_report(led: Ledger, r: dict) -> str:
    files = sorted((SCRATCH / r["worker"].strip("`") / "reports" / led.run.name).glob("*.md"), key=lambda p: p.stat().st_mtime)
    if not files:
        return "no report file"
    w, typed, before = r["worker"].strip("`"), 0.0, 0.0
    for event in led.events():
        if f" typing: {w} " in event:
            typed, before = when(event[2:]), typed
        elif f" prompt refused: {w} " in event:  # herdr typed nothing
            typed = before
    age = "" if files[-1].stat().st_mtime >= typed else ", OLDER THAN YOUR LAST PROMPT"
    text = files[-1].read_text("utf-8", "replace")
    return f"newest report file {files[-1].as_posix()}{age}:\n{text[:6000]}" + ("\n[cut here: read the file]" if len(text) > 6000 else "")


def when(text: str) -> float:
    try:
        return dt.datetime.strptime(text[:20], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.UTC).timestamp()
    except ValueError:
        return 0.0


def row_time(r: dict) -> float:
    return when(r["last event (UTC)"])


def look(led: Ledger, live: dict, seen: dict, told: list, idle: float) -> str:
    """The first thing that needs the orchestrator, or ''. seen: worker -> [state number, state, since]."""
    clock = time.time()
    for r in led.rows():
        w, stamp = r["worker"].strip("`"), r["last event (UTC)"]
        codex, owes = is_codex(led, w), state_of(r) in ACTIVE
        late = state_of(r) in OVER and pane_open(led, w) and led.has(f"close deferred: {w}: it is")  # it was still at work
        if state_of(r) not in ACTIVE | PAUSED and not late or not r["pane"].strip("` -"):
            continue
        agent = find(live, led, w)
        state = agent["agent_status"] if agent else "gone"
        if state == "done" or agent and not late and not codex and awaits_agents(agent):  # herdr turns `done` into `idle` after a while
            state = "idle"
        key = [agent.get("state_change_seq", 0) if agent else 0, state]
        if seen.get(w, [None, None, 0])[:2] != key:
            seen[w] = key + [clock]
        stood = (clock - seen[w][2]) / 60
        since = min(stood, (clock - row_time(r)) / 60)  # an idle time counts from the row's last change if that is later
        # The same standstill is told once, and once more after the row was changed for new work.
        mark = f"{w} {key[0]} {state} "
        if any(x == mark + stamp or not owes and x.startswith(mark) for x in told):
            continue
        why, tail = "", []
        if late and state != "blocked":
            why = "" if state == "working" else "can be closed now: `ORCH close` again"
        elif state == "gone" and stood >= 0.8:
            why = "has exited"
        elif state == "blocked" and stood >= 0.8:
            why = "is at a dialog, which is the user's to answer"
        elif state == "working" and since > 720:
            why = "has been working for 12 hours without a report: take what its pane shows, and tell the user"
        elif state == "idle" and state_of(r) == "starting":
            why = "stands idle and has no brief yet: confirm it as after a start, then dispatch" if since >= 2 else ""
        elif state == "idle" and codex and since >= 0.3:
            why = "ended its turn"
        elif state == "idle" and owes and since >= idle:
            if since < 90 and in_background(agent):
                continue
            why = f"is idle for {since:.0f} minutes and no final report is in the ledger"
        if why:
            if state == "blocked" or state != "gone" and not late:
                tail = read_pane(agent["name"], 30) + ([newest_report(led, r)] if codex and state == "idle" else [])
            told.append(mark + stamp)
            return "\n".join([f"{w} {why} (row: {r['state']}, {r['brief']})", *tail])
    return ""


def against_compacting(led: Ledger, r: dict, agent: dict | None) -> list[str]:
    """Why /compact must not be typed into this worker now, whoever asks for it."""
    w = r["worker"].strip("`")
    if is_codex(led, w):
        return ["a Codex worker is never compacted"]
    if not agent or agent["pane_id"] != r["pane"].strip("`"):
        return ["herdr does not find it in the pane its row records"]
    if not stands(agent):
        return ["it is not idle"]
    typed = input_line(w)
    owes = state_of(r) in ACTIVE and not in_background(agent)
    return [text for bad, text in (
        (state_of(r) in {"starting", "closed"}, f"its row says {r['state']}"),
        (owes, "it owes a report and has nothing running: read its pane first, a report may stand only there"),
        ("pane" in r["state"], "the user is to answer in its pane"),
        (typed is None, "its pane shows no input line"),
        (typed, "somebody's text stands in its input line"),
        (lock_owner(led.run) == w, "it holds the commit lock")) if bad]


def by_itself(led: Ledger) -> bool:
    """False once the user has stopped or narrowed the compacting: then only the orchestrator types it, within their words."""
    return re.match(rf"({FREE}( \(|;|$)|$)", led.field("Compacting workers")) is not None  # a remark may follow


def who_compacts(led: Ledger) -> str:
    return "compacting: " + ("ORCH types it by itself" if by_itself(led) else "only you type it, within the words above")


def shrank(agent: dict, size: int, seconds: int) -> bool:
    """Whether the transcript shows the compaction in this time."""
    end = time.time() + seconds
    while not 0 <= context_of(agent) < size:  # an unknown size shows nothing
        if time.time() > end:
            return False
        time.sleep(1)
    return True


def type_compact(run: str, agent: dict, size: int, wait: bool) -> str:
    w, awaits = agent["name"], awaits_agents(agent)  # then herdr says `working` all the time, and only the transcript shows the end
    slow = wait and not awaits
    more = ["--timeout", "220000"] if slow else ["--until", "working", "--timeout", "20000"]
    got = herdr("agent", "prompt", w, "/compact", "--wait", *more, timeout=230 if slow else 40)
    # From an idle worker herdr's own wait counts if the size could not be read before.
    seen = not wait or (size > 0 or not awaits) and (size <= 0 or shrank(agent, size, 220 if awaits else 10))
    doubt = f"herdr answered {got['error']}" if "error" in got else "" if seen else "its transcript shows none"
    said = f"/compact not confirmed, {doubt}: read its pane, do not type again blind" if doubt else "compacted" if wait else "compact typed"
    with Locked(run):
        led = Ledger(run)
        led.log(f"{said.split(':')[0]}: {w} ({size // 1000}k tokens)")
        led.write()
    return f"{said}: {w} ({size // 1000}k tokens)"


def compact_idle(led: Ledger, live: dict, seen: dict, typed: dict) -> None:
    """The watch's own part: types /compact into workers that wait for an answer or for their own background work."""
    clock = time.time()
    if not by_itself(led):
        return
    for r in led.rows():
        w, agent = r["worker"].strip("`"), live.get(r["worker"].strip("`"))
        if state_of(r) not in {"dispatched", "rework", "waiting", "blocked", "failed"} or not agent or w not in seen or is_codex(led, w):
            continue
        if not stands(agent) or min(clock - seen[w][2], clock - row_time(r)) < 60 * PATIENCE:
            continue
        size = context_of(agent)
        if size < COMPACT_FROM:
            typed.pop(w, None)
        elif clock - typed.get(w, 0) > 3600 and not against_compacting(led, r, agent):  # after a failure not again for an hour
            typed[w] = clock
            type_compact(str(led.run), agent, size, wait=False)


def cmd_watch(a) -> None:
    run = Path(a.run)
    first = watch_file(run)
    while watch_runs(run):  # a fresh beat may be the last one of a watch that was stopped: see whether another follows
        if watch_file(run).get("beat") != first.get("beat"):
            print("a watch already runs")
            return
        time.sleep(0.5)
    old, me = watch_file(run), secrets.token_hex(4)
    seen, told, typed, silent = old.get("seen", {}), old.get("told", [])[-60:], old.get("typed", {}), 0
    (run / "watch.owner").write_text(me, "utf-8")

    def save(beat: float) -> None:
        temp = run / f"watch.{me}.tmp"
        temp.write_text(json.dumps(dict(beat=beat, seen=seen, told=told, typed=typed)), "utf-8")
        for _ in range(20):
            try:
                os.replace(temp, run / "watch.json")
                return
            except PermissionError:
                time.sleep(0.1)

    save(time.time())
    while True:
        live = agents()
        silent = 0 if live is not None else silent + 1
        if live is not None and "herdr" in told:
            told.remove("herdr")
        try:
            said = look(Ledger(a.run), live, seen, told, a.idle) if live is not None else ""
            if live is not None and not said and watch_owner(run, me) == me:
                compact_idle(Ledger(a.run), live, seen, typed)
        except (OSError, KeyError):  # the ledger was being replaced
            said = ""
        if silent >= 10 and "herdr" not in told:
            told.append("herdr")
            said = "herdr has not answered ten times in a row; the workers are not watched until it does"
        if watch_owner(run, me) != me:
            print("another watch took over")
            return
        save(0 if said else time.time())
        if said:
            print(said)
            return
        time.sleep(a.every)


def cmd_compact(a) -> None:
    led, w = Ledger(a.run), full(a.run, a.worker)
    r = led.row(w) or sys.exit(f"{w} is not in the ledger")
    agent = (settled(w) or {}).get(w)
    no = against_compacting(led, r, agent)
    if no:
        sys.exit("nothing typed: " + "; ".join(no))
    said = type_compact(a.run, agent, max(0, context_of(agent)), wait=True)
    print(said)
    sys.exit(0 if said.startswith("compacted") else 1)


def typable(*paths: str) -> None:
    for p in paths:
        if not re.fullmatch(r"C:/[A-Za-z0-9/._-]+", p) or "//" in p or ".." in p:
            sys.exit(f"path with a character that must not be typed: {p}")


def cmd_type(a) -> None:
    led, w = Ledger(a.run), full(a.run, a.worker)
    contract, target = ((p.as_posix()) for p in (SKILL / "references" / "worker-contract-codex.md", Path(a.file).resolve()))
    if not is_codex(led, w):
        sys.exit(f"{w} is not a Codex worker: use SendMessage")
    typable(contract, target)
    if not target.startswith(Path(a.run).resolve().as_posix() + "/") or not Path(target).is_file():
        sys.exit(f"{target} is not a file in the run folder")
    if Path(target).parent.name not in ("briefs", "notes") or not Path(target).name.startswith(w.rsplit("-", 1)[-1] + "-"):
        sys.exit(f"{target} is no brief or note for {w}")
    r, agent = led.row(w), (agents() or {}).get(w)
    if not agent or agent["pane_id"] != r["pane"].strip("`") or not {agent["agent_status"], agent["pane_says"]} <= {"idle", "done"}:
        sys.exit(f"nothing typed: herdr shows {agent and agent['agent_status']} in {agent and agent['pane_id']}, the row names {r['pane']}")
    text = input_line(w, "›")
    if text != "":
        sys.exit("nothing typed: " + ("somebody's text stands in its input line" if text else
                                      "its pane shows no input line; a page of warnings or a menu is the user's to close"))
    with Locked(a.run):
        led = Ledger(a.run)
        led.log(f"typing: {w} {Path(target).name}")
        led.write()
    got = herdr("agent", "prompt", w, f"Read the file {contract} in full, then read the file {target} in full and act on it.",
                "--wait", "--until", "working", "--until", "blocked", "--timeout", "20000", timeout=40)
    with Locked(a.run):
        led = Ledger(a.run)
        word = {"": "typed", "agent_blocked": "refused"}.get(got.get("error", ""), "not confirmed")
        led.log(f"prompt {word}: {w} {Path(target).name}" + (f"; herdr answered {got['error']}" if "error" in got else ""))
        if word != "refused":  # it may have arrived: then the watch has to see the end of that turn
            name = Path(target).stem
            led.set_row(w, state="stopping" if state_of(r) == "stopping" else "dispatched",
                        **({"brief": prefix(led.run) + name} if re.fullmatch(r"w\d+-(b\d+|0)", name) else {}))
        led.write()
    if "error" in got:
        print("\n".join(read_pane(w, 20)))
        sys.exit(f"herdr answered {got['error']} {got['message']}: read the pane above; never type the line again blind")
    print("typed")
    remind(led)


def cmd_close(a) -> None:
    led, w = Ledger(a.run), full(a.run, a.worker)
    r = led.row(w) or sys.exit(f"{w} is not in the ledger")
    pane, live = r["pane"].strip("`"), settled(w) if state_of(r) in OVER and not a.user else agents()
    if not pane_open(led, w):
        sys.exit(f"the pane of {w} is already closed")
    if live is None:
        sys.exit("herdr does not answer")
    agent = live.get(w)
    rests = agent and agent["agent_status"] in ("idle", "done")
    no = [text for bad, text in (
        (state_of(r) not in OVER and not a.user, f"its row says {r['state']}"),
        (agent and agent["pane_id"] != pane, f"herdr finds it in {agent and agent['pane_id']}, not in {pane}"),
        (agent and not rests and not a.user, f"it is {agent and agent['agent_status']}"),
        (rests and not a.user and input_line(w, "›" if is_codex(led, w) else "❯"), "somebody's text stands in its input line"),
        (not agent and pane in live, "another agent runs in its pane"),
        (lock_owner(led.run) == w and not a.user, "it holds the commit lock")) if bad]
    got = {} if no else herdr("pane", "close", pane)
    done = not no and got.get("error") in (None, "pane_not_found")
    text = f"pane closed: {w}" if done else f"close deferred: {w}: " + ("; ".join(no) or f"{got['error']} {got['message']}")
    if done or not led.has(text):
        with Locked(a.run):
            led = Ledger(a.run)
            led.log(text + (f" (the user: {a.user})" if a.user else ""))
            if done and state_of(r) not in OVER:
                led.set_row(w, state="stopped")
            led.write()
    print(text + ("\nit held the commit lock: recovery.md § The commit lock" if done and lock_owner(led.run) == w else ""))
    if "it is working" in no:
        print("the watch tells you when it can be closed" if watch_runs(led.run) else NO_WATCH)
    sys.exit(0 if done else 1)


def cmd_claim(a) -> None:
    run = Path(a.run)
    folder, owner = run / "takeover", run / "takeover" / "owner"
    if not a.address.strip():
        sys.exit("the address is empty: it is the first line of ListAgents")
    if a.done:
        if owner.is_file() and owner.read_text("utf-8").strip() != a.address:
            sys.exit(f"claimed by {owner.read_text('utf-8').strip()}, not by you")
        with Locked(a.run):
            led = Ledger(a.run)
            led.set_field("Orchestrator address", a.address)
            led.log(f"taken over by {a.address}")
            led.write()
        owner.unlink(missing_ok=True)
        if folder.is_dir():
            folder.rmdir()
        (run / "watch.owner").write_text("claimed", "utf-8")  # a watch that an ended session left running sees it and ends
        print("the header names this session now")
        return
    need_herdr()
    mode, foot = own_mode()
    refuse_mode(mode)
    try:
        folder.mkdir()
        owner.write_text(a.address + "\n", "utf-8", newline="\n")
    except FileExistsError:
        who = owner.read_text("utf-8").strip() if owner.is_file() else "nobody named"
        if who != a.address:
            sys.exit(f"claimed by {who}. If ListAgents lists that session, stop and tell the user; otherwise ask the user whether "
                     f"another session is resuming this run, and after their no, if the file still names {who}, delete "
                     f"{owner.as_posix()} and its folder")
    led = Ledger(a.run)
    print(f"claimed; the ledger's orchestrator is {led.field('Orchestrator address')} (if `status` has just shown another, stop)")
    want = led.field("Permission mode").split(" ")[0].strip("`")
    print(f"mode of this session: {mode or 'not readable: ' + foot[:120]}; the workers': {want}"
          + ("" if mode == want else ". THEY DIFFER: message no worker before the user has set this session's mode or said to go on"))


# ---------------------------------------------------------------- commit lock: a folder with a file `owner`

def lock_owner(run: Path) -> str:
    """'' if the lock is free, else the owner's name or 'nobody named'."""
    lock = run / "commit.lock"
    if not lock.exists():
        return ""
    try:
        return (lock / "owner").read_text("utf-8").strip() or "nobody named"
    except OSError as e:
        return "" if not lock.exists() else "nobody named" if isinstance(e, FileNotFoundError) else "an owner that cannot be read"


def take(run: Path, worker: str) -> str:
    lock = run / "commit.lock"
    if not run.is_dir():
        return f"error: no run folder {run}"
    try:
        lock.mkdir()
    except FileExistsError:
        who = lock_owner(run)
        return "taken" if who == worker else f"held by {who}" if who else "free again"
    except OSError as e:
        return f"error: {e}"
    try:
        with open(lock / "owner", "x", encoding="utf-8", newline="\n") as f:
            f.write(worker + "\n")
        return "taken"
    except OSError as e:
        try:
            lock.rmdir()
            return f"error: owner not written, lock removed again: {e}"
        except OSError:
            return f"LEFT BEHIND: owner not written and {lock.as_posix()} not removed: {e}"


def still_his(run: Path, who: str, error: str) -> str:
    """The error if the lock is still this owner's, or that cannot be told; 'held by …' if it is another's by now; '' if it is free."""
    now = lock_owner(run)
    return error if now in (who, "an owner that cannot be read") else now and f"held by {now} by now"


def remove_lock(run: Path, who: str) -> str:
    """Take the lock away in one step, and only while it is this owner's; what `still_his` says if that fails."""
    lock, error = run / "commit.lock", ""
    for turn in range(8):
        aside = run / f"commit.lock.{secrets.token_hex(4)}"
        try:
            with Locked(str(run)):  # of two calls at once the second then sees whose lock it is by now
                if lock_owner(run) != who:
                    return still_his(run, who, "its owner cannot be read")
                if who == "nobody named":
                    lock.rmdir()  # fails if somebody has put his name there in this moment
                    return ""
                os.rename(lock, aside)
        except SystemExit as e:  # by Locked: the run folder cannot be written, or a writer hangs
            return still_his(run, who, str(e))
        except OSError as e:
            error = str(e)
            time.sleep(0.2 * (turn + 1))
            continue
        try:
            (aside / "owner").unlink(missing_ok=True)
            aside.rmdir()
        except OSError:
            pass  # whatever else lies in it stays there, out of the way
        return ""
    return still_his(run, who, error)


def cmd_lock(a) -> None:
    run = Path(a.run).resolve()
    if a.do in ("take", "release") and not a.worker:
        sys.exit("whose lock? give wN")
    worker = full(a.run, a.worker) if a.worker else ""
    if a.do == "take":
        end = time.time() + 60 * a.wait
        while True:
            said = take(run, worker)
            if said == "free again":
                continue
            if not said.startswith("held") or time.time() >= end:
                break
            time.sleep(min(20, max(0.1, end - time.time())))
        print("timeout, still " + said if said.startswith("held") and a.wait else said)
        sys.exit(0 if said == "taken" else 1)
    who = lock_owner(run)
    if a.do == "release":
        if who == "nobody named":  # just being taken, or left by a take that was stopped halfway
            time.sleep(2)
            who = lock_owner(run)
        if who == "nobody named":
            print(f"LEFT BEHIND: {(run / 'commit.lock').as_posix()} names no owner")
            sys.exit(1)
        if who != worker:
            print("not held" if not who else f"not yours: held by {who}")
            sys.exit(0 if not who else 1)
        error = remove_lock(run, who)
        if error.startswith("held by "):  # given back by another call meanwhile, and taken by somebody else
            error = ""
        print("released" if not error else f"LEFT BEHIND: {(run / 'commit.lock').as_posix()}: {error}")
        sys.exit(1 if error else 0)
    if not who:
        print("free")
        return
    if a.do == "clear" and who == "an owner that cannot be read":
        sys.exit("not removed: its owner cannot be read; delete nothing by hand, run `lock show` again. If it still cannot be read "
                 f"after ten minutes, tell the user that nobody can say whose lock {(run / 'commit.lock').as_posix()} is: they decide")
    if a.do == "clear" and who != (worker or "nobody named"):
        sys.exit(f"not removed: held by {who}. Once the user has agreed to clear that lock, name its owner as wN; "
                 "one whose owner is no worker of this run the user clears by hand")
    live, led = agents(), Ledger(a.run)
    root, owner = led.field("Project root"), find(live or {}, led, who)
    try:
        age = (time.time() - (run / "commit.lock").stat().st_mtime) / 60
    except FileNotFoundError:  # given back since the first look
        print("free")
        return
    print(f"held by {who} for {age:.0f} minutes; herdr: "
          + ("no answer" if live is None else owner["agent_status"] if owner else "no such agent"))
    if a.do == "show":
        for title, cmd in (("staged", ["diff", "--cached", "--name-only"]), ("changed", ["diff", "HEAD", "--name-only"])):
            paths = git(root, *cmd).splitlines()
            print(f"{title}:", ", ".join(paths[:200]) or "nothing", f"and {len(paths) - 200} more" if len(paths) > 200 else "")
        return
    if live is None or owner or (who == "nobody named" and age < 2):
        sys.exit("not removed: the owner is alive, or cannot be told yet")
    error = remove_lock(run, who)
    by_hand = f", the user has to clear {(run / 'commit.lock').as_posix()} by hand" if error not in ("", "its owner cannot be read") and lock_owner(run) == who else ""
    print("removed" if not error else f"not removed{by_hand}: {error}" + ("" if by_hand else "; delete nothing by hand, run `lock show` again"))
    sys.exit(1 if error else 0)


def cmd_note(a) -> None:
    folder = Path(a.run) / "status"
    folder.mkdir(exist_ok=True)
    with open(folder / f"{full(a.run, a.worker)}.log", "a", encoding="utf-8", newline="\n") as f:
        f.write(f"{now()} {one_line(a.text)}\n")
    print("noted")


def commits(repo: str, *more: str) -> set[str]:
    return set(git(repo, "rev-list", "--all", *more, "HEAD").split())


def copy_state(copy: Path, theirs: set[str]) -> str:
    size = 0
    for at, _, files in os.walk(copy):
        for f in files:
            try:
                size += os.path.getsize(os.path.join(at, f))
            except OSError:  # gone meanwhile, or a path too long for Windows
                pass
    paths = git(str(copy), "status", "--porcelain", "--ignored").splitlines()
    ignored = sum(x.startswith("!!") for x in paths)
    own = commits(str(copy), "--reflog") - theirs  # with those that a reset has left without a branch
    return (f"{copy.as_posix()}  at {git(str(copy), 'rev-parse', '--short', 'HEAD')}, {size / 1e6:.0f} MB, "
            f"{len(paths) - ignored} changed or new paths, {ignored} ignored, {len(own)} commits that the project does not have")


def cmd_copy(a) -> None:
    led = Ledger(a.run)
    root, who = led.field("Project root"), full(a.run, a.worker) if a.worker else prefix(led.run) + "orchestrator"
    if a.worker and not led.row(who):
        sys.exit(f"{who} is not in the ledger")
    copy = SCRATCH / who / "copy"
    if copy.exists():
        # From the project itself, whatever a trial has made of `origin`.
        done = call("git", "-C", str(copy), "fetch", "-q", root, "+refs/heads/*:refs/remotes/origin/*", timeout=600)
        print("already there" + (f"; fetch failed: {done.stderr.strip()[:300]}" if done.returncode else ", fetched"))
    else:
        try:
            copy.parent.mkdir(parents=True, exist_ok=True)
        except OSError as e:
            sys.exit(f"no copy: {e}")
        done = call("git", "clone", "-q", "--shared", root, str(copy), timeout=600)
        if done.returncode:
            sys.exit(f"no copy: {done.stderr.strip()[:600]}")
    print(copy_state(copy, commits(root)))
    theirs, ours = git(root, "rev-parse", "HEAD"), git(str(copy), "rev-parse", "HEAD")
    if theirs != ours:
        print(f"the project stands at another commit, {theirs[:12]}: switch the copy yourself if the trial needs it")


def cmd_copies(a) -> None:
    led = Ledger(a.run)
    found = sorted(SCRATCH.glob(prefix(led.run) + "*/copy"))
    if not found:
        print("no copy")
        return
    theirs = commits(led.field("Project root"))
    for copy in found:
        try:
            print(copy_state(copy, theirs))
        except SystemExit as e:
            print(f"{copy.as_posix()}  cannot be read: {e}")
    print("Each needs the project's own objects. One to be kept for long is made whole by `git -C <copy> repack -a -d`; "
          "then delete its .git/objects/info/alternates")


def main() -> None:
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help", "help"):
        print(__doc__)
        return
    if any(re.match(r"\S*[\\/]Program(s| Files)[\\/]Git[\\/]", x) for x in sys.argv[2:]):
        sys.exit("nothing done: Git Bash makes a Windows path of a text that begins with a slash; put a word and a space before it")
    p = argparse.ArgumentParser(add_help=False)
    sub = p.add_subparsers(dest="cmd", required=True)

    def add(name, do, *args, **options):
        s = sub.add_parser(name)
        s.set_defaults(do_it=do)
        for x in args:
            s.add_argument(x)
        for k, v in options.items():
            s.add_argument("--" + k, **v)
        return s

    text, flag = dict(default=""), dict(action="store_true")
    add("new", cmd_new, "project", address=dict(required=True), mode=text)
    add("find", cmd_find, "project")
    add("status", cmd_status, "run", events=dict(type=int, default=8))
    once = dict(default="", action=Once)
    add("log", cmd_log, "run", "event", row=once | dict(nargs="+"), item=dict(default=[], action=Each), settle=once, ruling=once,
        compacting=once, **{"no-compact": flag, "last-number": once})
    add("start", cmd_start, "run", "worker", model=text, effort=text, codex=flag, replaces=text)
    add("watch", cmd_watch, "run", idle=dict(type=float, default=10), every=dict(type=float, default=30))
    add("compact", cmd_compact, "run", "worker")
    add("type", cmd_type, "run", "worker", "file")
    add("close", cmd_close, "run", "worker", user=once)
    add("claim", cmd_claim, "run", "address", done=flag)
    add("note", cmd_note, "run", "worker", "text")
    add("copies", cmd_copies, "run")
    add("copy", cmd_copy, "run").add_argument("worker", nargs="?")
    s = sub.add_parser("lock")
    s.set_defaults(do_it=cmd_lock)
    s.add_argument("do", choices=["take", "release", "show", "clear"])
    s.add_argument("run")
    s.add_argument("worker", nargs="?")
    s.add_argument("--wait", type=float, default=0)
    a = p.parse_args()
    a.do_it(a)


if __name__ == "__main__":
    main()
