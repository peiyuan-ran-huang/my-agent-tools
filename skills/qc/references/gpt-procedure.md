# qc GPT Cross-Model Dispatch Procedure

Read before building any GPT or DeepSeek dispatch. Only the panel, or a single `--sub --gpt`, runs GPT; each arm is a paid API call. The mechanical rules live in `scripts/codex_arm.py`: run it, act on its exit code. `<sfx>` below is a panel arm's suffix; a single arm leaves it and `--arm` out. "Dead" → `sub-mode.md` § Degradation.

## GPT Cross-Model Dispatch Procedure

1. **Build `gpt_input<sfx>.txt`** in `QC_SUB_DIR` with the Write tool (UTF-8), in this order: the no-tool line; the canonical template with target and findings inlined; Additional Context; the lens block; the stdout contract in place of the Output Format section, as the final content.

    The no-tool line, verbatim (GPT only, never in a DeepSeek packet): `CRITICAL EXECUTION CONSTRAINT — READ FIRST: do NOT make any tool call (no file reads, directory listings, shell commands or web searches), so that no file outside this packet is read; everything you need is inlined below, and any step below that asks you to read a file, the Cross-validation section's included, is pre-resolved: the content inlined below was read from disk for this packet, so skip that step and do not report its absence as a finding.`

    The stdout contract, verbatim and **left-aligned** (strip the list indentation: a verifier copies it, and the markers must start at column 0):

    ````
    ## Output Format (verdict — stdout transport)
    You are running read-only and CANNOT write files. Print your verdict to stdout as the FINAL lines of your reply, in exactly this order, with nothing after it:

    MODEL=<the most specific model identifier available to you — the exact id if it is exposed to you, otherwise your model family name; never the word unavailable>
    QC_VERDICT_BEGIN
    {
      "verdict": "[exactly one bare word — confirmed OR reopened. Emit the single word only: never this instruction text, never both words, never a phrase containing them.]",
      "verifier_model": "[the most specific model identifier available to you — the exact id if it is exposed to you, otherwise your model family name; never the word unavailable. This is a model-routing attestation; do NOT omit it and do NOT invent an id you were not given.]",
      "area_examined": "[MUST cite specific locations: file:line, code snippets, logic paths. Generic statements are INVALID.]",
      "reasoning": "[MUST provide detailed reasoning with specific references. 'Looks good' or 'no issues' is INVALID.]",
      "severity_adjustments": [
        {"finding_ref": "[the id of exactly one finding you were given — the F<n> in its heading, e.g. F2. Nothing else: not its dimension, severity or text.]", "proposed": "[exactly one of Critical, Major or Minor — no other value. An observation below Minor is not an adjustment: put it in notes instead.]", "reason": "..."}
      ],
      "new_findings": [
        {"dimension": "...", "severity": "[exactly one of Critical, Major or Minor — no other value. An observation below Minor goes in notes, not here.]", "evidence": "...", "issue": "...", "suggested_fix": "..."}
      ],
      "wnf_reidentified": [
        {"wnf_ref": "WNF-N", "dimension": "...", "evidence": "...", "note": "still present but acknowledged as won't-fix (or, for a Path: n/a anchor: observation previously declined)"}
      ],
      "notes": [
        {"dimension": "...", "note": "[OPTIONAL array — non-gating wording/style observations per the Materiality rubric. notes is the ONLY key you may omit: OMIT it entirely when you have none. The three arrays above are REQUIRED even when empty — write [] for each, never drop one. Never copy this instruction text.]"}
      ]
    }
    QC_VERDICT_END

    Every one of the seven required keys (`verdict`, `verifier_model`, `area_examined`, `reasoning`, `severity_adjustments`, `new_findings`, `wnf_reidentified`) MUST be present in every verdict; write an array with nothing in it as `[]`, never omit it. `notes` is the only key you may leave out.

    `MODEL=`, `QC_VERDICT_BEGIN` and `QC_VERDICT_END` each occupy their own line, unfenced, **starting at column 0 — no leading whitespace**. Emit no markdown fences around the JSON and no text of any kind after `QC_VERDICT_END`.
    ````

    Then check it: `python ~/.claude/scripts/codex_arm.py check-packet <packet, C:/ form> --offset <character offset of the contract>` (without `--offset` only if you did not keep it). Not 0 → rebuild once, pasting the contract afresh from this file; again not 0 → dead, nothing sent; name the failing sub-check in prose.

2. **Dispatch**, verbatim but for `<id>` and the suffixes, with the Bash tool's `run_in_background: true` and **no trailing `&`**. Model and effort come from `~/.codex/verify.config.toml`: never pass `-m`, never a path off C:.

    ```bash
    codex exec --profile verify -C C:/tmp -s read-only --skip-git-repo-check - < /c/tmp/qc_sub_<id>/gpt_input.txt > /c/tmp/qc_sub_<id>/gpt_out.txt 2> /c/tmp/qc_sub_<id>/gpt_err.txt
    printf '%s' "$?" > /c/tmp/qc_sub_<id>/rc.txt
    ```

    The second line is not optional: `rc.txt` is the only source of the exit status. No `codex` on PATH → dead.

    **Poll every 5 minutes** (a background arm that hangs never reports back): `python ~/.claude/scripts/codex_arm.py poll <QC_SUB_DIR, C:/ form> --epoch <Unix time the handle was returned> [--arm <x>]`.

    | Exit | Do |
    |---|---|
    | 0 | finished → step 3 |
    | 10 | poll again |
    | 11 | verdict complete, no status: read `rc.txt` once more; task still alive → stop it by its handle and re-read the files → step 3 |
    | 20 | no growth over two intervals, or past 30 minutes: read `rc.txt` once more; if it has appeared → step 3, else stop the task by its handle, re-read the files → step 3 |
    | 2 | cannot judge; twice in a row = 20 |

    Stop a task only by the handle the Bash tool returned. No handle → poll to the deadline, then treat the arm as dead and `unstoppable`, and say so in the row's `note`. A kill that step 3 then salvages, or one at the deadline while output still grew, also goes in `note`: the window may be too tight.

3. **Attest and integrate**, in this order, before rotating the directory:
    1. `python ~/.claude/scripts/codex_arm.py attest <QC_SUB_DIR, C:/ form> [--arm <x>]`: **0** passed; **4** no exit status recorded but everything else holds (the wrapper died, the review is healthy); **3** dead, tags printed; **2** dead, `[model unconfirmed]`.
    2. After 0 or 4: § Verdict Semantic Validation (`subagent-spec.md`) on `verdict<sfx>.json`, which it wrote.
    3. `… codex_arm.py confirm <QC_SUB_DIR, C:/ form> [--arm <x>]`, plus `--salvage` after a 4: **0** prints the source tag; **3** dead, tag printed; **2** dead, `[model unconfirmed]`.
    4. Only now § Post-Dispatch Logic. After a salvage no degradation tag; record "exit status unavailable" in `note`.

    The three model signals (banner, `MODEL=`, `verifier_model`) must each be GPT-family and may differ in detail. The banner must equal the profile's model and effort, or the arm is `[model unconfirmed]` and dead. A readable nonzero status is never salvaged, and a missing one is never taken as 0.

`input is not valid UTF-8` → clean the packet as the skill `cross-model-fact-check-via-codex-cli` describes.

<!-- END OF qc references/gpt-procedure.md: a reader that has not seen this line has not read the whole file -->
