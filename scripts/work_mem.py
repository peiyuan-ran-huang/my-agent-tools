"""/work --mem: writes the real conversation of one session, from its transcript, to a text file.

  python work_mem.py <session uuid>     (read-only, except for its two files in C:/tmp)
  python work_mem.py --selftest

Kept, in order: the user's messages (those sent while Claude was working included), the answers to
AskUserQuestion, and Claude's text. A user message above 10,000 characters loses its middle; a
message of another agent is cut to its sender and first 200 characters. Compaction summaries go to a
second file. Left out: tool input and output (words typed when a tool call is refused included),
thinking, images, skill and command bodies, injected reminders, task notifications.

Prints the files, what to read of them, the compactions with their line numbers, the memory files
changed since the session began, and memory files that the conversation names but no index
(MEMORY.md, MEMORY-*-index.md) lists. A first word UNAVAILABLE means that nothing was recovered.
Exit: 0 done; 1 unavailable; 2 bad arguments; 3 the selftest failed.
"""
import collections
import datetime
import json
import pathlib
import re
import sys
import tempfile
import textwrap

PROJECTS = pathlib.Path.home() / ".claude" / "projects"
HOME_MEMORY = re.sub(r"[^A-Za-z0-9]", "-", str(pathlib.Path.home()))
OUT = pathlib.Path("C:/tmp")
UUID = re.compile(r"[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}")
OLDEST, NEWEST = 200_000, 100_000       # bytes to read when the text is longer than both together
PASTE_CAP, TAIL, AGENT_CAP, WRAP = 10_000, 3_000, 200, 1_000   # characters; TAIL: kept end of a long message
SHOWN = 5                               # newest compactions printed
MEMORY_NAME = re.compile(r"(?<![\w-])[A-Za-z][\w-]*\.md\b", re.A)      # ASCII: Chinese text may touch the name
# Cheap test before a line is parsed: transcripts can be larger than 1 GB
WANTED = (b'"type":"user"', b'"type":"assistant"', b'"queued_command"', b'"type": "user"', b'"type": "assistant"')


def texts(content):
    """The text blocks of a message."""
    if isinstance(content, str):
        return [content]
    return [b.get("text") or "" for b in content or [] if isinstance(b, dict) and b.get("type") == "text"]


def clip(text, cap, tail=0):
    if len(text) <= cap:
        return text
    return "%s [... %d characters cut] %s" % (text[:cap - tail], len(text) - cap, text[len(text) - tail:])


def turns(lines, count):
    """Yields (time, speaker, text); speaker COMPACTION carries a summary."""
    seen, asked = set(), set()
    for raw in lines:
        if not count["start"]:
            m = re.search(rb'"timestamp": ?"([^"]+)"', raw)
            count["start"] = m.group(1).decode("ascii", "replace") if m else None
        if not any(w in raw for w in WANTED):
            count["malformed"] += raw[-3:].strip()[-1:] not in (b"", b"}")      # cut off before its type
            continue
        try:
            found = [(when, who, t.encode("utf-8", "replace").decode("utf-8"))      # half an emoji cannot be written
                     for when, who, t in record(json.loads(raw), seen, asked)]
        except (ValueError, AttributeError, TypeError):
            count["malformed"] += 1
            continue
        yield from found


def record(r, seen, asked):
    """The turns in one transcript record."""
    if r.get("isSidechain") or (r.get("uuid") and r["uuid"] in seen):
        return []
    seen.add(r.get("uuid"))
    when, kind = r.get("timestamp") or "?", r.get("type")
    origin, content = (r.get("origin") or {}).get("kind"), (r.get("message") or {}).get("content")
    if kind == "attachment":
        a = r.get("attachment") or {}
        if a.get("type") != "queued_command":
            return []
        origin, content, kind = (a.get("origin") or {}).get("kind"), a.get("prompt"), "user"
        first = "" if origin else (texts(content) or [""])[0].lstrip()
        if first.startswith("<task-notification>"):
            origin = "task-notification"
        elif first.startswith(("<agent-message", "<cross-session-message", "Another Claude session")):
            origin = "peer"
    blocks = content if isinstance(content, list) else []
    if kind == "assistant":
        asked.update(b.get("id") for b in blocks if b.get("type") == "tool_use" and b.get("name") == "AskUserQuestion")
        return [(when, "ASSIST", t) for t in texts(content)]
    if kind != "user":
        return []
    if r.get("isCompactSummary"):
        return [(when, "COMPACTION", "\n".join(texts(content)))]
    if origin == "peer":
        body = "\n".join(texts(content))
        sender = re.search(r'<[a-z-]*message[^>]*? from="([^"]*)"', body)
        body = re.sub(r"^\s*Another Claude session sent a message:|<[^>\n]*>", "", body)
        return [(when, "AGENT", "(%s) %s" % (sender.group(1) if sender else "?", clip(" ".join(body.split()), AGENT_CAP)))]
    if r.get("isMeta") or origin == "task-notification":
        return []
    answers = [b.get("content") for b in blocks if b.get("type") == "tool_result" and b.get("tool_use_id") in asked]
    return [(when, "ANSWER", clip("\n".join(texts(a)), PASTE_CAP, TAIL)) for a in answers] + [
        (when, "USER", clip(t, PASTE_CAP, TAIL)) for t in texts(content)]


