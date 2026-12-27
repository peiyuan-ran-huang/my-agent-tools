# Leverage Exploration

The run above improves what exists; this imagines what **could** exist. "No opportunities" is as legitimate as "no changes". Nothing here is QC-looped: Build Test, feasibility and the user's approval suffice. Reuse what was read; do not read the source again.

**LE-1 Scan.** First the `[le]` entries of `pitfalls.md` (unavailable → `[degraded: LE calibration skipped]`, go on). Look at the source as a whole, insights filtered as L2 included (valve was open → on the shortened set, `[degraded: pressure valve]`): what could inspire a NEW capability?

- Types: `SKILL` new or extended skill · `TOOL` tool or MCP · `FLOW` way of working · `INFRA` hooks, logs, scripts · `ENHANCE` something existing made better.
- **Build Test**: the implementation can be described in two or three specific sentences.
- A config change in disguise belongs to the main run, not here.
- Overlap: search `~/.claude/skills/` (all but FLOW), also `hooks/`, `scripts/` and `~/.mcp.json` (TOOL, INFRA), `rules/` and CLAUDE.md (FLOW).
- At most 5, the best by value for effort. None passes → `le-no-opportunities`: "No opportunities identified. Source value fully captured by [main pipeline / RVA / neither]."

**LE-2 Feasibility.**

| | Low | Medium | High |
|---|---|---|---|
| Complexity | one file, under 100 lines | several files, under 500 lines | change of architecture |
| Dependencies | none, existing tools | new reference files | new MCP or packages |
| Value/Effort | nice to have | regular use | daily work |

- **Build Now**: complexity and dependencies at most Medium, value at least Medium; needs a clear path and an output that can be checked. All else fits and one dependency is uncertain, not clearly High → still Build Now, with the risk and what must be verified first (borderline; shown and counted as Build Now).
- **Plan First**: complexity or dependencies High, value High.
- **Incubate**: value unclear, or a dependency not available yet.
- **Skip**: value Low and complexity High, or it duplicates something.

Mention upkeep; it does not change the verdict.

**LE-3 Proposals**, Build Now first, then Plan First, Incubate; Skip in one line each:

```
### Opportunity [N]: [Title]
- Type:
- Source inspiration: [section or idea]
- What it does: [2-3 sentences for a non-programmer]
- How it maps to our ecosystem: [files, skills, tools]
- Feasibility: [verdict] — Complexity: [..., why] · Dependencies: [..., risk if borderline] · Value/Effort: [...]
- Existing overlap: [... or None]
- Related ref: [ref_*.md of this run for the same insight, else omit]
```

**LE-4 Integration.** 🔴 Only what the user picks is written, to `~/.claude/projects/<YOUR_CLAUDE_PROJECT_SLUG>/memory/ai-dev-idea-todo.md`; read it before you ask, and say which proposals are new and which enrich an entry.

- An entry on it already exists in Part A or B → enrich it where it stands; that does not count as an addition. At most 3 additions.
- New ones go to Part B: Build Now and Plan First to "High", Incubate to its lower sections, Skip nowhere. Form: `- **[Title]** — [description] — [来源: <source>, <date>] | Status: [status]`; in Part A without the source.
- File missing → show the proposals only, `[LE-4: todo file not found — proposals displayed only]`; never create it. Not writable, or the write fails → report that, show the proposals only. With `--dry-run` show what would be written.
- No three-check, and not counted among the 10 files.
- A `ref_*.md` made in this run for the same insight (with `--dry-run` its draft, shown only) gets `**Related LE proposal**: [Title] (ai-dev-idea-todo.md)`.

States: `le-skip` (no output), `le-complete`, `le-no-opportunities`.
