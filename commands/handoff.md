---
description: "Generate a session handoff document for seamless work continuity across sessions"
argument-hint: "[output path]"
allowed-tools: Read, Write, Bash, Grep, Glob, TaskList, Skill
---
<!-- version: 0.3.0 (2026-07-10) — source-anchored upgrade from the official best-practices doc + prompt-library (approved proposal C:/tmp/prompt-orch-optimization-20260710/proposal.md §3, items H0–H3): H0 frontmatter `argument-hint` (input-time hint; consistency with charter/checkpoint). H1 §7 action items now carry their own checks ("— verify: <command/output>") and the top-priority item gets an end-to-end check (full render/run), not only spot checks — evidence over assertion. H2 new "Verify-before-acting" rule paragraph parallel to "Reference, don't duplicate": the handoff is a timestamped snapshot, so §7's preamble instructs the inheriting session to re-verify cheap live facts (git status/log vs §5; key-file existence) and treat live state as the truth; complements the verify-inherited-state-before-acting behavior on the consumer side. H3 §4 gains an explicit out-of-scope bullet (self-contained spec: state what is out of scope, so a fresh session does not wrongly resume adjacent work). Insertion texts latent-trigger-neutral. L4 edit; verified /qc --loop --sub.
     0.2.2 (2026-06-02) — user-requested QC-depth upgrade: handoff reclassified L1 → L2. Phase 4 `---qc --loop 2` (L1) → `---qc --loop` (L2, 3 consecutive passes); Phase 4 description + self-review note updated; high-stakes manual-escalation pointer bumped `---qc --loop 2 --sub` (L3) → `---qc --loop --sub` (L4) to stay strictly above the new L2 base. Rationale: handoff governs cross-session continuity — one extra self-review pass is low-cost vs the downstream cost of a wrong "blocker / next-step" leading the inheriting session astray. Ladder synced in CLAUDE.md + ref_verification_depth_ladder.md (+ MEMORY.md / plugin-details.md version pointers). L4 edit; verified `---qc --loop --sub`.
     0.2.1 (2026-06-01) — darwin v2.0 pass: align Phase 4 QC depth to the verification-depth ladder (handoff = L1 meta-workflow artifact): `---qc --loop --sub` (L4, over-spec) → `---qc --loop 2` (L1); rewrite the orphaned self-review note that referenced the removed `--sub`; add a Phase 2 content-safety note (the handoff is a persistent, potentially-synced/shared artifact).
     0.2.0 (2026-05-30) — add §8 Suggested Skills for Next Session + Phase 2 "Reference, don't duplicate" rule (borrowed from mattpocock/skills handoff, MIT); fix pre-existing non-C drive example D:/→C:/ per research-data-policy (QC R2 catch)
     0.1.0 (2026-03-29) — converted from skill to slash command -->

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
that proves it done>". Give the top-priority item an end-to-end check (full
render/run), not only spot checks.

## 8. Suggested Skills for Next Session
Skills, slash commands, or agents the inheriting session should invoke to
continue this work. For each, state when and why to use it:
- `/skill-or-command` — its role in the pending work
List only items genuinely relevant to the Action Items above; if none apply,
write "None". The next session should confirm each item still exists before
relying on it.
```

Ensure every section is substantive. If the session had very little work, still
generate all sections but note "minimal activity" in the overview and simplify
content accordingly.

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

Invoke the qc skill to review the handoff document at its calibrated depth
(L2 — handoff is a meta-workflow artifact per the verification-depth ladder):

```
Skill(qc, "--loop \"<generated file path>\"")
```

The Skill tool loads qc by name, bypassing the `/qc` sentinel trigger (which
is a user-message guard). Arguments are parsed by qc's Parameter Parsing rules.

**Safety fallback**: if qc does not activate with the above invocation, retry
with `/qc` prepended to the args. If path parsing fails due to nested quotes,
qc's auto-detect mechanism will find the most recently written file (which is
the handoff document) — this is acceptable.

After QC completes, report to the user:
- Final QC rating
- File location (full path)
- Any degradation notes

**Self-review note**: QC here runs in the same agent that generated the
document. A handoff is an L2 meta-workflow artifact (it governs cross-session
continuity), so `--loop` (three consecutive self-review passes) plus the
Phase 3 structural write-verification is the calibrated depth. For a
particularly high-stakes handoff where you want an independent counterfactual,
escalate manually to `/qc --loop --sub` (adds subagent isolation on top of
the three passes).

## Degradation Paths

| Failure | Behavior |
|---------|----------|
| qc skill unavailable | Perform inline lightweight checks: (1) verify all 8 sections are non-empty and correspond to session content, (2) Read-verify all file paths mentioned in the document, (3) compare against TaskList and conversation records for omissions. Report `[degraded: inline QC fallback]` |
| Skill tool unavailable | Same as "qc skill unavailable" above |
| Write tool failure | Report the error with the attempted path; suggest the user create the file manually or specify an alternative path |
| Bash unavailable | Use day-level timestamp from known date; skip `mkdir -p` and prompt the user to confirm the directory exists |
| Read verification failure | Warn but do not block; note `[degraded: write unverified]` |
| Write verification mismatch | Retry Write once; if still failing, report `[degraded: write verification mismatch]` |
| OneDrive file lock | Retry once; if still failing, suggest `C:/tmp/` as an alternative output location |
| Insufficient context (long session after compaction) | Generate a simplified document covering available context; note `[degraded: partial context — some early session details may be missing]` |