def layout(when, speaker, text):
    """Lines of one turn: none too long for the Read tool, and '[' first only in a turn's header."""
    out = []
    for n, line in enumerate(text.strip().splitlines()):
        line = "[%s] %s: %s" % (when, speaker, line) if n == 0 else (" " + line if line.startswith("[") else line)
        for k, part in enumerate(textwrap.wrap(line, WRAP, drop_whitespace=False, break_on_hyphens=False,
                                               replace_whitespace=False) or [""]):
            out.append(" " + part if k and part.startswith("[") else part)
    return out


def memory_report(folders, start, corpus):
    """(changed since start, named in the corpus but not in MEMORY.md)"""
    changed, unlisted, names = [], [], collections.Counter(MEMORY_NAME.findall(corpus))
    for folder in folders:
        index = folder / "MEMORY.md"
        listed = {name for i in [index, *folder.glob("MEMORY-*-index.md")] if i.is_file()
                  for name in MEMORY_NAME.findall(i.read_text(encoding="utf-8", errors="replace"))}
        for f in sorted(p for p in folder.glob("*.md") if p.is_file()):
            if start and f.stat().st_mtime >= start:
                m = re.search(r"^(?:description:|#)\s*(.+)$", f.read_text(encoding="utf-8", errors="replace"), re.M)
                changed.append("%s | %s" % (f.as_posix(), clip(m.group(1), 150) if m else "-"))
            if f != index and f.name not in listed and names[f.name]:
                unlisted.append((names[f.name], f.as_posix()))
    return changed, ["%s | named %d times" % (p, n) for n, p in sorted(unlisted, reverse=True)]


def run(session, projects=PROJECTS, out=OUT):
    found = list(projects.glob("*/%s.jsonl" % session))
    if len(found) != 1:
        print("UNAVAILABLE: %d transcripts of this session found" % len(found))
        return 1
    if any(p.resolve().drive.upper() != "C:" for p in (found[0], out)):
        print("UNAVAILABLE: the transcript or the output folder is not on C:")
        return 1
    main, notes, count = [], [], collections.defaultdict(int)
    speakers, compactions = collections.Counter(), []
    notes_path, main_path = out / ("work-mem-%s-summaries.md" % session), out / ("work-mem-%s.md" % session)
    try:
        with open(found[0], "rb") as fh:
            for when, speaker, text in turns(fh, count):
                if not text.strip():
                    continue
                speakers[speaker] += 1
                if speaker == "COMPACTION":
                    compactions.append("%s | line %d | summary at line %d" % (when, len(main) + 1, len(notes) + 1))
                    notes += layout(when, speaker, text)
                    text = "summary in the second file, line %s" % compactions[-1].rsplit(" ", 1)[1]
                main += layout(when, speaker, text)
        if not main:
            print("UNAVAILABLE: the transcript holds no conversation text")
            return 1
        for path, body in ((main_path, main), (notes_path, notes)):
            with tempfile.NamedTemporaryFile("w", dir=out, encoding="utf-8", newline="\n", delete=False) as fh:
                fh.write("\n".join(body) + "\n")
            pathlib.Path(fh.name).replace(path)     # never writes through a link, never leaves half a file
    except OSError as exc:
        print("UNAVAILABLE: %s" % exc)
        return 1
    sizes = [len(x.encode("utf-8")) + 1 for x in main]
    print("conversation: %s | %d bytes, %d lines | %s" % (
        main_path.as_posix(), sum(sizes), len(main), ", ".join("%s %d" % s for s in speakers.items())))
    if sum(sizes) > OLDEST + NEWEST:
        total, a = 0, 0
        while total + sizes[a] <= OLDEST:
            total, a = total + sizes[a], a + 1
        total, b = 0, len(main)
        while total + sizes[b - 1] <= NEWEST:
            total, b = total + sizes[b - 1], b - 1
        print("read: lines 1-%d and %d-%d; %d bytes between them only by Grep" % (a, b + 1, len(main), sum(sizes[a:b])))
    else:
        print("read: all")
    if count["malformed"]:
        print("skipped: at least %d malformed records" % count["malformed"])
    for c in compactions[-SHOWN:]:
        print("compaction: " + c)
    if compactions:
        print("summaries: %s | %d compactions in all; Grep 'COMPACTION:' finds the others" % (
            notes_path.as_posix(), len(compactions)))
    print("transcript: %s | began %s" % (found[0].as_posix(), count["start"]))
    try:
        start = datetime.datetime.fromisoformat((count["start"] or "").replace("Z", "+00:00")).timestamp()
    except ValueError:
        start = None
    folders = [p for p in dict.fromkeys([projects / HOME_MEMORY / "memory", found[0].parent / "memory"]) if p.is_dir()]
    try:
        changed, unlisted = memory_report(folders, start, "\n".join(main))
    except OSError as exc:
        print("memory folders not checked: %s" % exc)
        return 0
    for c in changed:
        print("memory changed: " + c)
    for u in unlisted:
        print("memory not in its index: " + u)
    return 0


