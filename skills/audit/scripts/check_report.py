#!/usr/bin/env python3
"""Check the content of a written AUDIT report. Reads only, changes nothing.

Usage: check_report.py REPORT [APPENDIX]     check a full report (split output: both files)
       check_report.py --selftest            try it on the goldens and on broken copies

Exit status: 0 nothing wrong; 1 errors listed; 2 cannot read, or a heading is missing.
validate-report.sh checks the shape (headings, table heads); this checks what is in it.
"""
import re
import sys
from pathlib import Path

FIELDS = ["Category", "Severity", "Location", "Issue Description", "Verification Source",
          "Related Issues", "Potential Impact", "AI Preliminary Suggestion", "User Response"]
SEVERITY = {"🔴 Critical": "Critical", "🟡 Major": "Major", "⚪ Minor": "Minor"}
LEVELS = ["Critical", "Major", "Minor"]
STAR = "⭐"
HEADINGS = ["## Issue List", "## Summary Statistics", "## Overall Assessment", "## Recommended Next Steps",
            "### Number Mapping Table", "### Cross-Round Independent Discoveries"]


def not_full(text):
    """Why the text is no full report, or an empty string."""
    top = re.search(r"^# .*$", text, re.M)
    if top and top.group().strip() == "# AUDIT Partial Report":
        return "a partial report is not checked here"
    missing = [heading for heading in HEADINGS if not re.search(rf"^{heading}[ \t]*$", text, re.M)]
    return f"not a full report, no heading {', '.join(missing)}" if missing else ""


def references(text):
    """The issue numbers of this audit; 'v10 P-24' belongs to an earlier one."""
    return [name for name in re.findall(r"(?<![A-Za-z0-9])(?:v\d+ )?P-\d+", text) if name[0] == "P"]


def sources(cell):
    return re.findall(r"R\d+-\d+", cell)


def section(text, heading):
    """The text below a heading, up to the next heading of the same or a higher level."""
    level = heading.split(" ")[0]
    found = re.search(rf"^{re.escape(heading)}[ \t]*$", text, re.M)
    if not found:
        return ""
    rest = text[found.end():]
    end = re.search(rf"^#{{1,{len(level)}}} ", rest, re.M)
    return rest[:end.start()] if end else rest


def rows(block):
    """The cells of each table row, without the separator lines."""
    out = []
    for line in block.splitlines():
        line = line.strip()
        if line.startswith("|") and not re.fullmatch(r"[|\s:-]+", line):
            cells = re.split(r"(?<!\\)\|", line)[1:]
            if len(cells) > 1 and not cells[-1].strip():
                cells.pop()
            out.append([cell.strip().strip("*").strip() for cell in cells] + [""] * (2 - len(cells)))
    return out


def number(cell):
    found = re.search(r"(?<![-\d])\d+", cell)
    return int(found.group()) if found else None


