# qc — Loop Mode

Read whenever `--loop` or `--resume` is in force (`SKILL.md` § Load map).

### Loop Mode

A **round** is one complete review→fix cycle, whoever reviews. A loop **drains** (you review and fix), then **confirms**. Hard cap 15 rounds; the longest normal path is 12 (drain 8, panel, gate, re-lock, delta). "C/M" = Critical or Major.

1. **Drain.** Review the whole target; fix every finding in the round, Critical first (under `--lite`, C/M only). Repeat. Drain ends with the first full-coverage review that finds no C/M; one is enough. Never dispatch during drain: the counterfactual is inline by design. Eight drain rounds, whatever they found, without reaching an exit or the panel → `paused`, cause `drain-overrun`. A finding that returns after its fix is `M(recur)`; at the third recurrence pause and ask (WNF path 2). **Concision** of the whole target is judged in round 1, where you also make the small cuts that lose nothing, and once more by the panel; every other round judges it only in text changed since, or no loop would end. A cut that loses information is proposed in the Summary, not made.
2. **Confirmation without `--sub` (L1/L2, one and the same shape).** The exit round must review the whole target as it is on disk and apply **zero fixes**. If the round that ended drain fixed anything, Minors included, run another; the first such round with no C/M exits `npass`. All these rounds are phase `drain`.
3. **Confirmation with `--sub` (L3/L4).** Panel round, then Opus gate round: `sub-mode.md` § Confirmation Layer. An `npass` or `out-of-scope` exit of a `--sub` loop without panel and gate is a protocol violation.
4. **Header** of every round: `🔄 Round X/15 | Phase: <drain|panel|gate|relock|delta> | History: [P, M, m, …]`, plus ` | lite` under `--lite`. P/C/M/m = the round's rating; decorators `(recur)`, `(N WNF)`, `(N C-WNF)`, `P(N def-m)` for N Minors deferred by lite. A panel or gate round is rated once its verdict is integrated; earlier ratings stay.
5. **Target** is fixed at the start and re-read from disk each round (in-context: the latest corrected version). An auto-detected target → confirm with the user before entering the loop. Unreadable → the fallbacks of `SKILL.md`; two rounds in a row → `[Loop terminated: target unreadable since round X]`.
6. **Calibration files** are consulted once, at loop start (again after `--resume`).
7. **State**: § Loop State Persistence & Resume.

In a loop "report only" is suspended. Another form in the target rated C/M, found while repairing a Minor, counts as that review's C/M. If a test in the target covers the repaired defect, extend it to every form repaired. Report each fix in one line, `- [dim] loc: what changed`; add one **Why:** sentence only for a non-obvious fix that went through a WNF path. Pause if a fix needs the user or cannot be applied.

### Lite Mode

`--lite` has two levers. Nothing else changes: caps, blast radius, re-reads, dispatches and checkpoints stay.

1. **Minors are deferred**: reported, not fixed, listed as `Deferred (lite)` in the final Summary. A drain round whose only findings are Minors counts as clean. A gate that finds only Minors lets the exit stand, without fix or delta round.
2. **Evolution is skipped.**

### Every round

Emit these five lines; a missing one is a protocol violation:

1. the header;
2. the verdict on the five dimensions;
3. `RCPT: reread=<file@mtime | in-context-vN> phase=<phase> angle=<counterfactual angle> blast=<files scanned | NA> pitfalls=<checked/matched/triggered>`: one line, no spaces inside a value (hyphenate; a path with spaces → `basename@mtime`);
4. `**Counterfactual**:`, under `--sub` with its source tag (`sub-mode.md` § Output Format Change);
5. `**Overall Rating**:`.

