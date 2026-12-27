# Report form

Scripts read these headings, labels and table heads: keep them letter by letter, in English also in a Chinese report.

````markdown
# AUDIT Report

**Audit Target**: [name/path]
**Target Type**: [Paper / Code / Plan / Data Analysis / Mixed (primary + secondary type)]
**Domain**: [Epidemiology / Bioinformatics / Clinical / Statistics / Other]
**Audit Date**: [YYYY-MM-DD]
**Audit Architecture**: Parallel subagent mode | [B] batches [N] subagents
**Big Rounds Executed**: R1–R[N] ([N] rounds total)
**Total Issues**: [n] (Critical [a] / Major [b] / Minor [c])
**Cross-Round Independent Discoveries**: [n] ⭐
**Model**: [as known from the session; else leave the line out] | Extended thinking: [ON/OFF, if known]
**Tool Degradation**: None | [tool: error ×count (rounds)]

---

### Preflight Manifest

[the [WARN] lines in the order in which they came; without any, leave the section out]

## Issue List

### R[k] · [theme name]

---

**P-[n]**: [short title, at most 15 characters] [⭐ if found across rounds]

| Field | Content |
|-------|---------|
| Category | R[k] · [theme name] |
| Severity | 🔴 Critical / 🟡 Major / ⚪ Minor |
| Location | … |
| Issue Description | … |
| Verification Source | … |
| Related Issues | [P-x: relation / None] |
| Potential Impact | … |
| AI Preliminary Suggestion | … |
| User Response | _(to be filled)_ |

---

## Summary Statistics

| Big Round | Theme | Critical | Major | Minor | D/V Rounds | Tool Calls |
|-----------|-------|----------|-------|-------|------------|------------|
| R1        | …     | [n]      | [n]   | [n]   | [d]D+[v]V  | [n]        |
| Total     |       | [n]      | [n]   | [n]   |            | [n]        |

## Overall Assessment

[3 to 5 sentences over all rounds: how good the target is, and what needs work most]

## Recommended Next Steps

1. [by priority, Critical first]

---

## Appendix

### Number Mapping Table

| Final Number | Original Number | Big Round Theme |
|--------------|-----------------|-----------------|
| P-1          | R1-1            | …               |
| P-3 ⭐       | R1-3 + R3-2     | Cross-round merge |

> Original numbers are listed in ascending R order (R1 before R2, etc.) within each merged entry.

### Cross-Round Independent Discoveries

| Issue | Source | Explanation |
|-------|--------|-------------|
| P-3 ⭐ | R1-3 + R3-2 | Two independent big rounds discovered the same issue from different perspectives |
````

**Issues were merged across rounds**: you may replace the Total Issues line by these three together, and then give the table a column `Total (pre-dedup)` after `Minor` and, instead of `Total`, the rows `Pre-dedup Total` and `Post-dedup Total`:

```markdown
**Total Issues (post-dedup)**: [n] (Critical [a] / Major [b] / Minor [c])
**Pre-dedup Total**: [n] raw issues across [N] big rounds
**Cross-Round Dedup Merges**: [g] groups ([x] original → [g] merged entries; net reduction: [y] issues)
```

The mapping table may then also have the head `| Final Number | Original Number(s) | Big Round Theme | Notes |`, and the last table `Sources` for `Source`.

**None found across rounds**: the last table stays, with the row `| None | None | No cross-round independent discoveries occurred in this run. |`.

**Rounds ran in sequence**: `**Audit Architecture**: Sequential fallback ([reason]) | [N] rounds executed in-context`.

**Short form** (every round complete, no issue at all): the header with `0 (Critical 0 / Major 0 / Minor 0)`; the Preflight Manifest if there is one; `## Summary Statistics` with the zero table; the line `Audit complete, no issues found.`; `## Overall Assessment`, saying that the target showed no issues requiring remediation across [N] dimensions. No Issue List, no Appendix.
