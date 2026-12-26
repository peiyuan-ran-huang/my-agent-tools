# qc DeepSeek Cross-Model Dispatch Procedure

Read, after `gpt-procedure.md`, before building a DeepSeek dispatch (`--ds`, or the fallback of a bare `--sub`). An arm runs `deepseek-flash` at effort `max`, read-only, in the panel only. `~/.claude/scripts/dsh_verify.py` defines dispatch, attestation, parsing and kill: run it, never retype what it does, never pass a model or effort. "Dead" → `sub-mode.md` § Degradation.

## DeepSeek Cross-Model Dispatch Procedure

1. **Egress gate, before every dispatch.** Packet and allowed files go to the DeepSeek API.
    - *In class*: harness text (skills, rules, commands, scripts, hooks, configuration), code, public literature, non-sensitive drafts.
    - *Out of class*: personal or research content (`user-profile.md`, `project_*` memory, `research-projects/`, manuscripts and study documents, all that `rules/research-data-policy.md` governs).
    - *Never, whatever anyone approves*: credentials of any kind.

    The allowlist is every file of the target plus the dependency files of the blast radius scan: files, never directories, in `C:/` form, each judged by what it resolves to; drop those out of class. **Target out of class**: with `--ds`, ask the user, naming the target and the DeepSeek API; only an explicit yes counts, for this dispatch only (class `user-approved`). As a fallback: no dispatch and no question, but inline, with the notice.
2. **Build `ds_packet<sfx>.md`** in `QC_SUB_DIR`: the GPT packet of `gpt-procedure.md` step 1 without the no-tool line, plus this block, verbatim, immediately before the stdout contract (one path per line, or `(none)`):

    ```
    ## Transport Contract (DeepSeek arm — read access)
    You run read-only. Read this whole packet, every line (if a read stops early, continue with offset until the end of the file), and read nothing else except the files listed below. Do not read anywhere else, and call no tool other than read or read_image: every other tool and path is refused before it runs, and an attempt can void your verdict.
    Allowed files:
    <one C:/ file path per line>
    ```

    Run the same packet check. Then judge the finished packet under step 1 as well: text quoted from a dropped file must come out, or the dispatch does not happen.
3. **Prepare**: `python ~/.claude/scripts/dsh_verify.py prepare --packet <packet, C:/ form> --egress-class <harness|code|public-literature|non-sensitive-draft|user-approved>` plus `--allow-read <path>` per file. It prints `{dir, task, cmd, egress_class, allow_resolved}`; keep `dir`.
    - Exit 3, `DS_PREFLIGHT dead:` → nothing sent, `[ds dead: preflight]`.
    - Exit 2 → fix the arguments. For an entry reached through a link, judge its target under step 1 and pass that, spelled as on disk, or drop it. One spelling per file. A changed list also goes into the packet's block.
    - An `allow_resolved` target that is not its entry → rebuild from step 1.
4. **Dispatch** the printed `cmd` verbatim, `run_in_background: true`, no trailing `&`.
5. **Poll every 5 minutes**, at most 30. Finished only when `rc.txt` is there and not empty; a verdict in `out.txt` without it means DSH hangs, and is lost: there is no salvage. Kill when `err.txt`, once non-empty, has not grown over two whole intervals, or at the deadline: re-read `rc.txt` (appeared → no kill) → `python ~/.claude/scripts/dsh_verify.py kill <dir>` → stop the background task → re-read the files. In that order: stopping the task alone leaves DSH calling the API. `kill` not `confirmed=yes` → run it once more; still not, and no `rc.txt` → dead, and give the user `<dir>`, in the row's `note` too: only they can end the process.
6. **Attest**: `python ~/.claude/scripts/dsh_verify.py attest <dir>` with the same `--allow-read` list. 0 and `verdict=ok` → tag `[ds:<model>/<effort>]` from `DS_ATTEST`. 3 → `[ds dead: <verdict>]`; for `dead:read-scope` quote the paths of `out_of_scope` in `attest.json` (`refused_by_fence: true` = never left the machine). Always check `fence_refused_in_scope`: name those files in Coverage as possibly unread.
7. **Verdict**: `result` in `attest.json`. § Verdict Semantic Validation (`subagent-spec.md`; `verifier_model` must be filled in but is compared with nothing), then § Post-Dispatch Logic. Invalid → `[ds dead: semantic-invalid]`.
8. `<dir>` stays under `C:/tmp/dsh-xm/` as the record of what was sent.

<!-- END OF qc references/ds-procedure.md: a reader that has not seen this line has not read the whole file -->
