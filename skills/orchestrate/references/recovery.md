# Resume, stop, and what goes wrong

`ORCH`, `RUN`, `wN` and rule numbers are those of `SKILL.md`.

## Resume

For a new session, a restart, or `/orchestrate resume`. After a compaction of this same session, `SKILL.md` rule 11 is enough.

1. Phase 0 step 1. Then `ORCH status RUN`. If the `Orchestrator address` is another session that `ListAgents` still lists, stop: the user has to end it first, or two orchestrators act on the same reports.
2. `ORCH claim RUN "<your address>"`. It keeps a second session from resuming at the same time, and compares permission modes: if they differ, message no worker until the user has set yours or says to go on.
3. If a stop is in force, resuming does not lift it: tell the user so, go through steps 4 to 7 without giving anyone work, and with the message of step 5 send the stop (§ Stop 2) to each worker whose pane shows none. A pause the user asked for is no stop.
4. Compare the ledger with what is there: `git log`, `git --no-optional-locks status`, the project's reservations, the lock. Do not ask again what `Rulings in force` or `Items for the user` record as answered.
5. For each living worker whose row is not over: Phase 3 step 4 again, and where that says not to dispatch, send it nothing before the user has decided. Read the end of its pane and take a whole report there that the ledger does not have. Then send it once: `I am now the orchestrator of run <run-id>; report to this address. No reply needed.` If no stop is in force and its row is `starting`, `dispatched` or `rework`, add: `Brief <brief id>: read <path>. If you have already begun, just go on.` (`sent:` in the log proves only that it was about to be sent; after a `send failed:` add this only once the user has answered.) Never dispatch a brief again without these words. If the log's last word to it is `sent: wN lock clear`, tell it that again too.
6. A row `ready`, its worker alive or gone: Phase 5. A worker that is gone: below. A row that is over with its pane still open: close it as Phase 6 says.
7. `ORCH claim RUN "<your address>" --done`, then the watch.

**A run begun before version 0.2.0** (`ORCH status` says so): write `RUN/common.md` from the ledger (project root, `Run folder`, time of approval, request verbatim, project rules, other units). A worker whose line `started: …` in the event log names no `(contract <version>)` keeps its old contract: let it finish its brief, answer it as usual, only log the `progress` messages it still sends, and give every further unit, rework included, to a fresh worker. Ignore the idle notices you are still owed, and subscribe to no new ones. The old header line on Remote Control no longer matters.

## Stop

The stop belongs to the session that holds the run. If the ledger or `RUN/takeover/owner` names another session that `ListAgents` lists, write nothing and ask the user to give it there. If that session is gone, log the stop, then go through § Resume.

1. Log `stop requested: <the user's words>` before anything else. It holds, over every other rule and after the final report, until the user says to go on, logged as `stop lifted: <their words>`. While it holds, nobody gets work: no start, no replacement, no brief, remedy or rework, no answer that sets a worker going. A worker that exits becomes `stopped`. A `ready` still goes through acceptance, but a rework verdict makes it `stopped`, with the findings listed as unfinished.
2. To each living worker whose row is not over: `Stop for run <run-id>: finish or undo your current step so that files, git and reservation are consistent, then send your final report.` Add `If you never got brief <brief id>, just send: REPORT <worker> stopped <brief id>` if you have had no sign that it arrived. Log it with the row: `ORCH log RUN 'stop sent: wN' --row wN state=stopping`. Do not send it twice, unless the pane shows that it never arrived. A worker that never got any brief gets no message: set its row to `stopped`. Keep the watch running until each has reported, has exited or stays open as in step 3.
3. Close a pane only after the worker's final report, or once it has exited. One at a dialog, or one that does not answer, stays open: tell the user its state and pane, and when they say so, `ORCH close RUN wN --user '<their words>'`.
4. Final report (Phase 6), with every unfinished unit and every reservation still open.

After `stop lifted:`, a unit that is `stopped` and still wanted needs a new brief and a fresh worker, stated to the user first (rule 6).

## A worker is gone

herdr no longer finds it, and `ListAgents` does not list it. Tell the user, and log `exited: wN`, once.

- If it owned the commit lock, or the lock has no owner: next section.
- Row over: close it as Phase 6 says. Row `ready`: Phase 5 as usual, from the commits and the recorded report; only a rework verdict needs a replacement.
- Otherwise, unless a stop is in force: write the brief again under the next unused number, with the replacement's line of `brief-template.md`; state count and model (rule 6); `ORCH start RUN wM --replaces wN`, which closes the old row and carries the rework count over; confirm, dispatch, and close the old pane.

Never start a replacement while the old worker lives. If it is stuck, the user closes it, or has you do it (`ORCH close … --user`).

## The commit lock

`ORCH lock show RUN` names the owner, whether it lives, and what is staged and changed.

- **The owner is a living worker of this run**: leave the lock alone.
- **The owner has exited, or nobody is named** for two minutes: show the user the staged paths and the changed shared files. When they agree that those are dealt with, `ORCH lock clear RUN <owner>` (without a name if nobody is named); it refuses if the owner lives or is another by now. If it does not remove the lock, the user clears it by hand only where it says so; otherwise look again later.
- **A living worker names it as `LEFT BEHIND`**: that worker has given it up. Enter it once under `Items for the user` with path and error, and ask them to delete it by hand. Look again whenever the user says so and at each later event. If it then belongs to another living worker, it is theirs: tell the user not to touch it. Once it is free, log `sent: wN lock clear` with `--settle` for the item, and with `--row wN state=dispatched` if its row is `blocked`, then tell the worker that gave it up, if it still lives, before you send it anything else.

Until a lock question is settled, send nobody a step that needs the lock, and do not put the question to the user a second time.

## Other trouble

| What | Do |
|---|---|
| `ORCH start` ends at a dialog, or `ListAgents` does not list the worker | read its pane; a dialog goes to the user (rule 4) |
| `[Cross-session delivery notice]`: messages held or refused | usually another permission mode: read it in the worker's footer and tell the user. Never start a second worker over a living one |
| Idle, no report, and it does not answer one request for it | tell the user its state and pane |
| The watch says that herdr does not answer | tell the user; workers go on, but nobody sees a dialog or an exit until it is back. Start the watch again as usual: it says this only once |
| `ORCH` itself fails | tell the user the error, then `herdr-recipes.md` § Without `ORCH` |
