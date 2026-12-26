"""Sizes and readers of a skill that is being slimmed. Reads and prints only; Python 3.12 or later, standard library.

  slim.py measure   <work folder> [<mode> ...]      characters in <work folder>/old -> new, and the files changed;
                                                    a mode is <file>,<file>... or <old list>=<new list>
  slim.py consumers <skill folder or command file> [<repository> ...]
                                                    who cites the skill, in ~/.claude and the repositories
"""
import os
import re
import sys
from pathlib import Path

HOME = Path.home() / ".claude"
PLACES = ("skills", "commands", "agents", "rules", "references", "hooks", "scripts", "docs", "CLAUDE.md", "settings.json")
SCRIPTS = {".py", ".sh", ".js", ".mjs", ".ps1", ".r"}
SKIPPED = {".git", "__pycache__", "node_modules", "_trash", ".trash", ".secrets", "dev-docs", "command-history"}
TEXT = SCRIPTS | {".md", ".json", ".yaml", ".yml", ".toml", ".txt"}


def tree(base: Path) -> dict[str, str]:
    """The text of every file below base (or of base itself, if it is a file), without Python's caches."""
    files = [base] if base.is_file() else [p for p in sorted(base.rglob("*"))
                                           if p.is_file() and not {"__pycache__", ".git"} & set(p.parts)]
    if not files:
        sys.exit(f"nothing in {base}")
    return {base.name if p == base else p.relative_to(base).as_posix():
            p.read_bytes().decode("utf-8", "surrogateescape").replace("\r\n", "\n") for p in files}


def texts(root: Path) -> list[Path]:
    """The text files at or below root, without changelogs, the folders in SKIPPED and files above 1 MB that are not .md."""
    if root.is_file():
        return [root]
    found = []
    for folder, below, names in os.walk(root, onerror=lambda e: print(f"not searched: {e.filename}") if root.exists() else None):
        below[:] = sorted(set(below) - SKIPPED)
        found += [p for p in (Path(folder, n) for n in sorted(names))
                  if p.suffix.lower() in TEXT and not p.name.lower().startswith("changelog")
                  and (p.suffix.lower() == ".md" or p.stat().st_size <= 1_000_000)]
    return found


def description(main: str) -> int:
    """Length of the `description` in the frontmatter of a SKILL.md or command, as written there."""
    head = re.match(r"---\n(.*?\n)---", main, re.S)
    text = re.search(r"^description:(.*\n(?:[ \t]+.*\n|\n)*)", head.group(1), re.M) if head else None
    return len(text.group(1).strip()) if text else 0


def measure(work: Path, modes: list[str]) -> None:
    old, new = tree(work / "old"), tree(work / "new")

    def row(label: str, a: int, b: int) -> None:
        print(f"{a:>9,} -> {b:>9,}  {f'{100 * (b - a) / a:+.1f}%' if a else 'new':>6}  {label}")

    def size(files: dict[str, str], side: str, names: list[str]) -> int:
        if wrong := [n for n in names if n not in files or names.count(n) > 1]:
            sys.exit(f"not in {side}, or named twice: {', '.join(wrong)}")
        return sum(len(files[n]) for n in names)

    for name in sorted(old.keys() | new.keys()):
        if Path(name).suffix.lower() == ".md" or old.get(name) != new.get(name):
            row(name, len(old.get(name, "")), len(new.get(name, "")))
    main = "SKILL.md" if "SKILL.md" in old else next(iter(old))
    row("description, as written", description(old[main]), description(new.get(main, "")))
    for mode in modes:
        before, after = (part.split(",") for part in (mode.split("=", 1) if "=" in mode else (mode, mode)))
        row("mode: " + mode, size(old, "old", before), size(new, "new", after))
    for label, names in (("changed", {n for n in old.keys() & new.keys() if old[n] != new[n]}),
                         ("added", new.keys() - old.keys()), ("retired", old.keys() - new.keys())):
        print(f"{label} {len(names)}: {', '.join(sorted(names)) or '-'}")


def consumers(live: Path, repositories: list[Path]) -> None:
    live = live.expanduser().resolve()
    for folder in [live.parent, *repositories]:
        if not folder.is_dir():
            sys.exit(f"no such folder: {folder}")
    files = tree(live)
    name = live.stem if live.is_file() else live.name
    others = {p.name for p in texts(HOME / "skills") if live != p and live not in p.parents}
    mine = {Path(n).name for n in files if "changelog" not in n.lower()}
    own = sorted(re.escape(f) + r"(?![\w-]|\.\w)" for f in mine - others)
    headings = {re.escape(h) for n, t in files.items() if n.endswith(".md") for h in re.findall(r"^#{2,6}\s+(.+?)\s*$", t, re.M)}
    not_home = r"(?<!Users[/\\])(?<!Users\\\\)"  # a skill can be called like the user's home folder
    word = re.compile(rf"(?<![\w-])({'|'.join([not_home + re.escape(name) + r'(?![\w-])', *own])})")
    cites = [rf"((skills|commands)[/\\]|(?<![\w-]){not_home}){re.escape(name)}([/\\][\w.-]|\.md)",
             rf"(?<![\w-]){re.escape(name)}(?![\w-]).{{0,40}}§", *(rf"(?<![\w-]){f}" for f in own)]
    if headings:
        cites.append(rf"(§|#{{2,6}}) ({'|'.join(sorted(headings, key=len, reverse=True))})")
    cite = re.compile("|".join(cites))
    outside, naming, seen = [], [], set()
    for root in [HOME / p for p in PLACES] + sorted(HOME.glob("projects/*/memory")) + [r.resolve() for r in repositories]:
        for path in texts(root):
            if live == path or live in path.parents or path in seen:
                continue
            seen.add(path)
            text = path.read_text(encoding="utf-8", errors="replace")
            if not word.search(text):
                continue
            shown = path.relative_to(HOME).as_posix() if HOME in path.parents else path.as_posix()
            hits = [f"{shown}:{i}: " + (line[max(0, hit.start() - 90):hit.end() + 90].strip() if path.suffix != ".json" else "(not shown)")
                    for i, line in enumerate(text.split("\n"), 1) if (hit := cite.search(line))
                    and not (path.suffix.lower() == ".md" and line.startswith("#"))]
            outside += hits
            if not hits:
                naming.append(shown)
    inside = [n for n, t in files.items() if Path(n).suffix.lower() in SCRIPTS and (".md" in t or any(f in t for f in mine - {Path(n).name}))]
    print("\n".join(outside))
    print(f"{len(outside)} lines cite the skill, its files or its headings. Changelogs and files above 1 MB other than .md left out.")
    print(f"{len(naming)} files only name it: {', '.join(naming[:20]) or '-'}{' ...' if naming[20:] else ''}")
    print(f"searched only beside the skill's name, because other skills have files so called: {', '.join(sorted(mine & others)) or '-'}")
    print(f"its own scripts that may read its files: {', '.join(inside) or '-'}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    command, *rest = sys.argv[1:] or [""]
    if command not in ("measure", "consumers") or not rest or not all(rest):
        sys.exit(__doc__)
    if command == "measure":
        measure(Path(rest[0]), rest[1:])
    else:
        consumers(Path(rest[0]), [Path(r) for r in rest[1:]])
