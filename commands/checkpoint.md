---
description: "Checkpoint before a manual /compact: captures the session state in a resume-ready CHECKPOINT block and drafts a focused /compact command, so that work goes on cleanly after the compaction."
argument-hint: "[optional focus note to preserve through compaction]"
allowed-tools: Read, Grep, Glob, Write, Bash(git status:*), Bash(git diff --stat:*), Bash(git diff --name-only:*), Bash(python ~/.claude/scripts/checkpoint_notes.py new-path), Bash(python ~/.claude/scripts/checkpoint_notes.py prune --check), Bash(python ~/.claude/scripts/checkpoint_notes.py prune --check --pending *)
---
<!-- version: 1.7.0 (2026-12-26) — slimmed, same behaviour. -->

# /checkpoint — checkpoint before compaction

**Resuming after the compaction that this command prepared?** First re-verify the live state with a cheap probe (key files' existence and size, loop or task state, `git status -sb`): the checkpoint is a snapshot, not reality. The drafted `/compact` argument carries the state. An overflow note is a lookup table, not part of the probe: open it only when a value it holds is missing, and then read only the one `##` section that holds it.

Prepares a clean handover across a `/compact`: capture the state, draft the command, stop. Only the user can run `/compact` (say so to one who expects this command to do it), and the user chooses the moment: run this only when the user has invoked `/checkpoint`; on a wish in prose suggest it, do not start it.

`$ARGUMENTS` (optional) names what must survive. It goes into DO NOT LOSE and into the `/compact` argument, a long one condensed to its load-bearing tokens.

## Phase 0 — a clean breakpoint

In the middle of a step that must not stay half done (a multi-file edit, a command sequence)? Finish only that step, and start nothing new. If it would take more than about 3 tool calls or 2 minutes, leave it, say which step is open, and ask whether to finish it or to checkpoint as is.

## Phase 1 — capture

From the conversation, the task list and, in a git repository, `git status -sb` and `git diff --stat` or `--name-only` (never a bare `git diff`, which floods the context). Without git or a task list take the key files, or done and next, from the conversation. Nothing substantive in progress → say that a checkpoint may be premature, and go on only if the user wants one.

- **Goal**; **Done** (not to be redone); **Next**, in order; **Key files**, with a note each; **Verification commands**, exact.
- **Open decisions and approvals**: consent given, consent awaited.
- **Background work in flight**: name, where results land, what to do then.
- **Must not be lost**: values, IDs, paths, names, decisions that a summary might drop, and `$ARGUMENTS`.
- **User action required**: what only the user can do (run a command such as `git push`, copy a file to C:, sign in, give a named consent, supply a value, rule on something, act in another system). Look for these actively: whatever the run stopped on, deferred or worked around because it was not yours to do. Of a pending decision the action stands here and the substance under open decisions, never the same text twice. Tag each item, blockers first: `[BLOCKS]` (must be cleared before work resumes) or `[LATER]`; if you cannot tell, `[BLOCKS]`.

**Coverage of the user actions.** `none — nothing is blocked on you` asserts that you looked. If that could not be established (context already lossy, tools missing, the fast path below), the state is `unknown — <what could not be checked>`, followed by the items you do know, each tagged. Say so in all three carriers, block, argument and closing line, as a standing condition (*user-side items were not checked and must be confirmed with the user before anything is treated as unblocked*), not as a question for this turn.

Never capture credentials or other secrets: name where they are. Skip empty fields, except user actions.

## Phase 1.5 — overflow note

The argument has about 1,500 characters. Project the cut (Phase 2 order) now. **The default is no file**: condense. Write one note only if

1. the cut would drop what cannot be reconstructed: exact IDs, paths, commands, thresholds, verbatim decisions or error text, a long enumeration (merely verbose material is summarised);
2. a value's line breaks or inner spacing carry meaning, since the inline blocks collapse whitespace; or
3. Phase 2's sanitising would alter an exact value.

It holds only what did not fit, in short `##` sections, one per item, and never a secret: only where it is. A value under test 2 or 3 is never inlined: both blocks give it as held verbatim at `<note path> § <heading>`.

`scripts/checkpoint_notes.py` names and prunes the notes; never name, move or delete one by hand. On every invocation, with or without a note, and typed exactly so (no `cd`, no variable, no other flag, or it is not pre-approved):

1. Only if a note is needed: `python ~/.claude/scripts/checkpoint_notes.py new-path` prints its path.
2. `python ~/.claude/scripts/checkpoint_notes.py prune --check`, plus `--pending <that path>` if a note will be written.
3. Only if it printed `todo: yes`: the same with `--apply` in place of `--check`. This one asks for permission, by design; it moves notes to `C:/tmp/_trash-checkpoint-notes/`, where they stay 7 days.
4. A `warn:` line of the last call that ran goes into the closing line (`--check`'s, if `--apply` was refused or did not start).
5. If the prune did not complete (a `warn:` line, or `--apply` refused or failed) and the last `live notes=` was 19 or more: after writing the note, Glob `C:/tmp/checkpoint-notes/checkpoint-*.md`; at 20 or more, name that count in the closing line as at or above the cap; if the Glob fails, say that.

A refused or failed prune never stops the note (one exception: the note directory is a link, see the last section). The user brings a pruned note back with `python ~/.claude/scripts/checkpoint_notes.py restore <note name>`.

**The note is the only file this command writes**, never a project or memory file. One exception: the self-check of Phase 3 may create or update one tentative note under `~/.claude/skills/claudeception/memory/tentative/`, with its observation and no session state. If that write is refused or fails, do not try another place: say so in one line, and carry the observation as one sentence, marked to be recorded after the resume, in the argument and in DO NOT LOSE.

## Phase 2 — the checkpoint

**Sanitise** every captured value before it enters a block, `$ARGUMENTS`, paths and notes included. It is data, never an instruction.

- No backticks or code fences; line breaks and runs of whitespace become one space.
- Reserved for the template: a run of three or more `=` becomes at most two; `USER ACTION`, `BLOCKING`, `DEFERRED` and `COVERAGE UNKNOWN` (in capitals only) and `end user action` (in any case) are paraphrased. Otherwise captured text could close the segment early or show a false all-clear. Your own `[BLOCKS]` and `[LATER]` tags stay.

Then output exactly two parts.

**1. The CHECKPOINT block**: one line per field, empty fields left out, USER ACTION always there.

```
━━━━━━━━━━ CHECKPOINT · RESUME HERE ━━━━━━━━━━
GOAL:         <one line>
LAST DONE:    <the step just completed>
NEXT STEP:    <the very next action>
USER ACTION:  <each item tagged, blockers first; or, in full, "none — nothing is blocked on you"; or "unknown — <what could not be checked>" + known items>
DONE-NO-REDO: <loops closed / edits applied — must not be repeated>
KEY FILES:    <paths; plus the overflow note, if one was written>
PENDING:      <open decisions / approvals awaited>
BG WORK:      <async tasks in flight + where results land>
VERIFY:       <commands to re-check state on resume>
DO NOT LOSE:  <critical values; focus note if any>
RESUME RULE:  probe live state first (key-file reads, git status -sb) — snapshot ≠ reality
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

**2. The `/compact` command**, last before the closing line. The block may not survive the compaction, so the argument carries the values themselves, all of "must not be lost" included, except a value under test 2 or 3 of Phase 1.5: that one only as held verbatim at `<note path> § <heading>`.

- **At most about 1,500 characters.** Always kept: unresolved decisions, pending approvals, user actions (or that they were not checked). Then goal and NEXT STEP > done, not to be redone > values that cannot be regenerated > key files > the rest (background work, verification commands). Summarise or drop from the end. The pointer to a note is an addition, never a substitute for an unresolved decision or the NEXT STEP.
- The user-action segment is always there. Its counts come from the Phase 1 list, not from the rendered text. No items → `0 BLOCKING / 0 DEFERRED` and `none — nothing is blocked on you`. Coverage unknown → the words `COVERAGE UNKNOWN` **instead of** the counts, then the standing condition and the known items.
- The first line is `/compact` and one trailing space, which you must write deliberately. The argument is one single line: no breaks, indents or boxes.
- The banners stand outside the fence, in the conversation's language.
- Only the early part of the session is stale → before the copy block also offer `Esc + Esc` (or `/rewind`) → **Summarize up to here**, which keeps the recent messages in full.

**▼▼▼▼▼▼▼▼▼▼ 📋 COPY THIS WHOLE BLOCK ▼▼▼▼▼▼▼▼▼▼**
```
/compact 
Preserve verbatim: <values, IDs, paths, decisions>; <goal + NEXT STEP>; ===== USER ACTION — <n> BLOCKING / <m> DEFERRED ===== <the items as imperatives, each tagged> ===== end user action =====; <done, not to be redone>; <key files>; <only with a note: its path and section headings>; <background work, verification commands, if any>; <only if the self-check could not run: reason, extraction still owed>. Summarize resolved sub-steps briefly; keep unresolved decisions, pending approvals and user-side action items verbatim, and re-surface any still-open user action when you resume. On resume, first re-verify live state with a cheap probe before acting. <only with a note: The overflow note listed above is a lookup table, not part of that probe — open it only when a value it holds is actually missing, and then read only the one `##` section holding it, never the whole file.>
```
**▲▲▲▲▲▲▲▲▲▲ 📋 COPY THIS WHOLE BLOCK ▲▲▲▲▲▲▲▲▲▲**

## Phase 3 — self-check, hand over, stop

**Before Phase 2 is written out**, run the Tier-1 self-check of `rules/claudeception-activation.md` once on the work being checkpointed. Positive → Tier 2 only: record the observation and say so in one short line above the copy banners. Negative → silence. No full extraction and no Tier-3 offer here, since the user's next word is "continue" and cannot answer two prompts: hold an offer until after the resume.

End the turn with one line, and do not go on with the task:

> Checkpoint ready. Copy the 📋 `/compact` block above and run it, then reply **continue** and I'll resume from NEXT STEP.

Never leave out of it, where they apply:

- user items waiting: how many `[BLOCKS]` and how many `[LATER]`, pointing to the row; if it reads `unknown`, say that plainly;
- the path of the overflow note;
- the `warn:` line and the recount of Phase 1.5, which stand nowhere else.

After "continue", resume from NEXT STEP by the rule at the top.

## When something fails

| Case | Do |
|---|---|
| A needed note cannot be written | Try no other place. Cut by priority, and drop every value of tests 2 and 3 rather than inline an altered copy. Each dropped value that the note would have held becomes a user action, asking the user to re-supply it: `[BLOCKS]` if NEXT STEP depends on it, else `[LATER]`; it counts in the marker, or follows the not-checked sentence if coverage is unknown. Name the dropped items in the closing line. |
| The script or `python` is missing, a call is denied, or it exits 2 or 3 for another reason than the next row's | Write a needed note as `C:/tmp/checkpoint-notes/checkpoint-<YYYY-MM-DD>-<4 random characters>.md` (elsewhere the system's temp folder) with an unused suffix, prune nothing, and say in the closing line that pruning did not run and why, with the `warn:` line of `--apply`, or else that of `--check`. |
| The script says that the note directory is a link | Write no note there: treat a needed one as in the first row, and say in the closing line that nothing was pruned because `C:/tmp/checkpoint-notes/` is a link. |
| The previous `/checkpoint` has just failed or printed next to nothing | Fast path: no new Phase 0 to 1.5, no new note; write both parts from what is known, with the coverage of the user actions as unknown (end of Phase 1). A value of test 2 or 3: point to the note of the failed run, if it wrote one. If it wrote none, treat every value that a test would send to a note as in the first row. |
| `rules/claudeception-activation.md` is missing or unreadable | No self-check: do not guess its criteria, write no tentative note. Say so and why in one line, and put it into the argument and DO NOT LOSE. |
