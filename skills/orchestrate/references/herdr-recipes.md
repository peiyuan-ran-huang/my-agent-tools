# herdr by hand

`scripts/orch.py` runs these steps; read this only when it fails or herdr behaves oddly. Seen with herdr 0.9.5. After an upgrade compare with `herdr --help` and see whether `ORCH status RUN` still shows every worker's state (`scripts/test_orch.py` tests the script against an invented herdr, not the installed one).

```bash
herdr agent list                                   # name, pane_id, agent_status of every agent
herdr pane current                                 # this session's pane
herdr pane split --current --direction right --cwd "<project root>" --no-focus   # first worker; then --pane <tallest run pane> --direction down
herdr agent start <worker> --kind claude --pane <pane> --timeout 120000 -- --name <worker>-<pane> \
  --permission-mode <your mode> --effort medium --append-system-prompt-file "<skill folder>/references/worker-contract.md"
herdr agent read <worker> --source recent-unwrapped --lines 140   # a new or just compacted session has a gap of empty lines above its input line
herdr agent wait <worker> --timeout 3600000        # idle, done or blocked; in the background
herdr pane close <pane>                            # only panes of this run
```

The effort levels stand in `EFFORT` in `orch.py`: `medium` for Opus, `high` with `--model sonnet`. Never add `--remote-control`.

## Without `ORCH`

Before any worker has started: offer an ordinary session. In a run: start nobody new and let those at work finish.

- Ledger: edit it by hand, with the time from `date -u +%FT%TZ`; a new item for the user as `- [ ] #<next number> <time> <text>`, with that number also in the header's `Last number for the user`.
- Watch: for each worker at work `herdr agent wait` as above; for an idle one it returns at once.
- Commit lock, the same folder as `ORCH` uses. Take: `mkdir RUN/commit.lock && (set -C; echo <worker> > RUN/commit.lock/owner)`; if `mkdir` fails, somebody holds it; if only the rest fails, `rmdir RUN/commit.lock`, and if that fails too, it is `LEFT BEHIND`. Release, only one's own: `rm RUN/commit.lock/owner && rmdir RUN/commit.lock`. Send the Claude workers both lines once. A Codex worker cannot be reached: tell the user its pane and what is still open there.

## Traps

- herdr starts claude through PowerShell with the arguments joined into one string: no argument after `--` may hold a space. `--cwd` of `pane split` may.
- At the folder-trust dialog `agent start` and `agent get` said `idle`, and only `pane list` said `blocked`.
- After a worker has exited, `agent get` answers `agent_not_found`, and its pane stays open as a plain shell (`agent_status` `unknown`).
- herdr knows a worker by its worker name or its pane id, not by its display name. Whether a pane keeps its id when the user moves it is not tested.
- While an agent works, `agent read` refuses more lines than one screen (`agent_not_idle`): use `--source visible`.
- The footer shows the permission mode (`auto mode on`) and `↓ to manage` while a background command or subagent of the session runs. The line above holds model and effort (`[Opus 5.6 ◔ medium]`).
- A session whose turn has ended but whose background subagents still run is `working` for herdr; above its input line stands `Waiting for N background agents to finish`.
- `herdr agent prompt` types as the user. `--timeout` needs `--wait`. At a dialog it answers `agent_blocked` and types nothing; without a change of state in five seconds, `agent_prompt_stalled`: read the pane, never type again blind. In Git Bash a text that begins with `/` becomes a Windows path unless `MSYS_NO_PATHCONV=1` is set. The Bash timeout has to be longer than herdr's.
