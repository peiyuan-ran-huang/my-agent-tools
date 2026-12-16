# Ledger template

The ledger is the record of truth for a run. Keep it at `C:/tmp/orch-runs/<project-slug>/<run-id>/ledger.md`, outside the repository (user ruling D2, 2026-11-03). Update it **before** acting on any event. After compaction, read it first. Read every time you write into it from the clock (`date -u +%Y-%m-%dT%H:%M:%SZ`); never estimate one. A wrong time cannot be edited away: append a correction line instead.

```markdown
# Orchestrator ledger: <project> — run <run-id>

- Started (UTC): <time>
- Project slug: <slug, SKILL.md Phase 0 step 5>
- Orchestrator address: <this session's name and `[ref]`, from the first line of ListAgents>
- Permission mode (workers must match): <mode>
- Project root: <path>
- Skill folder (re-read SKILL.md from here after any compaction): <Base directory line>
- Baseline commit: <sha>
- Baseline status (`git --no-optional-locks status --porcelain`, taken with the baseline commit): <output, or clean>
- Constitution sections used: <names>
- Workers' Remote Control auto-connect (SKILL.md Phase 0 step 7): <settled by a project false in <file> | user will add a project false (answered <UTC>), not yet found | user adds a project false, found in <file> at <UTC> | user allows workers under the current setting (<UTC>) | unanswered>
- Compacting workers (SKILL.md § Compacting a worker): <not stopped or narrowed | the user's words stopping or narrowing it for this run, verbatim, with UTC>

## User request (verbatim)

<exact text>

## Plan

Status: pending approval | approved <UTC time> | approved <UTC time>; revised <UTC time> (reason; rows: <units>), pending approval | revised <UTC time> (reason), approved <UTC time>

| wave | unit | worker | write scope | depends on | model / effort | done check |
|---|---|---|---|---|---|---|

## Workers

| worker | pane | brief | state | last event (UTC) | commits | verdict |
|---|---|---|---|---|---|---|

A worker's display name is `<worker>-<pane>`, from its row's first two cells, unless the event log has a `display name <worker>:` line, which gives it instead (SKILL.md Phase 3, worker names).

States: planned, starting, dispatched, waiting, blocked, failed, stopped, ready, accepted, rework <n>, rejected, closed.

Rework count: `<n>` in `rework <n>` counts the unit's rework rounds, those sent to workers it replaced included. Each time a row is set to `rework <n>`, and when a replacement's row is added for a unit with rework rounds, write `rework count: <n>` in that row's `verdict` cell, replacing any earlier count there, and keep it beside any later verdict, so the count survives the row's state changing. The unit's next rework round is `rework <n+1>`. The count belongs to the unit: when a worker takes a different unit (Phase 6), clear it from the row, so the new unit starts from none.

## Acceptance evidence

### <worker>, <unit>
- <check>: <command> -> <key output line>
- Judgment: <findings>; verdict <accept | rework | reject>

## Event log (append-only, oldest first)

- <UTC> <event>

## Items for the user

- [ ] <decision or action, with exact steps or commands>

An item under `Items for the user` is closed by turning its `- [ ]` into `- [x]`, naming the ruling or the event that closed it, in the same write that records that ruling or completion.

## Rulings in force

- <UTC> <the user's words, verbatim, or where they are recorded>; scope: <what it lets you do, or stops you doing, in this run>; ends: <when it ends, or with the run>
```

`Rulings in force` holds every ruling of the user that widens or limits what you may do in this run, such as an authorisation, a "do not ask again" or a withdrawn authorisation; the user's word on compacting workers, the auto-connect answer and a plan's approval go in the header's `Compacting workers` line, its `Workers' Remote Control auto-connect` line and the Plan status instead. Keep a ruling that has ended, with the time it ended.

While a revision awaits approval, the Plan status keeps the latest approval in front of it: `approved <t1>; revised <t2> (reason; rows: <units>), pending approval`, where `<units>` names every unit whose row differs from the version the user approved at `<t1>` (added, changed or removed; a further revision before approval keeps `<t1>` in front and widens the list), and the plan table shows the revised version. A brief written in that time copies `<t1>`, and only for a unit not named in `rows:`, because its row is the same in the version the user approved at `<t1>`; a unit named there gets no brief until the user approves the revision. Once the user approves it, the status becomes `revised <t2> (reason), approved <t3>`, and a later revision keeps `<t3>` in front: `approved <t3>; revised <t4> (reason; rows: <units>), pending approval`.