- **No shortcuts.** Re-read the target, judge all five dimensions afresh, and aim the counterfactual at another area than last round (small target: from another angle). Copying the previous round is a protocol violation. From round 2: "someone else wrote this; my job is to find problems."
- **Phase** follows from the rounds on record, not from memory. Panel, gate, re-lock and delta occur at most once per confirmation cycle, and only when no C/M from drain is open.
- **Rounds 5, 10, 15 are checkpoints**: a full expanded report with fresh eyes, besides the phase's normal dispatch. Impossible for lack of room → compact report, `[degraded: checkpoint abbreviated]`.
- **Context pressure** (round ≥ 6, not a checkpoint): older rounds up to X−4 may shrink to one line each (round, rating, finding IDs); never the WNF register and its counters. Note `[degraded: context pressure]`, back up the state file, and, if it holds the last round, tell the user once that `/compact` followed by `/qc --resume` is safe. Limit reached → `[Loop terminated: context limit reached at round X — state preserved: <path>; resume with /qc --resume]`; if the state file is missing or behind, say that instead.

### Exit protocols (D4)

A loop ends through exactly one path, recorded as `exit_path`:

1. **`npass`**: confirmed as in § Loop Mode step 2 or 3.
   - **Caveat — a clean exit records clean verdicts, not absence of defects.** An LLM reviewer is not repeatable: one byte-identical packet got a pass and then two Majors (n=1 pair; it must not be read as a rate). So the Summary says what the exit does and does not establish. Where a deterministic check (tests, schema, invariant grep) covers something that matters, run it too and report it; it never replaces the exit condition.
2. **`proportional`**: retired, historical rows only.
3. **`early-close`**: only when the user ends the loop; their exact words go in `note`.
4. **`out-of-scope`**: a real finding outside the scope, reported apart from the in-scope Pass, so that `final` covers only the scope. The same defect in the file a scratch copy stands for is not one: name it, never edit it.
5. **`cap`**: 15 rounds without convergence, and no trigger of path 6 (that is `paused`, at round 15 too). Report `[Loop cap reached: 15/15 rounds completed. Final rating: … Unresolved findings remain — see last round above.]`
6. **`paused`**: a WNF decision or a fix needs the user, or a structural trigger. `note` names the cause and `state: <stem>`. Triggers: `drain-overrun`, `relock-erupted`, `delta-erupted`, `gate-undispatchable`. A pause never resumes by itself. In an unattended run it ends the task as **FAIL-PAUSED**: report cause, open findings and the exact `/qc --resume` command (after 15 rounds say instead that no resume is possible), then go on to the next task. Never retry the loop silently and never exit past an open eruption: a structural problem is not solved by repetition.
7. **`terminated`**: target unreadable or context limit.

**Summary at a loop exit** also carries **Exit basis** (what this exit establishes and what not) and, after any autonomous flag change, **Level correction**: that the level was misjudged at the start, the flags at start and at finish, each autonomous change with its round, and, if an added GPT arm ended degraded or replaced by the Opus substitute, that it added no breadth.

**Order at exit**: last snapshot → report → round-log row → state file. The row's `rounds` is the true number of completed rounds: the last snapshot's, unless that snapshot failed. What turns up after the report (a refused row, a failed move) goes in a line below it.

- **Paths 1–5**: move (never delete) the state file to `/c/tmp/qc-loop-state/_trash/trashed-<YYYY-MM-DD>--<name>`, and a backup of the same stem from `~/.claude/qc-round-log/active-loops/` there as `trashed-<YYYY-MM-DD>--backup--<name>`. Never overwrite (add `-<n>` before `.md`) and never empty that folder. A move fails → add `terminal: <exit path> @ <ISO time>` just before the file's end marker and name the file to the user; that fails too → tell them "do not resume `<stem>`".
- **Paths 6–7**: keep both; add `interrupted: <paused|terminated> @ <ISO time>` just before the end marker.

### Mid-loop flag change

A transition, not an exit; the loop goes on.

