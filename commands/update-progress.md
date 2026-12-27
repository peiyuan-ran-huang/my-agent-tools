---
description: "Refresh a project's snapshot-type guidance files (CLAUDE.md / AGENTS.md / status doc) so they state the current state — replace, never append. Bare = changes since the last run; free text = only the changes you describe"
argument-hint: "[--dry-run] [what changed, free text]"
disable-model-invocation: true
allowed-tools: Read, Edit, Grep, Glob, Bash(git rev-parse:*), Bash(git cat-file:*), Bash(git log:*), Bash(git diff:*), Bash(git status:*), Bash(git ls-files:*), Bash(grep:*), Bash(ls:*), Bash(find:*), Bash(stat:*), Bash(date:*), Write(C:/tmp/update-progress/**), Write(//c/tmp/update-progress/**)
---
<!-- version: 0.2.0 (2026-12-26) — slimmed; the never-edited list now also wins over a file's own rules. -->

# /update-progress — refresh project snapshot files

Brings the project's guidance files up to date with where the work stands. The snapshot is a **state**, not a log: each run replaces what the last one wrote; history stays in git or the project's changelog. Never stage or commit. (Session summary → `/work`, handover → `/handoff`, task state → `/relay`.)

| `$ARGUMENTS` | Mode |
|---|---|
| none | **Auto**: everything since the recorded baseline |
| free text | **Focus**: only the changes described, in any language |
| `--dry-run` as the first word, with either (elsewhere it is free text) | print draft, routing (slot → section or block), stale-fact hits, unconfirmed renames with their old-name hits, failed items and marker line; write nothing |

## 1. Root, targets, marker

- **Root** = `git rev-parse --show-toplevel`, else the working directory. Only "not a git repository" means no repository; other git failures: last section. Never read or write outside it (`C:/tmp/update-progress/` excepted), and give every Grep and Glob a path in it. The root is the home folder or its `.claude` → stop: not a project. `~/.claude/CLAUDE.md` is never a target, whichever path or link reaches it.
- **Targets**: `CLAUDE.md`, `.claude/CLAUDE.md`, `AGENTS.md`, `README.md`; at the root any `*.md` with the word `status` or `progress` in its name, or `STATE.md` (any case); any file inside the root that a target's own rules name for status or progress. None → stop: "No guidance file at the project root; run `/init` first." Read each in full before editing.
- **Marker**: `<!-- update-progress: updated=YYYY-MM-DD base=<commit|date> -->`. It counts only as a whole line outside fenced code and blockquotes; the same holds for the block's `start` and `end` comments.
- **Host** (one; holds marker and block): the file with the marker; else the first of: a status-type file (alphabetically), the place the files' own rules name, `CLAUDE.md`, `.claude/CLAUDE.md`, `AGENTS.md`, `README.md`.
  - Marker in two files → the one higher in this order; report the other. Several in one file with the same `base=` → keep the one in the marker's place (step 4), else the first, remove the others, report it. Different `base=` → stop, report each line, write nothing.
- What a target says about its own content overrides the defaults below, never the next line.
- **Never edited**: sections headed as a chronological record (Changelog, History, Release notes, Version history, Log as a whole word, 变更记录, 版本历史, 版本记录, 日志; not "Version requirements" or "Logging"), `CHANGELOG.md`, `.relay/`, `docs/adr/`.

## 2. What changed

Both auto modes also add what this session did, from the conversation; focus does not.

**Auto, with git**: § 6 gives the baseline, the commands and when a rename counts as confirmed.

**Auto, no git**: files whose mtime is on or after the marker's `base=` date (without `.git`, `node_modules`, `renv`, `.venv`, `__pycache__` and the like); deleted = Layout entries that no longer exist. No marker, or a commit in `base=` → the current tree only; `updated=` is no baseline.

**Focus**: split the text into items (create, rename, delete, modify, other) and check each against disk or git where there is something to check, looking only at what the item names (form of git calls and paths: § 6, Commands). Contradicted → report it, do not write it; nothing to check (a status, a decision, a next step) → write it as stated. Scan nothing else. No marker yet → first do the auto first run in full, with its marker, then apply the items.

## 3. Draft

In the conversation (`C:/tmp/update-progress/` only if it must be kept elsewhere), in the host's main language (the block's heading too), at most 30 lines; too long → cut Recent changes first, then Layout detail. Leave out empty slots.

- **State**, 1–2 sentences: phase, what works, what is in flight.
- **Layout**, ≤ 8 lines: what a new session needs in order to find things.
- **Active work**, ≤ 5 bullets, each ending in its next concrete step.
- **Recent changes**, ≤ 5 bullets: what changes how one works here (files new, renamed, removed; conventions), no commit list. Replaced at every run; what stays important moves to State or Layout.
- **Open issues**, ≤ 3 bullets, and not counted among them the bullet **`Unconfirmed renames:`** (always these English words, a later run looks for them) with `<old> → <new>?`, or `<old> → <new1> | <new2>?`, for every rename unconfirmed in step 2 or already listed there in a target file. A rename leaves it when the conversation or a focus item settles it, when its old name has no other hit in any target, or when the old path exists again. Never inside fenced code or a blockquote, where it is neither written nor read; in a blockquoted section it is a plain line right after the last quoted line.

Focus redrafts only the slots its items touch; the others keep what the file says. Its Recent changes keeps the old bullets and adds or amends the described ones, merging or dropping the least important to stay within five.

## 4. Write

- **A slot has a home** if a section of the host, then of another target, means the same: Layout ↔ structure, architecture, setup, files; State ↔ status, current state, progress (an overview only if it already says where the work stands); Active work ↔ todo, roadmap, next steps, in progress; Open issues ↔ known issues, limitations, open questions; or a place the file's rules name. Recent changes never has one, and the block is never one. Edit only the lines that the facts require, in that section's style.
- **No home** → the block, replaced whole at every run and removed when no slot needs it: `<!-- update-progress:start — generated; edit outside this block -->`, `## Project snapshot (as of <date>)`, the slots under bold labels, `<!-- update-progress:end -->`. A new one goes before the first changelog-type section, else at the end of the host.
- **A file's own rules leave a slot no place** → put its content in the report only.
- **Stale facts**: for each rename and deletion grep the old name as a distinctive token in all targets (full path; basename and old folder where distinctive) and fix every hit, except for an unconfirmed rename, whose hits are only listed. For a changed description fix the lines that state it. Facts only (paths, names, counts, status words); never rewrite prose or remove the user's content.
- **Marker**, one per project, directly above the block or where the block would go: `updated=` today.
  - Auto: `base=` becomes `HEAD` (no git: today) **only if** step 2 was complete, every target was read and every edit succeeded. Otherwise the old `base=` stays (no marker yet → the baseline this run used, without git today) and the report calls the refresh incomplete. An unconfirmed rename does not hold it back, unless Open issues has no permitted place and the old name still has hits.
  - Focus: `base=` stays.

## 5. Report

One line per edited file (replaced, integrated, fixed, with counts), the marker line with the date of its `base=`, unconfirmed renames with their hits (left unfixed for the user to confirm), items that failed verification.

## 6. Change detection with git

### Baseline

The marker's `base=` commit, if `git cat-file -e <base>^{commit}` succeeds. Otherwise say why (no marker, no such commit) and take the last commit that touched the host (`git log -1 --format=%H -- <host>`), else 20 commits back or the root commit; the draft then describes the current state, not a difference.

### Commands

From the root: if the working directory is another, start each Bash command with `cd '<root>' && ` (single quotes, a `'` inside as `'\''`), never one `cd` beforehand; it may ask for permission. Never `git -C`, which the pre-approved patterns do not match. Never stage anything.

- `git log --oneline <base>..HEAD`
- `git diff --name-status -M <base>`: to the working tree; `R` renames, `D` deletions, `A` additions
- `git diff --stat <base>`: sizes only, long paths are cut; `Bin` = binary (if unclear, `git diff --numstat <base> -- <old>` shows `-` twice)
- `git status --short -unormal`: a new folder is one `??` line. Before you settle any `D` or `R`, list the files of every such folder with `git status --short -uall -- <dir>`.

Paths may come in quotes (spaces) or with octal escapes (other characters): decode them before comparing.

### Renames

Git pairs a file only if the new path is tracked and similar enough, so for each `D` path every `??` and `A` file is a candidate.

- **Order of comparison**: same basename first; then the candidates that contain distinctive lines of the old file (`git cat-file -p <base>:<old>`, trimmed, two or more each from start, middle and end, `grep -lF` with one `-e` per line). No hit rules nothing out: compare those in full before calling a path deleted.
- **Text** is confirmed by content or by the conversation, never by size (line endings change it). **Binary**: never print it; equal size (`git cat-file -s <base>:<old>`) only shortlists, and only the conversation confirms. One of another size is a candidate only if the conversation names it.
- One candidate confirms at most one `D` path, and the reverse. Where a copy of the confirming file, or one candidate that matches several `D` paths, leaves it open, all paths involved are **unconfirmed** unless the conversation settles them. An `R` line too counts only if no `??` or `A` file is a copy of its new file. You may stop comparing once one candidate confirms and no other is a copy of it.
- **Plain deletion**, for a `D` path that no candidate confirms: none shares substantial content (licence headers, imports and standard preambles do not count).
- **Unconfirmed rename**, treated as a deletion plus a new file, for a `D` path that no candidate confirms: one shares substantial content without matching; a text candidate was not compared in full; a binary of the same size is not settled by the conversation; or the output of that comparison stays cut short. A `-uall` listing that stays cut short leaves every `D` and `R` not yet confirmed unconfirmed.

Any other output that stays cut short, such as that of `git diff --name-status`, means that step 2 is not complete.

## When something fails

- Output or a file comes back cut short → read the rest in pieces, never treat it as complete. Output of step 2 still cut short → step 2 is not complete (renames: § 6). A target still not read in full, unreadable or outside the root → skip it and say so; `base=` stays.
- Git fails otherwise (dubious ownership, git missing, no commits yet) → say so and use the no-git way; root = the working directory if git cannot name it. A commit in `base=` stays, and the refresh is incomplete; otherwise the marker rule applies.
- Read, Edit or Grep unavailable or denied → stop and say so, write nothing.
- Bash unavailable or denied → auto: stop and say so. Focus: check with Read and Glob, `base=` stays; without a marker only report, write nothing.
