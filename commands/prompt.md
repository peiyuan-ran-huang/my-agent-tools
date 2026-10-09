---
description: "Generate a session continuation prompt for the next Claude Code session"
argument-hint: "[task description] [--file [path]]"
allowed-tools: Read, Write, Bash, TaskList, Glob, Skill
---
<!-- version: 0.3.5 (2026-08-27) — Phase 4 and § QC Policy re-synced: the continuation prompt stays L2, now `/qc --loop`. -->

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
- **Verify**: [the concrete check that proves completion — the exact command,
  render, test, or diff review the next session can actually run; where no
  executable check can prove it, say so and name the acceptance criterion
  instead; never invent a runnable-looking one]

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

**Length calibration**: match the prompt to what the next session actually needs
in order to start — cover the substance, but do not pad with filler, redundant
summaries, or boilerplate. The five required sections stay (Phase 3 verifies
them) unless a Degradation Paths row prescribes fewer — then emit that row's
reduced set with its stated note; keep each section as short as the task allows,
and drop Notes when there is nothing to note.

**EARS quality principles** (3 of 5 EARS patterns applicable to task prompts;
Event-driven and State-driven patterns are omitted as session prompts are
primarily goal-oriented):
- **Goal** → Ubiquitous: "The session shall [specific action]"
- **Success criteria** → Conditional: "If [condition], the task is complete"
- **Constraints** → Unwanted behavior: "If [situation], shall NOT [action]"
- Eliminate vague language: "继续完善" → "在 methods section 第 3 段后添加
  sensitivity analysis 描述，包含 leave-one-out 和 MR-PRESSO 结果"
- **Verification** (quality rule, not an EARS pattern): name the specific check
  the next session can actually run (run / test / compare / render) — the value
  is in identifying which check, which it cannot infer for itself. Where no
  executable check can prove completion, say so and name the human or external
  acceptance criterion instead; never invent a runnable-looking one
- Prefer outcome over steps ("add rate limiting and make sure existing tests
  still pass" beats a click-path); include ordered steps only when order is
  load-bearing

### Phase 3: Establish the QC target

1. **`--file` present** — resolve the user's kept output path (generate
   `<timestamp>` via Bash: `date +%Y-%m-%d_%H%M%S`):
   - No path argument → default: `C:/tmp/prompt_<timestamp>.md`
   - Directory path → generate `prompt_<timestamp>.md` inside it
   - `.md` file path → use directly
   - Other extension → prompt user to confirm
   - Paths containing spaces **must be double-quoted**
   Ensure the directory exists, write the prompt, then read it back and verify
   that it is non-empty and carries the required section set (or the reduced
   set prescribed by a Degradation Paths row). Retry the write once on a
   mismatch; if it still fails, note `[degraded: write verification failed]`.

2. **No `--file`** — the generated prompt itself is the explicit in-context QC
   target. Do not create a transient file merely to satisfy L2's from-disk
   wording. Phase 4 re-reads the rendered prompt as written and labels the
   evidence as in-context.

### Phase 4: Verify, QC & Present

1. **Path verification**: for each file listed in Key Files, check if it exists
   on disk (Glob). Non-existent paths → annotate the prompt with
   `[unverified: file not found on disk]`, and update the written QC-target
   file so the QC pass reviews the annotated version.

2. **QC Review** — review the explicit QC target at its calibrated depth (L2 — a
   continuation prompt is a synthesized cross-session meta-workflow artifact per
   the verification-depth ladder). Under the current ladder (changed 2026-08-27),
   L2 is **`/qc --loop`** — the inline drain-confirm machine, no subagent dispatch
   — **plus an evidence line**: review→fix rounds until one full-coverage round
   finds zero Critical/Major, then one exit round applying zero fixes. In
   `--file` mode that exit round re-reads the resolved file from disk; in
   conversation-only mode it re-reads the in-context prompt as actually written
   and the evidence line must say `in-context re-read`. Its content is the same substantive check as before: re-read the
   generated prompt against the source conversation and confirm every
   non-regenerable value survived. Close with
   `已核：<claim> via <tool + its output>；未核：<claim>`, written in the session
   language (in an English session:
   `Verified: <claim> via <tool + its output>; Unverified: <claim>`).

   Escalate to a **dispatching** `/qc` run only if this prompt is itself
   high-stakes, in which case use the ladder's current L3/L4 form per
   `CLAUDE.md` § Workflow.
   The Skill tool loads qc by name, bypassing the `/qc` sentinel trigger, which
   is a user-message guard. In `--file` mode always pass the resolved path
   explicitly — `Skill(qc, "<path> --loop")`; never rely on auto-detection.
   In conversation-only mode pass the generated prompt itself as the explicit
   in-context target. If qc does not activate, retry with `/qc` prepended.

