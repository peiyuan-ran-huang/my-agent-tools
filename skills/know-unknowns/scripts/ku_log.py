"""Run log of know-unknowns: write one checked line to the buffer, archive the buffer. Standard library, no network.

ku_log.py write <entry.json>    check one schema-1 entry against the accounting rules and append it to the buffer
ku_log.py archive <run_id>      claim the buffer, append what the durable file lacks, move the claimed files away
Both take --buffer DIR and --durable DIR (tests). Exit 0 done, 1 entry refused, 2 something was left for a later run.
"""
import argparse
import json
import math
import sys
import time
from datetime import datetime
from pathlib import Path

COUNTS = ("total_points", "asked", "correct", "misconception", "gap", "other_free", "defect_candidates", "domain_items")
KEYS = ("schema", "date", "run_id", "target", "target_kind", "focus", *COUNTS, "verify_used", "coverage_pct",
        "aborted", "session_lang", "notes")
KINDS = ("spec", "code", "plan", "config", "skill", "manuscript", "wiki", "data", "dir", "change", "other")
NAME = "ku-runs.jsonl"
HOUR = 3600


def faults(row: dict) -> list[str]:
    if type(row) is not dict:
        return ["not a JSON object"]
    if missing := [key for key in KEYS if key not in row]:
        return [f"missing: {', '.join(missing)}"]
    if bad := [key for key in ("date", "run_id") if type(row[key]) is not str or not row[key]]:
        return [f"not a text: {', '.join(bad)}"]
    if bad := [key for key in COUNTS if type(row[key]) is not int or row[key] < 0]:
        return [f"not a whole number from 0: {', '.join(bad)}"]
    total, asked, share = row["total_points"], row["asked"], row["coverage_pct"]
    if type(share) is not int or not 1 <= share <= 100:
        return ["coverage_pct is the requested value, 1 to 100"]
    most = total if total < 5 else min(max(math.ceil(share * total / 100), 5), 20)
    scored = sum(row[key] for key in ("correct", "misconception", "gap", "other_free"))
    checks = ((row["schema"] == 1, "schema is not 1"),
              (row["target_kind"] in KINDS, "unknown target_kind"),
              (row["session_lang"] in ("zh", "en", "other"), "session_lang is zh, en or other"),
              (all(type(row[key]) is bool for key in ("verify_used", "aborted")), "verify_used and aborted are true or false"),
              (asked <= most, f"asked {asked} is more than K can be ({most})"),
              (scored <= asked, f"the four buckets add up to {scored}, more than asked ({asked})"),
              (row["domain_items"] <= asked, "more domain_items than asked"))
    return [text for good, text in checks if not good]


def write(entry: Path, buffer: Path) -> int:
    try:
        row = json.loads(entry.read_text(encoding="utf-8"))
        found = faults(row)
    except (OSError, ValueError) as err:
        found = [f"{entry} cannot be read: {err}"]
    if found:
        print("refused, nothing written: " + "; ".join(found))
        return 1
    buffer.mkdir(parents=True, exist_ok=True)
    with open(buffer / NAME, "a", encoding="utf-8", newline="\n") as out:
        out.write(json.dumps({key: row[key] for key in KEYS}, ensure_ascii=False) + "\n")
    print(f"written: {buffer / NAME}")
    return 0


def pair(line: str) -> tuple | None:
    try:
        row = json.loads(line)
        key = row["date"], row["run_id"]
        hash(key)  # TypeError for a list
        return key
    except (ValueError, KeyError, TypeError):
        return None


def archive(run_id: str, buffer: Path, durable: Path) -> int:
    """A file at the top level of the buffer folder is not archived yet; a claim younger than an hour may be in use."""
    left, claimed = [], []
    now = time.time()
    waiting = [buffer / NAME] if (buffer / NAME).exists() else []
    for path in sorted(buffer.glob("ku-runs.claim-*.jsonl")):
        try:
            stamp = datetime.strptime("-".join(path.name.split("-")[2:4]), "%Y%m%d-%H%M%S").timestamp()
        except ValueError:
            left.append(f"{path.name}: no time stamp in its name")
            continue
        if now - stamp > HOUR:
            waiting.append(path)
    for number, path in enumerate(waiting, 1):
        goal = buffer / f"ku-runs.claim-{time.strftime('%Y%m%d-%H%M%S', time.localtime(now))}-{run_id}-{number}.jsonl"
        try:
            path.rename(goal)
            claimed.append(goal)
        except FileNotFoundError:
            pass  # another run claimed it
        except OSError as err:
            left.append(f"{path.name}: {err.strerror}")
    added = 0
    target = durable / NAME
    try:
        if claimed:
            durable.mkdir(parents=True, exist_ok=True)
            (buffer / "_consolidated").mkdir(exist_ok=True)
        for path in claimed:
            if not path.exists():
                continue  # reclaimed by a later run
            old = target.read_text(encoding="utf-8") if target.exists() else ""
            seen = {pair(line) for line in old.split("\n") if line.strip()} - {None}
            fresh = []
            for line in path.read_text(encoding="utf-8").split("\n"):  # splitlines would cut at U+2028
                key = pair(line)
                if line.strip() and (key is None or key not in seen):
                    fresh.append(line)
                    seen.add(key)
            with open(target, "a", encoding="utf-8", newline="\n") as out:
                out.write(("\n" if old and not old.endswith("\n") else "") + "".join(line + "\n" for line in fresh))
            added += len(fresh)
            path.rename(buffer / "_consolidated" / f"{time.strftime('%Y%m%d-%H%M%S')}-{path.name}")
    except OSError as err:
        left.append(f"archive stopped: {err}")
    print(f"archived {added} line(s) from {len(claimed)} file(s) to {target}")
    for text in left:
        print(f"left for a later run: {text}")
    return 2 if left else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("write", "archive"))
    parser.add_argument("value", help="entry.json, or the run_id")
    parser.add_argument("--buffer", type=Path, default=Path("C:/tmp/know-unknowns-log"))
    parser.add_argument("--durable", type=Path, default=Path.home() / ".claude/know-unknowns-log")
    args = parser.parse_args()
    sys.exit(write(Path(args.value), args.buffer) if args.command == "write"
             else archive(args.value, args.buffer, args.durable))
