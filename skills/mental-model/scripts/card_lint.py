"""card_lint.py: mechanical checks for a mental-model card (stdlib only, read-only).

Usage:  python -I card_lint.py <card.md>
Prints one PASS/FAIL line per check and exits 1 if any check fails.
It checks structure and bookkeeping (sections, ids, statuses, receipts, ledger counts,
skeleton and length budgets). It cannot check whether a claim is TRUE: that is Step 5.
"""
import re
import sys

SECTIONS = [
    "## 0. In one breath", "## 1. Skeleton", "## 2. How it works", "## 3. Parts and vocabulary",
    "## 4. Invariants and assumptions", "## 5. Decisions and rationale", "## 6. Failure modes and traps",
    "## 7. Levers and parameters", "## 8. State and open questions", "## 9. Evidence ledger",
    "## 10. Coverage", "## 11. Check log", "## Appendix A. Verification receipts", "## Appendix B. Change history",
]
FM_KEYS = ["mental-model-card", "object", "object-type", "target", "root", "mission", "focus", "tier", "built",
           "refreshed", "fingerprint", "verification"]
TYPES = {"paper", "tool", "script", "task", "project", "system"}
BUDGET = {"S": 150, "M": 300, "L": 450}
ZOOM_BUDGET = 300
ID_RE = re.compile(r"^[HPNXFLO]\d+$")
STATUS_RE = re.compile(r"^(V|S|R|C|D|I\(([A-Z]\d+(?:,\s*[A-Z]\d+)*)\))$")
RCPT_RE = re.compile(r"^RCPT ([A-Z]\d+): (.+) → (V|R|WITHDRAWN|I\(([A-Z]\d+(?:,\s*[A-Z]\d+)*)\)|C\(winner: .+\))$")
PREFIX = dict(zip(SECTIONS[2:8], "HPNXFL"))
NCOLS = dict(zip(SECTIONS[2:8], (5, 6, 6, 8, 7, 7)))  # column counts of the template's claim tables
SEP_RE = re.compile(r"^:?-+:?$")
RCPT_BLIND_RE = re.compile(r"^RCPT (blind|contra)-\d+: not added — .+$")
RCPT_WITHHELD_RE = re.compile(r"^RCPT ([A-Z]\d+) withheld: .+$")
CELL_SPLIT_RE = re.compile(r"(?<!\\)\|")

results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))