- **On the user's instruction**: any valid change, in any phase.
- **On your own (ratchet)**: only to tighten, only during drain, before the panel is dispatched. Allowed moves, singly or together:
  1. add `--sub`;
  2. add `--gpt`, only if the panel is already GPT (`--hybrid`): on any other panel it replaces the arm family the user chose;
  3. raise the shape: `--sub` alone → `--loop 2 --sub` → `--loop 3 --sub`. Adding `--loop` is part of this move.

  Everything else needs the user: dropping a flag, lowering N, `--lite`, a cost tier, `--hybrid`, `--ds`. The change must really raise the review (3 → 4 does not, nor `--gpt` after the circuit breaker) and end in a combination that § Parameter Parsing accepts, so from `--loop 1` add `--sub` and raise N together. It resets no cap, and is not available when the rounds left do not cover the phases it adds. Seen as needed only after the panel → pause and say why.

In the same round, before the snapshot, rewrite the `level:`/`flags:` line of the state header (a resume restores it), and record `{"type":"flag-change","round":R,"from":"<whole regime>","to":"<whole regime>","origin":"autonomous|instructed"}`.

### WNF (won't fix)

A finding becomes WNF only through one of these paths. Never infer consent.

1. **The user rejects the fix**, meaning that fix. Ambiguous → try again next round; after three, use path 3.
2. **Third recurrence** → ask: confirm WNF, or give guidance and the fix cycle goes on.
3. **You judge a fix infeasible or decline one** (constraint, capability, cost), a Minor of a `reopened` gate included → `⚠️ WNF proposal: [finding] — [reason]` and wait. Consent: `WNF` / `skip` / `跳过` / `不修`, or another unambiguous phrase, recorded verbatim. "好", "继续", "OK" are not consent: ask once more, then pause with "WNF consent unclear for [ref] — confirm with WNF/skip/跳过/不修 or provide fix guidance." Findings you decline at the panel, or that came with `confirmed`, become `Path: n/a` entries instead (`sub-mode.md` § Confirmation Layer; `subagent-spec.md` § Post-Dispatch Logic, step 5).
4. **Automatic**: a Minor found by the delta round is `deferred-after-bounded-verify`. Reported, and the user can retract it.

WNF items no longer count in later ratings (`P(1 WNF)`). A Critical needs explicit confirmation and shows as `P(1 C-WNF)`.

**Retraction** ("还是修一下"): the finding is live again. C/M, or any severity once drain is over → back to drain in a **new confirmation cycle** (drain, re-lock and delta budgets reset, the 15-round cap does not). A Minor during drain is just fixed. After the loop has ended → a fresh `/qc`.

### Loop State Persistence & Resume

**State file**: `/c/tmp/qc-loop-state/qc_loop_<session-id>_<target-hash>.md`, one per loop (`mkdir -p` first). `<session-id>` comes from `echo "$(date +%s)_${BASHPID}_${RANDOM}"`; `<target-hash>` = a short (8-hex) hash of the resolved target. Create it at loop entry. At the end of every round insert one self-contained snapshot just before the end marker:

```
<!-- qc-loop-state v3 -->
created: <ISO timestamp> | session: <session-id>
target_desc: <human-readable, REQUIRED>
target_mode: file | in-context
target_path: <path | none>
level: <L1-L4 | null> | flags: <regime now in force>
main_model_start: <main-session model at loop start>

## Target Content    <- in-context only: the ORIGINAL target

## Snapshots

### Round <X> @ <ISO timestamp>
status: completed
history: <full History, comma-separated, decorators kept>
phase: <drain|panel|gate|relock|delta> | relock_used: <0|1> | delta_used: <0|1> | drain_rounds: <n> | angle: <this round's angle>
target_mtime: <file mtime | vN>
wnf_register: <all settled entries verbatim, Path: n/a anchors included; open proposals are left out>
deferred_lite: <list | none>
events: <JSON array of all events so far>
sub_tally: dispatches=<n> reopens=<n> reopen_preexit=<n> gpt_attempts=<n> gpt_integrated=<n> gpt_reopens=<n> opus_attempts=<n> opus_integrated=<n> opus_reopens=<n> gpt_degraded=<n> ds_attempts=<n> ds_integrated=<n> ds_reopens=<n> ds_degraded=<n>
sub_models: <attested model strings in integration order, repeats folded | empty>

#### Current Content    <- in-context only: the corrected target after this round

<!-- QC-LOOP-STATE-END -->
```

