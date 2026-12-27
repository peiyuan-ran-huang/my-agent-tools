# Defense line checks (`/relay done`)

For each name in the config's `defense_lines`; results inform, they never block. A name in neither table → report it as unrecognised and skip it.

**Run yourself (Grep, Glob, Read)**

| Name | Pass |
|---|---|
| `seed-set` | `set.seed(<your-seed>)` in `*.R`, `*.Rmd`, or `random.seed(<your-seed>)` / `np.random.seed(<your-seed>)` in `*.py` (also `torch.manual_seed(<your-seed>)` with deep learning), before any stochastic step |
| `no-hardcoded-paths` | no `C:/Users/`, `/home/` or `~/` in project scripts, comments, config and dotfile references (`~/.gitignore`) aside; else list files and lines |
| `documented` | README or main script header says what it is for |
| `raw-processed-separated` | separate `data/raw/` and `data/processed/`, or the like |

**Ask the user [Y/N]**

| Name | Question |
|---|---|
| `code-runnable` | Has the code been run successfully? |
| `tests-pass` | Have tests passed? [Y/N/NA] |
| `word-limit` | Confirm word count is within funder limits |
| `budget-justified` | Confirm budget justification is complete |
| `timeline-realistic` | Confirm timeline is achievable |
| `point-by-point-complete` | Confirm all reviewer comments addressed? |
| `track-changes-match` | Confirm track changes match modifications? |
| `no-orphan-comments` | Confirm no orphan comments in response letter? |
| `results-reproducible` | Confirm results have been reproduced? |
| `STROBE-checked` | Confirm STROBE checklist reviewed? |

`reviewer-signoff` → report as deferred: it needs a reviewer agent (domain-reviewer), which `/relay` does not call yet.
