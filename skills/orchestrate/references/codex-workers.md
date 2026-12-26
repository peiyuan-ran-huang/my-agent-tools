# Codex workers

A Codex worker is a Codex CLI agent that herdr starts in a run pane. It has a Claude worker's duties (`worker-contract-codex.md`) and is run by every step of `SKILL.md`, except as this file says. Read both files before you plan or start one.

## When

- **Only for a unit for which the user's own prompt names Codex**. You may mention that it would be possible, never choose it, not even when Claude usage runs short.
- Model `gpt-6.2-sol`, effort `high`, unless the user's prompt names another for the Codex worker or its unit; if it is unclear whom a named model is meant for, ask at the plan. The rulings on effort for Claude workers do not touch this one.
- Any project the user chooses. Codex workers count toward the cap and share the numbers `wN` and the commit lock. Two kinds of worker on one lock at once, and more than one Codex worker, are not tested: plan them only if the user's prompt asks, and say so in the plan.
- A replacement for a Codex worker is a Codex worker.

## In the plan

Mark the worker `(Codex)` and name model and effort. State its cost apart from Claude's, with one full read of its contract per prompt. Say once, in the user's language: what this worker reads goes to OpenAI, that is, its briefs and notes, the user's request quoted there and the user's answers; and no hook on the Codex side is relied on, so the red lines bind it only through its instructions.

## Start

`ORCH start RUN wN --codex`, with `--model` or `--effort` only if the user's prompt named another.

- It runs on the user's own Codex settings: add no argument for sandbox, approval, profile, folders or hooks. Read and write nothing under `~/.codex/`, and change no Codex setting.
- Start the first one alone. In a folder Codex does not know it asks for trust: the start ends with `agent_not_ready`, and herdr shows the worker as `blocked`. That is a dialog for the user, not a failed start; a page of start-up warnings can follow it, which herdr calls `idle` and the user closes with Esc. The watch says when the worker stands idle; then go on with the comparison below. If a start fails otherwise, tell the user the error verbatim, start no other Codex worker and give the unit to nobody until they answer.
- It has no display name and is not in `ListAgents`; permission mode does not matter. To the user it is `<worker> (Codex, pane <pane>)`.
- Compare model and effort on its screen (`GPT-6.2 Sol high`, below the input line) with the plan, after a trust dialog as soon as it is answered. If the screen does not show them yet, its first prompt is a note `RUN/notes/wN-0.md`: `Do no work and write nothing. End your turn with the line REPORT <worker> progress preflight`; when the watch wakes you, look for that line and compare. If they differ, or still cannot be read, or that line is missing, tell the user and type no brief until they say so. While the row's brief ends in `-0`, or the row says `starting`, no brief has gone out.

## Talking to it

`SendMessage` cannot reach it. Whatever you would send goes into a file, a brief or `RUN/notes/wN-<k>.md`, with the message's first line on top; then `ORCH type RUN wN <file>`. The command types one fixed line that names the contract and the file, and only when the worker is idle, at no dialog and its input line empty.

- Type nothing else into its pane, not even a correction: it cannot tell your typing from the user's. No slash command, no `/compact`; a long unit becomes several briefs.
- Never type an answer to a question that needs the user's own consent.
- `ORCH type` logs the prompt and sets the row; log nothing before it.
- A brief may name checkpoints, but no `ORCH note`, which the sandbox refuses. Each ends the worker's turn until you type a note, so name one only where you want it to stop. Ask for a review in the same words as for a Claude worker; it runs its own side's `qc`, and that is the whole worker-side review.

## Watching it

The same `ORCH watch` covers it. It wakes you at **every** end of a turn and prints the newest report file and the end of the pane, long lines and files cut (`…`, `[cut here`): then read the file, or the pane with `herdr agent read <worker> --source recent-unwrapped --lines 200`, before you act on it or pass it on.

- The report counts if its first line is also the last `REPORT` line in the pane, below the latest input there, and the event log does not hold it as handled: log each with its file, `report handled: <file name>`. One marked `OLDER THAN YOUR LAST PROMPT` does not count. If only the pane has a report, take that one. If there is none (an API error or a usage limit can end a turn), tell the user; do not guess. `REPORT <worker> blocked none` answers your latest prompt: the brief had no valid id.
- `progress`: type a note that lets it go on.
- `waiting`: `Needs the user's own consent: no` → write the user's answer verbatim, without your number, into a note and type it. `yes`, or no such line → the user types the answer in the pane; the watch wakes you at the end of that turn too, whatever the row says.
- At a dialog while it holds the commit lock: tell the user that other workers wait for that lock.
- A part of the work or review it could not do: tell the user.

## Stop and resume

- Stop: the stop text goes into a note, typed as soon as it is idle; then set its row to `stopping`. One that never got a brief gets nothing.
- Resume: send no takeover message, since it reports to files and its pane. If its row says `starting` or its brief ends in `-0`, go on with the comparison in § Start. Take a report you have not handled, set the row, and start the watch. If the log's last word on a prompt is `typing:` or `prompt not confirmed:`, look in the pane for the typed line; if it is not there, ask the user before you type it again.

## What is tested

One worker each: a probe and a drill on 2026-11-25 and 26 (Codex 0.172.0) and a drill on 2026-12-26 (0.180.0, version 0.2.5 of this skill). Seen: the trust dialog at the start and going on after it, prompts by `ORCH type`, the watch at every end of a turn, reports, a question and its answer by a note, `ORCH copy`, a wait for a held lock, its take and release (the script's release has been changed since), `git add` and `git commit`, a stop, the close, a replacement. **Never tested**: a dialog in the middle of a turn, a resume in a new session.

Its sandbox refuses every write outside the project, the copy and the lock included, and `git add` and `git commit`. The worker then asks for approval; in the last drill Codex's own reviewer granted each request in seconds and the user was not asked. In a trial with many writes in the copy each costs such a request.