def check(text):
    """(errors, related pairs) of a full report."""
    errors, pairs = [], []
    listing = section(text, "## Issue List")
    marks = list(re.finditer(r"^(\**)P-(\d+)(\**)(.*)$", listing, re.M))
    issues = {}
    for pos, mark in enumerate(marks):
        name = f"P-{mark.group(2)}"
        body = listing[mark.end():marks[pos + 1].start() if pos + 1 < len(marks) else len(listing)]
        head = re.fullmatch(r"\*\*P-\d+\*\*: (.+)", mark.group(0).rstrip())
        if not head:
            errors.append(f"{name}: heading is not '**{name}**: title'")
        title = (head.group(1) if head else mark.group(4)).replace("\ufe0f", "")
        starred = STAR in title
        title = title.split(STAR)[0].strip()
        if len(title) > 15:
            errors.append(f"{name}: title has {len(title)} characters, at most 15")
        cells = {}
        names = []
        for row in rows(body):
            if len(row) < 2 or row[0] == "Field":
                continue
            names.append(row[0])
            cells[row[0]] = row[1]
            if len(row) > 2:
                errors.append(f"{name}: {row[0]} holds a bare |, write \\|")
        if names != FIELDS:
            missing = [field for field in FIELDS if field not in names]
            errors.append(f"{name}: fields differ from the nine in their order"
                          + (f"; missing: {', '.join(missing)}" if missing else ""))
        for field in FIELDS:
            if field in cells and not cells[field]:
                errors.append(f"{name}: {field} is empty")
        severity = SEVERITY.get(cells.get("Severity", "").replace("\ufe0f", ""))
        if not severity:
            errors.append(f"{name}: Severity is '{cells.get('Severity', '')}'")
        if name in issues:
            errors.append(f"{name}: number used twice")
        issues[name] = {"title": title, "star": starred, "severity": severity,
                        "related": cells.get("Related Issues", "")}

    numbers = sorted(int(name[2:]) for name in issues)
    if numbers != list(range(1, len(numbers) + 1)):
        errors.append(f"numbers are not P-1 to P-{len(numbers)} without a gap")

    for name, issue in issues.items():
        if re.search(r"(?<![A-Za-z0-9])R\d+-\d+", issue["related"]):
            errors.append(f"{name}: Related Issues still holds a round number: {issue['related']}")
        related = []
        for other in dict.fromkeys(references(issue["related"])):
            if other not in issues:
                errors.append(f"{name}: Related Issues names {other}, which does not exist")
            elif other == name:
                errors.append(f"{name}: Related Issues names itself")
            else:
                related.append(f"{other} ({issues[other]['title']})")
        if related:
            pairs.append(f"{name} -> {', '.join(related)}: {issue['related']}")

    mapping = [row for row in rows(section(text, "### Number Mapping Table"))
               if row[0].startswith("P-")]
    for row in mapping:
        if not re.match(r"P-\d+", row[0]):
            errors.append(f"mapping: '{row[0]}' is no issue number")
    mapping = [row for row in mapping if re.match(r"P-\d+", row[0])]
    mapped = [re.match(r"P-\d+", row[0]).group() for row in mapping]
    if sorted(mapped) != sorted(issues):
        errors.append("Number Mapping Table does not list each issue exactly once: "
                      f"{sorted(set(mapped) ^ set(issues)) or 'a row is doubled'}")
    for row in mapping:
        if not sources(row[1]):
            errors.append(f"mapping: {row[0]} has no original number")
    originals = [name for row in mapping for name in sources(row[1])]
    twice = sorted({name for name in originals if originals.count(name) > 1})
    if twice:
        errors.append(f"mapping: original number used twice: {', '.join(twice)}")
    multi = [row for row in mapping if len(sources(row[1])) > 1]
    across = [row for row in multi if len({name.split("-")[0] for name in sources(row[1])}) > 1]
    found = rows(section(text, "### Cross-Round Independent Discoveries"))
    in_list = {name for name, issue in issues.items() if issue["star"]}
    in_map = {re.match(r"P-\d+", row[0]).group() for row in mapping if STAR in row[0]}
    in_table = {re.match(r"P-\d+", row[0]).group() for row in found if re.match(r"P-\d+", row[0])}
    if not in_list == in_map == in_table:
        errors.append(f"{STAR} differs: Issue List {sorted(in_list)}, mapping {sorted(in_map)}, "
                      f"discoveries table {sorted(in_table)}")
    merged = {re.match(r"P-\d+", row[0]).group() for row in across}
    if merged != in_map:
        errors.append(f"mapping: rows from several rounds {sorted(merged)}, rows with {STAR} {sorted(in_map)}")
    origin = {re.match(r"P-\d+", row[0]).group(): sorted(sources(row[1])) for row in mapping}
    for row in found:
        name = re.match(r"P-\d+", row[0])
        if name and STAR not in row[0]:
            errors.append(f"discoveries table: {row[0]} has no {STAR}")
        if name and sorted(sources(row[1])) != origin.get(name.group()):
            errors.append(f"discoveries table: {name.group()} has other sources than the mapping")

    head = re.split(r"^## Issue List[ \t]*$", text, flags=re.M)[0]

    def header(label):
        line = re.search(rf"^\*\*{re.escape(label)}\*\*:(.*)$", head, re.M)
        return line.group(1) if line else None

    richer = [header(label) for label in
              ("Total Issues (post-dedup)", "Pre-dedup Total", "Cross-Round Dedup Merges")]
    if any(line is not None for line in richer) and (None in richer or header("Total Issues") is not None):
        errors.append("header: the three lines for merged issues go together, without Total Issues")
    total = richer[0] if richer[0] is not None else header("Total Issues")
    counts = {level: sum(issue["severity"] == level for issue in issues.values()) for level in LEVELS}
    if total is None:
        errors.append("header: no Total Issues line")
    else:
        if number(total) != len(issues):
            errors.append(f"header: total {number(total)}, the list has {len(issues)}")
        for level in LEVELS:
            said = re.search(rf"{level} (\d+)", total)
            if not said or int(said.group(1)) != counts[level]:
                errors.append(f"header: {level} {said.group(1) if said else 'missing'}, "
                              f"the list has {counts[level]}")
    stars = header("Cross-Round Independent Discoveries")
    if stars is None or number(stars) != len(in_list):
        errors.append(f"header: Cross-Round Independent Discoveries {stars}, the list has {len(in_list)}")
    if richer[2] is not None and number(richer[2]) != len(across):
        errors.append(f"header: {number(richer[2])} merges, the mapping table has {len(across)}")

    table = rows(section(text, "## Summary Statistics"))
    lost = [name for name in LEVELS + ["Tool Calls"] if table and name not in table[0]]
    if lost:
        errors.append(f"Summary Statistics: no column {', '.join(lost)}")
    elif table:
        columns = {name: pos for pos, name in enumerate(table[0])}
        wanted = [name for name in LEVELS + ["Total (pre-dedup)", "Tool Calls"] if name in columns]
        rounds = [row for row in table[1:] if re.match(r"R\d+$", row[0])]
        labels = [row[0] for row in table[1:]]
        for label in sorted({label for label in labels if labels.count(label) > 1}):
            errors.append(f"Summary Statistics: {label} has more than one row")
        sums = {}
        for name in wanted:
            values = [number(row[columns[name]]) for row in rounds if len(row) > columns[name]]
            if None in values or len(values) != len(rounds):
                errors.append(f"Summary Statistics: a cell of {name} holds no number")
            sums[name] = sum(value or 0 for value in values)
            if name in LEVELS and not multi and sums[name] != counts[name]:
                errors.append(f"Summary Statistics: {name} adds up to {sums[name]}, the list has {counts[name]}")
        raw = sum(sums.get(level, 0) for level in LEVELS)
        for row in rounds:
            if "Total (pre-dedup)" in columns and len(row) == len(table[0]):
                parts = sum(number(row[columns[level]]) or 0 for level in LEVELS)
                if parts != number(row[columns["Total (pre-dedup)"]]):
                    errors.append(f"Summary Statistics: {row[0]} adds up to {parts}")
        for label in (["Pre-dedup Total", "Post-dedup Total"] if richer[0] is not None else ["Total"]):
            if label not in labels:
                errors.append(f"Summary Statistics: no row {label}")
        for row in table[1:]:
            if len(row) != len(table[0]):
                errors.append(f"Summary Statistics: row '{row[0]}' has {len(row)} of {len(table[0])} cells")
                continue
            if row[0] in ("Total", "Pre-dedup Total"):
                for name in wanted:
                    if number(row[columns[name]]) != sums[name]:
                        errors.append(f"Summary Statistics: {row[0]}, {name} is "
                                      f"{row[columns[name]]}, the rounds add up to {sums[name]}")
            if row[0] == "Post-dedup Total":
                if "Total (pre-dedup)" in columns and number(row[columns["Total (pre-dedup)"]]) != len(issues):
                    errors.append(f"Summary Statistics: Post-dedup Total is not {len(issues)}")
                for level in LEVELS:
                    if number(row[columns[level]]) != counts[level]:
                        errors.append(f"Summary Statistics: Post-dedup Total, {level} is "
                                      f"{row[columns[level]]}, the list has {counts[level]}")
        if richer[1] is not None and number(richer[1]) != raw:
            errors.append(f"header: Pre-dedup Total {number(richer[1])}, the rounds add up to {raw}")
        absorbed = sum(len(sources(row[1])) - 1 for row in multi)
        if raw - absorbed != len(issues):
            errors.append(f"{raw} issues in the rounds less {absorbed} absorbed are not {len(issues)}")
    else:
        errors.append("no Summary Statistics table")

    for heading in ("## Overall Assessment", "## Recommended Next Steps"):
        part = section(text, heading)
        for name in dict.fromkeys(references(part)):
            if name not in issues:
                errors.append(f"{heading[3:]}: {name} does not exist")
        # Only what plainly gives a severity: "P-2 (Major)", "P-2 is Major", "Major P-2".
        own = re.sub(r"(?<![A-Za-z0-9])v\d+ P-\d+", "", part)
        level, sign = "(Critical|Major|Minor)(?![A-Za-z])", "[ *⭐🔴🟡⚪\ufe0f]*"
        said = re.findall(rf"(?<![A-Za-z0-9])(P-\d+){sign}(?:[(（:：]|is |为|是){sign}(?:an? )?{level}", own)
        said += [pair[::-1] for pair in re.findall(rf"(?<![A-Za-z]){level}[ *:：]+(P-\d+)", own)]
        for name, called in said:
            if name in issues and issues[name]["severity"] != called:
                errors.append(f"{heading[3:]}: {name} is called {called}, "
                              f"the list says {issues[name]['severity']}")
    return errors, pairs


