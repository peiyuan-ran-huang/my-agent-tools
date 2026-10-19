# --change targets (git change sets)

Read in full as soon as `--change` appears in the arguments, before finishing argument parsing (SKILL.md § Invocation). A rule written here binds exactly as if written in SKILL.md.

## Grammar

- **Baseline.** Bare `--change` = the default baseline, `git diff HEAD` semantics (worktree including staged, compared to the most recent commit — the pre-merge/pre-commit moment). The immediately following token is consumed as an explicit git range ONLY when it contains `..` (mechanical criterion, e.g. `--change "main.."`); a following token without `..` re-enters the token stream.
- **Criterion consequences.** A token containing `..` is ALWAYS a range — a `../`-style relative path is thus consumed and aborts as an unresolvable baseline; supply path restrictions as the positional target, never as the --change value. A token without `..` — including a bare git ref like `HEAD~3` — is NEVER a baseline: it re-enters the token stream as a positional token. With the target slot free it becomes a positional pathspec and typically yields an empty diff (the inventory-0 brief); with a target already present it is a second positional and aborts per the illegal-input rule. Worktree-vs-an-older-ref is therefore not expressible in this grammar (use a `..` range for commit-to-commit, bare --change for worktree-vs-HEAD).
- **Positional target.** With --change, a positional target restricts the diff to that file/directory (`git diff -- <path>` semantics) rather than naming a whole artifact; orthogonal to --focus (topic restriction within the change).
- **Omitted target.** Does NOT trigger the artifact auto-detect chain or its confirmation checkpoint (under --change the change itself is the target): the default is the whole-repo diff, repo root resolved from the cwd via `git rev-parse`.
- **Scope.** Git-only. Untracked brand-new files are outside a change — quiz them as ordinary file targets.

## Step 1 — reading a change

Resolve the diff first: baseline = the most recent commit (`git diff HEAD` semantics) or the explicit range; locate the repo root via `git rev-parse` (from the positional target's directory when one is given, else from the cwd). Not a repo / resolution fails / baseline unresolvable → the degradation row below.

**Baseline endpoints** (the single definition point): resolve the baseline to SHAs before reading anything, as an old endpoint `<O>` and, on a range, a new endpoint `<N>`. Bare --change: `<O>` = `HEAD`'s SHA (the new side is the worktree). Two-dot `A..B`: `<O>` = A's SHA, `<N>` = B's SHA. Three-dot `A...B` takes git's three-dot meaning: `<O>` = `git merge-base A B`, NOT A, and `<N>` = B's SHA; no merge base → the baseline is unresolvable. An omitted endpoint is `HEAD` (git's own rule: `main..` = `main..HEAD`). From here on every read, the identity record, the Step 5 re-check and the --verify feed use `<O>` and `<N>`, never symbolic `HEAD`, the typed A, or the range as typed (another session may commit mid-run).

Read ALL changed hunks, PLUS the full text of each changed file on BOTH comparison sides, sourced per baseline type:

- **Worktree-vs-HEAD (bare --change)**: new side = the file on disk; old side via `git show <O>:<path>`.
- **Explicit range (`A..B` or `A...B`)**: BOTH sides from the object store — new side `git show <N>:<path>`, old side `git show <O>:<path>`, never the worktree (which is outside a commit-to-commit comparison).

The git object store is on-disk evidence, so ground truths on either side re-derive from disk, never from session memory. One-sided entries take their existing side only (expected, NOT a read failure): an added file has no old side — its hunk IS the full new text; a deleted file has no new side — its hunk IS the full old text; a rename reads the old side from `<O>:<oldpath>` and the new side from the new path (worktree baseline) or `<N>:<newpath>` (range).

Traversal/appearance order for Steps 2–3: lexicographic changed-path order → within-file hunk order.

**Identity record** = repo root + the baseline as resolved SHAs (`<O>`, plus `<N>` on a range, with the range as given also recorded) + (on worktree comparisons) each still-present changed file's mtime (deleted files have none) + a one-line diff summary. The log's notes field MUST carry the baseline.

## Steps 2 and 4 on a change

Defined in SKILL.md, not here: the lens-table mapping (Step 2, single-table rule) and the pre-change distractor source (Step 4).

## Step 5 — drift re-check on a change

The re-check = re-run the diff against the SAME baseline recorded in Step 1 (on worktree comparisons additionally re-check each still-present changed file's mtime). "Large" is isomorphic to the file case: at least one sampled question's hunk no longer appears in the re-derived diff → recommend aborting and re-running.

## Step 8 — report on a change

The Target line additionally shows the baseline (the explicit range, or the resolved short SHA), and the coverage caveat notes that the enumeration domain is change-derived knowledge points (hunks + their interaction surface), not the changed files' full content.

## Step 9 — log fields

target = the repo root (or the restricting path when a positional target was given); target_kind = `change`; notes MUST carry the baseline (the rev/range as resolved in Step 1). See `references/run-log.md`.

## --verify feed

Defined in `references/verify-protocol.md` (Input, item 1).

## Degradation

| Failure | Behavior |
|---|---|
| --change on a non-git target / repo-root resolution fails / baseline unresolvable | Abort + one-line guidance: without an on-disk baseline the change's ground truths cannot be re-derived; suggest an ordinary file/dir target instead, or provide a git environment / a valid range |
| The diff's full reading surface (both comparison sides of every changed file) is too large to read fully | Abort, same as the Step 1 too-large row; narrow via a positional path restriction or --focus |

<!-- END OF references/change-targets.md -->
