"""Tests of orch.py with an invented herdr and a throwaway repository. Run: python test_orch.py"""
import importlib.util
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

HERE = Path(__file__).resolve().parent
FAKE = '''
import json, os, sys, time
from pathlib import Path
def patient(do):  # Windows refuses a file for the moment in which another process replaces it
    for _ in range(100):
        try: return do()
        except PermissionError: time.sleep(0.02)
    return do()
f = Path(os.environ["FAKE_STATE"]); s = json.loads(patient(lambda: f.read_text("utf-8"))); a = sys.argv[1:]
def out(x): print(json.dumps({"id": "x", "result": x})); sys.exit(0)
def bad(c): print(json.dumps({"error": {"code": c, "message": c}})); sys.exit(1)
def opt(n): return a[a.index(n) + 1]
def save():
    new = f.with_suffix(".%d" % os.getpid()); new.write_text(json.dumps(s), "utf-8"); patient(lambda: os.replace(new, f))
with open(str(f) + ".calls", "a", encoding="utf-8") as c: c.write(json.dumps(a) + chr(10))
if s.get("down"): bad("no_server")
if a[:2] == ["agent", "list"]: out({"agents": s["agents"]})
if a[:2] == ["pane", "list"]: out({"panes": s["panes"]})
if a[:2] == ["pane", "current"]: out({"pane": {"pane_id": "w1:p1"}})
if a[:2] == ["pane", "layout"]:
    me = [p.get("tab") for p in s["panes"] if p["pane_id"] == opt("--pane")]
    if not me: bad("pane_not_found")
    out({"layout": {"panes": [p for p in s["panes"] if p.get("tab") == me[0]]}})
if a[:2] == ["pane", "split"]:
    if s.get("nosplit"): bad("no_room")
    s["n"] += 1; new = {"pane_id": "w1:p%d" % s["n"], "agent_status": "unknown", "rect": {"x": 100, "y": s["n"], "width": 100, "height": 40}}
    s["panes"].append(new); save(); out({"pane": new})
if a[:2] == ["pane", "close"]:
    s["panes"] = [p for p in s["panes"] if p["pane_id"] != a[2]]; save(); out({})
if a[:2] == ["agent", "start"]:
    s["agents"].append({"name": a[2], "pane_id": opt("--pane"), "agent_status": "idle", "state_change_seq": 1,
                        "agent_session": {"value": "00000000-0000-0000-0000-%012d" % s["n"]}})
    [p.update(agent_status="idle") for p in s["panes"] if p["pane_id"] == opt("--pane")]; save(); out({"agent": {}})
if a[:2] == ["agent", "prompt"]:
    if s.get("refuse"): bad(s["refuse"])
    if a[3] == "/compact" and not s.get("stuck"):
        who = next(x for x in s["agents"] if x["name"] == a[2])
        with open(os.path.join(os.environ["ORCH_PROJECTS"], "p", who["agent_session"]["value"] + ".jsonl"), "a") as f:
            f.write(json.dumps({"type": "system", "subtype": "compact_boundary"}) + chr(10))
    out({"agent": {}})
if a[:2] == ["agent", "read"]:
    lines = s["text"].get(a[2], s["text"]["*"]).split(chr(10))
    print(chr(10).join(lines[-int(opt("--lines")):] if "--lines" in a else lines)); sys.exit(0)
bad("unknown " + " ".join(a))
'''
FOOT = "❯ \n  [Opus 5.6 medium]\n  ⏵⏵ auto mode on (shift+tab to cycle)"
SHELL = {"*": FOOT + " · 1 shell · ↓ to manage"}  # a background command runs: herdr says idle
AGENTS = {"*": "✻ Waiting for 2 background agents to finish\n" + "\n" * 50 + FOOT + " · ↓ to manage\n  ● main\n  ◯ general-purpose  Reading\n"
               "  ◯ Explore  Reading"}  # subagents run: herdr says working (seen 2026-12-26)


