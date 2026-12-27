---
description: "Generate a session handoff document for seamless work continuity across sessions"
argument-hint: "[output path]"
allowed-tools: Read, Write, Bash, Grep, Glob, TaskList, Skill
---
<!-- version: 0.4.0 (2026-12-26) — slimmed, same behaviour. -->

# /handoff — session handoff document

Writes a document from which a new session can carry on this one's work. Runs only when the user invokes `/handoff`, not on a wish in prose or a `/handoff` inside a code fence or blockquote.

## Output path (`$ARGUMENTS`)

- None → `C:/tmp/handoff_<timestamp>.md`, with `date +%Y-%m-%d_%H%M%S`.
- An existing path is what it is on disk. A new one: trailing `/` or no extension → folder; `.md` → file; another extension → ask. In a folder the file is `handoff_<timestamp>.md`.
- A path with spaces must stand in double quotes; several unquoted words → ask for it again in quotes.

## 1. Collect

The conversation first. TaskList if available: `in_progress` and `completed` tasks that belong to this session's topics (it has no timestamps). In a git repository `git status`, `git diff --stat`, `git log --oneline -10`.

## 2. Write

In the language of the conversation: if mixed, that of most of the substance; if even, English. All eight headings stay (step 3 checks them); one with nothing to report gets one line saying so, never invented content. Match the length to the substance; after very little work say "minimal activity" in the overview.

```markdown
# Session Handoff — <date>
## 1. Session Overview
Date, estimated duration, objectives, outcome (completed / partially completed / blocked)
## 2. Completed Work
By importance: what was done, files created, modified or deleted, decisions and why
## 3. Incomplete / In-Progress Work
Per item: status, what has been done so far, blocker, next steps, priority (High / Medium / Low)
## 4. Key Decisions & Context
Trade-offs and why, the user's instructions and constraints, assumptions, what is explicitly out of scope
## 5. File Change Log
From `git diff --stat` if available, otherwise from the conversation

| File Path | Operation (Added / Modified / Deleted) | Description |
|---|---|---|
## 6. Known Issues & Risks
Pitfalls and edge cases found, what could go wrong, technical debt introduced
## 7. Action Items for Next Session
- [ ] by priority, what to do first at the top, each with "— verify: <the command or output that proves it done>"
## 8. Suggested Skills for Next Session
- `/skill-or-command`, or an agent — when and why, only for the items above, or "None"; the next session confirms that each still exists
```

- **§7 opens with**: this is a snapshot of <time>; first re-verify the cheap facts (`git status` and `git log` against §5, key files exist); live state wins.
- A check in §7 must be one that can really be run; if there is none, say so and name the acceptance criterion, never invent one. For the top item name the end-to-end check, if one exists.
- What a durable file, commit or issue already holds is linked, not repeated.
- **No secrets**: name where a credential is kept, never its value; copy nothing from a `.env` file. The file may be synced or read by others.

## 3. Save

`mkdir -p` the folder, write, read back: not empty, not cut off, `## 1` to `## 8` all there. Otherwise write once more; if it still fails, report `[degraded: write verification mismatch]` and go on.

## 4. Review and report

L2 (`~/.claude/references/workflow-contract.md` ④), the current L3 or L4 form if this handoff is itself high-stakes (submission-grade or persistent state). Call `Skill(qc, "<path> --loop")`, always with the path; if qc does not start, put `/qc` in front. What it checks: the file against the conversation, and that every value that cannot be regenerated (paths, IDs, commands, thresholds) was carried over. If qc asks to confirm a target it found itself: confirm only if it is this document, otherwise reject it and give the path once more; a second time → as if qc were unavailable.

Report: qc's rating, the evidence line `已核：<claim> via <tool + its output>；未核：<claim>` in the session's language (in an English session `Verified: <claim> via <tool + its output>; Unverified: <claim>`), the full path, any degradation.

## When something fails

- qc or the Skill tool unavailable → run the L2 loop of contract ④ inline, with the evidence line and `[degraded: qc unavailable — inline drain-confirm]`; if an isolated review was wanted, add `[degraded: escalation unavailable — no isolation]`.
- Writing fails → report error and path, and suggest another path or that the user creates the file. File locked by OneDrive → try once more, then suggest `C:/tmp/`.
- Reading back fails → warn and go on, `[degraded: write unverified]`.
- No Bash → date only in the name, and ask the user to confirm that the folder exists.
- Early context lost to a compaction → write what is there, `[degraded: partial context — some early session details may be missing]`.