- All 14 `sub_tally` keys are always present, zero when unused.
- **The snapshot is the last write of a round**, after fixes, integrated verdicts, history and any header rewrite: it certifies work already on disk.
- **Key-node backups**: copy the file to `~/.claude/qc-round-log/active-loops/` after the first snapshot, on entering `paused`, and under context pressure. They stay until the loop ends through paths 1–5.
- Directory or write failure → `[degraded: loop-state unavailable]` once, in Coverage, go on, and promise no resume.

→ `--resume`: read `loop-resume.md` before touching the state file.

## Round-Effectiveness Logging

At every loop exit, a pause included (not for a single `/qc`), write one JSON row:

1. Save it as one line in `/c/tmp/qc-round-log-rows/<state-stem>-<date +%Y%m%d-%H%M%S>.json`. Use multi-character keys only.
2. `python ~/.claude/scripts/qc_round_log_append.py <row-file> --append`. This gate is the only permitted way to write `/c/tmp/qc-round-log/qc-rounds.jsonl`.
   - **0**: written. A `HINT [conduct/snapshot]` is information only.
   - **1**: refused, nothing written. `[record]` → fix the slip, resubmit. `[conduct]` or `[unclassified]` → if a field is wrong, correct it; if it truly describes the run, **never edit it to pass**: move the file unchanged to `/c/tmp/qc-round-log-rows/quarantine/` without overwriting, note `[degraded: round-log skipped]` with the violation, and ask the user for a ruling.
   - **2**: could not run → `[degraded: round-log skipped]`, go on. Exception: `APPEND UNVERIFIED`, or exit 2 with no output at all. Then never resubmit and never edit the log. Read the first line at the byte offset the message gives (skip one leading line break): nothing there → not written; your row → written, say it could not be verified; a fragment, another row, or no offset known → tell the user, unresolved.
3. `python ~/.claude/scripts/qc_round_log_archive.py`, whatever step 2 gave. Mention it only for `diverged` or `ERROR`; `SOURCE SHRANK` means lost rows: tell the user.

After paths 1–4, then the Evolution Protocol. Logging never changes a review.

`{"schema":2,"date":"<YYYY-MM-DD>","level":"<L1|L2|L3|L4, or null>","main_model":"<sonnet|opus|fable, null if unknown>","category":"<config-rule|skill-agent|memory-file|manuscript|analysis-code|wiki-ingest|handoff-meta|other>","npass":<N as invoked; 3 for a bare --loop>,"sub":<true|false: --sub in force at exit>,"lite":<true|false>,"rounds":<total>,"history":"<P,M(recur),P(1 WNF),P>","exit_path":"<npass|proportional|early-close|out-of-scope|cap|paused|terminated>","events":[…],"note":"<free text>","sub_model":"<see below; null without --sub>","sub_dispatches":<n>,"sub_reopens":<n>,"sub_reopen_preexit":<n>,"notes":<n>,"phase_rounds":{"drain":<n>,"panel":<n>,"gate":<n>,"relock":<n>,"delta":<n>},"target_class":"<below>","cm_upheld":{"upheld":<n>,"retracted":<n>},"final":"<Pass|Minor|Major|Critical|paused|terminated>"}`

