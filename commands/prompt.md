---
description: "Generate a session continuation prompt for the next Claude Code session"
argument-hint: "[task description] [--file [path]]"
allowed-tools: Read, Write, Bash, TaskList, Glob, Skill
---
<!-- version: 0.3.0 (2026-07-10) — source-anchored upgrade from the official prompt-library + best-practices docs and the Anthropic-teams blog post (approved proposal C:/tmp/prompt-orch-optimization-20260710/proposal.md §3, items P0–P4): P0 frontmatter `argument-hint` (input-time hint; local consistency with charter/checkpoint). P1 template Task Specification gains a **Verify** element and the EARS principles gain a "Verification & evidence" quality rule (give the next session a way to check its own work in the same prompt; evidence over assertion). P2 Current State gains an as-of timestamp + cheap re-verify head line (self-contained spec; live state wins over the snapshot; complements the verify-inherited-state-before-acting skill on the consumer side). P3 new "Reference, don't duplicate" rule between the template and the EARS principles (context economy; parity with /handoff's existing rule). P4 Constraints bullet now states explicit out-of-scope, plus a new outcome-over-steps EARS-list principle. Insertion texts kept latent-trigger-neutral. L4 edit; verified /qc --loop --sub.
     0.2.0 (2026-06-02) — user-requested QC-depth upgrade: /prompt output reclassified L0/L1 → L2 (parity with /handoff). Phase 4 now runs a real qc-skill review of the generated prompt at `---qc --loop` (L2, 3 consecutive passes), mirroring handoff Phase 4. Structural adaptation for the conversation-only default (no `--file`): the prompt is written to a transient temp file `C:/tmp/prompt_qc_<ts>.md` so the file-based qc skill has a target, QC'd, then the temp file is deleted (conversation output unchanged); `--file` mode QC's the user's real file (kept). `Skill` added to allowed-tools; Phase 3 reworked to always write a QC-target file; Phase 4 "Lightweight Verification" → "Verify, QC & Present"; "QC Rationale" (which argued full QC was omitted) rewritten to "QC Policy"; inline semantic self-review demoted to the qc-unavailable degradation fallback. Rationale: a continuation prompt is a synthesized, directly-actionable cross-session artifact — a wrong success-criterion/constraint misdirects a context-blind next session; "short" ≠ "low stakes"; structured qc resists the execution-drift inline self-review suffers. Ladder synced in CLAUDE.md + ref_verification_depth_ladder.md (+ MEMORY.md / plugin-details.md pointers). L4 edit; verified `---qc --loop --sub`.
     0.1.0 (2026-03-29) -->

# Session Continuation Prompt Generator

Generate a precise, actionable prompt that enables a new Claude Code session to
seamlessly continue the current session's unfinished work.

## Trigger

Activate only when invoked via `/prompt`. Do NOT activate on natural language
such as "generate a prompt", "write a prompt", "优化提示词", "生成提示词", or
similar phrases. Ignore `/prompt` appearing inside code fences or blockquotes.

## Parameter Parsing

Syntax: `/prompt [description] [--file [path]]`

1. Scan all tokens for the `--file` flag.
2. **Description**: all non-flag tokens before `--file` (and any tokens after
   the resolved file path) are concatenated as the task description — merged
   into Task Specification during generation.
3. **File path**: the first token after `--file` that looks like a path
   (contains `/`, `\`, or starts with `.`) is the output file path. If the
   token is a double-quoted string, treat the entire quoted string as the path
   (handles paths with spaces). If no path-like token follows `--file`, use the
   default path.
4. **No `--file`**: output to conversation only (default).

Examples:
- `/prompt` — auto-generate from context, output to conversation
- `/prompt finish the MR sensitivity analysis` — with task description
- `/prompt --file` — output to conversation + default file path
- `/prompt fix the STROBE table --file ./next.md` — description + custom path

## Workflow

Execute these four phases in order.

### Phase 1: Collect Context

Gather information from the following sources:

| # | Source | Tool | Condition |
|---|--------|------|-----------|
| 1 | Conversation context | Context window | Always (primary source) |
| 2 | Task states | TaskList | Always attempt; skip if unavailable or empty. Include tasks with status `in_progress`, `pending`, or `completed`; match subjects against session topics. Use `completed` for Current State, `in_progress`/`pending` for Task Specification. |
| 3 | File changes | Bash: `git status`, `git diff --stat` | Only if current directory is a git repository |
| 4 | Recent commits | Bash: `git log --oneline -5` | Only if current directory is a git repository |
| 5 | User description | Parameter parsing | If description provided, merge into Task Specification |

From these sources, identify:
- **What was worked on** this session (tasks, files, topics)
- **What remains unfinished** (the core of the next session's task)
- **Key decisions and constraints** that the next session must know
- **Critical file paths** the next session will need to read or modify

### Phase 2: Generate Prompt

Write in the **session's conversation language** (Chinese session → Chinese;
English → English; mixed → majority language; if roughly equal, default to
English). Template labels and section headers also follow this language rule.

Generate a prompt using this structure:

```markdown
# Task: [one-sentence task title]

## Context
- Project/repo: [name]
- Working directory: [full path]
- Background: [1-2 sentence project context]

## Current State
- State captured at [timestamp] — re-verify cheap facts (git status; Key Files
  still exist / unchanged) before acting; live state wins over this snapshot
- [completed work, ordered by importance]
- [key decisions and their rationale]

## Task Specification
[Precise task description using EARS-inspired patterns]
- **Goal**: [Ubiquitous] "The next session shall [specific action]"
- **Success criteria**: [Conditional] "If [condition], the task is complete"
- **Constraints**: [Unwanted] "Shall NOT [action] / If [situation], stop and
  ask"; state what is explicitly out of scope
- **Verify**: [the concrete check the next session runs to prove completion — a
  command, render, test, or diff review — pasting its output as evidence]

## Key Files
| File path | Role |
|-----------|------|
| path/to/file | Modify / Reference / Create |

## Notes
- [special considerations, known pitfalls, dependencies]
```

**Reference, don't duplicate**: where content already lives in a durable
artifact (project CLAUDE.md, plan/analysis docs, memory files, commits), point
to it by path instead of restating it — the prompt stays lean and cannot go
stale against its source.

**EARS quality principles** (3 of 5 EARS patterns applicable to task prompts;
Event-driven and State-driven patterns are omitted as session prompts are
primarily goal-oriented):
- **Goal** → Ubiquitous: "The session shall [specific action]"
- **Success criteria** → Conditional: "If [condition], the task is complete"
- **Constraints** → Unwanted behavior: "If [situation], shall NOT [action]"
- Eliminate vague language: "继续完善" → "在 methods section 第 3 段后添加
  sensitivity analysis 描述，包含 leave-one-out 和 MR-PRESSO 结果"
- **Verification & evidence** (quality rule, not an EARS pattern): name a
  check the next session can actually run (run / test / compare / verify), and
  require its output in the completion report — evidence over assertion
- Prefer outcome over steps ("add rate limiting and make sure existing tests
  still pass" beats a click-path); include ordered steps only when order is
  load-bearing

### Phase 3: Write the QC-target file

The generated prompt is always written to a file first, so that Phase 4's qc
skill (a file reviewer) has a concrete target — even in the default
conversation-only mode. The conversation copy is presented in Phase 4, after
QC, so the user sees the QC-approved version.

1. **Resolve the QC-target path** (generate `<timestamp>` via Bash:
   `date +%Y-%m-%d_%H%M%S`):
   - **`--file` present** → resolve the user's output path; this file is
     **kept**:
     - No path argument → default: `C:/tmp/prompt_<timestamp>.md`
     - Directory path → generate `prompt_<timestamp>.md` inside it
     - `.md` file path → use directly
     - Other extension → prompt user to confirm
     - Paths containing spaces **must be double-quoted**
   - **No `--file`** (conversation-only default) → use a transient target
     `C:/tmp/prompt_qc_<timestamp>.md`; this file exists only to give the qc
     skill a target and is **deleted** after Phase 4 QC.

2. **Ensure the directory exists**: `mkdir -p "<directory>"`.

3. **Write the prompt** to the resolved path using the Write tool.

4. **Verify the write**: Read the file back and confirm:
   - File is non-empty
   - All 5 expected section headings are present (Task, Context, Current
     State, Task Specification, Key Files — Notes is optional)
   - If verification fails → retry Write once; if still failing, note
     `[degraded: write verification failed]` and proceed to Phase 4.

### Phase 4: Verify, QC & Present

1. **Path verification**: for each file listed in Key Files, check if it exists
   on disk (Glob). Non-existent paths → annotate the prompt with
   `[unverified: file not found on disk]`, and update the written QC-target
   file so the QC pass reviews the annotated version.

2. **QC Review** — invoke the qc skill on the QC-target file at its calibrated
   depth (L2 — a continuation prompt is a synthesized cross-session
   meta-workflow artifact per the verification-depth ladder):

   ```
   Skill(qc, "--loop \"<QC-target path>\"")
   ```

   The Skill tool loads qc by name, bypassing the `/qc` sentinel trigger
   (which is a user-message guard). Arguments are parsed by qc's Parameter
   Parsing rules.

   **Safety fallback**: if qc does not activate with the above invocation,
   retry with `/qc` prepended to the args. If path parsing fails due to
   nested quotes, qc's auto-detect mechanism will find the most recently
   written file (which is the QC-target) — this is acceptable.

3. **Present** (always): re-read the QC-target file (QC may have edited it) and
   output its final content in a markdown code fence for easy copy-paste — the
   conversation copy must match what QC approved. In `--file` mode, also state
   the saved file path.

4. **Cleanup** (conversation-only mode): after presenting, delete the transient
   QC-target file: `rm "C:/tmp/prompt_qc_<timestamp>.md"`. In `--file` mode,
   keep the user's file. If cleanup fails, note `[note: temp QC file left at
   <path>]` non-fatally — do not block.

5. **Report**: the final QC rating, the saved file location (`--file` mode
   only), and any degradation notes.

**Self-review note**: QC here runs in the same agent that generated the
prompt. A continuation prompt is an L2 cross-session meta-workflow artifact
(the next session acts on it directly), so `--loop` (three consecutive
self-review passes) plus the Phase 3 structural write-verification is the
calibrated depth. For a particularly high-stakes prompt where you want an
independent counterfactual, escalate manually to `/qc --loop --sub` (adds
subagent isolation on top of the three passes).

## Degradation Paths

| Failure | Behavior |
|---------|----------|
| Very short session (1-2 exchanges) | Generate simplified prompt (Task + Context only), note `[simplified: limited session context]` |
| Long session after compaction | Generate from available context, note `[note: early session details may be incomplete]` |
| No clear next task identified | Prompt user: "No clear follow-up task identified. Please describe what the next session should do." |
| No substantive work in session | Prompt user: "No substantive work was performed this session. Consider starting fresh in a new session." |
| qc skill / Skill tool unavailable | Skip the qc-skill call; fall back to inline semantic self-review: re-read the generated prompt cold — (1) does the Task Specification reflect what was discussed? (2) are the Key Files roles correct? (3) could the next session start with only this prompt? Fix issues in place. Note `[degraded: inline QC fallback]` |
| Write tool unavailable | No QC-target file can be written → output to conversation only and fall back to the inline semantic self-review above. Note `[degraded: file write unavailable — inline QC fallback]` |
| Temp QC-file cleanup failed (conversation-only mode) | Non-fatal: note `[note: temp QC file left at <path>]` and proceed |
| File system lock | Retry Write once; if still failing, suggest system temp directory as alternative |
| Bash unavailable for timestamp | Use day-level precision from known date (e.g., `prompt_2026-03-29.md`) |
| TaskList unavailable | Skip task collection, proceed normally |
| Not a git repository | Skip git information collection, proceed normally |

## QC Policy

The generated prompt is reviewed at **L2** (`/qc --loop`, three consecutive
self-review passes) via the qc skill in Phase 4 — the same treatment as
`/handoff` output. Although a continuation prompt is short, it is a synthesized,
directly-actionable cross-session artifact: a wrong success criterion or
constraint misdirects a context-blind next session that cannot easily detect
the error. Structured qc also resists the execution-drift that ad-hoc inline
self-review is prone to. (History: pre-v0.2.0, full QC was intentionally omitted
on the rationale that the prompt was "short and forward-looking"; v0.2.0
reclassifies it to L2 for parity with handoff — "short" does not mean "low
stakes" for a cross-session instruction.) For a particularly high-stakes prompt,
escalate manually to `/qc --loop --sub` (L4); to review without re-running
generation, run `/rus` or `/qc` on the output file.
