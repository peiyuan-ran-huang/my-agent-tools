# Run log (Step 9) and idempotent archive

Read in full before writing any Step 9 log line — including a log line written from a degradation row — and before the Step 10 archive (SKILL.md). A rule written here binds exactly as if written in SKILL.md.

## Accounting boundary

Defined in SKILL.md Step 9 (one line per run that completed Step 2). Examples: target read failure, too-large abort and the --change non-git/unresolvable-baseline abort write NO line (total_points is non-nullable); "inventory = 0", "--focus no match", user stop and context-pressure wrap-up DO write.

## Buffer write

Append one JSONL line to `C:/tmp/know-unknowns-log/ku-runs.jsonl` (create the directory first if missing; write failure → silently skip + note once in the report). Schema v1 (all keys multi-character):

`{"schema":1,"date":"YYYY-MM-DD","run_id":"<hhmmss>-<nonce>","target":"<path|in-context>","target_kind":"<spec|code|plan|config|skill|manuscript|wiki|data|dir|change|other>","focus":"<topic|null>","total_points":<total>,"asked":<administered>,"correct":n1,"misconception":n2,"gap":n3,"other_free":n4,"defect_candidates":n5,"domain_items":n6,"verify_used":bool,"coverage_pct":<requested_pct>,"aborted":bool,"session_lang":"zh|en|other","notes":"<optional; for file/directory targets MUST carry the target mtime, and for change runs the baseline, per Step 1>"}`

## Counting rules

- **n1–n4** count scored items only (n1+n2+n3+n4 = K', SKILL.md Step 8). Semantic bucketing (not by answer channel): SKILL.md Step 8 Score.
- **defect_candidates** = pre-flight suspicious withdrawals (disposition-class: including --verify challenge-upheld withdrawals, handled as pre-flight FAILs; anchor-unavailable withdrawals do NOT count) + protocol-(c) unscored items. Two sources summed in one key.
- **domain_items** = questions carrying the `[domain]` tag in the FINAL administered set (pre-flight-withdrawn ones don't count; backfilled questions count by their own tag).
- **asked** = questions actually administered (complete run with no backfill gap = K; with a gap = K − gap; aborted run = the questions answered, since administered means answered, so a batch's presented-but-unanswered questions at a stop, and a question left unanswered in an otherwise answered batch, do not count (SKILL.md Step 8 Score); INCLUDES administered items later unscored by (c); all identities hold on the administered set).
- **aborted** = true iff administration had started and then either was truncated early or left a question unanswered, leaving sampled-but-unadministered residue (administration starts when the first batch is presented, so a stop after that and before the first answer is aborted with asked=0, while a stop before it is not; user stop, a question left unanswered in an otherwise answered batch (SKILL.md Step 8 Score) and context-pressure wrap-up qualify; inventory=0 never enters administration, all-withdrawn asked=0 has no residue, and normal completion — all false).
- **verify_used** = whether the isolated review ACTUALLY EXECUTED and returned a usable verdict — false when --verify was requested but the dispatch failed, timed out or returned an invalid verdict and the run fell back inline (`references/verify-protocol.md` § Degradation); "requested but failed" is carried by the `[degraded: verify unavailable]` label and optionally notes. This is actual-execution semantics, the OPPOSITE polarity of coverage_pct; log consumers must not conflate them.
- **coverage_pct** = the REQUESTED value (the coverage flag, or default 30). Realized coverage is not stored; reconstruct as asked/total_points.
- **session_lang** = the session's main language; anything outside zh/en records `other`.
- **focus** = the --focus value (null when absent); with focus active, total_points counts within the focus scope — log consumers must know this when reading.
- **target / notes**: target stores only the path or `in-context`. For file/directory targets notes MUST carry the target mtime (an evolution trail with versions/sizes satisfies this when the target evolved mid-run); for in-conversation targets no mtime is fabricated. Change runs: see `references/change-targets.md` § Step 9.
- **run_id** = the value minted at run start (SKILL.md Step 1); together with date, the per-run key consumed by the archive dedup guard below.
- **Non-stationarity warning (log consumers)**: n1–n4 rates are conditioned on that run's sampling policy, and the policy drifts as pitfalls.md blindspot-pattern entries accumulate (Step 2 raises unknown_likelihood on matched patterns); before reading a cross-run rate change as user progress or regression, account for this sampling drift.

## Idempotent archive (executed at Evolution time)

Archive to `~/.claude/know-unknowns-log/ku-runs.jsonl` (buffer→archive pattern, same filename both sides; create missing directories on first use — the durable directory, and `_consolidated/` on the move step).

0. **Claim (atomic)**: before reading any line, rename the top-level buffer `ku-runs.jsonl` to `ku-runs.claim-<YYYYMMDD-HHMMSS>-<run_id>-<k>.jsonl` in the same directory (the stamp is the claim time; k = 1, 2, … within this run), and claim the same way each top-level `ku-runs.claim-*.jsonl` whose stamp is more than one hour old, which is left over from an archive that did not finish (a younger one may still be in another run's hands, so leave it). A rename is atomic, so of two runs renaming the same file at once only one succeeds: a line another session appends after the rename starts a fresh buffer instead of being moved unarchived, and a rename that fails because the file is gone means another run claimed it, so skip that file; a rename that fails for any other reason (the file held open by another process, for example) leaves that file where it is for a later run, noted once in the report as in step 4. Archive only the files this run claimed.
1. **Dedup guard**: before appending each claimed line, skip it if its date + run_id pair already appears in the durable file (run_id alone is not enough; the date pair is required). Run the check inside the same single write operation that appends: one Bash command (running a short script, inline or saved to a file under C:/tmp first) that, for all claimed files in one call, confirms each claim file still exists under this run's claim name, re-reads the durable file, drops the pairs already there and appends the rest (opening the durable file for append only, never rewriting or truncating it), so a permission prompt can come only before the check and never between check and append. A Read followed by an Edit or Write does not satisfy this step, because its prompt falls between them. A claim file found gone in that operation was reclaimed by a later run as more than an hour old, so append nothing from it, leave its lines to that run, and do not move it in step 2. This shrinks the window for a duplicate to two such operations running at the same instant; it is not a lock.
2. **Success path (load-bearing)**: archive succeeded → move each claimed file into `C:/tmp/know-unknowns-log/_consolidated/` (prefix the moved name with date-time against collisions; the next run starts a fresh buffer). Invariant: a buffer or claim file at the top level ⟺ not yet archived.
3. **Permission**: the archive is a persistent write under `~/.claude/` and is EXPECTED to raise one permission prompt, for step 1's Bash command, unless the host's permission settings already allow that command; the "non-blocking/silent" promise covers only the C:/tmp buffer write.
4. **Failure**: archive refused or failed → each claimed file stays at the top level, keeping its claim name, for a later run to claim and archive once it is more than an hour old; note once in the report.

<!-- END OF references/run-log.md -->
