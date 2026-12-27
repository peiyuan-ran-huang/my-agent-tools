---
description: "Generate a session continuation prompt for the next Claude Code session"
argument-hint: "[task description] [--file [path]]"
allowed-tools: Read, Write, Bash, TaskList, Glob, Skill
---
<!-- version: 0.4.4 (2026-12-27) — the written file is checked for completeness; a clear next task is enough for a prompt. -->

# /prompt — continuation prompt for the next session

Writes a precise prompt with which a new session finishes what this one leaves open. Runs only when the user invokes `/prompt`, not on a wish in prose (「生成提示词」, 「优化提示词」) or a `/prompt` inside a code fence or blockquote.

## Arguments: `[description] [--file [path]]`

- **Description**: every word that is neither `--file` nor its path. It goes into the Task Specification.
- **No `--file`** → conversation only; create no file.
- **`--file`** → the path is the very next token, if it contains `/` or `\`, starts with `.` or is a bare file name with an extension (`next.md`, in the working directory); a later path or name (`--file fix the rules/README.md wording`) is description. A double-quoted string is one path, and a path with spaces needs the quotes. No path → `C:/tmp/prompt_<timestamp>.md` (`date +%Y-%m-%d_%H%M%S`). A folder → `prompt_<timestamp>.md` in it. An extension other than `.md` → ask. A file that stood at the path before this run → ask before writing over it.

## 1. Collect

The conversation first. TaskList if available, only tasks that belong to this session's topics: `completed` for Current State, `in_progress` and `pending` for the Task Specification. In a git repository `git status`, `git diff --stat`, `git log --oneline -5`.

No next task in sight, neither in the description nor in the conversation → "No clear follow-up task identified. Please describe what the next session should do.", or, if nothing of substance was done either, "No substantive work was performed this session. Consider starting fresh in a new session."

## 2. Write

In the language of the conversation, headings included: if mixed, that of the majority; if even, English.

```markdown
# Task: [one-sentence task title]

## Context
- Project/repo: [name]
- Working directory: [full path]
- Background: [1-2 sentences]

## Current State
- State captured at [timestamp] — re-verify cheap facts (git status; Key Files
  still exist / unchanged) before acting; live state wins over this snapshot
- [completed work, by importance]
- [key decisions and why]

## Task Specification
- **Goal**: The next session shall [specific action]
- **Success criteria**: If [condition], the task is complete
- **Constraints**: Shall NOT [action] / If [situation], stop and ask; out of scope: […]
- **Verify**: [the exact command, render, test or diff review that proves completion]

## Key Files
| File path | Role (Modify / Reference / Create) |
|-----------|------|

## Notes
- [pitfalls, dependencies; leave the section out if there are none]
```

- Concrete, never vague: not 「继续完善」 but 「在 methods section 第 3 段后添加 sensitivity analysis 描述，包含 leave-one-out 和 MR-PRESSO 结果」. Outcomes rather than steps; steps only where their order matters.
- Verify names a check that can really be run; if there is none, say so and name the acceptance criterion, never invent one.
- What a durable file or commit already holds is given as a path, not repeated. As short as the task allows, but only Notes may be left out (short form: next line).
- Little done and little said: title, Context and Task Specification only, `[simplified: limited session context]`. After a compaction: from what is there, `[note: early session details may be incomplete]`.

## 3. Check, review, present

1. `--file`: make the folder, write, read back: complete, as you wrote it, every section that § 2 requires is there. Otherwise write once more; if it still fails, `[degraded: write verification failed]`, tell the user that the file at that path is not usable, then as without `--file`.
2. Every key file that is not on disk gets `[unverified: file not found on disk]`, in the saved file too.
3. Review at L2 (`~/.claude/references/workflow-contract.md` ④), the current L3 or L4 form if this prompt is itself high-stakes. With a file `Skill(qc, "<path> --loop")`, always with the path; without one give qc the prompt itself as an explicit in-context target. If qc does not start, put `/qc` in front. It checks the prompt against the conversation and that every value that cannot be regenerated survived. The exit round re-reads the file from disk; without a file, the prompt as written, and the evidence line says `in-context re-read`.
4. Show the final prompt in a code fence, with `--file` read afresh from disk (unreadable or incomplete → as after the second failure in step 1). Then qc's rating, the evidence line `已核：<claim> via <tool + its output>；未核：<claim>` in the session's language (in an English session `Verified: <claim> via <tool + its output>; Unverified: <claim>`), the saved path, any degradation.

## When something fails

- qc or the Skill tool unavailable → run the L2 loop of contract ④ inline (review and fix until one full pass finds nothing Critical or Major, then one pass without a fix), `[degraded: inline QC fallback]`.
- Writing impossible → conversation only and in-context review, `[degraded: requested file unavailable — in-context QC]`. File locked → first try once more.
- No Bash → date only in the file name.