class Orch(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix="orch-test-", ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        self.tmp = Path(folder.name)
        (self.tmp / "fake.py").write_text(FAKE, "utf-8")
        self.state = self.tmp / "state.json"
        self.put(agents=[], panes=[{"pane_id": "w1:p1", "agent_status": "working", "rect": {"x": 0, "y": 0, "width": 99, "height": 80}}],
                 n=1, text={"*": FOOT})
        self.repo = self.tmp / "My_Repo"
        self.repo.mkdir()
        self.git("init", "-q")
        (self.repo / "a.txt").write_text("a\n")
        self.git("add", "a.txt")
        self.git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "a")
        self.env = os.environ | {"ORCH_RUNS": str(self.tmp / "runs"), "ORCH_SCRATCH": str(self.tmp / "scratch"), "HERDR_ENV": "1",
                                 "ORCH_HERDR": str(self.tmp / "fake.py"), "ORCH_PATIENCE": "0",
                                 "ORCH_PROJECTS": str(self.tmp / "projects"), "FAKE_STATE": str(self.state), "PYTHONUTF8": "1"}
        said = self.ok("new", self.repo, "--address", "boss [abc123]", text="Do {this}\n## Workers\n| not | a | row |\n")
        self.run_folder = said.split("RUN ")[1].split("\n")[0]
        self.name = said.split("workers ")[1].split("w1")[0]
        self.approve()

    def approve(self):
        common = Path(self.run_folder) / "common.md"
        common.write_text(re.sub("<time; .*>", "2026-01-01T00:00:00Z", common.read_text("utf-8")), "utf-8", newline="\n")
        path = Path(self.run_folder) / "ledger.md"
        path.write_text(self.ledger().replace("Status: pending approval", "Status: approved 2026-01-01T00:00:00Z"), "utf-8", newline="\n")

    def leave(self, worker):
        """This worker has exited; its pane is a plain shell again."""
        gone = next(a for a in self.get("agents") if a["name"] == self.name + worker)
        self.put(agents=[a for a in self.get("agents") if a != gone],
                 panes=[p | {"agent_status": "unknown"} if p["pane_id"] == gone["pane_id"] else p for p in self.get("panes")])

    def size(self, worker, tokens):
        """This worker's transcript ends with a request of so many tokens."""
        folder = self.tmp / "projects" / "p"
        folder.mkdir(parents=True, exist_ok=True)
        name = next(a["agent_session"]["value"] for a in self.get("agents") if a["name"] == self.name + worker)
        with open(folder / f"{name}.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps({"message": {"usage": {"input_tokens": 1, "cache_read_input_tokens": tokens - 1}}}) + "\n")
            f.write(json.dumps({"isSidechain": True, "message": {"usage": {"input_tokens": 7}}}) + "\n")

    def compactions(self, worker="w1"):
        return sum(c[:2] == ["agent", "prompt"] and c[2:4] == [self.name + worker, "/compact"] for c in self.get("calls"))

    def ledger_time(self, worker, stamp):
        path = Path(self.run_folder) / "ledger.md"
        path.write_text(re.sub(rf"(\| {self.name}{worker} \|.*?\| )20\S+Z \|", rf"\g<1>{stamp} |", self.ledger()), "utf-8", newline="\n")

    def git(self, *args):
        subprocess.run(["git", "-C", str(self.repo), *args], check=True, capture_output=True)

    def patient(self, do):
        for _ in range(100):
            try:
                return do()
            except PermissionError:
                time.sleep(0.02)
        return do()

    def put(self, **new):
        old = json.loads(self.patient(lambda: self.state.read_text("utf-8"))) if self.state.exists() else {}
        (self.tmp / "state.new").write_text(json.dumps(old | new), "utf-8")
        self.patient(lambda: os.replace(self.tmp / "state.new", self.state))

    def get(self, key):
        if key == "calls":
            return [json.loads(x) for x in Path(str(self.state) + ".calls").read_text("utf-8").splitlines()]
        return json.loads(self.patient(lambda: self.state.read_text("utf-8")))[key]

    def orch(self, *args, text=""):
        return subprocess.run([sys.executable, str(HERE / "orch.py"), *map(str, args)], input=text, capture_output=True, text=True,
                              encoding="utf-8", env=self.env, timeout=60)

    def ok(self, *args, text=""):
        done = self.orch(*args, text=text)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        return done.stdout

    def no(self, *args, text="x"):
        done = self.orch(*args, text=text)
        self.assertNotEqual(done.returncode, 0, done.stdout)
        return done.stdout + done.stderr

    def ledger(self):
        return (Path(self.run_folder) / "ledger.md").read_text("utf-8")

    def agent(self, worker, **new):
        agents = self.get("agents")
        for a in agents:
            if a["name"] == self.name + worker:
                a.update(new)
        self.put(agents=agents, panes=[p | {k: v for k, v in new.items() if k == "agent_status"}
                                       if any(a["pane_id"] == p["pane_id"] and a["name"] == self.name + worker for a in agents) else p
                                       for p in self.get("panes")])

    def test_new(self):
        self.assertTrue(self.name.startswith("my-repo-"), self.name)
        self.assertIn("Do {this}", self.ledger())
        self.assertIn("Do {this}", (Path(self.run_folder) / "common.md").read_text("utf-8"))
        self.assertIn("mode): auto", self.ledger().replace("(workers must match", "mode").replace("Permission mode ", ""))
        self.put(text={"*": "⏸ plan mode on"})
        self.assertIn("plan", self.no("new", self.repo, "--address", "x"))
        self.put(text={"*": "nothing here"})
        self.assertIn("ask the user", self.no("new", self.repo, "--address", "x"))
        self.assertIn("no git repository", self.no("new", self.tmp, "--address", "x"))
        self.assertIn("not on the C drive", self.no("new", "//host/share", "--address", "x"))
        self.put(text={"*": FOOT})
        said = self.ok("new", self.repo, "--address", "x", text="  indented\nEOF\n")
        folder = said.split("RUN ")[1].split("\n")[0]
        self.assertIn("\n  indented\nEOF\n", (Path(folder) / "common.md").read_text("utf-8"))
        self.assertIn("the user's approval", self.no("start", folder, "w1"))
        self.run_folder = folder
        for status in ("Status: pending approval", "Status:", "", "Status: approved", "Status: pending approval, asked 07:31Z",
                       "Status: revised 2026-01-01T00:00:00Z"):
            self.approve()
            path = Path(folder) / "ledger.md"
            path.write_text(self.ledger().replace("Status: approved 2026-01-01T00:00:00Z", status), "utf-8", newline="\n")
            self.assertIn("no approval", self.no("start", folder, "w1"), status)
            path.write_text(self.ledger().replace(f"## Plan\n\n{status}\n", "## Plan\n\nStatus: pending approval\n"), "utf-8", newline="\n")
        self.approve()
        path.write_text(self.ledger().replace("Status: approved 2026-01-01T00:00:00Z", "Status: approved 2026-01-01T00:00:00Z; pending: "
                                              "import w1; export w12"), "utf-8", newline="\n")
        self.assertIn("as pending", self.no("start", folder, "w1"))
        self.assertIn("as pending", self.no("start", folder, "w12"))
        self.ok("start", folder, "w2")
        self.assertIn("--address is empty", self.no("new", self.repo, "--address", " "))
        (self.tmp / "empty").mkdir()
        subprocess.run(["git", "init", "-q", str(self.tmp / "empty")], check=True, capture_output=True)
        self.assertIn("rev-parse failed", self.no("new", self.tmp / "empty", "--address", "x"))
        self.put(down=True)
        self.assertIn("herdr route is unavailable", self.no("new", self.repo, "--address", "x", "--mode", "auto"))

    def test_start_names_panes_and_cap(self):
        out = self.ok("start", self.run_folder, "w1")
        self.assertIn(f"address for SendMessage: {self.name}w1-w1:p2", out)
        begun = next(c for c in self.get("calls") if c[:2] == ["agent", "start"])
        self.assertEqual(begun[begun.index("--effort") + 1], "medium")
        self.assertNotIn("--model", begun)
        self.assertTrue(all(" " not in x for x in begun))
        self.ok("start", self.run_folder, "w2", "--model", "sonnet")
        begun = [c for c in self.get("calls") if c[:2] == ["agent", "start"]][-1]
        self.assertEqual((begun[begun.index("--effort") + 1], begun[begun.index("--model") + 1]), ("high", "sonnet"))
        splits = [c for c in self.get("calls") if c[:2] == ["pane", "split"]]
        self.assertIn("--current", splits[0])
        self.assertIn("down", splits[1])
        self.assertIn("already", self.no("start", self.run_folder, "w1"))
        self.ok("start", self.run_folder, "w3")
        self.ok("start", self.run_folder, "w4")
        self.assertIn("hard cap", self.no("start", self.run_folder, "w5"))
        self.ok("log", self.run_folder, "x", "--row", "w4", "state=rework 1", "verdict=rework count: 1")
        self.assertIn("still lives", self.no("start", self.run_folder, "w5", "--replaces", "w4"))
        self.assertIn("not in the ledger", self.no("start", self.run_folder, "w5", "--replaces", "w9"))
        self.assertIn("no space", self.no("start", self.run_folder, "w5", "--model", "a b"))
        self.assertIn("no name of this run", self.no("start", self.run_folder, "other-1234-w5"))
        self.assertNotIn("w5", self.ledger())
        self.assertEqual(len(self.get("panes")), 5, "a refused start opens no pane")
        lost = self.get("agents")
        self.put(agents=[a for a in lost if a["name"] != self.name + "w4"])
        self.assertIn("still lives", self.no("start", self.run_folder, "w5", "--replaces", "w4"), "its pane still shows an agent")
        self.put(agents=lost)
        self.leave("w4")
        self.ok("start", self.run_folder, "w5", "--replaces", "w4")
        self.ok("log", self.run_folder, "x", "--row", "w3", "state=accepted")
        self.assertIn("hard cap", self.no("start", self.run_folder, "w6"))  # accepted, but it still lives
        lost = self.get("agents")
        self.put(agents=[a for a in lost if a["name"] != self.name + "w3"])
        self.assertIn(self.name + "w3", self.no("start", self.run_folder, "w6"), "only its pane still shows it")
        self.put(agents=lost)
        rows = [x for x in self.ledger().splitlines() if x.startswith(f"| {self.name}")]
        self.assertIn("closed", rows[3])
        self.assertIn("rework count: 1", rows[4])
        self.assertEqual(self.ledger().count("| not | a | row |"), 1)

    def test_start_twice(self):
        self.ok("log", self.run_folder, "starting", "--row", "w1", "state=starting")
        self.assertIn("by another call", self.no("start", self.run_folder, "w1"))
        self.ledger_time("w1", "2026-01-01T00:00:00Z")  # that call was broken off long ago
        self.put(nosplit=True)
        self.assertIn("nothing was started", self.no("start", self.run_folder, "w1"))
        self.put(nosplit=False)
        self.ok("start", self.run_folder, "w1")

    def test_panes_in_no_column(self):
        def pane(worker, **new):
            row = next(x for x in self.ledger().splitlines() if x.startswith(f"| {self.name}{worker} "))
            self.put(panes=[p | new if p["pane_id"] in row else p for p in self.get("panes")])
        self.assertNotIn("NO COLUMN", self.ok("start", self.run_folder, "w1"))
        self.assertNotIn("NO COLUMN", self.ok("start", self.run_folder, "w2"))
        pane("w1", tab="other")
        self.assertIn("NO COLUMN", self.ok("start", self.run_folder, "w3"))
        self.assertNotIn("NO COLUMN", self.ok("start", self.run_folder, "w4"), "said once in a run")
        path = Path(self.run_folder) / "ledger.md"
        path.write_text(self.ledger().replace("panes in no column", "x"), "utf-8", newline="\n")
        self.leave("w3")
        self.put(panes=[p for p in self.get("panes") if p.get("tab") != "other"])  # the user has closed the pane of w1
        self.assertNotIn("NO COLUMN", self.ok("start", self.run_folder, "w5", "--replaces", "w3"))
        self.leave("w2")
        pane("w4", rect={"x": 300, "y": 1, "width": 50, "height": 9})
        self.assertIn("NO COLUMN", self.ok("start", self.run_folder, "w6", "--replaces", "w2"))

    def test_copy(self):
        self.assertIn("no copy", self.ok("copies", self.run_folder))
        self.assertIn("not in the ledger", self.no("copy", self.run_folder, "w1"))
        self.ok("log", self.run_folder, "x", "--row", "w1", "state=dispatched")
        said = self.ok("copy", self.run_folder, "w1")
        copy = self.tmp / "scratch" / (self.name + "w1") / "copy"
        self.assertTrue(said.startswith(copy.as_posix() + "  at "), said)
        self.assertNotIn("another commit", said)
        self.assertIn("0 changed or new paths, 0 ignored, 0 commits that", said)
        self.assertTrue((copy / ".git" / "objects" / "info" / "alternates").is_file(), "shares the project's objects")
        (copy / ".gitignore").write_text("*.tmp\n")
        (copy / "b.tmp").write_text("b\n")
        me = ["-c", "user.name=t", "-c", "user.email=t@t"]
        subprocess.run(["git", "-C", str(copy), *me, "commit", "-q", "--allow-empty", "-m", "own"], check=True, capture_output=True)
        subprocess.run(["git", "-C", str(copy), "remote", "set-url", "origin", str(self.tmp / "nowhere")], check=True, capture_output=True)
        self.git(*me, "commit", "-q", "--allow-empty", "-m", "new in the project")
        again = self.ok("copy", self.run_folder, "w1")
        self.assertIn("already there, fetched", again)
        seen = subprocess.run(["git", "-C", str(copy), "rev-list", "--all"], capture_output=True, text=True).stdout
        self.assertEqual(len(seen.split()), 3, "its own commit and both of the project, whatever `origin` says")
        self.assertIn("the project stands at another commit", again)
        self.assertIn("1 changed or new paths, 1 ignored, 1 commits that", again)
        self.git("fetch", "-q", str(copy), "HEAD:refs/heads/taken")
        self.assertIn("0 commits that", self.ok("copies", self.run_folder), "the project has them now")
        self.assertIn("orchestrator/copy", self.ok("copy", self.run_folder))
        self.assertEqual(self.ok("copies", self.run_folder).count("/copy  at "), 2)
        subprocess.run(["git", "-C", str(copy), *me, "commit", "-q", "--allow-empty", "-m", "left"], check=True, capture_output=True)
        subprocess.run(["git", "-C", str(copy), "reset", "-q", "--soft", "HEAD~1"], check=True, capture_output=True)
        self.assertIn("1 commits that", self.ok("copies", self.run_folder), "no branch names it any more")
        subprocess.run(["git", "-C", str(copy), "repack", "-q", "-a", "-d"], check=True, capture_output=True)
        (copy / ".git" / "objects" / "info" / "alternates").unlink()  # as the list says: now it needs the project no more
        subprocess.run(["git", "-C", str(copy), "fsck", "--full"], check=True, capture_output=True)
        self.assertIn("1 commits that", self.ok("copies", self.run_folder))
        (self.tmp / "scratch" / (self.name + "orchestrator") / "copy" / ".git" / "objects" / "info" / "alternates").write_text("")
        said = self.ok("copies", self.run_folder)
        self.assertIn("orchestrator/copy  cannot be read: git", said)
        self.assertIn("w1/copy  at ", said)
        self.assertEqual(subprocess.run(["git", "-C", str(self.repo), "status", "--porcelain"], capture_output=True, text=True).stdout, "")

    def test_log_and_status(self):
        self.ok("start", self.run_folder, "w1")
        out = self.ok("log", self.run_folder, "sent: w1 b1", "--row", "w1", "state=dispatched", "brief=b1|x")
        self.assertIn("NO WATCH RUNS", out)
        self.ok("log", self.run_folder, "again", "--row", "w1", "commits=abc")
        self.assertIn("b1\\|x | dispatched", self.ledger())
        for row in (["w1", "colour=red"], ["w1", "worker=w2"], ["w1"]):
            self.assertIn("wants wN", self.no("log", self.run_folder, "x", "--row", *row))
        for other in ("../w1", "other-1234-w1"):
            self.assertIn("no name of this run", self.no("note", self.run_folder, other, "x"))
        text = self.ledger().replace("## Items for the user\n", "## Items for the user\n\n- [ ] decide A\n- [x] old B\n")
        (Path(self.run_folder) / "ledger.md").write_text(text, "utf-8", newline="\n")
        self.ok("note", self.run_folder, "w1", "half way")
        (Path(self.run_folder) / "status" / f"{self.name}w2.log").write_text("")
        self.ok("start", self.run_folder, "w2")
        out = self.ok("status", self.run_folder)
        for x in ("decide A", "half way", "herdr: idle", "dispatched", "lock: free"):
            self.assertIn(x, out)
        self.assertNotIn("old B", out)
        self.assertNotIn("run opened", self.ok("status", self.run_folder, "--events", "0"))
        self.assertLess(self.ledger().index("again"), self.ledger().index("## Items for the user"))

    def test_numbers_of_items(self):
        out = self.ok("log", self.run_folder, "asked", "--item", "which licence", "--item", "push: command above")
        self.assertRegex(out, r"for the user: #1 \S+ which licence\nfor the user: #2 \S+ push")
        out = self.ok("log", self.run_folder, "A", "--settle", "#2")
        self.assertRegex(out, r"settled: #2 \S+ push: command above\n")
        self.assertRegex(self.ledger(), r"- \[x\] #2 \S+ push: command above \(settled \S+ A\)")
        for k in range(3, 13):  # a settled number is not given again
            self.assertIn(f"for the user: #{k} ", self.ok("log", self.run_folder, "asked", "--item", f"question {k}"))
        before = self.ledger()
        for wrong in ("#2", "#1 #2", "#13", "#0"):  # settled, one of two settled, never given
            self.assertIn("the open items are: ", self.no("log", self.run_folder, "x", "--settle", wrong))
        for bare in ("12", "#1, 12", "1 12"):  # one open item holds each of them
            self.assertIn("wants its #", self.no("log", self.run_folder, "x", "--settle", bare))
        self.assertEqual(before, self.ledger())
        self.ok("log", self.run_folder, "1 yes, 12 no", "--settle", "#1、#12")
        self.assertRegex(self.ledger(), r"- \[x\] #1 .*\(settled \S+ 1 yes, 12 no\)")
        self.assertRegex(self.ledger(), r"- \[x\] #12 .*\(settled")
        self.assertEqual(self.ledger().count("(settled"), 3)
        out = self.ok("log", self.run_folder, "nothing new")
        self.assertNotIn("for the user", out)
        self.assertNotIn("settled", out)

    def test_numbers_and_edits_by_hand(self):
        ledger = Path(self.run_folder) / "ledger.md"
        self.ok("log", self.run_folder, "asked", "--item", "one", "--item", "two", "--item", "three")
        text = self.ledger().replace("- [ ] #3 ", "- [x] (ANSWERED 2026-12-26) #3 ").replace("- [ ] #2 ", "- [closed 2026-12-26] #2 ")
        ledger.write_bytes(text.replace("\n", "\r\n").encode())
        self.assertIn("for the user: #4 ", self.ok("log", self.run_folder, "asked", "--item", "four"))
        self.assertIn("Last number for the user: 4\n", self.ok("status", self.run_folder))
        raw = ledger.read_bytes()
        self.assertEqual(raw.count(b"\n"), raw.count(b"\r\n"))
        ledger.write_bytes(raw.replace(b"- [ ] #4 ", b"- [ ] #9 "))  # written by hand, the header forgotten
        self.assertIn("for the user: #10 ", self.ok("log", self.run_folder, "asked", "--item", "ten"))
        raw = ledger.read_bytes()
        ledger.write_bytes(raw.replace(b"for the user: 10", b"for the user: #10 (by hand)"))
        self.assertIn("Last number for the user: 10\n", self.ok("status", self.run_folder))
        twice = raw.replace(b"- [ ] #1 ", b"- [ ] #10 ")
        ledger.write_bytes(twice)
        for wrong in ("#10", "#1 #10"):  # #10 stands at two open items, #1 at none
            self.assertIn("the open items are: #10, #10", self.no("log", self.run_folder, "x", "--settle", wrong))
        self.assertEqual(twice, ledger.read_bytes())
        jobs = [threading.Thread(target=self.ok, args=("log", self.run_folder, "asked", "--item", f"a{i}", "--item", f"b{i}")) for i in range(6)]
        [j.start() for j in jobs]
        [j.join() for j in jobs]
        numbers = re.findall(r"- \[ \] #(\d+) \S+ [ab]\d", self.ledger())
        self.assertEqual(sorted(map(int, numbers)), list(range(11, 23)))

    def test_numbers_in_a_run_from_before(self):
        ledger = Path(self.run_folder) / "ledger.md"
        old = "- [ ] (added 2026-12-22) old note of 168 pages\n- [x] question 167: old\n- [ ] 2026-12-24T00:00:00Z question 168 (asked): may it?\n"
        text = self.ledger().replace("- Last number for the user: 0\n", "").replace("## Items for the user\n", "## Items for the user\n\n" + old)
        ledger.write_text(text, "utf-8", newline="\n")
        self.assertIn("--last-number", self.ok("status", self.run_folder))
        out = self.ok("log", self.run_folder, "asked", "--item", "a new one")
        self.assertIn("--last-number", out)
        self.assertRegex(out, r"for the user: 2\S+ a new one")
        self.assertIn(old, self.ledger())
        before = self.ledger()
        for wrong in (["--settle", "168"], ["--settle", "#168"], ["--last-number", "x"]):
            self.assertIn("nothing logged", self.no("log", self.run_folder, "x", *wrong))
        self.assertEqual(before, self.ledger())
        ledger.write_text(before.replace("- [ ] 2026-12-24", "- [ ] #168 2026-12-24"), "utf-8", newline="\n")  # as the message says
        self.assertIn("not below the 168", self.no("log", self.run_folder, "x", "--last-number", "100"))
        self.assertNotIn("NO NUMBERS", self.ok("log", self.run_folder, "the series stands at 168", "--last-number", "168"))
        self.assertIn("Last number for the user: 168\n", self.ok("status", self.run_folder))
        out = self.ok("log", self.run_folder, "asked again", "--item", "a new one", "--settle", "a new one")
        self.assertRegex(out, r"settled: 2\S+ a new one\nfor the user: #169 ")
        self.assertIn("settled: #168 2026-12-24", self.ok("log", self.run_folder, "A", "--settle", "#168"))
        self.assertIn("- [ ] (added 2026-12-22) old note of 168 pages\n- [x] question 167: old\n", self.ledger())
        self.assertIn("not below the 169", self.no("log", self.run_folder, "x", "--last-number", "168"))

    def test_states_items_rulings(self):
        self.ok("start", self.run_folder, "w1")
        self.assertIn("no row state", self.no("log", self.run_folder, "never", "--row", "w1", "state=progress"))
        self.assertNotIn("never", self.ledger())
        self.ok("log", self.run_folder, "asked", "--item", "licence of the page: question above", "--ruling", "no new files, whole run")
        self.ok("log", self.run_folder, "asked", "--item", "push: command in the final report")
        out = self.ok("status", self.run_folder)
        self.assertIn("): 2\n", out)
        self.assertIn("no new files, whole run", out)
        self.assertIn("2 open items", self.no("log", self.run_folder, "x", "--settle", "e"))
        before = self.ledger()
        for twice in (["--settle", "A", "--settle", "B"], ["--row", "w1", "state=ready", "--row", "w2", "state=ready"], ["--ruling", " "]):
            self.assertIn("once per call", self.no("log", self.run_folder, "x", *twice))
        self.assertIn("--item is empty", self.no("log", self.run_folder, "x", "--item", "A", "--item", " "))
        self.assertIn("event is empty", self.no("log", self.run_folder, ""))
        self.assertEqual(before, self.ledger())
        self.ok("log", self.run_folder, "MIT", "--settle", "licence of")
        out = self.ok("status", self.run_folder)
        self.assertNotIn("licence of the page", out)
        self.assertIn("push: command", out)
        self.assertRegex(self.ledger(), r"- \[x\] #1 \S+ licence of the page: question above \(settled \S+ MIT\)")
        self.ok("log", self.run_folder, "x", "--item", "see 'C:/a  b.md'\n and answer", "--ruling", "only C:/a  b.md")
        self.assertIn("see 'C:/a  b.md' and answer", self.ledger())
        self.ok("log", self.run_folder, "x", "--settle", "see 'C:/a  b.md'\nand")
        self.assertIn("Z only C:/a  b.md\n", self.ledger())
        before = self.ledger()
        for made in ("C:/Program Files/Git/docs is off limits", "(C:/Program Files/Git/docs)", r"C:\Program Files\Git\docs;C:\Program Files\Git\src",
                     "C:/Users/a/AppData/Local/Programs/Git/docs"):  # what Git Bash makes of /docs
            self.assertIn("begins with a slash", self.no("log", self.run_folder, "x", "--ruling", made))
        self.assertEqual(before, self.ledger())
        self.ok("log", self.run_folder, "x", "--ruling", "user: /docs is off limits, C:/Program Files/Git/bin too")

    def test_parallel_logs_lose_nothing(self):
        jobs = [threading.Thread(target=self.ok, args=("log", self.run_folder, f"event-{i}-")) for i in range(8)]
        [j.start() for j in jobs]
        [j.join() for j in jobs]
        self.assertTrue(all(f"event-{i}-" in self.ledger() for i in range(8)))

    def module(self):
        spec = importlib.util.spec_from_file_location("orch", HERE / "orch.py")
        orch = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(orch)
        return orch

    def test_ledger_lock_outlives_its_age(self):
        with self.module().Locked(self.run_folder) as held:
            os.utime(held.path, (1, 1))
            self.assertRaises(PermissionError, held.path.unlink)
        self.assertFalse(held.path.exists())
        held.path.write_text("")  # its process has ended
        os.utime(held.path, (1, 1))
        self.ok("log", self.run_folder, "after a dead writer")

    def test_find(self):
        self.assertTrue(self.ok("find", self.repo).startswith("open"))
        self.ok("log", self.run_folder, "final report given")
        self.assertTrue(self.ok("find", self.repo).startswith("ended"))
        self.ok("log", self.run_folder, "stop lifted: go on")
        self.assertTrue(self.ok("find", self.repo).startswith("open"))
        self.assertIn("no run", self.ok("find", self.tmp))

    def watch(self, *more):
        return self.ok("watch", self.run_folder, "--every", "0.05", *more)

    def test_watch(self):
        self.ok("start", self.run_folder, "w1")
        self.ok("start", self.run_folder, "w10")
        self.ok("log", self.run_folder, "s", "--row", "w1", "state=dispatched")
        self.ok("log", self.run_folder, "s", "--row", "w10", "state=accepted")
        self.agent("w1", agent_status="done")
        self.assertIn(f"{self.name}w1 is idle", self.watch("--idle", "0"))
        self.agent("w1", agent_status="idle")
        self.assertTrue(self.quiet("--idle", "0"), "done and then idle is one standstill")
        # the same standstill is told once; a new state is told again
        self.agent("w1", agent_status="working", state_change_seq=2)
        job = threading.Thread(target=lambda: setattr(self, "said", self.watch("--idle", "0.01")))
        job.start()
        self.rounds(job)
        self.assertIn("already", self.ok("watch", self.run_folder))
        self.assertNotIn("NO WATCH", self.ok("log", self.run_folder, "quiet"))
        self.put(text=AGENTS)
        self.rounds(job)
        self.assertTrue(job.is_alive(), "a worker that waits for its own subagents is left alone")
        self.put(text=SHELL)
        self.agent("w1", agent_status="idle", state_change_seq=3)
        self.rounds(job)
        self.assertTrue(job.is_alive(), "a worker that waits for its own background command is left alone")
        self.put(text={"*": FOOT})
        job.join(20)
        self.assertIn("no final report", self.said)

    def record(self, worker, *state, told=()):
        """The watch's memory: this worker has stood in this state for 100 minutes."""
        (Path(self.run_folder) / "watch.json").write_text(
            json.dumps({"beat": 0, "told": list(told), "seen": {self.name + worker: [*state, time.time() - 6000]}}))

    def rounds(self, job, number=4):
        """Waits until the running watch has written its record so many times more, or has ended."""
        beats, end = set(), time.time() + 50
        while job.is_alive() and len(beats) <= number and time.time() < end:
            try:
                beats.add(json.loads((Path(self.run_folder) / "watch.json").read_text("utf-8"))["beat"])
            except (OSError, ValueError):
                pass
            time.sleep(0.02)

    def quiet(self, *more):
        """True if a watch says nothing for some rounds; it is ended the way a takeover ends one."""
        job = threading.Thread(target=lambda: setattr(self, "said", self.watch(*more)))
        job.start()
        self.rounds(job)
        silent = job.is_alive()
        self.ok("claim", self.run_folder, "boss [abc123]", "--done")
        job.join(20)
        self.assertFalse(job.is_alive(), "a takeover ends a watch that was left running")
        return silent and "took over" in self.said

    def test_watch_that_writes_while_it_is_taken_over(self):
        self.ok("start", self.run_folder, "w1")
        self.ok("log", self.run_folder, "s", "--row", "w1", "state=dispatched")
        job = threading.Thread(target=lambda: setattr(self, "said", self.ok("watch", self.run_folder, "--every", "3")))
        job.start()
        self.rounds(job, 1)
        record = Path(self.run_folder) / "watch.json"
        before = record.read_text("utf-8")
        self.ok("claim", self.run_folder, "boss [abc123]", "--done")
        record.write_text(before, "utf-8")  # the old watch had begun to write its record before the claim
        self.assertNotIn("already", self.ok("watch", self.run_folder, "--idle", "0"), "a new watch need not wait for the old one")
        job.join(20)
        self.assertFalse(job.is_alive())
        self.assertIn("took over", self.said)

    def test_watch_counts_from_the_row(self):
        self.ok("start", self.run_folder, "w1")
        self.ok("log", self.run_folder, "rework", "--row", "w1", "state=dispatched")
        self.record("w1", 1, "idle")
        self.assertTrue(self.quiet(), "an old standstill before new work is no finding")
        self.put(text=AGENTS)
        self.agent("w1", agent_status="working")
        self.ledger_time("w1", "2026-01-01T00:00:00Z")
        self.record("w1", 1, "idle")
        self.assertIn("is idle for 100 minutes", self.watch(), "herdr says working, but it only waits for its subagents")

    def test_watch_after_a_stopped_one(self):
        self.ok("start", self.run_folder, "w1")
        self.ok("log", self.run_folder, "s", "--row", "w1", "state=dispatched")
        (Path(self.run_folder) / "watch.json").write_text(json.dumps({"beat": time.time() - 98, "seen": {}, "told": []}))
        self.assertIn("is idle", self.watch("--idle", "0"))

    def test_watch_paused_and_stopping(self):
        self.ok("start", self.run_folder, "w1")
        for state in ("waiting", "ready", "failed"):
            self.ok("log", self.run_folder, "s", "--row", "w1", f"state={state}")
            self.record("w1", 1, "idle")
            self.assertTrue(self.quiet("--idle", "0"), state)
        self.ok("log", self.run_folder, "stop sent: w1", "--row", "w1", "state=stopping")
        self.assertIn("is idle", self.watch("--idle", "0"))
        self.ok("log", self.run_folder, "s", "--row", "w1", "state=blocked")
        self.leave("w1")
        self.record("w1", 0, "gone")
        self.assertIn("has exited", self.watch())
        self.assertTrue(self.quiet(), "an exit is told once")

    def test_watch_tells_when_a_deferred_close_can_be_made(self):
        self.ok("start", self.run_folder, "w1")
        self.ok("log", self.run_folder, "s", "--row", "w1", "state=accepted")
        with open(Path(self.run_folder) / "ledger.md", "r+", encoding="utf-8", newline="\n") as f:
            text = f.read().replace("run opened\n", f"run opened\n- 2026-01-01T00:00:00Z close deferred: {self.name}w1: it is working\n")
            f.seek(0)
            f.write(text)
        self.agent("w1", agent_status="working", state_change_seq=2)
        self.assertTrue(self.quiet())
        self.agent("w1", agent_status="idle", state_change_seq=3)
        self.assertIn("can be closed now", self.watch())
        self.assertTrue(self.quiet(), "told once")
        self.agent("w1", agent_status="blocked", state_change_seq=4)
        self.record("w1", 4, "blocked")
        self.assertIn("at a dialog", self.watch(), "also when only its close is still due")

    def test_watch_past_the_first_dialog(self):
        self.ok("start", self.run_folder, "w1")
        self.assertTrue(self.quiet("--idle", "0"), "the orchestrator is just about to confirm it")
        self.ledger_time("w1", "2026-01-01T00:00:00Z")
        self.record("w1", 1, "idle")
        self.assertIn("has no brief yet", self.watch())

    def test_watch_without_herdr(self):
        self.ok("start", self.run_folder, "w1")
        self.ok("log", self.run_folder, "s", "--row", "w1", "state=dispatched")
        self.put(down=True)
        self.assertIn("not answered", self.watch())
        self.assertTrue(self.quiet(), "told once")
        self.put(down=False)
        self.assertIn("is idle", self.watch("--idle", "0"))

    def test_watch_dialog_and_exit(self):
        self.ok("start", self.run_folder, "w1")
        self.ok("log", self.run_folder, "s", "--row", "w1", "state=dispatched")
        panes = [p | {"agent_status": "blocked"} if p["pane_id"] == "w1:p2" else p for p in self.get("panes")]
        self.put(panes=panes)  # as at the folder-trust dialog: only the pane list says so
        record = Path(self.run_folder) / "watch.json"
        record.write_text(json.dumps({"beat": 0, "told": [], "seen": {self.name + "w1": [1, "blocked", time.time() - 99]}}))
        self.assertIn("at a dialog", self.watch())
        named = self.get("agents")
        self.put(agents=[])  # herdr has lost its name, its pane still shows the dialog
        record.write_text(json.dumps({"beat": 0, "told": [], "seen": {self.name + "w1": [0, "blocked", time.time() - 99]}}))
        self.assertIn("at a dialog", self.watch())
        self.put(agents=named)
        self.leave("w1")
        record.write_text(json.dumps({"beat": 0, "told": [], "seen": {self.name + "w1": [0, "gone", time.time() - 99]}}))
        self.assertIn("has exited", self.watch())

    def test_lock(self):
        self.assertIn("taken", self.ok("lock", "take", self.run_folder, "w1"))
        self.assertEqual((Path(self.run_folder) / "commit.lock/owner").read_bytes(), (self.name + "w1\n").encode())
        self.assertIn(f"held by {self.name}w1", self.no("lock", "take", self.run_folder, "w2"))
        self.assertIn("timeout", self.no("lock", "take", self.run_folder, "w2", "--wait", "0.02"))
        self.assertIn("not yours", self.no("lock", "release", self.run_folder, "w2"))
        self.put(agents=[{"name": self.name + "w1", "pane_id": "w1:p1", "agent_status": "idle"}])
        self.assertIn("alive", self.no("lock", "clear", self.run_folder, "w1"))
        self.assertIn("released", self.ok("lock", "release", self.run_folder, "w1"))
        self.assertIn("not held", self.ok("lock", "release", self.run_folder, "w1"))
        self.ok("lock", "take", self.run_folder, "w3")
        (self.repo / "a.txt").write_text("b\n")
        self.assertRegex(self.ok("lock", "show", self.run_folder), r"staged: nothing.*\nchanged: a.txt")
        for other in ([], ["w2"]):
            self.assertIn(f"held by {self.name}w3", self.no("lock", "clear", self.run_folder, *other), "not the lock the user has seen")
        self.assertIn("removed", self.ok("lock", "clear", self.run_folder, "w3"))
        self.assertEqual(list(Path(self.run_folder).glob("commit.lock*")), [])
        (Path(self.run_folder) / "commit.lock").mkdir()
        self.assertIn("nobody named", self.no("lock", "take", self.run_folder, "w1"))
        self.assertIn("cannot be told yet", self.no("lock", "clear", self.run_folder))
        (Path(self.run_folder) / "commit.lock" / "owner").write_text("somebody-else\n")
        self.assertIn("held by somebody-else", self.no("lock", "clear", self.run_folder))
        (Path(self.run_folder) / "commit.lock" / "owner").unlink()
        self.assertIn("LEFT BEHIND", self.no("lock", "release", self.run_folder, "w1"), "a take that was stopped halfway")
        os.utime(Path(self.run_folder) / "commit.lock", (1, 1))
        self.assertIn("removed", self.ok("lock", "clear", self.run_folder))
        self.ok("lock", "take", self.run_folder, "w1")
        (Path(self.run_folder) / "commit.lock" / "other.txt").write_text("x")
        self.assertIn("released", self.ok("lock", "release", self.run_folder, "w1"))
        self.assertEqual([x.name for x in Path(self.run_folder).glob("commit.lock.*/*")], ["other.txt"], "nothing else is deleted")
        (Path(self.run_folder) / "commit.lock").mkdir()
        self.assertIn("free", self.ok("lock", "show", self.run_folder) if not (Path(self.run_folder) / "commit.lock").rmdir() else "")

    def test_release_that_cannot_write(self):
        self.ok("lock", "take", self.run_folder, "w1")
        path = Path(self.run_folder) / "ledger.lock"
        held = os.open(path, os.O_CREAT | os.O_EXCL)
        self.assertRegex(self.no("lock", "release", self.run_folder, "w1"), r"^LEFT BEHIND: \S+/commit\.lock: .*ledger\.lock")
        os.close(held)
        path.unlink()
        self.assertIn("released", self.ok("lock", "release", self.run_folder, "w1"))

    def test_lock_that_is_no_longer_his(self):
        orch, run, owner = self.module(), Path(self.run_folder), Path(self.run_folder) / "commit.lock/owner"
        w1, w2 = self.name + "w1", self.name + "w2"

        class Stuck:
            """The ledger cannot be locked, and `then` happens to the commit lock meanwhile."""
            def __init__(self, _): pass
            def __enter__(self): self.then(); sys.exit("ledger.lock: stuck")
            def __exit__(self, *_): pass

        def free(): owner.unlink(); owner.parent.rmdir()
        def taken(): owner.write_text(w2 + "\n", "utf-8")
        def nothing(): pass

        def say(do, then, real=False):
            owner.parent.mkdir(exist_ok=True)
            owner.write_text(w1 + "\n", "utf-8")
            Stuck.then = staticmethod(then)
            before = orch.Locked

            class Late(before):
                """The ledger can be locked, but `then` happens first."""
                def __enter__(self): then(); return super().__enter__()

            said = io.StringIO()
            with mock.patch.object(orch, "Locked", Late if real else Stuck), mock.patch.object(orch, "agents", dict), \
                    redirect_stdout(said), self.assertRaises(SystemExit) as end:
                orch.cmd_lock(SimpleNamespace(run=str(run), do=do, worker="w1", wait=0))
            return end.exception.code, said.getvalue().strip().splitlines()[-1]

        path = (run / "commit.lock").resolve().as_posix()
        again = "; delete nothing by hand, run `lock show` again"
        for real in (False, True):
            self.assertEqual(say("release", free, real), (0, "released"))
            self.assertEqual(say("release", taken, real), (0, "released"), "another worker's lock is not left behind")
            self.assertEqual(orch.lock_owner(run), w2)
            self.assertEqual(say("clear", free, real), (0, "removed"))
            self.assertEqual(say("clear", taken, real), (1, f"not removed: held by {w2} by now{again}"), "nobody is sent to delete it")
            self.assertEqual(orch.lock_owner(run), w2)
        self.assertEqual(say("release", nothing), (1, f"LEFT BEHIND: {path}: ledger.lock: stuck"))
        self.assertEqual(say("clear", nothing), (1, f"not removed, the user has to clear {path} by hand: ledger.lock: stuck"))
        with mock.patch.object(orch, "lock_owner", side_effect=[w1, "an owner that cannot be read"]):
            self.assertEqual(say("release", nothing), (1, f"LEFT BEHIND: {path}: ledger.lock: stuck"), "in doubt it is still his")
        unread = "an owner that cannot be read"
        for do, start, end in (("release", f"LEFT BEHIND: {path}", ""), ("clear", "not removed", again)):
            with mock.patch.object(orch, "lock_owner", side_effect=[w1, unread, unread, unread]):
                self.assertEqual(say(do, nothing, True), (1, f"{start}: its owner cannot be read{end}"))
        for do, start in (("release", f"LEFT BEHIND: {path}"), ("clear", f"not removed, the user has to clear {path} by hand")):
            with mock.patch.object(orch.os, "rename", side_effect=PermissionError("in use")), mock.patch.object(orch.time, "sleep"):
                self.assertEqual(say(do, nothing, True), (1, f"{start}: in use"))
            self.assertEqual(orch.lock_owner(run), w1)

    def test_lock_whose_owner_cannot_be_read(self):
        lock = Path(self.run_folder) / "commit.lock"
        (lock / "owner").mkdir(parents=True)  # a folder of that name cannot be read as a file
        os.utime(lock, (1, 1))
        self.assertIn("held by an owner that cannot be read", self.ok("lock", "show", self.run_folder))
        for worker in ([], ["w1"]):
            said = self.no("lock", "clear", self.run_folder, *worker)
            self.assertIn("not removed: its owner cannot be read; delete nothing by hand, run `lock show` again", said)
            self.assertIn("after ten minutes, tell the user", said)  # a way out if it stays so
            self.assertIn("commit.lock", said)
        self.assertTrue((lock / "owner").is_dir())

    def test_lock_whose_owner_can_be_read_again_at_the_last_look(self):
        orch, said = self.module(), io.StringIO()
        self.ok("lock", "take", self.run_folder, "w1")
        with (mock.patch.object(orch, "agents", lambda: {}), redirect_stdout(said), self.assertRaises(SystemExit),
              mock.patch.object(orch, "remove_lock", lambda run, who: "its owner cannot be read")):
            orch.cmd_lock(SimpleNamespace(run=self.run_folder, do="clear", worker="w1", wait=0))
        self.assertIn("not removed: its owner cannot be read; delete nothing by hand", said.getvalue())
        self.assertNotIn("the user has to clear", said.getvalue())

    def test_lock_given_back_during_the_look(self):
        orch, lock = self.module(), Path(self.run_folder) / "commit.lock"
        for do in ("show", "clear"):
            self.ok("lock", "take", self.run_folder, "w1")

            def nobody_lives():
                (lock / "owner").unlink()
                lock.rmdir()
                return {}

            said = io.StringIO()
            with mock.patch.object(orch, "agents", nobody_lives), redirect_stdout(said):
                orch.cmd_lock(SimpleNamespace(run=self.run_folder, do=do, worker="w1", wait=0))
            self.assertEqual(said.getvalue(), "free\n")

    def test_lock_wait_gets_it(self):
        self.ok("lock", "take", self.run_folder, "w1")
        job = threading.Thread(target=lambda: setattr(self, "said", self.ok("lock", "take", self.run_folder, "w2", "--wait", "0.05")))
        job.start()
        time.sleep(1)
        self.ok("lock", "release", self.run_folder, "w1")
        job.join(20)
        self.assertIn("taken", self.said)

    def test_compact_and_close(self):
        self.ok("start", self.run_folder, "w1")
        self.ok("log", self.run_folder, "s", "--row", "w1", "state=dispatched")
        self.size("w1", 90_000)
        self.assertIn("a report may stand only there", self.no("compact", self.run_folder, "w1"))
        self.assertIn("its row says", self.no("close", self.run_folder, "w1"))
        self.put(text=SHELL)
        self.assertIn("compacted", self.ok("compact", self.run_folder, "w1"))  # while its own background command runs
        self.assertIn("(90k tokens)", self.ledger())
        self.put(text=AGENTS)
        self.agent("w1", agent_status="working")
        self.assertIn("not confirmed", self.no("compact", self.run_folder, "w1"), "nothing left to show that it worked")
        self.size("w1", 91_000)
        self.assertIn("compacted", self.ok("compact", self.run_folder, "w1"))  # while its own subagents run
        self.agent("w1", agent_status="idle")
        self.ok("log", self.run_folder, "r", "--row", "w1", "state=waiting in pane")
        self.assertIn("answer in its pane", self.no("compact", self.run_folder, "w1"))
        self.ok("log", self.run_folder, "r", "--row", "w1", "state=ready")
        for screen, words in (("❯ half a sentence\n" + FOOT[3:], "somebody's text"), ("❯ 1. Yes\n  2. No", "somebody's text"),
                              ("no prompt", "no input line")):
            self.put(text={"*": screen})
            self.assertIn(words, self.no("compact", self.run_folder, "w1"))
        esc = chr(27)
        for hint in (f"❯ {esc}[2mTry this{esc}[0m", f"{esc}[38;2;168;2;7m❯ {esc}[0m{esc}[7mT{esc}[0;2mry this{esc}[0m"):
            self.put(text={"*": hint + "\n" + FOOT[3:]})
            self.assertIn("compacted", self.ok("compact", self.run_folder, "w1"))
        self.put(text={"*": FOOT}, stuck=True)
        self.size("w1", 80_000)
        self.assertIn("its transcript shows none", self.no("compact", self.run_folder, "w1"))
        before = self.compactions()

        def take_away():
            while self.compactions() == before:
                time.sleep(0.05)
            for file in (self.tmp / "projects" / "p").glob("*.jsonl"):
                file.unlink()
        end = threading.Thread(target=take_away)
        end.start()
        self.assertIn("its transcript shows none", self.no("compact", self.run_folder, "w1"), "it has gone meanwhile")
        end.join()
        self.put(stuck=False)
        self.ok("lock", "take", self.run_folder, "w1")
        self.assertIn("lock", self.no("compact", self.run_folder, "w1"))
        self.ok("lock", "release", self.run_folder, "w1")
        self.ok("log", self.run_folder, "a", "--row", "w1", "state=accepted")
        self.put(text={"*": "❯ one more thing\n" + FOOT[3:]})
        self.assertIn("somebody's text", self.no("close", self.run_folder, "w1"))
        self.put(text={"*": FOOT})
        self.assertIn("--user is empty", self.no("close", self.run_folder, "w1", "--user", " "))
        self.agent("w1", agent_status="working")  # its report came in, its turn has not ended yet
        end = threading.Timer(2, lambda: self.agent("w1", agent_status="idle"))
        end.start()
        self.assertIn("pane closed", self.ok("close", self.run_folder, "w1"))
        end.join()
        self.assertIn("already closed", self.no("close", self.run_folder, "w1"))
        self.ok("start", self.run_folder, "w2")
        kept = self.get("agents")
        self.put(agents=[])  # the agent list has lost it, the pane list still shows an agent there
        self.assertIn("another agent runs in its pane", self.no("close", self.run_folder, "w2", "--user", "close it"))
        self.put(agents=kept)
        self.agent("w2", agent_status="blocked")
        self.assertIn("deferred", self.no("close", self.run_folder, "w2"))
        self.ok("lock", "take", self.run_folder, "w2")
        self.assertIn("it held the commit lock", self.ok("close", self.run_folder, "w2", "--user", "close it"))
        self.assertIn("pane closed", self.ledger())
        self.assertIn("(the user: close it)", self.ledger())
        self.assertRegex(self.ledger(), r"w2 \| \S+ \|[^|]*\| stopped")

    def test_compact_before_work(self):
        self.ok("start", self.run_folder, "w1")
        self.ok("log", self.run_folder, "r", "--row", "w1", "state=ready")
        self.size("w1", 199_000)
        self.ok("log", self.run_folder, "sent: w1 b2", "--row", "w1", "state=dispatched")
        self.assertEqual(self.compactions(), 0, "below the limit")
        self.ok("log", self.run_folder, "r", "--row", "w1", "state=ready")
        self.size("w1", 200_000)
        self.ok("log", self.run_folder, "sent: w1 go", "--row", "w1", "state=dispatched", "--no-compact")
        self.assertEqual(self.compactions(), 0)
        self.ok("log", self.run_folder, "r", "--row", "w1", "state=ready")
        self.assertIn("compacted", self.ok("log", self.run_folder, "sent: w1 b3", "--row", "w1", "state=dispatched"))
        self.assertEqual(self.compactions(), 1)
        self.assertLess(self.ledger().index("(200k tokens)"), self.ledger().index("sent: w1 b3"))
        whole = next((self.tmp / "projects" / "p").glob("*.jsonl"))
        whole.rename(whole.with_suffix(".kept"))
        whole.mkdir()  # it cannot be opened
        self.ok("log", self.run_folder, "x", "--row", "w1", "state=ready")
        self.ok("log", self.run_folder, "sent: w1 all the same", "--row", "w1", "state=dispatched")
        self.ok("status", self.run_folder)
        whole.rmdir()
        whole.with_suffix(".kept").rename(whole)
        self.size("w1", 250_000)
        self.ok("log", self.run_folder, "the user", "--row", "w1", "state=ready", "--compacting", "leave w1 alone")
        self.ok("log", self.run_folder, "sent: w1 b4", "--row", "w1", "state=dispatched")
        self.assertEqual(self.compactions(), 1, "the user narrowed it")
        self.assertIn("leave w1 alone", self.ok("status", self.run_folder))
        self.assertIn("250k tokens", self.ok("status", self.run_folder))
        said = self.ok("log", self.run_folder, "x", "--row", "w1", "state=dispatched", "--compacting", "not stopped, but leave w1 alone")
        self.assertIn("only you type it", said)
        self.ok("log", self.run_folder, "x", "--row", "w1", "state=ready")
        self.ok("log", self.run_folder, "x", "--row", "w1", "state=dispatched")
        self.assertEqual(self.compactions(), 1, "words of the user that begin like the default are still a limit")
        for wish in ("not stopped or narrowed; the owner asks for it", "not stopped or narrowed (a standing wish)"):
            self.assertIn("by itself", self.ok("log", self.run_folder, "x", "--row", "w1", "state=ready", "--compacting", wish))
        self.assertIn("by itself", self.ok("status", self.run_folder))
        self.ok("log", self.run_folder, "x", "--row", "w1", "state=dispatched")
        self.assertEqual(self.compactions(), 2, "a wish for more compacting is no limit")
        path = Path(self.run_folder) / "ledger.md"
        path.write_text(re.sub(r"- Compacting workers: .*\n", "", self.ledger()), "utf-8", newline="\n")
        self.ok("log", self.run_folder, "x", "--compacting", "none")
        self.assertIn("\n- Compacting workers: none\n", self.ledger(), "an older ledger lacks the line")

    def test_watch_compacts(self):
        self.ok("start", self.run_folder, "w1")
        self.ok("log", self.run_folder, "s", "--row", "w1", "state=dispatched")
        self.size("w1", 300_000)
        self.assertTrue(self.quiet())
        self.assertEqual(self.compactions(), 0, "it owes a report and nothing runs: the watch wakes the orchestrator instead")
        self.put(text=SHELL)
        self.assertTrue(self.quiet())
        self.assertEqual(self.compactions(), 1, "it waits for its own background command; once is enough")
        self.ok("start", self.run_folder, "w2")
        self.ok("log", self.run_folder, "s", "--row", "w2", "state=dispatched")
        self.size("w2", 300_000)
        self.agent("w2", agent_status="working")
        for screen in (AGENTS["*"].replace("to cycle)", "to cycle) · esc to interrupt"), AGENTS["*"].replace("❯", "✢ Reading… (9s)\n❯", 1)):
            self.put(text={"*": screen})
            self.assertTrue(self.quiet())
            self.assertEqual(self.compactions("w2"), 0, "its turn runs")
        self.put(text=AGENTS)
        self.assertTrue(self.quiet())
        self.assertEqual(self.compactions("w2"), 1, "it waits for its own subagents; once is enough")
        self.ok("log", self.run_folder, "s", "--row", "w2", "state=ready")
        self.agent("w2", agent_status="idle")
        self.size("w1", 210_000)
        self.put(text={"*": FOOT}, stuck=True)
        for state, more in (("ready", 0), ("stopping", 0), ("waiting in pane", 0), ("waiting", 1)):
            self.ok("log", self.run_folder, "s", "--row", "w1", f"state={state}")
            self.assertTrue(self.quiet(), state)
            self.assertEqual(self.compactions(), 1 + more, state + ": a compaction that did not work is not tried again at once")
        self.assertIn("compact typed: ", self.ledger())

    def test_codex(self):
        brief = Path(self.run_folder) / "briefs" / "w1-b1.md"
        if " " in str(brief) or not str(brief.resolve()).startswith("C:"):
            self.skipTest("path not typable")
        self.ok("start", self.run_folder, "w1", "--codex")
        begun = next(c for c in self.get("calls") if c[:2] == ["agent", "start"])
        self.assertIn("model_reasoning_effort=high", begun)
        self.assertNotIn("--permission-mode", begun)
        self.assertIn("CODEX", self.ok("status", self.run_folder))
        brief.write_text("x", "utf-8")
        for screen, word in ((FOOT, "no input line"), ("› do not lose me\n  GPT-6.2 Sol", "somebody's text")):
            self.put(text={"*": FOOT, self.name + "w1": screen})
            self.assertIn(word, self.no("type", self.run_folder, "w1", brief))
        self.agent("w1", agent_status="working")
        self.put(text={"*": AGENTS["*"], self.name + "w1": AGENTS["*"] + "\n› "})
        self.assertIn("herdr shows working", self.no("type", self.run_folder, "w1", brief), "what tells a waiting Claude counts for no Codex")
        self.agent("w1", agent_status="idle")
        self.assertNotIn("typing:", self.ledger())
        self.put(text={"*": FOOT, self.name + "w1": "\x1b[1m›\x1b[0m \x1b[2mAsk Codex to do anything\x1b[0m\n  GPT-6.2 Sol"})
        self.assertIn("typed", self.ok("type", self.run_folder, "w1", brief))
        typed = next(c for c in self.get("calls") if c[:2] == ["agent", "prompt"])[3]
        self.assertTrue(typed.startswith("Read the file C:/") and typed.endswith("in full and act on it."), typed)
        self.assertIn(f"| {self.name}w1-b1 | dispatched |", self.ledger())
        self.assertLess(self.ledger().index(f"typing: {self.name}w1 w1-b1.md"), self.ledger().index(f"prompt typed: {self.name}w1 w1-b1.md"))
        (Path(self.run_folder) / "notes").mkdir()
        (Path(self.run_folder) / "notes" / "w1-0.md").write_text("x", "utf-8")
        self.ok("type", self.run_folder, "w1", Path(self.run_folder) / "notes" / "w1-0.md")
        self.assertIn(f"| {self.name}w1-0 | dispatched |", self.ledger(), "only the first note has gone out")
        self.ok("type", self.run_folder, "w1", brief)
        self.assertIn("not a file in the run folder", self.no("type", self.run_folder, "w1", self.repo / "a.txt"))
        (brief.parent / "w2-b1.md").write_text("x", "utf-8")
        for other in (brief.parent / "w2-b1.md", Path(self.run_folder) / "ledger.md"):
            self.assertIn("no brief or note for", self.no("type", self.run_folder, "w1", other))
        for error, word in (("timeout", "not confirmed"), ("agent_blocked", "refused")):
            self.put(refuse=error)
            self.assertIn("read the pane", self.no("type", self.run_folder, "w1", brief))
            self.assertIn(f"prompt {word}: {self.name}w1 w1-b1.md", self.ledger())
        self.put(refuse=None)
        self.assertIn("never compacted", self.no("compact", self.run_folder, "w1"))
        folder = self.tmp / "scratch" / (self.name + "w1") / "reports" / Path(self.run_folder).name
        folder.mkdir(parents=True)
        (folder / "b1-1.md").write_text("REPORT x ready b1\n" + "y" * 7000, "utf-8")
        os.utime(folder / "b1-1.md", (1, 1))
        self.record("w1", 1, "idle")
        self.ledger_time("w1", "2026-01-01T00:00:00Z")
        said = self.watch()
        self.assertIn("OLDER THAN YOUR LAST PROMPT", said)
        self.assertIn("[cut here", said)
        os.utime(folder / "b1-1.md", (2, 2))  # after the last prompt typed, before the last change of the row
        before, last = re.sub(r"\S+Z (typing: )", r"1970-01-01T00:00:01Z \1", self.ledger()).rsplit(f"Z typing: {self.name}w1 ", 1)  # herdr refused this prompt, so its time does not count
        (Path(self.run_folder) / "ledger.md").write_text(
            f"{before[:-19]}2099-01-01T00:00:00Z typing: {self.name}w1 {last}", "utf-8", newline="\n")
        self.record("w1", 1, "idle")
        said = self.watch()
        self.assertNotIn("OLDER THAN", said)
        self.assertIn("ended its turn", said)
        self.assertIn("REPORT x ready b1", said)
        # a question with the user: the end of the same turn is not told again, the end of the next one is
        self.ok("log", self.run_folder, "r", "--row", "w1", "state=waiting")
        self.ledger_time("w1", "2026-01-01T00:00:01Z")
        self.assertTrue(self.quiet())
        self.agent("w1", state_change_seq=3)
        self.record("w1", 3, "idle", told=json.loads((Path(self.run_folder) / "watch.json").read_text("utf-8"))["told"])
        self.assertIn("ended its turn", self.watch())

    def test_claim(self):
        self.assertIn("claimed", self.ok("claim", self.run_folder, "new [1]"))
        self.ok("claim", self.run_folder, "new [1]")
        self.assertIn("claimed by new [1]", self.no("claim", self.run_folder, "other [2]"))
        self.assertIn("not by you", self.no("claim", self.run_folder, "other [2]", "--done"))
        self.ok("claim", self.run_folder, "new [1]", "--done")
        self.assertIn("Orchestrator address: new [1]", self.ledger())
        self.assertFalse((Path(self.run_folder) / "takeover").exists())
        self.put(text={"*": "⏵⏵ bypass permissions on"})
        self.assertIn("would hold", self.no("claim", self.run_folder, "x"))
        self.assertFalse((Path(self.run_folder) / "takeover").exists())
        self.put(text={"*": "⏵⏵ accept edits on"})
        self.assertIn("address is empty", self.no("claim", self.run_folder, ""))
        self.put(down=True)
        self.assertIn("route is unavailable", self.no("claim", self.run_folder, "x"))
        self.assertFalse((Path(self.run_folder) / "takeover").exists())
        self.put(down=False)
        self.assertIn("THEY DIFFER", self.ok("claim", self.run_folder, "x"))


if __name__ == "__main__":
    unittest.main()
