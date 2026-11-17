# Brief template

Write one brief per dispatch at `<run folder>/briefs/<brief id>.md`, in the project's repository language. Fill every section. Write "none" where a section does not apply; never leave one out.

```markdown
# Brief: <worker name> (run <run-id>)

- Brief id: <worker name>-b<n>, where <n> counts this worker's briefs from 1
- Your worker name is `<worker name>`. Your display name, which `ListAgents` and the terminal title show, is that name, a hyphen and the id of the pane you were started in. Use the worker name in every report's first line, in the commit lock's `owner` file and for any scratch folder
- Orchestrator name: <this session's ListAgents name> (reports go to the `from` address of the orchestrator's latest message; see the worker contract)
- Project root: <path>
- Baseline commit: <sha>
- Commit lock: <run folder>/commit.lock (hold it as the worker contract says)

## Approved plan

- The user approved the plan with orchestrator <name> at <the UTC time, from the ledger's Plan status, at which the user approved the version of the plan that holds this unit's row as copied below: the `approved` time of `approved <time>`, the trailing `approved` time of `revised <time> (reason), approved <time>`, or, while a revision is pending, the leading `approved` time, and then only for a unit not named in that revision's `rows:` (a unit named there gets no brief until the user approves the revision; see the ledger template); a revision time alone, or a revision still pending approval, is not it>
- This unit's plan row: <the row, copied from the ledger>

## The user's request (verbatim)

<the request exactly as the user wrote it; do not paraphrase>

## Source material (verbatim or by exact path)

<files, URLs or quoted text the unit depends on; never a summary in place of the source>

## Your unit

- Goal: <one or two sentences>
- How it fits: <which other units exist and what they own, so you do not duplicate or collide>
- Write scope (in the project, nothing outside this; the worker contract lists the only other places you may write): <exact paths or globs>
- Shared files you may edit under the project's own protocol: <list, or none>
- Depends on: <accepted units or commits this builds on, or none>
- Out of scope: <what not to do, including tempting adjacent work>

## Project rules that apply

<cite the constitution's sections by name: reservations, commit-message format, shared-file procedure, red lines, language, promotion limits>

## Done definition (the orchestrator will re-run these)

<commands or checks with their expected result, e.g. the project's validator, a link check, file counts, `git show --name-only` listing only the write scope, reservation closed>

## Reporting

Follow the worker contract: the first line is `REPORT <worker> <state> <brief id>`, with this brief's id, send it to the `from` address of the orchestrator's latest message, and send a final report before you stop.

- Progress reports: <milestones to report as `progress`, or none>
```

Checklist before sending:
- The request is quoted, not restated.
- The write scope is disjoint from every other active worker's.
- Each done check is something the orchestrator can run itself without writing anything in the project tree, not even an ignored cache; a check that writes is a step in the brief.
- No write scope holds a path that the ledger's baseline status shows already changed, unless the user assigned that change to this unit.
- Every red line is restated.