def selftest():
    sid = "01234567-89ab-cdef-0123-456789abcdef"
    t = "2026-01-01T00:00:%02d.000Z"

    def rec(n, kind, content, **more):
        return dict({"type": kind, "uuid": "u%d" % n, "timestamp": t % n, "message": {"content": content}}, **more)
    block = lambda s: [{"type": "text", "text": s}]
    records = [
        rec(1, "user", "first <system-reminder>quoted</system-reminder> request\n[pasted] 见ref_lost.md的 ref_kept.md"),
        rec(2, "user", "hidden2 skill body", isMeta=True),
        rec(3, "assistant", block("quotes <system-reminder> as prose") + [
            {"type": "thinking", "thinking": "hidden3"},
            {"type": "tool_use", "id": "q1", "name": "AskUserQuestion", "input": {}},
            {"type": "tool_use", "id": "b1", "name": "Bash", "input": {"command": "hidden4"}}]),
        rec(4, "user", [{"type": "tool_result", "tool_use_id": "q1", "content": "option B"},
                        {"type": "tool_result", "tool_use_id": "b1", "content": "hidden5"}]),
        rec(4, "user", "hidden6, a repeated record"),
        rec(5, "user", "<task-notification>hidden7", origin={"kind": "task-notification"}),
        rec(6, "user", "Another Claude session sent a message:\n<agent-message from=\"x\">\n" + "r" * 300, origin={"kind": "peer"}),
        {"type": "attachment", "uuid": "u7", "timestamp": t % 7, "attachment": {
            "type": "queued_command", "prompt": "<task-notification> sent in between", "origin": {"kind": "human"}}},
        {"type": "attachment", "uuid": "u8", "timestamp": t % 8, "attachment": {
            "type": "queued_command", "prompt": "<task-notification>hidden8"}},
        rec(9, "user", "SUMMARY TEXT", isCompactSummary=True),
        rec(10, "user", "hidden9", isSidechain=True),
        rec(11, "assistant", block("last " + "w" * 2500)),
        rec(12, "user", "P" * 12_000 + " request after the paste"),
    ]
    bad = []

    def check(name, ok):
        if not ok:
            bad.append(name)
    import contextlib
    import io
    with tempfile.TemporaryDirectory(dir="C:/tmp") as tmp:
        root = pathlib.Path(tmp)
        mem = root / "p" / HOME_MEMORY / "memory"
        mem.mkdir(parents=True)
        (mem / "MEMORY.md").write_text("- [k](ref_kept.md) [o](old_ref_lost.md)", encoding="utf-8")
        (mem / "ref_kept.md").write_text("description: kept note", encoding="utf-8")
        (mem / "ref_lost.md").write_text("# Lost note", encoding="utf-8")
        body = [json.dumps(r, separators=(",", ":") if n % 2 else None, ensure_ascii=False) for n, r in enumerate(records)]
        body[5:5] = ['{"type":"user", broken "type":"user"', '["type","user",{"type":"user"}]',
                     '{"type":"user","message":"text","uuid":"v1"}',
                     '{"type":"assistant","message":{"content":["x"]},"uuid":"v2"}',
                     '{"type":"assistant","message":{"content":[{"type":"text","text":7}]},"uuid":"v3"}']
        body.append(json.dumps(rec(13, "assistant", block("half " + chr(0xD83D) + " emoji")), separators=(",", ":")))
        body.append('{"message":{"content":[{"type":"text","text":"cut off')
        (mem / "odd.md").mkdir()
        path = root / "p" / HOME_MEMORY / (sid + ".jsonl")

        def go(lines):
            path.write_text("\n".join(lines), encoding="utf-8")
            said = io.StringIO()
            with contextlib.redirect_stdout(said):
                code = run(sid, root / "p", root)
            f = root / ("work-mem-%s.md" % sid)
            return code, said.getvalue(), f.read_text(encoding="utf-8") if f.is_file() else ""
        code, said, text = go(body)
        lines = text.splitlines()
        check("exit 0", code == 0)
        check("nothing hidden", "hidden" not in text)
        check("quoted reminder of the user kept", "USER: first <system-reminder>quoted</system-reminder> request" in text)
        check("pasted bracket is indented", "\n [pasted]" in text)
        check("quoted tag kept", "ASSIST: quotes <system-reminder> as prose" in text)
        check("answer kept", "ANSWER: option B" in text)
        check("message sent in between kept", "USER: <task-notification> sent in between" in text)
        check("agent message cut", "AGENT: (x) " + "r" * 200 + " [... 100 characters cut]" in text)
        check("summary apart", "SUMMARY TEXT" not in text and
              "SUMMARY TEXT" in (root / ("work-mem-%s-summaries.md" % sid)).read_text(encoding="utf-8"))
        m = re.search(r"compaction: \S+ \| line (\d+) \| summary at line 1\n", said)
        check("line of the compaction", bool(m) and "COMPACTION" in lines[int(m.group(1)) - 1])
        check("long lines wrapped, nothing lost", max(map(len, lines)) <= WRAP + 1 and text.count("w") >= 2500)
        check("malformed counted", "skipped: at least 6 malformed" in said)
        check("long message keeps its end", " request after the paste" in text and "characters cut] PPP" in text)
        check("half an emoji", "half ? emoji" in text)
        check("read all", "read: all" in said)
        check("memory changed", "ref_kept.md | kept note" in said and "ref_lost.md | Lost note" in said)
        check("only the unlisted file is reported", re.findall(r"not in its index: \S*/(\S+)", said) == ["ref_lost.md"])
        big = [json.dumps(rec(1, "assistant", block("%04d " % n + "é" * 400), uuid="b%d" % n), separators=(",", ":"),
                          ensure_ascii=False) for n in range(500)]
        code, said, text = go(big)
        m = re.search(r"read: lines 1-(\d+) and (\d+)-500; (\d+) bytes", said)
        check("long text: two parts", bool(m))
        if m:
            size = [len(x.encode("utf-8")) + 1 for x in text.splitlines()]
            a, b = int(m.group(1)), int(m.group(2))
            check("parts within their limits", sum(size[:a]) <= OLDEST < sum(size[:a + 1]) and
                  sum(size[b - 1:]) <= NEWEST < sum(size[b - 2:]))
            check("middle", sum(size[a:b - 1]) == int(m.group(3)))
        code, said, _ = go(["{}"])
        check("empty transcript", code == 1 and said.startswith("UNAVAILABLE"))
        path.unlink()
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            code = run(sid, root / "p", root)
        check("no transcript", code == 1 and said.getvalue().startswith("UNAVAILABLE: 0"))
    print("selftest: " + ("FAILED: " + "; ".join(bad) if bad else "OK"))
    return 3 if bad else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) != 2 or not UUID.fullmatch(sys.argv[1]):
        print("UNAVAILABLE: give one session UUID (lower case), or --selftest")
        sys.exit(2)
    sys.exit(run(sys.argv[1]))