3. **Present** (always): present the loop's final corrected prompt in a markdown
   code fence. In `--file` mode, re-read the file first so the conversation copy
   matches disk, and state the saved file path. In conversation-only mode,
   re-read the latest corrected in-context version before presenting it.

4. **Report**: qc's rating and the evidence line, plus the saved file location
   (`--file` mode only) and any degradation notes.

**Why an inline loop, and not more than that, is the calibrated depth here**: review
runs in the same agent that generated the prompt, so no number of inline passes
supplies independence — repeating a self-review does not make it independent, and the
2026-08-27 amendment does not claim otherwise. What the loop does buy is narrower and
real: a re-read of the actual delivered form — from disk when `--file` is used,
otherwise the rendered in-context text — that catches a defect the previous round's own fix
introduced, and a claim never checked against the prompt as written. Beyond that, what
protects a continuation prompt is mechanical: the conditional write verification, plus the
evidence line's requirement to cite tool output rather than recall. When you want
independence (a high-stakes prompt the next session will act on unsupervised),
escalate to the ladder's `--sub` form per `CLAUDE.md` § Workflow — that adds subagent
isolation, which is the thing inline repetition cannot.

## Degradation Paths

| Failure | Behavior |
|---------|----------|
| Very short session (1-2 exchanges) | Generate simplified prompt (Task + Context only), note `[simplified: limited session context]` |
| Long session after compaction | Generate from available context, note `[note: early session details may be incomplete]` |
| No clear next task identified | Prompt user: "No clear follow-up task identified. Please describe what the next session should do." |
| No substantive work in session | Prompt user: "No substantive work was performed this session. Consider starting fresh in a new session." |
| qc skill / Skill tool unavailable | Fall back to qc's drain-confirm methodology inline (review→fix until one full-coverage pass finds zero Critical/Major, then one zero-fix landing). Re-read from disk in `--file` mode or re-read the actual in-context prompt otherwise; label the latter in the evidence line. Note `[degraded: inline QC fallback]` |
| Write tool unavailable (`--file` mode) | Output to conversation, switch the QC target to the generated in-context prompt, and note `[degraded: requested file unavailable — in-context QC]` |
| File system lock (`--file` mode) | Retry Write once; if still failing, switch to conversation output and the in-context QC path |
| Bash unavailable for timestamp (`--file` mode) | Use day-level precision from known date (e.g., `prompt_2026-03-29.md`) |
| TaskList unavailable | Skip task collection, proceed normally |
| Not a git repository | Skip git information collection, proceed normally |

## QC Policy

The generated prompt is reviewed at **L2** (`/qc --loop` inline + evidence line,
per the ladder's current L2 action) in Phase 4 — the same treatment as
`/handoff` output. Although a continuation prompt is short, it is a synthesized,
directly-actionable cross-session artifact: a wrong success criterion or
constraint misdirects a context-blind next session that cannot easily detect
the error. The evidence line is what resists execution-drift here: it forces the
self-review to name the tool output it relied on. (History: pre-v0.2.0, full QC was intentionally omitted
on the rationale that the prompt was "short and forward-looking"; v0.2.0
reclassifies it to L2 for parity with handoff — "short" does not mean "low
stakes" for a cross-session instruction.) For a particularly high-stakes prompt,
escalate manually to the ladder's current L4 `--sub` form (CLAUDE.md § Workflow); to review without re-running
generation, run `/rus` or `/qc` on the output file.
