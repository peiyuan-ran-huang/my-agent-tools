# `/auto-run`: what only some runs need

Read by `commands/auto-run.md`; § numbers are that file's.

## Inventory failed

- You see the `!` command itself in §3 (the file was Read, not invoked) → run it with Bash.
- The output, there or in Bash, says that the command moved to the background → wait for that task and read its output file before you apply the next points.
- No `newest:` line → run the script once with `--inventory` alone, never the pass again. That fails too → pause.
- No `cleanup:` line → the retention pass failed: go on, and write `cleanup: failed` with its error wherever that line is asked for.

## Earlier runs

From §3 step 3, before a run is created, or from step 1. The inventory names the newest run (by directory mtime) with its last marker, and the session id and log age in minutes of each `IN_PROGRESS:` run. Take the first point that fits:

1. **Live in another session**: an `IN_PROGRESS:` run whose session id differs from yours, or is `unknown`, **and** whose log is under 60 minutes old. A newest run without a marker (`NONE`) counts as one with the id `unknown`; look at the age of its log yourself. Never take it over or call it stale. Note it in one log line and apply the points below to the newest of the other runs; if the live one is the newest, the inventory does not name that one: `ls -dt C:/tmp/auto-run-logs/run-*/ | head`, last marker in its log. **Your own id is `unknown`** → such a run may be yours: pause and ask instead.
2. **Started by this session, still `IN_PROGRESS:`** → announce it and ask: return to it, or abandon and restart. On abandon, append `PAUSED: abandoned, superseded by a new run` at column 0 to its log before you create the new run. Never nest loops.
3. **The run that the user names, else the newest, is `PAUSED:` or a stale `IN_PROGRESS:` or `NONE`** (treated alike) → read the task in its log.
   - The user now asks for a clearly different task → start fresh and name the open run in one line of the kickoff; it stays recoverable.
   - They named no task, the two overlap, or you cannot tell → recover its context, re-plan from the current state, and ask: continue or restart (a restart leaves the old run recoverable). Never continue it unasked.
4. **That run is `COMPLETED:`** → finished: start fresh, or, without an unambiguous task, pause and ask (§3 step 1).

**To return to a run**, create none. Append to its log a fresh `IN_PROGRESS:`, a line `- session: <your session id>` at column 0 (the script takes the last one as the owner) and step 3's `cleanup:` line prefixed `pre-flight `. Then run `python ~/.claude/scripts/autorun_prune.py --prune --current <that run's directory name>`.

## Judge

At L3/L4, a subagent started at §7 step 2, blind to your view of the work.

- **Mandate**: (a) each criterion is literally satisfied; (b) all promised artifacts exist; in a repository it runs read-only `git status` and `git diff --stat` (never `add`, `commit`, `clean` or `checkout`) and flags, without ruling, any change that may be another session's; (c) the ask is satisfied end to end. It does not audit again the quality that QC closed.
- **Input**: the ask and the criteria verbatim, the absolute paths of the deliverables, the repository's path. A deliverable that is only in the conversation goes into a temporary file under `C:/tmp/`, moved to `C:/tmp/_trash/` once the verdict is logged. Never your own summary.
- **Output**: `satisfies`, `does-not-satisfy` or `uncertain`; a judgement per criterion; a cited location for every gap.
- **Then**: `satisfies` → §7 step 3. Otherwise check each cited gap against the deliverable (judges can invent gaps), fix the real ones within the same 5 rounds of §4, and judge again. Rounds used up → `PAUSED:` with the gaps.
- **Model**: `opus`; `sonnet` with `--lite` or in 省流 mode (state unknown → `opus`). Never passed on to `/qc`.
- **Judge unavailable** → re-read the ask and compare yourself, logged as a degradation.
- The verdict stands only in the log entry, in no file of its own.

## Without `/qc`

At L1/L2 apply its method inline at the same depth: review and fix until one full-coverage round finds zero Critical/Major, then a clean confirming round. At L3/L4 the isolation of `--sub` cannot be had inline, so QC has not passed: `PAUSED:`.

## Notification

`PushNotification` (not loaded → `ToolSearch` with `select:PushNotification` first), `status: "proactive"`, one line under 200 characters naming what the user must act on; no file contents, data values or credentials. "Not sent" while the user is present is expected. Tool unavailable → say so in the reply and in that pause's log entry; at completion in the summary before `COMPLETED:`, never after. Never stall silently.
