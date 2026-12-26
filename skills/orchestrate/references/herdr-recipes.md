# herdr recipes for the orchestrator

These commands were observed working on the author's Windows machine on 2026-11-03: herdr v0.9.5, Claude Code v2.1.317, a smoke test with one worker and a drill with two. Re-check the syntax with `herdr --help` after an upgrade.

## Preflight

```bash
test "${HERDR_ENV:-}" = 1 && echo herdr-ok
herdr agent list
herdr pane current   # this session's pane: pane_id, cwd
```

`herdr agent list` shows every agent, with its session UUID. `ListAgents` shows the sessions you can message, and its first line gives this session's own address.

## Open a pane and start a worker

```bash
herdr pane split --current --direction right --cwd "<project root>" --no-focus
# parse the new pane id from the JSON result; do not guess it

herdr agent start <worker> --kind claude --pane <pane-id> --timeout 120000 -- \
  --name <worker>-<pane-id> --permission-mode <orchestrator's mode> --effort medium \
  --append-system-prompt-file "<your-home>/.claude/skills/orchestrate/references/worker-contract.md"
```

- `--effort medium` is the level SKILL.md Phase 3 step 3 sets for a worker started without `--model`, as here; with `--model sonnet` it is `--effort high`. Pass another level only for a worker whose departure meets that step's approval condition.
- Never add `--remote-control` or `--rc` to a worker's arguments: workers are started without that flag (whether they connect anyway depends on auto-connect). Start none until the auto-connect question of SKILL.md Phase 0 step 7 is settled for the run and that step's check just before each start allows it.
- `agent start` returns only once herdr sees the agent ready for input; the herdr skill says a worker blocked during startup makes it return `agent_not_ready`. In the 2026-11-08 drill it returned `agent_started` with `agent_status: idle` while the folder-trust dialog was up (n=1). So its result alone does not show that the worker is ready; SKILL.md Phase 3 step 4's `ListAgents` check does.
- `--name` sets the session's display name. That name is its `ListAgents` address and the pane's terminal title. A worker's display name is its worker name, a hyphen and its pane id (SKILL.md Phase 3, worker names); herdr knows the worker only by its worker name or its pane id. In the 2026-11-12 trial, `--name myproj-3f2a-w14-w35:p1B` passed the PowerShell start whole, `ListAgents` listed `myproj-3f2a-w14-w35:p1B` about ten seconds after the start (not in the first seconds), and `herdr agent get myproj-3f2a-w14` found the agent (n=1).
- A headless probe on 2026-11-03 confirmed that `--append-system-prompt-file` injects its text. It goes into the system prompt rather than the conversation, so compaction should not summarise it away. This is expected behaviour, not yet tested through an actual compaction.
- A run's worker panes form one column (SKILL.md Phase 3 step 2). While any worker pane of this run is open, a live worker's or an exited worker's leftover shell, split down from the tallest, the lowest of the tallest on a tie: `herdr pane split --pane <run pane> --direction down --cwd "<project root>" --no-focus` (used in the 2026-11-03 drill). Only when none is open, split right from your own pane as for the first worker. `herdr pane layout --pane <pane-id>` lists the panes of that pane's tab, each with `rect` `x`, `y`, `width` and `height`, and answers `pane_not_found` for a pane that is not open; the run's panes form one column when they share `rect.x` and `rect.width` (seen 2026-11-12, read from another pane of the same tab, n=1) and all of them are in one such list: a run pane missing from it that still answers is in another tab. `herdr pane current` returned the caller's pane while focus was in another workspace (2026-11-12, n=1). Whether herdr keeps a pane's id when the user moves the pane is not tested.
- Keep every argument after `--` free of spaces. herdr starts claude through PowerShell `Start-Process` with the arguments joined into one string; the 2026-11-03 drill's pane showed `Start-Process -FilePath claude -ArgumentList '--name drill-1b72-w1 --permission-mode auto ...'`. An argument with a space would probably be split (not tested). The `--cwd` of `pane split` may contain spaces.
- A project folder that was never opened in Claude Code stops the first worker at the folder-trust dialog, and `agent start` may return `agent_not_ready` or, as in the 2026-11-08 drill, `agent_started` (previous bullet). That dialog is the user's (SKILL.md rule 4). Once the user answers it, later workers in the same folder start without it (drill, 2026-11-03).

## Dispatch and watch

- Dispatch with `SendMessage` (`to: <worker>-<pane-id>`, the whole display name, `notify_when_idle: true`). Do not dispatch through `herdr agent prompt`.
- An idle notice arrives once per subscription and expires after 12 hours. If the worker is already idle when you subscribe, the notice comes at once (cross-session messaging docs), so do not subscribe to a worker that is waiting for the human. A subscription that ends before the worker goes idle produces an expiry notice instead (SendMessage tool description). While the orchestrator is mid-turn, the notice is delivered at its next turn boundary. Notices can also arrive late: in the 2026-11-03 drill, one for an already-accepted worker came about 19 minutes after the turn it reported.
- To inspect a worker:

