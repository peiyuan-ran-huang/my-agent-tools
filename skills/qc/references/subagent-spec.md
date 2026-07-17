---
name: qc-subagent-spec
description: Full canonical subagent prompt template, post-dispatch cross-check logic, fill-in field definitions, and Additional Context constraint for the qc skill's --sub mode. Loaded on-demand when executing --sub; not required for reviews without --sub.
type: reference
parent_skill: qc
---

# qc Subagent Counterfactual Mode — Full Specification

This is the detail reference for the `qc` skill's `--sub` (Subagent Counterfactual Mode). The `qc/SKILL.md` body contains the per-round behavioral rules (dispatch if/else, confirmed/reopened blockquotes, Subagent Specification, Degradation, Output Format Change). This file contains the quasi-static content extracted from SKILL.md (v1.6 onward; in v2.0.0 the `--sub` input file was renamed `findings_temp.md` → `qc_input_temp.md` and the GPT dispatch procedure was moved here) to reduce per-load token cost:

- **Post-Dispatch Logic** — verdict retrieval (file transport) + full pseudocode (WNF protection, cross-check, reopen handling)
- **Canonical Subagent Prompt Template** — verbatim template the main agent must use
- **GPT Cross-Model Dispatch Procedure** — the verbatim `--gpt` Codex steps (the behavior rules stay in `qc/SKILL.md`)
- **Fill-in Field Definitions** — the 5 `{{...}}` placeholders
- **Additional Context Constraint** — rules for optional main-agent context section

## Subagent Working Directory (QC_SUB_DIR)

Setup + cleanup mechanics for the `--sub` temp files (moved from `qc/SKILL.md` § Subagent Specification in v2.0.0 to cut the fixed non-`--sub` read cost). The main agent runs these; the safety-critical constraint is the **literal `/c/tmp/qc_sub_<id>` path form**.

