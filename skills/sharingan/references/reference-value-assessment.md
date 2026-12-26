# Reference Value Assessment (RVA)

> Externalized from `sharingan/SKILL.md` § Reference Value Assessment (originally L230-311 in v0.11.2).
> Loaded on-demand by the SKILL.md stub when RVA activates.
> SKILL.md retains the activation/skip rules + cross-references; the full Distillation Process, Reference File Template, Self-Critique Gate, and On-User-Approval workflow live here.

## Activation Context

Triggered at EXIT POINTs (Phase 3, Phase 5) for all sources, and at Phase 10 Final Report for reference-value candidates that survived the full pipeline (see SKILL.md § Phase 5 Non-config Insight Routing). Bridges the gap between "no config changes" and "zero value."

**Skip if**: `--no-ref` flag is set, or the source clearly has no reference value.

In `--dry-run` mode: output the assessment but do not create `ref_*.md` even if user says Y — note `[DRY RUN] ref_*.md creation skipped`.

## Distillation Process (mandatory, in order — each step is a gate)

**Step 1: Essence Extraction**
Answer two questions:
- What is the **single most valuable transferable insight** from this resource? (1 sentence)
- Based on MEMORY.md References pointers, does this appear to overlap with any existing `ref_*.md`? (preliminary check — formal scan in Step 3)
If you cannot state the essence concisely → "No reference value identified." — terminate.

**Step 2: Application Mapping**
- Where in the user's ecosystem would this have **highest impact**? Name the specific file, mechanism, workflow, or future design decision.
- If no concrete application can be named → "No reference value identified." — terminate.

**Step 3: Conflict & Overlap Scan**
- Contradicts any rule in `~/.claude/rules/*`? → reject with reason
- Overlaps with existing `ref_*.md`? → merge into existing ref (or reject: "Already captured by ref_X.md")
- Creates tension with existing skill design decisions? → note and present to user for judgment

**Step 4: Compression Draft**
Draft the `ref_*.md` with a **hard line budget: ≤50 lines** (including YAML frontmatter). Use the reference file template below.

## Reference File Template (≤50 lines, enforced)

The ref_*.md file must follow this structure:

```
‹yaml frontmatter: name, description, type: reference› (~5 lines)

## [Title]

**Core insight**: [1-2 sentences — the essence distilled to maximum density]

**Key patterns**:
- [pattern] — *ecosystem: [how this maps to our system / what gap it fills]*
- [pattern] — *ecosystem: [...]*
(2-5 patterns, each one line, with inline ecosystem mapping in italics)

**When to reference**:
- [specific scenario trigger — e.g., "When designing a new QC loop for a skill"]
- [specific scenario trigger]
(2-4 triggers, scenario-based not abstract)

**Why no changes**: [1-2 sentences]

**Source**: [URL or citation]
**Related LE proposal**: [Title] (ai-dev-idea-todo.md) — populated retroactively after LE; omit if no LE proposal
```

Requirements:
- Every line must be **load-bearing** — no throat-clearing, no restating what's obvious from the title
- Patterns use **inline ecosystem mapping** (italics) showing how each relates to user's system
- Triggers are **specific and scenario-based**, not abstract categories ("data analysis" ✗ → "When building an EHR cohort extraction pipeline" ✓)
- Aim for **shortest length that preserves full actionable value** — A-tier refs average 35 lines

If no reference value identified: output one line — "No reference value identified." — and terminate.

## Self-Critique Gate (mandatory, before presenting to user)

After drafting the ref_*.md, answer three questions honestly:

1. **Recall test** (structural, not predictive): "Does the MEMORY.md 'When to reference' pointer for this ref cover a trigger scenario NOT already covered by existing ref pointers?" → If all scenarios already covered → reject. This avoids sunk-cost bias from the agent who just created the draft.
2. **Line audit**: "Is every line in this draft load-bearing? Could I delete any line without losing actionable information?" → If yes → trim before presenting
3. **MEMORY.md budget test**: "Is this ref worth ~1 line in a 150-line-limited MEMORY.md index?" → If marginal → reject

All three must pass. Present the draft to user only after passing: `Save as reference memory? (Y / N / custom title)`

## On User Approval

1. Create `ref_<name>.md` in `memory/` with YAML frontmatter (`type: reference`). `memory/` is `~/.claude/projects/<YOUR_CLAUDE_PROJECT_SLUG>/memory/` for a note on configuration, harness, tools or general method, and `~/.claude/projects/<slug of that repository>/memory/` for a note about one repository, whatever folder the session runs in
2. Add pointer to the MEMORY.md of the same folder (its References section, where it has one)
3. Log to `memory/changelog.md`

(Steps 1–3 above constitute the three-check for `ref_*.md` creation.)

One `ref_*.md` per invocation (see SKILL.md § Hard Limits).