def main(path):
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    lines = text.splitlines()

    # frontmatter
    check("frontmatter opens on line 1", lines and lines[0] == "---")
    try:
        fm_end = lines.index("---", 1)
    except ValueError:
        check("frontmatter closes", False)
        return
    fm = {}
    for l in lines[1:fm_end]:
        m = re.match(r"^([a-z-]+):\s*(.*)$", l)
        if m:
            fm[m.group(1)] = m.group(2)
    missing = [k for k in FM_KEYS if k not in fm]
    check("frontmatter has all keys", not missing, "missing: %s" % missing if missing else "")
    tier = fm.get("tier", "").strip()
    check("tier is S, M or L", tier in BUDGET, tier)
    check("object-type is valid", fm.get("object-type", "").strip() in TYPES, fm.get("object-type", ""))

    # sections, in order
    pos = []
    for s in SECTIONS:
        idx = next((i for i, l in enumerate(lines) if l.strip() == s), -1)
        check("section present: " + s, idx >= 0)
        pos.append(idx)
    present = [p for p in pos if p >= 0]
    check("sections in template order", present == sorted(present))
    twice = [s for s in SECTIONS if sum(1 for l in lines if l.strip() == s) > 1]
    check("each section heading occurs once", not twice, str(twice))

    def section_body(title):
        i = next((k for k, l in enumerate(lines) if l.strip() == title), -1)
        if i < 0:
            return []
        j = next((k for k in range(i + 1, len(lines)) if lines[k].startswith("## ")), len(lines))
        return lines[i + 1:j]

    # claim rows in sections 2-7
    claims = {}
    dup = []
    bad_status = []
    malformed = []
    for title in SECTIONS[2:8]:
        body = section_body(title)
        if title == "## 2. How it works":  # the worked-trace table is not a claim table
            body = body[:next((k for k, l in enumerate(body) if l.strip().startswith("### Worked trace")), len(body))]
        ncols = None
        sec = title.split(".")[0][3:]
        for l in body:
            if not l.startswith("|"):
                continue
            cells = [c.strip() for c in CELL_SPLIT_RE.split(l.strip().strip("|"))]
            if cells and cells[0] == "id":
                ncols = len(cells)
                if ncols != NCOLS[title]:
                    malformed.append("§%s header has %d columns, the template has %d" % (sec, ncols, NCOLS[title]))
                continue
            if cells and all(SEP_RE.match(c) for c in cells):
                continue
            if not cells or not ID_RE.match(cells[0]):
                malformed.append("§%s id %r" % (sec, cells[0] if cells else ""))
                continue
            if cells[0][0] != PREFIX[title]:
                malformed.append("§%s %s: prefix should be %s" % (sec, cells[0], PREFIX[title]))
            if ncols is None:
                malformed.append("§%s %s: row before the table's header" % (sec, cells[0]))
            elif len(cells) != NCOLS[title]:
                malformed.append("§%s %s: %d cells, the template has %d" % (sec, cells[0], len(cells), NCOLS[title]))
            if len(cells) < 4 or not cells[-2]:
                malformed.append("§%s %s: no anchor" % (sec, cells[0]))
            cid, star, status = cells[0], cells[1] if len(cells) > 1 else "", cells[-1]
            if cid in claims:
                dup.append(cid)
            if not STATUS_RE.match(status):
                hint = " (the winner goes in the receipt)" if status.startswith("C(") else ""
                bad_status.append("%s=%r%s" % (cid, status, hint))
            claims[cid] = {"star": "★" in star, "status": status}
    check("claim rows found", claims, "%d claims" % len(claims))
    check("claim rows are well-formed (id, section prefix, column count, anchor)", not malformed, "; ".join(malformed[:6]))
    check("claim ids unique", not dup, str(dup))
    check("every status is V, S, I(ids), R, C or D", not bad_status, "; ".join(bad_status))
    bad_premise = []
    for cid, c in claims.items():
        m = STATUS_RE.match(c["status"])
        if m and m.group(2):
            for p in re.split(r",\s*", m.group(2)):
                if p not in claims:
                    bad_premise.append("%s→%s" % (cid, p))
    check("inferred claims cite existing claim ids", not bad_premise, str(bad_premise))
    stars = {k: v for k, v in claims.items() if v["star"]}
    weak = [k for k, v in stars.items() if v["status"] in ("S", "D")]
    check("no ★ claim left at S or D", not weak, str(weak))
    ledger_lines = section_body("## 9. Evidence ledger")
    # the Domain claims bullet with its continuation lines, up to the next "- **" bullet
    d0 = next((k for k, l in enumerate(ledger_lines) if "**Domain claims**" in l), -1)
    d1 = next((k for k in range(d0 + 1, len(ledger_lines)) if ledger_lines[k].startswith("- **")), len(ledger_lines))
    domain_line = "\n".join(ledger_lines[d0:d1]) if d0 >= 0 else ""
    # only the "checked:" part counts; a hedged D fact listed in the same bullet is not a checked premise
    m_checked = re.search(r"(?<![\w-])checked:(.*?)(?:(?<![\w-])hedged:|\Z)", domain_line, re.S)
    checked_part = m_checked.group(1) if m_checked else ""
    weak_premise = []
    for cid, c in stars.items():
        m = STATUS_RE.match(c["status"])
        if m and m.group(2):
            for p in re.split(r",\s*", m.group(2)):
                if p not in claims:
                    continue
                st = claims[p]["status"]
                checked_d = st == "D" and re.search(r"\b%s\b" % re.escape(p), checked_part)
                if st != "V" and not checked_d:
                    weak_premise.append("%s→%s=%s" % (cid, p, st))
    check("every premise of an inferred ★ claim is V, or D listed in the checked: part of the ledger's Domain claims line",
          not weak_premise, str(weak_premise))

    # receipts
    rc_lines = [l for l in section_body("## Appendix A. Verification receipts") if l.startswith("RCPT ")]
    bad_rc = [l for l in rc_lines
              if not (RCPT_RE.match(l) or RCPT_BLIND_RE.match(l) or RCPT_WITHHELD_RE.match(l))]
    check("every receipt line has the pinned form", not bad_rc,
          "%d bad, first: %s" % (len(bad_rc), bad_rc[:3]) if bad_rc else "")
    withheld = [RCPT_WITHHELD_RE.match(l).group(1) for l in rc_lines if RCPT_WITHHELD_RE.match(l)]
    bad_withheld = [k for k in withheld if k not in stars]
    check("withheld receipts name ★ claims", not bad_withheld, str(bad_withheld))
    rc = {}
    dup_rc = []
    for l in rc_lines:
        m = RCPT_RE.match(l)
        if m:
            if m.group(1) in rc:
                dup_rc.append(m.group(1))
            rc[m.group(1)] = m.group(3)
    check("one outcome receipt per claim id", not dup_rc, str(dup_rc))
    no_rc = [k for k in stars if k not in rc]
    check("every ★ claim has a receipt", not no_rc, str(no_rc))
    mism = []
    for k, v in stars.items():
        out = rc.get(k)
        if not out:
            continue
        st = v["status"]
        def premises(s):
            return sorted(re.split(r",\s*", s[2:-1])) if s.startswith("I(") and s.endswith(")") else None
        ok = (st == out) or (premises(st) is not None and premises(st) == premises(out)) \
            or (st == "C" and out.startswith("C("))
        if not ok:
            mism.append("%s card=%s rcpt=%s" % (k, st, out))
    check("receipt outcome matches the card status", not mism, "; ".join(mism))
    live_withdrawn = [k for k, out in rc.items() if out == "WITHDRAWN" and k in claims]
    check("withdrawn claims are not still in the tables", not live_withdrawn, str(live_withdrawn))
    orphan_rc = [k for k, out in rc.items() if out != "WITHDRAWN" and k not in claims]
    check("every outcome receipt names a claim in the tables, or is WITHDRAWN", not orphan_rc, str(orphan_rc))

    # ledger counts derived, not stated
    def counts(subset):
        # counted by first letter; a cell that starts with no status letter (empty, "WITHDRAWN")
        # is skipped here and already reported by the status check, so it cannot crash the run
        c = {"V": 0, "S": 0, "I": 0, "R": 0, "C": 0, "D": 0}
        for v in subset.values():
            k = v["status"][:1]
            if k in c:
                c[k] += 1
        return c
    ledger = "\n".join(ledger_lines)
    for label, subset, keys in (("All claims", claims, "VSIRCD"), ("★ claims", stars, "VIRC")):
        m = re.search(re.escape(label) + r":\s*(.+)", ledger)
        if not m:
            check("ledger line present: " + label, False)
            continue
        stated = dict(re.findall(r"\b([VSIRCD]) (\d+)", m.group(1)))
        actual = counts(subset)
        diff = ["%s stated %s actual %d" % (k, stated.get(k, "?"), actual[k]) for k in keys if str(actual[k]) != stated.get(k)]
        if label == "★ claims":
            diff += ["%s actual %d (must be 0)" % (k, actual[k]) for k in "SD" if actual[k]]
        check("ledger counts match the tables: " + label, not diff, "; ".join(diff))
    check("conflicts line present in the ledger", "**Conflicts**" in ledger)

    # skeleton and length budget
    skel = [l for l in section_body("## 1. Skeleton") if l.strip()]
    check("skeleton ≤ 25 lines", len(skel) <= 25, "%d lines" % len(skel))
    excl = set()
    for title in ("## 11. Check log", "## Appendix A. Verification receipts", "## Model delta"):
        i = next((k for k, l in enumerate(lines) if l.strip().startswith(title)), -1)
        if i >= 0:
            j = next((k for k in range(i + 1, len(lines)) if lines[k].startswith("## ")), len(lines))
            excl.update(range(i, j))
    counted = len(lines) - len(excl)
    zoom = "--" in path.replace("\\", "/").rsplit("/", 1)[-1]
    budget = ZOOM_BUDGET if zoom else BUDGET.get(tier, 0)
    check("length within budget", counted <= budget, "%d counted lines, budget %d" % (counted, budget))

    # coverage
    cov = "\n".join(section_body("## 10. Coverage"))
    check("coverage records its enumeration", "Enumeration:" in cov)
    no_n = [t for t in ("Read in full:", "read partially:", "excluded:", "not read:") if not re.search(re.escape(t) + r" *\d", cov)]
    check("coverage gives read / partial / excluded / not-read counts", not no_n, str(no_n))
    check("coverage lists what the card does not cover", "Not covered by this card" in cov)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    try:  # the output contains ★, ≤ and →; do not depend on the console code page
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    main(sys.argv[1])
    for n, ok, d in results:
        print(("PASS " if ok else "FAIL ") + n + (("  [" + d + "]") if d else ""))
    nf = sum(1 for r in results if not r[1])
    print("\n%d checks, %d failed" % (len(results), nf))
    sys.exit(1 if nf else 0)