GOOD = """# AUDIT Report

**Total Issues (post-dedup)**: 2 (Critical 1 / Major 1 / Minor 0)
**Pre-dedup Total**: 3 raw issues across 2 big rounds
**Cross-Round Dedup Merges**: 1 groups (2 original → 1 merged entries; net reduction: 1 issues)
**Cross-Round Independent Discoveries**: 1 ⭐

## Issue List

### R1 · Numbers

**P-1**: HR outside CI ⭐

@A@

**P-2**: 样本量不一致

@B@

## Summary Statistics

| Big Round | Theme | Critical | Major | Minor | Total (pre-dedup) | D/V Rounds | Tool Calls |
|---|---|---|---|---|---|---|---|
| R1 | Numbers | 1 | 1 | 0 | 2 | 2D+1V | 3 |
| R2 | Methods | 0 | 1 | 0 | 1 | 2D+1V | 3 |
| **Pre-dedup Total** | | **1** | **2** | **0** | **3** | | **6** |
| **Post-dedup Total** | | **1** | **1** | **0** | **2** | | |

## Overall Assessment

P-1 is Critical. P-2 is Major.

## Recommended Next Steps

1. Mend P-1 (Critical); then P-2.

## Appendix

### Number Mapping Table

| Final Number | Original Number(s) | Big Round Theme | Notes |
|---|---|---|---|
| P-1 ⭐ | R1-1 + R2-1 | Cross-round merge | |
| P-2 | R1-2 | Numbers | |

### Cross-Round Independent Discoveries

| Issue | Sources | Explanation |
|---|---|---|
| P-1 ⭐ | R1-1 + R2-1 | Two rounds |
"""


