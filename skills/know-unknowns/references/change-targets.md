# `--change`: a git change set as target

## Arguments

- The token after `--change` is a range if and only if it contains `..`, so a path like `../x` is taken as a range and fails: give path restrictions as the target. A token without `..`, a bare ref such as `HEAD~3` included, is a positional token: as target it becomes a path and usually gives an empty diff; beside a target it is a second positional and aborts. Working tree against an older ref cannot be expressed.
- A target restricts the diff to that file or directory (`git diff -- <path>`); `--focus` still restricts by topic. No target → the whole repository of the current directory (`git rev-parse`), **without** the search for a target and its confirmation.
- Untracked new files are not part of a change: quiz them as ordinary files.

## Step 1: baseline and reading

Find the repository root (from the target's directory if given, else the current one). Resolve the ends to SHAs before you read anything:

| Given | old `<O>` | new `<N>` |
|---|---|---|
| bare (`git diff HEAD`, staged changes included) | SHA of `HEAD` | the working tree |
| `A..B` | A | B |
| `A...B` | `git merge-base A B`, not A; none → unresolvable | B |

An omitted end is `HEAD`. From here on use only these SHAs, never `HEAD` or the range as typed: another session may commit meanwhile.

Read all changed hunks **and** the full text of every changed file on both sides: old `git show <O>:<path>`; new the file on disk (bare) or `git show <N>:<path>` (range, never the working tree). An added or deleted file has one side only, which is no read failure; a renamed one has its old path on the old side. Never take a side from memory of the session. Order: changed path, lexicographic, then hunk.

Identity = root, SHAs (and the range as given), the mtime of each changed file still present (bare only), one line that sums up the diff.

## Later steps

- **Step 5, has it changed?** Run the diff again on the same SHAs, bare also the mtimes. "Anchor no longer resolves" means: the hunk of a sampled question is gone from the diff; then recommend starting again, also if no mtime changed.
- **Step 8**: the Target line shows the baseline (range or short SHA); the coverage line says that the points come from the change and what it touches, not from the whole files.
- **`/mental-model` line**: `build` on the changed file, or on the nearest directory that holds all changed files; deleted files do not count, none left → no line. After a range only if all those files exist on disk and `git diff --quiet <N> -- <files>` exits 0, because /mental-model reads the disk.
- **Log**: target = the root or the restricting path; target_kind `change`; notes MUST carry the resolved baseline.

## When it fails

- No git repository, root or baseline not resolvable → abort with one line: without a baseline on disk the answers cannot be derived again; offer an ordinary file or directory target, a git environment or a valid range.
- Both sides together too large to read in full → abort; narrow by a path target or `--focus`.

<!-- END OF references/change-targets.md -->
