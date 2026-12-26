# Leverage Exploration Framework

> Loaded on-demand when LE activates. See SKILL.md § Leverage Exploration for workflow.

## Section A: 5 Opportunity Types

| Type | Definition | Trigger Question | Example |
|------|-----------|-----------------|---------|
| `SKILL` | New skill idea (standalone or extension) | "Could this inspire a new skill?" | R script self-verification skill |
| `TOOL` | New tool or MCP integration | "Could this become a reusable tool?" | Config-doctor health check tool |
| `FLOW` | New workflow pattern or process | "Could this reshape how we work?" | Plan persistence across sessions |
| `INFRA` | Infrastructure improvement (hooks, logging, scripts) | "Could this improve our foundation?" | Capability-gaps logging system |
| `ENHANCE` | Enhancement to existing skill/tool/workflow | "Could this make something existing better?" | Add mode to existing audit skill |

## Section B: Feasibility Matrix

Per opportunity, evaluate four dimensions:

| Dimension | Low | Medium | High |
|-----------|-----|--------|------|
| Complexity | Single file, <100 lines | Multi-file, <500 lines | Architecture change |
| Dependencies | None, existing tools | New reference files | New MCP/packages |
| Value/Effort | Nice-to-have | Regular use | Daily workflow impact |
| Maintenance | Zero after build | Occasional updates | Version-coupled |

> Maintenance is informational context for the proposal — it does not factor into verdict rules. High-maintenance opportunities may still qualify for Build Now if other dimensions are met.

### Verdict Rules

- **Build Now**: Complexity Low/Med + Dependencies None/Low/Med + Value ≥ Medium
- **Plan First**: Complexity High OR Dependencies High, but Value High
- **Incubate**: Value unclear, or dependencies not yet available
- **Skip**: Value Low AND Complexity High, or duplicates existing capability
- **Borderline** (dependency uncertainty only): When most dimensions qualify for Build Now but one dependency is uncertain (not clearly High), use **Build Now** with an explicit risk note listing the verification prerequisite. Do not default to Plan First solely due to uncertainty — quantify what needs verification. (In proposal output and Final Report, Borderline counts as Build Now.)

## Section C: Proposal Output Format

```
### Opportunity [N]: [Title]
- Type: [SKILL/TOOL/FLOW/INFRA/ENHANCE]
- Source inspiration: [specific section/idea from source]
- What it does: [2-3 sentences, accessible to non-CS user]
- How it maps to our ecosystem: [which existing files/skills/tools it connects to]
- Feasibility: [Build Now / Plan First / Incubate / Skip] (Borderline → display as Build Now)
  - Complexity: [Low/Med/High] — [1 sentence justification]
  - Dependencies: [list] — Risk: [verification prerequisite, if Borderline verdict; omit if not applicable]
  - Value/Effort: [assessment]
- Existing overlap: [any existing skill/tool that partially covers this? or "None"]
- Related ref: [ref_*.md created by RVA for the same insight, if any — or omit this line]
```

## Section D: ai-dev-idea-todo.md Integration Rules

- Read current file before proposing additions (avoid duplicates)
- Map verdict to section: Build Now/Borderline/Plan First → Part B "High Priority Ideas", Incubate → Part B "Ideas", Skip → not added (output only)
- If opportunity matches an existing entry (search both Part A and Part B) → enrich in-place, don't create Part B duplicate. Enrichment of Part A entries stays in Part A. Enrichments do not count toward the addition limit below.
- Hard limit: max 3 todo additions per invocation (enrichment of existing entries does not count as an addition)
- Format: Part A → `- **[Title]** — [description] | Status: [status]`; Part B → `- **[Title]** — [description] — [来源: <source>, <date>] | Status: [status]`
- User must approve before any writes (including enrichments of existing entries)
- If `ai-dev-idea-todo.md` not found (non-project context or file deleted): present proposals in output only, note `[LE-4: todo file not found — proposals displayed only]`. Do not create the file automatically.

## Section E: LE Anti-Bias Rules

- "No opportunities" is legitimate and often correct — do not inflate
- Opportunity must pass the **Build Test**: describable in 2-3 specific implementation sentences (not vague "could be useful")
- Config changes disguised as opportunities → redirect to main pipeline, not LE
- Existing ecosystem duplication check by opportunity type:
  - SKILL/ENHANCE: Grep `~/.claude/skills/` for similar functionality
  - TOOL/INFRA: also check `~/.claude/hooks/`, `~/.claude/scripts/`, and MCP config (`~/.mcp.json`)
  - FLOW: check `~/.claude/rules/` and CLAUDE.md workflow sections
  - Report overlap source explicitly in the "Existing overlap" field
