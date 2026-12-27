# Run log and archive

`SCRIPT` = `python ~/.claude/skills/know-unknowns/scripts/ku_log.py`.

## Step 9: write the line

Write the entry with the Write tool to a new file in `C:/tmp/know-unknowns-log/entries/`, then `SCRIPT write <file>`. It checks the sums and appends one line to `C:/tmp/know-unknowns-log/ku-runs.jsonl`. "refused" → correct the entry by the rules below, never by adjusting the counts to fit. If it cannot write: skip, note once in the report.

`{"schema":1,"date":"YYYY-MM-DD","run_id":"<hhmmss>-<nonce>","target":"<path|in-context>","target_kind":"<spec|code|plan|config|skill|manuscript|wiki|data|dir|change|other>","focus":<"topic"|null>,"total_points":n,"asked":n,"correct":n1,"misconception":n2,"gap":n3,"other_free":n4,"defect_candidates":n,"domain_items":n,"verify_used":bool,"coverage_pct":n,"aborted":bool,"session_lang":"zh|en|other","notes":"..."}`

| Key | Meaning |
|---|---|
| which runs | one line for every run that finished Step 2, also "no points", "`--focus` matches nothing", stop by the user, context running short. None for: target unreadable, target too large, `--change` without git or baseline |
| `target_kind` | a prompt is `skill` |
| `total_points` | with `--focus`, the points inside the focus |
| `asked` | questions **answered**, those later unscored included; shown but unanswered ones do not count |
| n1–n4 | scored questions only, by the buckets of Step 8 |
| `defect_candidates` | suspicious withdrawals before asking (challenges upheld under `--verify` included, withdrawals for an unavailable anchor not) + unscored outcomes (c) |
| `domain_items` | `[domain]` questions in the set finally asked |
| `aborted` | true only if the first batch had been shown **and** a sampled question stayed unanswered, whether by a stop (even before the first answer), by context running short or by one question left open. False for a stop before the first batch, for no points, for all withdrawn |
| `verify_used` | true only if the blind review really ran and gave a usable verdict |
| `coverage_pct` | the value **requested**, or 30; the real rate is asked/total_points |
| `notes` | MUST hold the mtime for a file or directory (or the trail of versions, if it changed during the run), the baseline for a change (`change-targets.md`); no invented mtime for `in-context` |

Whoever reads the log across runs: the rates depend on the sampling of that run, which shifts as `pitfalls.md` grows; allow for that before you call a change progress.

## Step 10: archive

`SCRIPT archive <run_id>`. It claims the buffer by an atomic rename, takes over claims of other runs older than an hour, appends to `~/.claude/know-unknowns-log/ku-runs.jsonl` what is not there yet (by date + run_id; append only) and moves the claimed files to `_consolidated/`. A file at the top level of the buffer folder is one not archived yet. The write under `~/.claude/` may raise one permission prompt.

Refused, failed or exit 2 → leave the files as they are: a later run takes them after an hour. Note it once; the report is not held up.

<!-- END OF references/run-log.md -->