- **`exit_path` is the path, never the reason.** `delta-erupted`, `gate-confirmed` and the like are not paths: the path is `paused` or `npass`, the reason goes in `events` or `note`. Free text belongs only in `note`.
- **`level`**: the one the user named, else that of the shape (L2 without `--sub`).
- **`events`** (omit if empty) holds objects only, ordered by `round`, none above `rounds`: `flag-change` (above); `{"type":"resume","round","state":"<stem>"}`; `{"type":"gpt-circuit-break","round"}`; and the ones the live log had already grown: `gate-erupted`, `panel-erupted`, `relock-erupted`, `delta-erupted`, `concurrent-write-to-target`, `structural-pause`, `dispatch-failed-pre-banner`, `resume-fresh-confirmation`, `relock-minor`, `relock-minor-only`, `panel-3arm-gpt-all-rc0`, `panel-reopen-3of3`, `coverage-partial-panel-packet`, `relock-dispatch-lost`, `gate-retry-sent-once`, `fix-round-introduced-defects`, `delta-clean`, `checkpoint-compact-midloop`, `exit-npass`, `ds-fallback`; each requires only `round`. No autonomous `--gpt` at or after a circuit break.
- **Counts.** `sub_dispatches`: one per arm and per gate-role dispatch, a skipped (circuit-broken) or dead one included. `sub_reopens` = dispatched reviews that returned adopted findings; `sub_reopen_preexit` = those of them at the panel position. `notes` = note-class observations of this session. `phase_rounds` sums to `rounds`; the substitute counts as `panel`; a `--sub` run that exits `npass` has `gate` ≥ 1.
- **Arm fields**, only if a GPT or DeepSeek arm was scheduled or the flags changed mid-loop: `sub_{gpt,opus}_{attempts,integrated,reopens}` and `sub_gpt_degraded`; with a DeepSeek arm also `sub_ds_{attempts,integrated,reopens,degraded}`. Count by role: GPT arm = gpt; gate, re-lock, delta, substitute and any Claude panel arm = opus; DeepSeek arm or fallback = ds. A dead arm is an attempt and a degraded, not integrated. Attempts sum to `sub_dispatches` unless a flag change was instructed.
- **`sub_models`**, on every run with a dispatch: a JSON array of the exact attested strings in integration order, repeats folded, `unconfirmed` where that was the result. **`sub_model`**: the family of the first (`opus`, `sonnet`, `haiku`) or `gpt-<ver>`; with `--hybrid`, `hybrid(<gpt-ver>+opus)`, `hybrid(<gpt-ver>)`, `hybrid(opus)`, `hybrid(none)`, or `hybrid(mixed)` for several GPT versions or an unexpected model, a DeepSeek integration adding `+ds` inside the brackets.
- **`target_class`**: the first match for the target's own path (a scratch copy counts as the file it stands for): under `~/.claude/projects/*/memory/`, by name `lessons*` → `lessons`, `feedback_*` → `feedback`, `ref_*` → `ref`, `MEMORY*` → `memory-index`, `plugin-details*` → `plugin-details`, `changelog*` → `changelog-append`; in `~/.claude/` only, `skills/` → `skill`, `commands/` → `command`, `rules/` or `references/` → `rule`; any `CLAUDE.md` or `AGENTS.md` → `rule`; in `~/.claude/`, `hooks/` → `hook`, `scripts/` or other code → `script`; a knowledge-wiki repository → `wiki`; `.R .py .sas .do .sql` elsewhere → `analysis-code`; manuscript, thesis, grant or reviewer response → `manuscript`; else `other`. No path → `manuscript` or `analysis-code` if it is one, else `other`. Several files → the most frequent class, a tie going to the earlier one here, but to `manuscript`, then `analysis-code`, before `wiki`.
- **`cm_upheld`**, if a panel and a valid gate verdict exist, else null: of the panel's aggregated C/M findings, `upheld` = adopted as C/M and neither reversed nor lowered to Minor by the gate, or restored as C/M by it; `retracted` = the rest. Sum over cycles.
- **Resumed run**: the interruption's row has `state: <stem>` in `note`; the final row covers the whole run and carries the `resume` event. Main model changed → `main_model` is the exit session's, and `note` has `main_model mixed: <start>-><resume>`.

<!-- END OF qc references/loop-mode.md: a reader that has not seen this line has not read the whole file -->