def fields(severity, related):
    values = dict.fromkeys(FIELDS, "text")
    values["Severity"], values["Related Issues"] = severity, related
    return "| Field | Content |\n|---|---|\n" + "\n".join(f"| {k} | {values[k]} |" for k in FIELDS)


def selftest():
    good = GOOD.replace("@A@", fields("🔴 Critical", "P-2: same table"))
    good = good.replace("@B@", fields("🟡 Major", "None"))
    broken = [
        ("dead reference", "P-2: same table", "P-9: same table", "P-9, which does not exist"),
        ("round number left", "P-2: same table", "R1-2: same table", "still holds a round number"),
        ("itself", "P-2: same table", "P-1: same table", "names itself"),
        ("star lost in the list", "HR outside CI ⭐", "HR outside CI", "⭐ differs"),
        ("star lost in the mapping", "| P-1 ⭐ | R1-1 + R2-1 | Cross", "| P-1 | R1-1 + R2-1 | Cross", "⭐ differs"),
        ("heading", "**P-2**: ", "**P-2:** ", "heading is not"),
        ("long title", "样本量不一致", "样本量在正文与表二之间并不一致啊啊", "at most 15"),
        ("severity without sign", "| 🟡 Major |", "| Major |", "Severity is"),
        ("field missing", "| Location | text |\n", "", "missing: Location"),
        ("total", "(post-dedup)**: 2", "(post-dedup)**: 3", "total 3"),
        ("level count", "Critical 1 / Major 1", "Critical 0 / Major 2", "Critical 0"),
        ("star count", "Discoveries**: 1", "Discoveries**: 0", "Independent Discoveries"),
        ("merge count", "Merges**: 1", "Merges**: 2", "2 merges"),
        ("raw total", "Pre-dedup Total**: 3", "Pre-dedup Total**: 4", "Pre-dedup Total 4"),
        ("richer line missing", "**Pre-dedup Total**: 3 raw issues across 2 big rounds\n", "", "go together"),
        ("row sum", "| 1 | 1 | 0 | 2 | 2D", "| 1 | 1 | 0 | 5 | 2D", "R1 adds up to 2"),
        ("column sum", "| **1** | **2** |", "| **1** | **1** |", "add up to 2"),
        ("post-dedup row", "| **1** | **1** | **0** | **2** |", "| **1** | **2** | **0** | **2** |", "Post-dedup Total, Major"),
        ("severity in the steps", "P-1 (Critical)", "P-1 (Minor)", "is called Minor"),
        ("severity in the assessment", "P-2 is Major", "P-2 is Critical", "is called Critical"),
        ("unknown issue in the steps", "then P-2", "then P-7", "P-7 does not exist"),
        ("mapping row missing", "| P-2 | R1-2 | Numbers | |\n", "", "exactly once"),
        ("gap in the numbers", "**P-2**", "**P-3**", "without a gap"),
        ("no number in the mapping", "| P-1 ⭐ | R1-1 + R2-1 | Cross", "| P-X ⭐ | R1-1 + R2-1 | Cross", "is no issue number"),
        ("column renamed", "| Major | Minor | Total (pre", "| Serious | Minor | Total (pre", "no column Major"),
        ("original used twice", "| P-2 | R1-2 |", "| P-2 | R1-1 |", "used twice: R1-1"),
        ("star from one round", "R1-1 + R2-1 | Cross", "R1-1 + R1-3 | Cross", "from several rounds []"),
        ("other sources in the discoveries", "R1-1 + R2-1 | Two", "R1-1 + R3-1 | Two", "other sources"),
        ("round twice", "| R2 | Methods", "| R1 | Methods", "R1 has more than one row"),
        ("negative count", "| 2D+1V | 3 |", "| 2D+1V | -3 |", "holds no number"),
        ("bare pipe", "| Location | text |", "| Location | text | more |", "holds a bare |"),
        ("severity before the number", "Mend P-1 (Critical)", "Mend Minor P-1", "is called Minor"),
    ]
    # The same report without a merge, and variants that are right too.
    plain = good.replace("Total Issues (post-dedup)", "Total Issues").replace(" ⭐", "").replace("R1-1 + R2-1", "R1-1")
    plain = re.sub(r"\*\*(Pre-dedup Total|Cross-Round Dedup Merges)\*\*:.*\n", "", plain)
    plain = plain.replace("Discoveries**: 1", "Discoveries**: 0").replace("| P-1 | R1-1 | Two", "| None | None | Two")
    plain = plain.replace("| 0 | 1 | 0 | 1 | 2D", "| 0 | 0 | 0 | 0 | 2D")
    plain = re.sub(r"\| \*\*Post-dedup.*\n", "", plain)
    plain = plain.replace("| **Pre-dedup Total** | | **1** | **2** | **0** | **3** |", "| Total | | 1 | 1 | 0 | 2 |")
    fine = [
        ("no merge", plain),
        ("earlier audit", good.replace("then P-2", "then P-2 (see v10 P-24)")),
        ("severity only mentioned", good.replace("then P-2.", "address P-2 after the Critical findings.")),
        ("partial report quoted", good.replace("| Location | text |", "| Location | # AUDIT Partial Report |")),
        ("merge inside one round", plain.replace("| P-2 | R1-2 |", "| P-2 | R1-2 + R1-3 |")
         .replace("| 1 | 1 | 0 | 2 |", "| 1 | 2 | 0 | 3 |")),
    ]
    failed = 0
    base, pairs = check(good)
    if base or len(pairs) != 1:
        failed += 1
        print("FAIL clean report:", base, pairs)
    for label, old, new, expected in broken:
        if old not in good:
            failed += 1
            print("FAIL no such text:", label)
            continue
        errors, _ = check(good.replace(old, new, 1))
        if not any(expected in error for error in errors):
            failed += 1
            print("FAIL not noticed:", label, errors)
    for label, text in fine:
        errors = check(text)[0] + [not_full(text)] * bool(not_full(text))
        if text == good or errors:
            failed += 1
            print("FAIL clean variant:", label, errors)
    swapped = plain.replace("| 1 | 1 | 0 | 2 |", "| 2 | 0 | 0 | 2 |")
    if not any("the list has" in error for error in check(swapped)[0]):
        failed += 1
        print("FAIL not noticed: severity totals against the list")
    if not all(heading in not_full(good.replace(heading + "\n", "")) for heading in HEADINGS) \
            or not not_full(good.replace("# AUDIT Report", "# AUDIT Partial Report", 1)):
        failed += 1
        print("FAIL not noticed: missing heading or partial report")
    goldens = Path(__file__).resolve().parent.parent / "goldens"
    for name in ("normal-report.md", "richer-normal-report.md"):
        errors, _ = check((goldens / name).read_text(encoding="utf-8"))
        failed += bool(errors)
        print(f"golden {name}: {errors or 'clean'}")
    print(f"SELFTEST {'FAILED: ' + str(failed) if failed else 'OK'}, {len(broken)} broken copies")
    return 1 if failed else 0


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    args = sys.argv[1:]
    if args == ["--selftest"]:
        return selftest()
    if not 1 <= len(args) <= 2 or args[0] in ("-h", "--help"):
        print(__doc__, file=sys.stderr)
        return 2
    try:
        text = "\n\n".join(Path(arg).read_text(encoding="utf-8-sig") for arg in args)
    except (OSError, UnicodeDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    if not_full(text):
        print(f"ERROR: {not_full(text)} (the short form is not checked here)", file=sys.stderr)
        return 2
    errors, pairs = check(text)
    for error in errors:
        print("-", error)
    if pairs:
        print("Related pairs, to be read:")
        for pair in pairs:
            print(" ", pair)
    print(f"{len(errors)} errors" if errors else "OK")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