- **Session directory**: At the first subagent dispatch in a session, generate a session-unique working directory: run `echo "$(date +%s)_${BASHPID}_${RANDOM}"` via Bash to obtain a unique ID (includes PID to prevent same-second collisions across parallel Claude Code sessions), then use `/c/tmp/qc_sub_<id>/` as the working directory (Git Bash MSYS form, e.g., `/c/tmp/qc_sub_1776000000_4321_12345/`). Runtime scope: Windows with Git Bash (this skill's personal-use environment — `/c/tmp/` (MSYS form of Windows `C:\tmp\`) is Windows-specific; if porting to a non-Windows runtime, replace path root with `/tmp/` and verify `${BASHPID}` support, substituting `$$` if unavailable). Store this path as `QC_SUB_DIR` and reuse it for all subsequent subagent dispatches within the session. In loop mode, each round's cleanup and next round's write use the same `QC_SUB_DIR`. On a `--resume` continuation (`qc/SKILL.md` § Loop State Persistence & Resume), generate a FRESH directory in the resuming session — never reuse the interrupted session's `QC_SUB_DIR` (it may have been purged, and its ID embeds the dead session's PID). The same unique-ID generation is also borrowed by the loop-state file's `<session-id>` (generated independently there — a loop-state ID is never coupled to an actual `--sub` dir). **Inline the literal expanded path** (e.g., `/c/tmp/qc_sub_1776000000_4321_12345/`) in all subsequent `rm -rf` / `mkdir -p` / `cp` calls — do NOT reuse `$QC_SUB_DIR` variable in those commands. The literal-path form lets the user's `Bash(rm -rf /c/tmp/*)` allow rule prefix-match the command, avoiding Claude Code's internal dangerous-rm trigger on `$VAR/*` glob patterns.
- **Startup cleanup**: Before writing temp files, **wipe and recreate** the directory using this command **verbatim** (substitute only `<id>` with the actual session ID — this is a literal copy-paste template, not a description of intent):

    ```bash
    rm -rf /c/tmp/qc_sub_<id> && mkdir -p /c/tmp/qc_sub_<id>
    ```

    This clears stale files from crashed sessions and stays within the `Bash(rm -rf /c/tmp/*)` allow-rule fast path. **Forbidden forms** (each independently triggers a permission popup; do NOT use any of these even when "they look equivalent" — empirical N≥3 across parallel sessions through v1.7.8):

    - **Path form**: `C:/tmp/...` / `c:/tmp/...` / `C:\tmp\...` / `~/tmp/...` / `$TMP/...` / `$TEMP/...` / `\\?\C:\tmp\...` / `\\.\C:\tmp\...` — only `/c/tmp/...` (Git Bash MSYS lowercase forward-slash form) matches the allow rule's literal string prefix. Windows uppercase form is the most common drift.
    - **Suffix glob**: trailing `/*`, `/.*`, `/**`, `/{a,b}` — Claude Code's internal dangerous-rm hook fires on any `<path>/*`-style pattern regardless of allow rules.
    - **Variable indirection**: `$QC_SUB_DIR`, `${QC_SUB_DIR}`, `"$QC_SUB_DIR"`, `$(echo /c/tmp/...)` — allow rule matches by literal string prefix; unexpanded variables fail.
    - **Command position**: `rm` must be the first token. No `cd /c/tmp && rm ...`, no `QC_SUB_DIR=... && rm ...` assignment prefix, no `pushd && rm`. If you need `$QC_SUB_DIR` elsewhere in the same flow, separate into two Bash calls.
    - **Command mode**: `rm -rf <dir>/*` (keeps dir + glob — most common drift), `rm -f <dir>/*` (file-only + glob), `find <dir> -delete` (different binary, fails allow rule). Only the wipe-and-recreate template above is permitted; do not "improve" it.

    These constraints apply to ALL Bash commands referencing `QC_SUB_DIR` — `rm`, `mkdir`, `cp`, `echo`, `find`, `ls`, `cat`, etc. Always inline the literal `/c/tmp/qc_sub_<id>` path; do not invent variants because they "should be equivalent".
- **Cleanup** (after integrating each subagent result): **wipe and recreate** the directory using the same verbatim template as Startup cleanup:

    ```bash
    rm -rf /c/tmp/qc_sub_<id> && mkdir -p /c/tmp/qc_sub_<id>
    ```

    In loop mode, run after each subagent round, not just at loop exit. **All Forbidden forms above apply identically here** — path form / suffix glob / variable indirection / command position / command mode. In particular, do NOT emit `rm -rf C:/tmp/qc_sub_<id>/*` (Windows uppercase + `/*` glob) or `rm -rf /c/tmp/qc_sub_<id>/*` (MSYS form + `/*` glob); the former is the most common observed drift (empirical N≥3 across pre-v1.7.9 sessions).

## Post-Dispatch Logic

The simplified dispatch if/else remains in `qc/SKILL.md` § Subagent Counterfactual Mode → Dispatch Logic. After `dispatch_subagent_counterfactual()` returns, the main agent executes this post-dispatch full pseudocode:

> **Verdict retrieval (file transport, v1.11.0)**: `dispatch_subagent_counterfactual()` "returns" when the subagent's turn ends. The main agent then **Reads `QC_SUB_DIR`/`verdict_temp.json` and parses it as `result`** — the subagent's final chat message (expected to be exactly `done`) is NOT a verdict channel and is ignored regardless of content. Read the verdict file BEFORE the per-round Cleanup wipe (`qc/SKILL.md` § Subagent Specification → Cleanup deletes it). File missing, unreadable, unparseable, missing required fields, or markdown-wrapped content *inside the file* → degraded per `qc/SKILL.md` § Degradation (`[degraded: subagent JSON invalid]`, no retry; do NOT salvage a verdict from the final chat message). Rationale: final-message transport was empirically unreliable — prose-preamble and fence-wrap violations persisted despite strengthened byte-level anchors (pitfalls.md "Subagent JSON markdown-wrap despite explicit fence-ban" entry, main + preamble variant; 2026-06-10 evidence: 4/4 message-transport violations across two L4 loops in one session vs 2/2 file-transport compliance) — the file channel decouples the verdict from the first-byte position that the chat message's narrative impulse contends for.

```python
# After dispatch_subagent_counterfactual() returns:
if result.source == "subagent":  # source is synthesized by the main-agent wrapper (not a subagent-returned field); guard is defensive for future dispatch variants
    # WNF protection applies to BOTH severity_adjustments and new_findings — filter adjustments first
    safe_adjustments = [adj for adj in result.severity_adjustments if not matches_wnf_register(adj, wnf_register)]
    apply_severity_adjustments(safe_adjustments)  # applies for both confirmed and reopened; WNF-targeting adjustments dropped
    log_wnf_reidentifications(result.wnf_reidentified)  # audit trail only; does not affect verdict or rating

    # Cross-check: reclassify any new_findings that match WNF register entries
    for finding in result.new_findings[:]:  # iterate over copy
        if matches_wnf_register(finding, wnf_register):  # match on dimension + area/description
            result.wnf_reidentified.append(reclassify_as_wnf(finding))
            result.new_findings.remove(finding)

    if result.verdict == "reopened":
        if result.new_findings:  # genuinely new findings remain after cross-check
            apply_new_findings(result.new_findings)
            recalculate_overall_rating()
            update_round_history(round_number, new_overall_rating)  # replace initial 'P' with recalculated rating
            consecutive_passes = 0  # explicit reset — do not rely on implicit next-round detection
        else:
            # Subagent said "reopened" but only WNF re-identifications remain — override to confirmed
            result.verdict = "confirmed"
            # consecutive_passes NOT reset — WNF-only reopen is a false alarm
```

> **Lite carve-out (`--lite` active)**: in the `if result.verdict == "reopened":` branch above, before applying `consecutive_passes = 0`, inspect the severity of the surviving `new_findings` (after the WNF cross-check). If they are **all Minor**, do NOT reset the counter and do NOT recalculate to a gating rating — log each as `Deferred (lite)` and leave `consecutive_passes` (i.e., `consecutive_qualifying`) untouched so the round stays qualifying. Reset the counter and recalculate the overall rating **only** when a surviving new finding is Critical or Major. (Standard, non-lite mode is unchanged: any surviving new finding resets.)

> **Model attestation cross-check (every dispatch)**: after retrieving `result`, compare `result.verifier_model` to the requested model (`qc/SKILL.md` § Model Resolution). Claude path — the subagent self-reports it; GPT path — corroborate with the Codex `model:` header line (authoritative). Match → record the attested model in the Counterfactual source tag (`[subagent:<m>]` / `[gpt:<m>]`). Mismatch → `[model drift: requested X, attested Y]` per `qc/SKILL.md` § Degradation (a GPT mismatch additionally degrades to inline — a non-GPT verdict is not a cross-model check; a Claude mismatch keeps the verdict but reports the attested model). Never record the requested model as the one used.

The four edge-case blockquotes (`Confirmed + severity_adjustments`, `Confirmed + wnf_reidentified`, `Confirmed + new_findings`, `Anti-downgrade self-check`) remain in `qc/SKILL.md` body as per-round rule statements.

## Canonical Subagent Prompt Template

The main agent MUST use this template verbatim. Only the five `{{...}}` fields may be filled in. Do NOT add instructions to focus on specific dimensions, narrow the review scope, or skip any aspect.

````
You are an independent reviewer who has NOT participated in the creation or initial review of the target below. Your task is to provide a thorough, unbiased second opinion.

## Target Information
- **Type**: {{TARGET_TYPE}}
- **Domain context**: {{DOMAIN_CONTEXT}}
- **Target-specific checks**: {{TARGET_OVERLAYS}}
- **Content**: Read the file `{{QC_SUB_DIR}}/target_temp.md`
- **Original file path** (if file-based target): {{ORIGINAL_FILE_PATH}}

## Initial Review Findings
Read the file `{{QC_SUB_DIR}}/qc_input_temp.md`

## Cross-validation (file-based targets only — skip when ORIGINAL_FILE_PATH is `N/A — in-context content`)
If an original file path is provided above, ALSO read it directly from disk and compare with the temp copy. If they differ, the disk version is authoritative — base your review on it and note the discrepancy. If the original file cannot be read (not found, permission error), proceed with the temp copy and note: [cross-validation skipped: original file unreadable]. If `{{ORIGINAL_FILE_PATH}}` is `N/A — in-context content`, skip this section entirely (no action required).

## Your Task

Perform a COMPREHENSIVE independent review across ALL of the following five dimensions with EQUAL depth and rigor. Do NOT focus on any single dimension — every dimension deserves the same thoroughness.

1. **Correctness**: Facts accurate? Logic sound? No hallucinations or fabrications?
2. **Completeness**: All key points covered? Edge cases considered? Dependencies checked?
3. **Optimality**: Best approach? Any simpler or more efficient alternatives?
4. **Consistency**: Aligned with context / reference text / existing code / user requirements? No self-contradictions? Doc/code contract drift (documented return values, function signatures, schema fields silently mismatched in implementation) routes here, not Completeness. Completeness is reserved for *unaddressed edge cases* where no documentation exists (e.g., NA handling, empty input, NULL paths).
5. **Standards**: Compliant with relevant standards? (academic conventions / coding style / security rules)

Also apply the target-specific checks listed above.

You must:
- (a) Find issues the initial review MISSED — actively look for blind spots, not confirmations
- (b) Verify severity assignments of ALL existing findings — are any over- or under-rated?
- Start from the execution layer (scripts, configs) rather than documentation
- Verify implementation assumptions — comments/labels do not guarantee enforcement
- Check for namespace collisions (ID/key/variable uniqueness)

## Severity Definitions
- **Critical**: factually wrong, dangerous, or fundamentally broken
- **Major**: significant functional gap or risk
- **Minor**: style, edge case, or non-blocking improvement

## Output Format (subagent verdict — file transport)
Do NOT put your verdict in your final chat message. Instead, **Write your verdict to the file `{{QC_SUB_DIR}}/verdict_temp.json`** using the Write tool (use the path exactly as given — do not reformat it). The file content must be a single raw JSON object — no markdown wrapping (do NOT surround the JSON with triple-backtick fences), no commentary before or after the JSON. Expected schema (shown unfenced intentionally — the file content must also be unfenced raw JSON):

{
  "verdict": "confirmed | reopened",
  "verifier_model": "[the exact model you are actually running as — read it from your system context's 'You are powered by the model named X' line. This is a model-routing attestation; do NOT guess or omit.]",
  "area_examined": "[MUST cite specific locations: file:line, code snippets, logic paths. Generic statements are INVALID.]",
  "reasoning": "[MUST provide detailed reasoning with specific references. 'Looks good' or 'no issues' is INVALID.]",
  "severity_adjustments": [
    {"finding_ref": "Dimension — Severity", "proposed": "new severity", "reason": "..."}
  ],
  "new_findings": [
    {"dimension": "...", "severity": "...", "evidence": "...", "issue": "...", "suggested_fix": "..."}
  ],
  "wnf_reidentified": [
    {"wnf_ref": "WNF-N", "dimension": "...", "evidence": "...", "note": "still present but acknowledged as won't-fix (or, for a Path: n/a anchor: observation previously declined)"}
  ]
}

After writing the file, end your turn with the final message `done` — nothing else. The main agent reads ONLY `verdict_temp.json`; any analysis, summary, or JSON placed in your final chat message is ignored.
````

> **GPT cross-model variant (`--gpt`)**: for the Codex/GPT dispatch path the verdict travels via **stdout, not the file** (Codex runs read-only and cannot Write). The main agent replaces the "Output Format" section above with the stdout contract from `qc/SKILL.md` § GPT Cross-Model Dispatch — print a `MODEL=<name>` line, then the same JSON schema (including `verifier_model`) between `QC_VERDICT_BEGIN` / `QC_VERDICT_END` on their own lines, nothing after. All other template sections (Target Information, Cross-validation, Your Task, Severity Definitions, the schema fields) are used **verbatim**.

## GPT Cross-Model Dispatch Procedure (resolved model = gpt, via `--gpt`)

`qc/SKILL.md` § GPT Cross-Model Dispatch holds the **behavior rules** (prerequisite, model source, the MANDATORY attestation gate, cost/safety). This section holds the **verbatim procedure** (moved out of SKILL.md in v2.0.0 to cut per-load cost — SKILL.md keeps the rules + a pointer here). The Codex path reuses `QC_SUB_DIR`; the verdict travels via **stdout** (Codex runs `-s read-only` and cannot Write the file).

1. **Build `gpt_input.txt`** in `QC_SUB_DIR` (Write tool): the canonical subagent prompt above (5 fill-ins) with the **target content and findings inlined** (Codex reads stdin, not the Agent-tool temp files); then **replace the file-transport Output Format** with the **stdout contract** — "Print, as the FINAL lines, a `MODEL=<your model>` line, then the verdict JSON (same schema, including `verifier_model`) between `QC_VERDICT_BEGIN` / `QC_VERDICT_END` on their own lines; nothing after `QC_VERDICT_END`."
2. **Dispatch** — model pinned by the verification profile (`--profile verify` → `~/.codex/verify.config.toml`; do **NOT** pass `-m`). Run **verbatim** (substitute only `<id>`):

    ```bash
    codex exec --profile verify -C C:/tmp -s read-only --skip-git-repo-check - < /c/tmp/qc_sub_<id>/gpt_input.txt > /c/tmp/qc_sub_<id>/gpt_out.txt 2> /c/tmp/qc_sub_<id>/gpt_err.txt
    ```

   Foreground (returns when GPT finishes). `--profile verify` = load `~/.codex/verify.config.toml` over the base config (pins the verification model + high effort; a **missing/renamed profile file silently falls back to the base config** — exit 0, no warning — the attestation gate below catches a non-GPT fallback, while a same-family fallback shows only in the exact attested model: read the `model:` header value itself — a read that distinguishes a fallback only while verify pins a different model than base; a lockstep base==verify config makes a silent fallback indistinguishable, and harmless: the same tier runs either way); `-s read-only` = no writes; `--skip-git-repo-check` = skip the trust guard; `-C C:/tmp` = a config-trusted working dir (Windows form, empirically required by Codex `-C`); `-` = prompt from stdin. **stdout** (`gpt_out.txt`) carries the clean final answer (the `MODEL=` line + verdict block); **stderr** (`gpt_err.txt`) carries Codex's run header + `tokens used`.
3. **Attestation (anti-drift gate — MANDATORY, before parsing)**: Read `gpt_err.txt` — its header has an authoritative `model: <id>` line (the model Codex actually loaded; empirically verified). Confirm all **THREE** model signals agree (all GPT family, case-insensitive `GPT`): (a) `gpt_err.txt` `model:` (authoritative), (b) `gpt_out.txt` `MODEL=`, and (c) the parsed verdict's `verifier_model`. Any signal naming a Claude/non-GPT model, or the three disagreeing → **NOT confirmed cross-model** → tag `[model drift: gpt requested, attested <X>]`, degrade to inline, do **not** emit `[gpt:*]`; a signal merely *absent* → `[model unconfirmed]`. **Exit code**: gate on *content* (exit 0 alone can be a refusal — the trusted-directory-refusal-exits-0 failure mode in the cross-model skill), **and** treat a **nonzero exit** as failure → require exit 0 *and* valid content (do not accept partial output). An absent `model:` header = the run never happened. The `model:` header is authoritative; `MODEL=`/`verifier_model` corroborate.
4. **Parse verdict** from `gpt_out.txt`: extract the JSON between the **last** `QC_VERDICT_BEGIN` / `QC_VERDICT_END` pair (robust to any prompt echo), parse as `result`, then run the standard Post-Dispatch Logic (above). Treat any non-whitespace **after** that final `QC_VERDICT_END` as malformed/contaminated output → `[degraded: subagent JSON invalid]`. Read `gpt_out.txt` + `gpt_err.txt` **before** the per-round cleanup wipe. Missing/unparseable JSON → `[degraded: subagent JSON invalid]` per `qc/SKILL.md` § Degradation.

Stdin must be UTF-8 (the Write tool emits UTF-8); on `input is not valid UTF-8`, scrub per the `cross-model-fact-check-via-codex-cli` skill.

## Fill-in Field Definitions

- `{{TARGET_TYPE}}`: the target type from Parameter Parsing (Code / Plan / Document / Data / Advice / Skill/Prompt)
- `{{DOMAIN_CONTEXT}}`: 1-2 sentence description of the domain (e.g., "R tidyverse data processing script for epidemiological analysis" / "academic manuscript following STROBE guidelines")
- `{{TARGET_OVERLAYS}}`: copy the full overlay checklist for the target type from `qc/SKILL.md` § Target-Specific Overlays (e.g., for Code: "+Security vulnerabilities +Performance +Error handling +Readability +Dependency reasonableness +Test coverage")
- `{{ORIGINAL_FILE_PATH}}`: for file-based targets, the original file path on disk (e.g., `~/project/analysis.R`); for in-context content, write "N/A — in-context content"
- `{{QC_SUB_DIR}}`: the session-unique working directory path generated in the Session directory step (e.g., `/c/tmp/qc_sub_1776000000_4321_12345`) — Git Bash MSYS form; do NOT use Windows uppercase `C:/tmp/...` form (empirical drift cause through v1.7.8, fixed in v1.7.9)

## Additional Context Constraint

If the main agent needs to provide additional context (e.g., round number, what previous rounds found), it may add a `## Additional Context` section AFTER the template content, but this section MUST NOT override, narrow, or prioritize any dimension over others. Violations — such as "focus on Completeness" or "particularly check blast radius" — are prohibited. When the register is non-empty (WNF items or declined-observation entries), Additional Context SHOULD include: "The WNF Register in qc_input_temp.md lists items the user has marked as won't-fix and any declined-observation anchors (`Path: n/a` — observations previously adjudicated and declined with a recorded reason; audit-only, rating-neutral). Review these areas independently, but classify re-identifications under `wnf_reidentified`, not `new_findings`."
