---
description: "Preserve critical context-only content before running /compact"
argument-hint: "[topic hint]"
disable-model-invocation: true
allowed-tools: Read, Write, Bash(date:*), TaskList, Bash(python ~/.claude/scripts/checkpoint_notes.py hold-backups --check)
---
<!-- version: 0.4.1 (2026-12-26) — the closing block names the path really written. -->

# /pre-compact — back up what only the context holds

Saves to a file what would be lost in the user's next `/compact`. (`/checkpoint` drafts the `/compact` command itself and writes a file only for overflow.) All text after the command is a topic hint, flags included; without one take the topic from the conversation.

## 1. Select

From the whole conversation, and TaskList if there is one (only tasks on this session's topics), take what is **not in any file**, **needed later in this session** and **costly to rebuild**:

- **Plans & Decisions** (critical): approved plans in full, step by step with progress; decisions with their reasons
- **Pending Actions** (critical): open questions and options for the user, word for word with their constraints
- **Investigation Results** (high): findings, root causes, hypotheses tested, error patterns
- **Intermediate Artifacts** (high): drafts, code, computed values: the content itself, not a summary
- **Session State** (high): current task, next action, what is done and what remains
- **Cross-references** (medium): exact paths, line numbers, URLs

Leave out what files, git or a quick read give back, and small talk. **Never a credential or other secret** (token, password, key, cookie, any `.env` content): name where it is kept. Paths on other drives and names of data files may stand. Condense the discussion around it, never the exact details.

Nothing found, or a session of 1–2 exchanges → "no context-only critical content found — safe to `/compact` directly", and no file.

## 2. Write

`C:/tmp/pre-compact-<timestamp>.md`, with `date +%Y%m%d-%H%M%S` (no Bash → `pre-compact-<YYYYMMDD>.md`):

```
---
type: pre-compact-context-backup
created: {ISO 8601 with timezone, e.g. 2026-04-16T14:30:00+01:00}
session_topic: "{topic}"
status: active
cleanup: |
  Temporary context backup. Do not delete it.
  How it is retired: commands/pre-compact.md § Cleanup.
---
# Pre-Compact Context Backup

> Session: {topic} | Created: {human-readable time}
> Recovery: Read this file to restore context compressed by /compact.

## Plans & Decisions
...one section per category that has content
```

Context already compacted once → put `[warning: context may already be partially compressed — backup may be incomplete]` directly under the `# Pre-Compact Context Backup` heading; line 1 of the file stays `---`, or the retirement script rejects it. Read back: not empty, at least one section with content. Writing fails → once more, then `<your-home>/claude-temp/` if `C:/tmp/` is not writable, then the content in the conversation with `[degraded: file write failed — content in conversation only]`. Reading back fails → give the path with `[degraded: write unverified]`.

## 3. Close

**No file could be written** → say that the content stands only in this conversation and that the user should save it elsewhere before `/compact`; no invitation to run it, no block. Otherwise:

Say which categories were saved, roughly how much, and where, with the warning above if it applies; then "You can now run `/compact`." (at once, best). If only the early part is stale: `Esc + Esc` (or `/rewind`) → **Summarize up to here** is lighter. End with this block, the bridge across the compaction:

```
──────────────────────────────────────────────────────
PRE-COMPACT BACKUP: {the path really written}
If post-compact context feels incomplete, read this file.
──────────────────────────────────────────────────────
```

## After the compaction

If something critical seems missing: read the file that the closing block names. Only if the block is lost, Glob `pre-compact-*.md` in `C:/tmp/` and `<your-home>/claude-temp/` (other sessions write there too) and take the newest with `status: active` whose `session_topic` fits this session; not clear → ask the user. Then set the file you read to `status: consumed`.

## Cleanup

Not part of this command's run. Nobody deletes a backup directly. `python ~/.claude/scripts/checkpoint_notes.py hold-backups --check` finds those that are `consumed` or older than 24 hours; only if it printed `todo: yes`, run it with `--apply` in place of `--check` (asks for permission, by design). That moves them to `C:/tmp/_trash-pre-compact/`, where a later pass removes them after 7 days, never sooner. It leaves alone `pre-compact-auto-*.md` (from a retired hook) and the fallback folder. Running the `--check` at the end of a session is welcome, not required.