```bash
herdr agent get <worker>
herdr agent read <worker> --source recent-unwrapped --lines 80
herdr agent read <worker> --source recent-unwrapped --lines 14   # includes the status line and footer
```

- The claude-hud status line shows the model and effort (for example `[Opus 5.5 ◕ xhigh]`), and Claude Code's footer below it shows the permission mode (`auto mode on`). Seen on the orchestrator's own pane, read by pane id, 2026-11-04 (n=1). Reading that pane by the session's display name returned `agent_not_found`; `herdr pane current` gives the pane id.

## herdr agent prompt (not a fallback)

Never use it in place of a failed `SendMessage` (SKILL.md § Degradation): it types as the user and sets up no idle notice, so nothing would tell the orchestrator when the worker finishes. Notes for a use the user asks for, and for `/compact` (next section):

```bash
herdr agent prompt <worker> "<text>" --wait --timeout 120000
```

- `--timeout` requires `--wait`. The command fails without it.
- It types as the user. Never use it to answer a dialog or to send a slash command that changes configuration. The one command the orchestrator types on its own judgment is `/compact` (next section).
- It returns `agent_blocked` when the worker is at a dialog. That is the human's dialog.
- From Git Bash, a text that starts with `/` is rewritten as a Windows path before herdr sees it: in the 2026-11-08 drill `/exit` reached the worker as `C:/Program Files/Git/exit`. Set `MSYS_NO_PATHCONV=1` for that command.
- In the smoke test, its result showed `"focused":true` (n=1). It may move focus.

## /compact into a worker (SKILL.md § Compacting a worker)

```bash
herdr agent get <worker>                              # agent_status idle or done; pane_id is the ledger's pane for this worker
herdr pane list --workspace "$HERDR_WORKSPACE_ID"     # that pane's agent_status idle or done too
herdr agent read <worker> --source recent-unwrapped --lines 40   # input prompt, no dialog, no background task running
MSYS_NO_PATHCONV=1 herdr agent prompt <worker> "/compact" --wait --timeout 300000
herdr agent read <worker> --source recent-unwrapped --lines 20   # the compaction is done
```

- `herdr agent get` returns the worker's `pane_id` and `agent_status` (seen on a worker's own agent, 2026-11-16).
- Without `MSYS_NO_PATHCONV=1`, Git Bash would turn `/compact` into a Windows path, as it did `/exit` (previous section), and the worker would receive that path as a prompt.
- With a focus line the text is one argument: `"/compact focus on <brief path>, step <step>"`. Claude Code accepts `/compact [instructions]` (`code.claude.com/docs/en/commands`, read 2026-11-16); the focus form has not been tried on a worker.
- `--wait` returns at the first settled `idle`, `done` or `blocked` state; a prompt that causes no state change within five seconds returns `agent_prompt_stalled` (herdr skill). On a stall, a timeout or any other error, read the pane before anything else and never type the command again blind.
- `agent_blocked` means a dialog: type nothing, it is the human's (SKILL.md rule 4).
- Give the Bash call that runs the prompt a `timeout` above herdr's `--timeout` (for example 310000 ms; the Bash tool's default is 120000 ms), or the call ends before herdr does and its result is lost.
- Evidence: the owner reported on 2026-11-16 that they had verified the operation with another project's orchestrator (their report; how it was typed there is not recorded here). Not otherwise tried by this skill's author.
- After a compaction Claude Code says the system prompt still applies and re-attaches at most the start of each invoked skill, up to 5,000 tokens each and 25,000 in all, oldest dropped first (`code.claude.com/docs/en/context-window`, read 2026-11-17). It does not say whether text added with `--append-system-prompt-file` counts as that system prompt, nor whether deferred tools loaded through ToolSearch stay loaded; the orchestrator of one run reloaded `SendMessage` through ToolSearch after each of its own compactions. Hence the compaction note's wording.

## Close

```bash
herdr pane list --workspace "$HERDR_WORKSPACE_ID"   # every pane, with pane_id, agent and agent_status
herdr pane close <pane-id>   # only panes this run created
```

Seen in the 2026-11-08 drill (herdr 0.9.5, two throwaway workers, n=1):

- Once a worker has exited, `herdr agent get` returns `agent_not_found` for both its name and its pane id, and `ListAgents` no longer lists it. Its pane stays open as a plain shell: its `pane list` entry has no `agent` key and shows `agent_status` `unknown`.
- Closing that pane did not disturb a replacement worker in a sibling pane split from it. Closing a pane that is already closed returns `pane_not_found`.
- While a worker sat at the folder-trust dialog, `agent start` and `agent get` said `idle` but its `pane list` entry said `blocked`.
