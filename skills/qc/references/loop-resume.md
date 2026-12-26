# qc — Loop Resume

Read after `loop-mode.md`, only under `--resume`, before touching a state file.

### Resume procedure

1. **Find candidates** in `/c/tmp/qc-loop-state/` (top level, never `_trash/`), then in `~/.claude/qc-round-log/active-loops/` those whose stem has no primary.
   - Never resumable: a `terminal:` line; 15 rounds already spent; any header but `qc-loop-state v3` (`v1`/`v2` are npass era: refuse, never convert; their fixes on disk survive, re-run `/qc`). List them as `⛔` with the reason.
   - `interrupted:` line present → clean. Absent → possibly live in another session, or crashed.
   - None → error `No interrupted qc loop found`. Exactly one, clean → resume it. One without the marker, or any from `active-loops/` → show it with `⚠️` and its mtime, and wait for the user to confirm that no other session owns it. Several → list target, round, marker, time and session id; the user picks, and a pick without the marker or from `active-loops/` still needs that confirmation.
2. **Read only the last snapshot**: go back from the end marker to the last `### Round`. It is intact if it has every field of the layout, all five tokens of the `phase:` line and either all 14 `sub_tally` keys or exactly the 10 without `ds_*` (older files; count those as 0), each `key=<integer ≥ 0>` once and no unknown key; a `#### Current Content`, where present, must not be cut off. Otherwise use the previous intact one and say so; none left → not resumable, say so and stop.
3. **Regime** comes from the header. If the `events` chain contradicts it, `events` wins; say so. Explicit flags or target override; announce each. An explicit arm flag replaces the restored arm family, but `--ds` only adds its arm. Check the result against § Parameter Parsing.
4. **Staleness** (file targets, after any override): an mtime other than `target_mtime`, or another path than `target_path` → stop; the user chooses a fresh loop or resuming anyway.
5. **Announce**, then go on without waiting:

   ```
   🔁 QC Loop Resume | state: <file stem>
   Target: <target_desc> (<target_path | in-context>)
   Level: <level> | Flags: <effective regime; overrides marked>
   Interrupted: round <R> (<paused | terminated | crashed — reason>, <timestamp>)
   History: [<History>] | WNF: <count> | Staleness: <mtime OK | user-resolved: <choice> | n/a (in-context)>
   → Resuming at round <R+1>/15
   ```

   A confirmed candidate without marker reads `crashed — no marker`.
6. **Go on** at round R+1.
   - First remove the `interrupted:` line, since the loop is live again. That fails twice → `[degraded: loop-state unavailable]`, and warn that another session could resume this loop too.
   - After a structural pause (`drain-overrun`, `relock-erupted`, `delta-erupted`, `gate-undispatchable`; the cause is in the `note` of the round-log row with this stem, else follows from the snapshot's phase and budgets; unclear → ask) start in drain as a new confirmation cycle, with `drain_rounds`, `relock_used` and `delta_used` at 0. Round numbers, checkpoints and the 15-round cap run on.
   - Tallies and `sub_models` continue from the snapshot. Use a new `QC_SUB_DIR`.
   - A round that crashed is run again: file fixes are on disk. An in-context target continues from that snapshot's `#### Current Content`; if no snapshot has one, from `## Target Content`, and say that earlier fixes are lost.
7. The exit row carries a `resume` event (`loop-mode.md` § Round-Effectiveness Logging).

<!-- END OF qc references/loop-resume.md: a reader that has not seen this line has not read the whole file -->
