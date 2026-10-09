---
description: "Generate a session handoff document for seamless work continuity across sessions"
argument-hint: "[output path]"
allowed-tools: Read, Write, Bash, Grep, Glob, TaskList, Skill
---
<!-- version: 0.3.5 (2026-08-27) — Phase 4 re-synced: the handoff doc stays L2, now `/qc --loop` + evidence line. -->

# Session Handoff

Generate a thorough, accurate, and well-structured handoff document that enables
a new session to seamlessly continue the current session's work.

## Trigger

Activate only when invoked via `/handoff`. Do not activate on natural language
such as "summarize session", "create handoff", "write a handoff document", or
similar phrases. Ignore `/handoff` appearing inside code fences or blockquotes.

## Parameter Parsing

Syntax: `/handoff [output path]`

1. **No arguments**: output to default path:
   `C:/tmp/handoff_<timestamp>.md`
   Generate `<timestamp>` via Bash: `date +%Y-%m-%d_%H%M%S`
   <!-- Note: C:/tmp/ chosen to avoid OneDrive folder redirection (~/Desktop/ is cloud-synced on this machine). Users can override via /handoff [path]. -->

2. **With arguments**: the argument is the output path.
   - Paths containing spaces **must be double-quoted**
     (e.g., `/handoff "C:/My Projects/notes/"`)
   - **Path type detection**:
     - Path exists on disk: use its actual type (file or directory)
     - Path does not exist: trailing `/` or no file extension → directory;
       `.md` extension → file; other extensions → prompt for clarification
   - Directory path → generate `handoff_<timestamp>.md` inside it
   - File path (`.md`) → use directly
   - Unquoted multi-token path detected → prompt to re-enter with double quotes

3. **Degradation**: if Bash is unavailable for timestamp generation, use the
   current date at day-level precision (e.g., `handoff_2026-03-26.md`) and
   prompt the user to confirm the output directory exists.

## Workflow

Execute these four phases in order.

### Phase 1: Collect Context

Gather session information from the following sources:

| # | Source | Tool | Condition |
|---|--------|------|-----------|
| 1 | Conversation context | Context window | Always (primary source) |
| 2 | Task states | TaskList | Always attempt; skip if unavailable, empty, or errored. Include tasks with status `in_progress` or `completed`; match subjects against session topics. Note: TaskList lacks timestamps — session scope is inferred heuristically from status and subject. |
| 3 | File changes | Bash: `git status`, `git diff --stat` | Only if current directory is a git repository |
| 4 | Recent commits | Bash: `git log --oneline -10` | Only if current directory is a git repository |

### Phase 2: Generate Document

Produce a Markdown document with the following 8 sections. Write in the
**session's conversation language** (if the session was in Chinese, write in
Chinese; if English, write in English). For mixed-language sessions, use the
language of the majority of substantive discussion; if roughly equal, default
to English.

```markdown
# Session Handoff — <date>

## 1. Session Overview
- Date and estimated session duration
- Main objectives for this session
- Overall outcome summary (completed / partially completed / blocked)

## 2. Completed Work
For each completed task:
- What was done (concise description)
- Which files were created, modified, or deleted
- Key decisions made and their rationale
Order by importance, not chronology.

## 3. Incomplete / In-Progress Work
For each unfinished item:
- Current status and what has been done so far
- What is blocking progress (if anything)
- Suggested next steps
- Priority label (High / Medium / Low)

## 4. Key Decisions & Context
- Important trade-off decisions (why option A was chosen over B)
- User instructions or constraints that shaped the work
- Assumptions made that the next session should be aware of
- Explicitly out of scope (adjacent work a fresh session might wrongly resume)

## 5. File Change Log
| File Path | Operation | Description |
|-----------|-----------|-------------|
| path/to/file | Added / Modified / Deleted | Brief description |

Source from git diff --stat when available; otherwise from conversation records.

## 6. Known Issues & Risks
- Potential pitfalls or edge cases discovered
- Things that could go wrong if not handled carefully
- Technical debt introduced (if any)

## 7. Action Items for Next Session
Prioritized TODO list for the inheriting session:
- [ ] High priority items first
- [ ] Medium priority items
- [ ] Low priority / nice-to-have items
Suggest what the next session should do first.
Where a check exists, append it to the item: "— verify: <the command/output
that proves it done>"; where no executable check can prove an item done, say so
and name the acceptance criterion instead, never inventing a runnable-looking
one. Where an end-to-end check exists (full render/run) rather than only a spot
check, name that one for the top-priority item.

## 8. Suggested Skills for Next Session
Skills, slash commands, or agents the inheriting session should invoke to
continue this work. For each, state when and why to use it:
- `/skill-or-command` — its role in the pending work
List only items genuinely relevant to the Action Items above; if none apply,
write "None". The next session should confirm each item still exists before
relying on it.
```

Match each section's length to what the session actually produced: cover the
substance, but do not pad with filler, redundant summaries, or boilerplate.
All 8 headings stay (Phase 3 verifies them); a section with nothing to report
gets one line saying so, never invented content. If the session had very little
work, note "minimal activity" in the overview and keep the rest correspondingly
short.

