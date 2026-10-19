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
- **asked** = questions actually administered (complete run with no backfill gap = K; with a gap = K − gap; aborted run = administered before truncation; INCLUDES administered items later unscored by (c); all identities hold on the administered set).
- **aborted** = true iff administration had started and was truncated early, leaving sampled-but-unadministered residue (user stop and context-pressure wrap-up qualify; inventory=0 never enters administration, all-withdrawn asked=0 has no residue, and normal completion — all false).
- **verify_used** = whether the isolated review ACTUALLY EXECUTED — false when --verify was requested but dispatch failed and the run fell back inline; "requested but failed" is carried by the `[degraded: verify unavailable]` label and optionally notes. This is actual-execution semantics, the OPPOSITE polarity of coverage_pct; log consumers must not conflate them.
- **coverage_pct** = the REQUESTED value (the coverage flag, or default 30). Realized coverage is not stored; reconstruct as asked/total_points.
- **session_lang** = the session's main language; anything outside zh/en records `other`.
- **focus** = the --focus value (null when absent); with focus active, total_points counts within the focus scope — log consumers must know this when reading.
- **target / notes**: target stores only the path or `in-context`. For file/directory targets notes MUST carry the target mtime (an evolution trail with versions/sizes satisfies this when the target evolved mid-run); for in-conversation targets no mtime is fabricated. Change runs: see `references/change-targets.md` § Step 9.
- **run_id** = the value minted at run start (SKILL.md Step 1); together with date, the per-run key consumed by the archive dedup guard below.
- **Non-stationarity warning (log consumers)**: n1–n4 rates are conditioned on that run's sampling policy, and the policy drifts as pitfalls.md blindspot-pattern entries accumulate (Step 2 raises unknown_likelihood on matched patterns); before reading a cross-run rate change as user progress or regression, account for this sampling drift.

## Idempotent archive (executed at Evolution time)

Archive to `~/.claude/know-unknowns-log/ku-runs.jsonl` (buffer→archive pattern, same filename both sides; create missing directories on first use — the durable directory, and `_consolidated/` on the move step).

1. **Dedup guard**: before appending each buffer line, skip it if its date + run_id pair already appears in the durable file (run_id alone is not enough; the date pair is required).
2. **Success path (load-bearing)**: archive succeeded → move the buffer file into `C:/tmp/know-unknowns-log/_consolidated/` (prefix the moved name with date-time against collisions; the next run starts a fresh buffer). Invariant: a buffer at the top level ⟺ not yet archived.
3. **Permission**: the archive is a persistent write under `~/.claude/` and is EXPECTED to raise one permission prompt; the "non-blocking/silent" promise covers only the C:/tmp buffer write.
4. **Failure**: archive refused or failed → buffer stays at the top level for the next run to archive, note once in the report.

<!-- END OF references/run-log.md -->
