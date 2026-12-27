---
name: relay
description: "Keeps the state of a multi-session academic project (paper, revision, analysis, proposal, code) in files (.relay/): tasks, contract, decisions. Invoke only with /relay and a command: init, status, work, done, log, note, backlog, amend, reopen."
argument-hint: "<init|status|work|done|log|note|backlog|amend|reopen> [args]"
---

# Relay: project state across sessions

## Language

The script prints a few warnings and errors in Chinese (the author's working language). Pass them on in the session's language; tokens such as `tasks.json`, `log.md`, `done` and task IDs stay verbatim.

Runs only if `/relay` (any case) is the first token of the message, leading blank space aside; not inside code, quotes or examples, and not on words like relay, track, project or status. An unknown command → show the commands.

State lives in `.relay/` of the project root (default: the current folder), never in the conversation: after a break or a compaction read the files, not your memory. No relay there → suggest `/relay init`. Started exactly in the home folder → the script uses `~/.claude/.relay/`; it warns about a folder that only looks like home: ask the user before you go on.

**The script** keeps the state files; you do the thinking:

`python -I '<skill-dir>/scripts/relay.py' <command> --root '<absolute project root>' …` (`--help` lists the commands)

`tasks.json` and `log.md` are changed only through it (exception: the optional fields `progress`, `manuscript_ref`, `depends_on` of a task that exists: edit them, then run `status`, which checks the file), `config.json` and `contract.md` by you (read before you write). It prints `STOP:`, or a call, read or write that the command needs is refused or fails → end the whole command, do nothing that would follow, show the user the message; never retry on your own or repair the file: a half-written file is the evidence. `status` shows how far it came. Only a STOP about your own scratch file is yours to correct and run again.

## Commands

**init [project-root] [--type paper|revision|analysis|proposal|code|custom]** (a path with spaces is quoted; no type → ask, all six)
1. `look`. An earlier init broke off → go on at 2 and 3 without `init`; another type wanted → first replace `config.json` by `configs/<type>.json` of this skill (`custom`: `type` "custom", the other fields empty). A relay exists → ask "Existing relay (type: X, N/M done; K in_progress). Archive and start new Y relay? [Y/N]"; if K > 0 put first: `⚠️ Active in_progress task(s) will be archived without completion (contract.md + contract_history/ moved to archive dir). Confirm before proceeding.` N → stop. Y → `archive --to <new type>`; it writes the transition into `log.md`, which stays.
2. `init --type T`. Put in the project's name. `custom`: the user fills in `reviewers`, `evaluation_dimensions` (weights, sum 1.0), `defense_lines`, `task_structure`; show them the names in `references/defense-checks.md`, since others are only reported and skipped. No `task_structure` → first ask how the project breaks down.
3. Work out the tasks from `task_structure` with the user. **Once they agree**, write them as a JSON list to a scratch file: `id` (`paper-T1`), `title`, `priority` (lower = sooner), if useful `manuscript_ref` (revision), `depends_on` (analysis; list of ids), `progress: {sessions: [{date, summary}]}`. Then `tasks --file F` (later additions: `--add`).
4. In a git repository offer to add `.relay/` to `.gitignore`.

**status**: `status`, and pass on progress, drift messages, recent decisions, the current contract.

**work**
1. `next`. `IN PROGRESS` → show the contract and ask: **resume** / **done** / **blocked** (`block`); nothing else before that is settled. `NOTE: … depends on what is not done` → ask whether to take the named task first (`blocked` → `unblock` it; `no such task` → correct `depends_on` instead) or go on with this one. `NO PENDING TASK` → summary; suggest new tasks, unblocking (`unblock <id>`), or closing the project.
2. Write `contract.md`: scope, acceptance criteria, expected outputs, drawn from the task and the config's `task_structure`, `evaluation_dimensions` and `defense_lines`.
3. **The user confirms or changes it. Never start without that.** Then `start <id>`, and do the task as `CLAUDE.md` § Workflow says. Only the user triggers `done`; pause after each one.

**done**
1. No task in progress → say so and stop. Otherwise `references/defense-checks.md` for each of the config's `defense_lines`; report all results. A FAIL → list it with a fix and ask **continue** or **fix**; the checks advise, they never block.
2. `done <id>`; show the progress.

**log [message]**, also called **note**; **backlog [message]**: write the entry (first line the summary, then details) to a scratch file, `log --kind note --file F` or `--kind backlog`. No message → ask. Backlog is for what is left after a task and does not deserve one yet (`Grep '{backlog}'`); once its scope is clear it becomes a task whose contract names the entry.

**amend [reason]**: the scope of the task in progress changes. No reason → ask. `amend --reason='…'` keeps a snapshot (here and in `reopen`: if a reason begins with `/`, also after a quote, a bracket or `word=`, put a plain word and a space before it, or Git Bash turns the `/` into a path); then the user edits `contract.md`, or you with them, never on your own. The status stays, and an amend that nobody edited blocks nothing.

**reopen <task-id>**: only if the new work belongs to the old task; separable work becomes a new task. `reopen <id> [--reason='…']`; then tell the user which contract stands there now. It prints a `NOTE` (restored from before the last amend) → show the user that contract and the file with what `contract.md` held before, if one is named, and let them choose before the work goes on. No snapshot, or finished without a contract → offer to write it anew as in `work` 2, for the user to confirm.

**review**: not built. Suggest calling domain-reviewer, r-reviewer or proofreader by hand, as the config's `reviewers` say.

## Conventions

- **`log.md`** has two kinds of entry. Channel A, `### <date> -- [<task-id>] completed:` or `reopened:`, is written by the script only, and `status` compares it with `tasks.json`, from the last `## Phase transition:` on. Channel B, `### <date> -- {note|phase|backlog|amend|wnf} …`, is free text and never counts. Append only. Above 500 lines the script moves all but the last 200 to `log_archive_<date>.md`.
- **Limits**: 1 task in progress, 50 tasks.
- **Won't-Fix Register**: a flaw the user accepts within a task stands in `contract.md` under `## Won't-Fix Register` as `- WNF-1 <dim>: <description>. Reason: <rationale with its source>. Path: <1|2|3>` (1 = fix later, 2 = accept, 3 = pass on upstream; as in `qc`). Never delete an entry: mark it `[resolved <date>]`. Log each addition or change with `log --kind wnf --file F`.
- `.relay/` stands alone: deleting it, which is the user's to do, removes everything.