**Reference, don't duplicate**: where content is already captured in a durable
artifact (project CLAUDE.md, plan/analysis docs, memory files, GitHub issues,
commits, diffs), link to it by path or URL instead of restating it. This keeps
the handoff lean and avoids stale duplicate copies.

**Verify-before-acting**: the handoff records state as of its timestamp — the
inheriting session may start hours later, and parallel sessions or the user
may have moved things since. Instruct the inheriting session (in §7's preamble) to
re-verify cheap live facts first — `git status`/`git log` against §5, the
existence of key files — and to treat live state as the truth over this
snapshot.

**Content safety**: the handoff is a persistent file that may be synced (e.g.,
OneDrive) or read by another person or session. Do not transcribe credentials,
API tokens, `.env` contents, passwords, or other secrets into it — reference
their location instead (e.g., "API key stored in project `.env`"). Per
`~/.claude/rules/security.md` § Data Protection.

### Phase 3: Write File

1. Ensure the output directory exists: `mkdir -p <directory>`
2. Write the document using the Write tool
3. **Verify the write**: Read the file back and confirm:
   - File is non-empty
   - All 8 section headings (`## 1` through `## 8`) are present
   - If content appears truncated → retry Write once
   - If still failing → report `[degraded: write verification mismatch]`
     and proceed to Phase 4

### Phase 4: QC Review

Review the handoff document at its calibrated depth (L2 — handoff is a
meta-workflow artifact per the verification-depth ladder). Under the current
ladder (changed 2026-08-27), L2 is **`/qc --loop`** — the inline drain-confirm
machine, no subagent dispatch — **plus an evidence line**: run review→fix rounds
on the generated file until one full-coverage round finds zero Critical/Major,
then one exit round re-read from disk that applies zero fixes. The substantive
checks that were previously the whole of this phase remain the review's content:
re-read the generated file against the source conversation, and confirm every
non-regenerable value (paths, IDs, commands, thresholds) was carried across.
Close with `已核：<claim> via <tool + its output>；未核：<claim>`, written in the
session language (in an English session:
`Verified: <claim> via <tool + its output>; Unverified: <claim>`).

Escalate to a **dispatching** `/qc` run only if this handoff is itself high-stakes
(a submission-grade or persistent-state artifact), in which case use the ladder's
current L3/L4 form per `CLAUDE.md` § Workflow.

*Whether you run the L2 form or escalated*: the Skill tool loads qc by name, bypassing the `/qc`
sentinel trigger, which is a user-message guard; arguments follow qc's Parameter
Parsing rules. **Always pass the handoff document's path explicitly** —
`Skill(qc, "<path> --loop")`. If qc does not activate, retry with `/qc` prepended. If path
parsing fails on nested quotes, qc's auto-detect finds the most recently written
file — the handoff document — which is still the right file, but since 2026-08-27
L2 is a loop, and qc's Loop Mode step 5 requires **user confirmation before entering
a loop on an auto-detected target**. Confirm and proceed; passing the path
explicitly avoids the branch, which is why it is now mandatory rather than preferred.

Then report to the user:
- qc's rating and the evidence line
- File location (full path)
- Any degradation notes

**Why an inline loop, and not more than that, is the calibrated depth here**: review
runs in the same agent that generated the document, so no number of inline passes
supplies independence — repeating a self-review does not make it independent, and the
2026-08-27 amendment does not claim otherwise. What the loop does buy is narrower and
real: a from-disk re-read that catches a defect the previous round's own fix
introduced, and a claim never checked against the file as written. Beyond that, what
protects a handoff is mechanical: Phase 3's structural write-verification, plus the
evidence line's requirement to cite tool output rather than recall. When you want
independence (a submission-grade or persistent-state handoff), escalate to the
ladder's `--sub` form per `CLAUDE.md` § Workflow — that adds subagent isolation,
which is the thing inline repetition cannot.

## Degradation Paths

| Failure | Behavior |
|---------|----------|
| qc skill unavailable | Since 2026-08-27 this is reachable at the **base** depth too, not only on the escalation branch — L2 invokes qc. Fall back to applying qc's methodology inline: review→fix rounds until one full-coverage self-review finds zero Critical/Major, then one from-disk round applying zero fixes. Deliver that plus the evidence line and report `[degraded: qc unavailable — inline drain-confirm]`; if an *escalation* was also wanted, its `--sub` isolation cannot be reproduced inline, so report `[degraded: escalation unavailable — no isolation]` as well rather than implying it was reached |
| Skill tool unavailable | Same as "qc skill unavailable" above |
| Write tool failure | Report the error with the attempted path; suggest the user create the file manually or specify an alternative path |
| Bash unavailable | Use day-level timestamp from known date; skip `mkdir -p` and prompt the user to confirm the directory exists |
| Read verification failure | Warn but do not block; note `[degraded: write unverified]` |
| Write verification mismatch | Retry Write once; if still failing, report `[degraded: write verification mismatch]` |
| OneDrive file lock | Retry once; if still failing, suggest `C:/tmp/` as an alternative output location |
| Insufficient context (long session after compaction) | Generate a simplified document covering available context; note `[degraded: partial context — some early session details may be missing]` |