- Max 5 opportunities per invocation; if >5 pass Build Test, select the 5 with highest Value/Effort

---

> **Sections F-H below**: Externalized from `sharingan/SKILL.md` § Leverage Exploration (originally L513-561 in v0.11.2; appended here 2026-04-24 during T4 slim-down). Sections A-E above remain the LE framework details (opportunity types, feasibility matrix, proposal format, integration rules, anti-bias).

## Section F: Workflow (4 steps)

Post-pipeline extension. Activated after Reference Value Assessment (or directly after pipeline output when RVA is skipped) at non-abort terminal states.

**Activation**: `--explore` (auto) / `--no-explore` (suppress) / neither (prompt Y/N).

### LE-1: Opportunity Scan

**Calibration**: Before enumerating opportunities, read `pitfalls.md` entries tagged `[le]` and § E (LE Anti-Bias Rules) above. If unavailable, proceed without and note `[degraded: LE calibration skipped]` in LE output. Purpose: pre-commit to the Skip/Incubate bar before output-generation pressure kicks in. Symmetric to QC Sub-Procedure Calibration.

Re-examine the source holistically — not insight-by-insight, but as a whole:
- What approaches, philosophies, or patterns could inspire NEW capabilities in our ecosystem?
- Consider ALL extracted insights (including L2-filtered), plus broader source themes. Note: if pressure valve was active during Phase 3 (>15 Reads, truncated to top-5), LE-1 operates on the truncated set and should note `[degraded: pressure valve]` in output.
- Classify each opportunity by type (SKILL/TOOL/FLOW/INFRA/ENHANCE)
- Apply Build Test: can you describe the implementation in 2-3 specific sentences?
- Hard limit: max 5 opportunities (see SKILL.md § Hard Limits). If >5 pass Build Test, select the 5 with highest Value/Effort.

**LE EXIT POINT**: No opportunities pass Build Test → `le-no-opportunities`. Output: "No opportunities identified. Source value fully captured by [main pipeline / RVA / neither]."

### LE-2: Feasibility Assessment
Per opportunity: evaluate Complexity, Dependencies, Value/Effort (+ Maintenance for context) → verdict (per § B feasibility matrix above).

### LE-3: Proposal Synthesis
Structure proposals using the format in § C above. Order: Build Now first, then Plan First, then Incubate. Skip-verdict opportunities mentioned in one line only.

### LE-4: Integration (requires user approval)
Present proposals. User selects which to add to `ai-dev-idea-todo.md` (global memory file at `~/.claude/projects/<YOUR_CLAUDE_PROJECT_SLUG>/memory/ai-dev-idea-todo.md`; max 3 — see § D integration rules above). Deduplication mandatory. If file not found or write fails → present proposals in output only (see edge-cases.md). Three-check is NOT required for LE-4 writes: these are status/idea updates to a project todo file, not config modifications. MEMORY.md's topic pointer does not change (no three-check #2 trigger).

> LE proposals are informational and require user approval before any action — formal QC loops (Phase 6/9 style) do not apply. The Build Test + feasibility matrix + user approval gate provide sufficient quality control for inspirational proposals. LE-4 writes do NOT count toward the main pipeline's 10-file-per-invocation limit (which applies to Phase 8 config modifications only). Self-review note: LE opportunity generation and evaluation are performed by the same agent; confirmation bias toward generating opportunities remains a design limitation (see pitfall: Opportunity inflation).

## Section G: LE Terminal States

| State | Output |
|-------|--------|
| `le-skip` | (no LE output) |
| `le-complete` | Proposals + optional todo updates |
| `le-no-opportunities` | "No opportunities identified." |

## Section H: Key Principle + RVA-LE Cross-Reference

### Key Principle

The main pipeline optimises what EXISTS. LE imagines what COULD EXIST. Both "no changes" and "no opportunities" are legitimate outcomes. Do not conflate the two modes.

### RVA-LE Cross-Reference (retroactive)

If RVA created a ref_*.md in THIS invocation (skip when `--no-ref` is active or RVA was skipped) AND LE produced a proposal for the same insight, retroactively add the `**Related LE proposal**: [Title] (ai-dev-idea-todo.md)` field to the ref_*.md. In `--dry-run` mode, output the cross-reference that WOULD be added but do not execute the write. (This single-field addition to an already-created ref_*.md does not count toward the Phase 8 10-file limit, nor does it constitute a second ref_*.md creation under the 1-per-invocation Hard Limit — it modifies an existing file, not creates a new one.) This is the ONLY cross-reference direction that requires a write — the LE→ref direction is populated during LE-3 Proposal Synthesis (see 'Related ref' field in § C above).
