---
name: qc-subagent-spec
description: Full canonical subagent prompt template, post-dispatch cross-check logic, fill-in field definitions, and Additional Context constraint for the qc skill's --sub mode. Loaded on-demand when executing --sub; not required for reviews without --sub.
type: reference
parent_skill: qc
---

# qc Subagent Counterfactual Mode — Full Specification

This is the detail reference for the `qc` skill's `--sub` (Subagent Counterfactual Mode). The `qc/SKILL.md` specification contains the per-round behavioral rules (dispatch if/else, confirmed/reopened blockquotes, Subagent Specification, Degradation, Output Format Change); since qc v3.4.0 the bodies of those sections live in `qc/references/sub-mode.md`, which a `--sub` run must read in full (SKILL.md § Load map), and SKILL.md keeps each heading with a pointer. This file contains the quasi-static content extracted from SKILL.md (v1.6 onward; in v2.0.0 the `--sub` input file was renamed `findings_temp.md` → `qc_input_temp.md` and the GPT dispatch procedure was moved here) to reduce per-load token cost:

- **Post-Dispatch Logic** — verdict retrieval (file transport) + full pseudocode (WNF protection, cross-check, reopen handling)
- **Canonical Subagent Prompt Template** — verbatim template the main agent must use
- **Panel Dispatch** — confirmation-layer arm mechanics (v3.0.0): lens blocks, per-arm artifacts, aggregation, gate & delta packets
- **GPT Cross-Model Dispatch Procedure** — the verbatim GPT panel-arm Codex steps (the behavior rules stay in `qc/SKILL.md` § GPT Cross-Model Dispatch, whose body lives in `qc/references/sub-mode.md` since v3.4.0)
- **Fill-in Field Definitions** — the 5 `{{...}}` placeholders
- **Additional Context Constraint** — rules for optional main-agent context section (+ the two sanctioned v3.0.0 exceptions)

## Subagent Working Directory (QC_SUB_DIR)

Setup + cleanup mechanics for the `--sub` temp files (moved from `qc/SKILL.md` § Subagent Specification in v2.0.0 to cut the fixed non-`--sub` read cost). The main agent runs these; the safety-critical constraint is the **literal `/c/tmp/qc_sub_<id>` path form**.

- **Session directory**: At the first subagent dispatch in a session, generate a session-unique working directory: run `echo "$(date +%s)_${BASHPID}_${RANDOM}"` via Bash to obtain a unique ID (includes PID to prevent same-second collisions across parallel Claude Code sessions), then use `/c/tmp/qc_sub_<id>/` as the working directory (Git Bash MSYS form, e.g., `/c/tmp/qc_sub_1776000000_4321_12345/`). Runtime scope: Windows with Git Bash (this skill's personal-use environment — `/c/tmp/` (MSYS form of Windows `C:\tmp\`) is Windows-specific; if porting to a non-Windows runtime, replace path root with `/tmp/` and verify `${BASHPID}` support, substituting `$$` if unavailable). Store this path as `QC_SUB_DIR` and reuse it for all subsequent subagent dispatches within the session. In loop mode, each round's cleanup and next round's write use the same `QC_SUB_DIR`. On a `--resume` continuation (`qc/SKILL.md` § Loop State Persistence & Resume), generate a FRESH directory in the resuming session — never reuse the interrupted session's `QC_SUB_DIR` (it may have been purged, and its ID embeds the dead session's PID). The same unique-ID generation is also borrowed by the loop-state file's `<session-id>` (generated independently there — a loop-state ID is never coupled to an actual `--sub` dir). **Inline the literal expanded path** (e.g., `/c/tmp/qc_sub_1776000000_4321_12345/`) in all subsequent `mkdir -p` / `cp` calls — do NOT reuse `$QC_SUB_DIR` variable in those commands; a literal path is what an allow rule or a reviewer can match.
- **Startup cleanup**: Before writing temp files, **rotate** the directory with this command **verbatim** (substitute only `<id>` with the actual session ID — this is a literal copy-paste template, not a description of intent):

    ```bash
    python ~/.claude/scripts/qc_sub_rotate.py <id>
    ```

    The script moves a non-empty `/c/tmp/qc_sub_<id>` into the holding area `/c/tmp/_trash-qc-sub/` as `trashed-<YYYY-MM-DD>--qc_sub_<id>--<HHMMSS>`, stamps it with an admission sentinel recording a **7-day** recovery window, and recreates the directory empty. In the same call it removes only holding-area entries that it admitted itself and whose own recorded window has passed; anything it cannot prove it admitted is left in place. That is the holding-area form of `rules/security.md` § File Safety (owner ruling 2026-10-04, retention 7 days); the script's docstring is the full contract. **Never wipe `QC_SUB_DIR` with `rm`** — not `rm -rf <dir>`, not `rm -rf <dir>/*`, not `find <dir> -delete`: each is a hard delete with no recovery window, which the rule forbids. Exit `1` means this directory could not be cleared (usually a file another process still holds open) and **none of its files was deleted** (a sentinel the call wrote there is removed again, or a sentinel file it found there is written back, and its FAILED line says if that removal or restoration itself failed; the same call's expiry pass may still have purged aged holding-area entries, which their window allowed): generate a fresh session ID as above, and rotate that one instead. Exit `3` means the environment is at fault, not the directory (the holding area is a link, is not a directory, or cannot be created, or an unexpected error occurred outside this directory's own checks), so a fresh ID would fail the same way, or for an unexpected error most likely would: do not retry. **A rotation is retried at most once, and only after exit `1`.** Exit `2`, exit `3`, any other nonzero exit, or a failure of the fresh ID's own rotation means `QC_SUB_DIR` cannot be prepared: show the user the script's output, never fall back to `rm`, never write into the uncleared directory, and treat every dispatch that would use it, in this round or a later one, as failed under `references/sub-mode.md` § Degradation (for a Claude arm this is the "Write tool failure when creating temp files" it names). Exit `0` prints one summary line; a `quarantined=` count above 0 names holding-area entries it would not judge, and those are the user's to look at.

    The literal-path discipline still applies to every other Bash command referencing `QC_SUB_DIR` — `mkdir`, `cp`, `echo`, `ls`, `cat`, etc.: inline the literal `/c/tmp/qc_sub_<id>` path in MSYS form, never `$QC_SUB_DIR` or a Windows-form spelling, and do not invent variants because they "should be equivalent".
- **Cleanup** (after integrating each subagent result): **rotate** the directory with the same verbatim template as Startup cleanup:

    ```bash
    python ~/.claude/scripts/qc_sub_rotate.py <id>
    ```

    In loop mode, run after each subagent round, not just at loop exit. Each round's packet and verdict files therefore stay recoverable in the holding area for 7 days. A nonzero exit here is handled exactly as under Startup cleanup, including the one-retry bound.

## Post-Dispatch Logic

The simplified dispatch if/else remains in `qc/SKILL.md` § Subagent Counterfactual Mode → Dispatch Logic (since v3.4.0 that section's body lives in `qc/references/sub-mode.md`). After a dispatch returns — `dispatch_opus_gate()` directly, or `dispatch_panel_arms()` once its arms are aggregated per § Panel Dispatch — the main agent executes this post-dispatch full pseudocode:

> **Verdict retrieval (file transport, v1.11.0)**: a Claude-arm dispatch "returns" when the subagent's turn ends. The main agent then **Reads `QC_SUB_DIR`/`verdict_temp.json` and parses it as `result`** — the subagent's final chat message (expected to be exactly `done`) is NOT a verdict channel and is ignored regardless of content. Read the verdict file BEFORE the per-round Cleanup wipe (`qc/SKILL.md` § Subagent Specification → Cleanup moves it out of `QC_SUB_DIR` into the holding area). File missing, unreadable, unparseable, missing required fields, or markdown-wrapped content *inside the file* → degraded per `qc/SKILL.md` § Degradation (`[degraded: subagent JSON invalid]`; no retry for a PANEL-position Claude arm — a **gate-role** dispatch (gate / re-lock / delta / substitute) instead follows the gate-role carve-out: retry ONCE within the round, then `paused` `gate-undispatchable`, never inline (`qc/SKILL.md` § Degradation, v3.1.0); do NOT salvage a verdict from the final chat message). Rationale: final-message transport was empirically unreliable — prose-preamble and fence-wrap violations persisted despite strengthened byte-level anchors (pitfalls.md "Subagent JSON markdown-wrap despite explicit fence-ban" entry, main + preamble variant; 2026-06-10 evidence: 4/4 message-transport violations across two L4 loops in one session vs 2/2 file-transport compliance) — the file channel decouples the verdict from the first-byte position that the chat message's narrative impulse contends for.

> **Verdict semantic validation (BOTH transports — run BEFORE the pseudocode below)**: parsing to well-formed JSON is necessary but **not sufficient**. Both transports converge here (the stdout path is routed in by § GPT Cross-Model Dispatch Procedure step 4), so this single contract keeps the two sides at parity — do not duplicate a divergent copy into either template. Validate the parsed object before executing any branch:
>
> - **`verdict` MUST be exactly the bare string `confirmed` or `reopened`** (case-sensitive, no surrounding text or punctuation). The dangerous case is not a *missing* field — it is a **present but out-of-enum** one, above all a literally-copied placeholder: `if result.verdict == "reopened"` is simply false for it, so an unvalidated placeholder is silently read as **confirmed**. The failure direction is therefore *reopen → swallowed*, i.e. the loop converges while the verifier's reopen is discarded — the worst available outcome, and invisible in the report. **Never default an unrecognised verdict to `confirmed`**: the instinctively "safe" default is exactly backwards here.
> - **`verifier_model`, `area_examined`, `reasoning` MUST be non-empty** and MUST NOT be the bracketed instruction text carried by the template (the same literal-placeholder-copy failure, on the fields whose whole purpose is attestation and specificity).
> - **`severity_adjustments`, `new_findings`, `wnf_reidentified` MUST each be a JSON array**, and every element MUST be an object carrying its schema's keys (a `new_findings` element needs `dimension` / `severity` / `evidence` / `issue` / `suggested_fix`, with `severity` ∈ {Critical, Major, Minor}). **A `severity_adjustments` element's `proposed` is a severity too and MUST be one of those same three**: only three are defined (§ Severity Definitions; its fourth entry, `note`, is non-gating and belongs in the `notes` array, never in `proposed`), so any other value names none of them — and the schema's own example element, which carried the literal string `"new severity"` until v3.8.1 (it now carries bracketed instruction text naming the three values, which is equally copyable), has every required key, therefore clears a key-presence check untouched, and then reaches `apply_severity_adjustments()`. This is the same literal-placeholder-copy failure as `verdict` above, on the one collection whose elements are applied *before* the verdict branch is even evaluated. (Whether `finding_ref` **resolves** to a real finding is a separate question. Until v3.9.0 it was unresolved — the schema's `"Dimension — Severity"` form is not unique — and this bullet said it was deliberately not decided here; v3.9.0 decided it in the `finding_ref` resolution bullet below.) Absent or `null` is a schema violation, not an implicit empty list — silently coercing it would make a malformed verdict indistinguishable from a clean one, and a malformed *element* reaches `apply_new_findings()` unchecked.
> - **`finding_ref` resolution (v3.9.0)**: every finding the verifier was given carries an id, `[F<n>]` in its heading (`qc_input_temp.md` per `references/sub-mode.md` § Subagent Specification → Input; the delta packet's fix-diff items per § Delta re-verify packet), and a `severity_adjustments` element's `finding_ref` MUST name exactly one of those ids. This is not a validity rule: a ref that fails to resolve never invalidates the verdict. Resolve each element's ref **before** the WNF filter in the pseudocode below, so the WNF check runs on the one finding the ref resolves to and not on the ref text. A ref resolves when, after trimming whitespace and at most one pair of surrounding square brackets, it equals exactly one id in the packet that verifier received. An element whose ref matches **zero** ids (a misspelt id, an id from another packet, the template's bracketed instruction text, the pre-v3.9.0 `"Dimension — Severity"` form) or **more than one** (a packet that repeated an id, which is a builder defect to fix) is **not applied**. List every unapplied element in the round report's Coverage line with its `finding_ref`, `proposed` and `reason` verbatim. An unapplied element proposing `Critical` or `Major` MUST NOT stop there, because dropping it can leave a real Critical or Major rated lower and let a loop exit Pass early: before the round's rating is final, the main agent adjudicates it from its `reason`, either applying it to the finding it describes and naming that finding's id, or declining it with a recorded reason. An unapplied `Minor` proposal needs only the Coverage entry.
> - **`notes` (OPTIONAL, v2.9.0)**: when the key is present it MUST be a JSON array of objects each carrying `dimension`/`note`; when absent, treat as empty — **absence is NOT a violation**, unlike the three mandatory collections above (the template instructs omission when there are none). Note elements never gate, never move the machine's phase, and never enter the WNF register; surface them in the round report's Notes list only. An element whose `note` is the template's bracketed instruction text (a literal placeholder copy) is **discarded, not recorded** — the same placeholder defense as the mandatory fields above, here protecting the round-log `notes` count from being inflated by copies.
> - **Cross-field invariant**: a `reopened` verdict with **both** `new_findings` and `wnf_reidentified` empty is internally contradictory — the verifier declared a reopen and then named nothing — and MUST be treated as invalid. **Emptiness is only a proxy for the real test**: a `reopened` verdict MUST likewise be treated as invalid when **any** of its `wnf_reidentified` entries matches no entry in the WNF register. Where **none** match, the verifier named nothing the register knows, so no reclassification occurred at all. Where only **some** match a reclassification did occur — but an entry the register does not know is an observation nobody has adjudicated, and the override below would convert the reopen to a pass while it is still outstanding; **test every entry, not the set as a whole**, because "no entry matches" is a binary test on a collection that can be partial and the mixed case passes straight through it. Without that, a verbatim copy of this template's own example element (`{"wnf_ref": "WNF-N", …}`) is non-empty, clears every rule above, satisfies the emptiness form of this invariant, and reaches the override anyway — alone, or riding alongside one genuine re-identification. Without either, the pseudocode's WNF-only override converts the reopen to `confirmed`, which is a *second* silent-swallow path on the same failure direction as the placeholder above. That override exists for the documented case "reopened, but everything surviving was a WNF re-identification"; it must fire only when a reclassification actually occurred, never as a catch-all for an empty reopen. (The converse case — `confirmed` with non-empty `new_findings` — is deliberately NOT covered here: `qc/SKILL.md` § Subagent Counterfactual Mode already rules on it explicitly, verdict-takes-precedence plus a logged warning. Do not let this contract silently override a documented adjudication.)
>
> Any failure → treat as an invalid subagent response and tag **`[degraded: subagent JSON invalid]`** — the existing frozen-set member (`tests/validate_fixtures.py` `DEGRADATION_TAGS`); do **NOT** mint a new tag, which would break that frozen contract and F7's count. The fallback action is then the **caller's** dispatch-failure policy, exactly as for any other invalid response — the caller's, not a fixed action, because this file is shared: **for qc**, a panel-position Claude arm → inline (a **gate-role** dispatch — gate / re-lock / delta / substitute — NEVER takes inline: retry once within the round, then `paused` `gate-undispatchable`, per the gate-role carve-out, v3.1.0), GPT arm → the **Panel-arm degradation ladder** (surviving arms continue with Coverage Partial; 0 arms usable → the ONE Opus substitute) per `qc/SKILL.md` § Degradation. **On the GPT arm this failure does NOT short-circuit attestation classification**: before applying the fallback, still evaluate all three signals and add `[model unconfirmed]` if any is **UNUSABLE** — as defined once in `qc/SKILL.md` § Degradation — so the round carries **both** cause tags. Attestation is determined independently of verdict validity (`qc/SKILL.md` § Degradation → GPT-arm result matrix), and an unreadable `verifier_model` is precisely the case that fails validation *and* loses a carrier — routing straight to fallback here would emit only the invalid-JSON cause and silently drop the attestation one. The Claude arm keeps immediate fallback. Report the offending field and its received value verbatim in the round report, so a template-compliance regression surfaces as a visible degradation rather than being absorbed as a clean pass.

```python
# After a dispatched review returns (panel-arm aggregate, gate, re-lock, delta, or substitute):
if result.source == "subagent":  # source is synthesized by the main-agent wrapper (not a subagent-returned field); guard is defensive for future dispatch variants
    # WNF protection applies to BOTH severity_adjustments and new_findings — filter adjustments first
    # Resolve each finding_ref to exactly one packet finding id FIRST (§ Verdict semantic validation → finding_ref resolution);
    # unresolved elements are not applied: reported in Coverage, and a Critical/Major one adjudicated by the main agent
    resolved_adjustments = resolve_finding_refs(result.severity_adjustments, packet_finding_ids)
    safe_adjustments = [adj for adj in resolved_adjustments if not matches_wnf_register(adj.finding, wnf_register)]
    apply_severity_adjustments(safe_adjustments)  # applies for both confirmed and reopened; WNF-targeting adjustments dropped
    # Cross-check: reclassify any new_findings that match WNF register entries.
    # EXCEPTION (gate/re-lock dispatches only): a finding matching a declined-observation anchor
    # (Path: n/a) that carries independent evidence — a concrete consequence scenario the recorded
    # decline reason does not answer — is an OVERRULE, not a re-identification: it stays in
    # new_findings (qc/SKILL.md § Confirmation Layer; § Gate packet & overrule notice below).
    # Consent-gated WNF entries (Path 1/2/3) are NEVER overruled — user consent stands.
    for finding in result.new_findings[:]:  # iterate over copy
        if matches_wnf_register(finding, wnf_register) and not gate_overrule(finding):  # match on dimension + area/description
            result.wnf_reidentified.append(reclassify_as_wnf(finding))
            result.new_findings.remove(finding)

    # Logged AFTER the cross-check, not before: reclassified findings are appended
    # to result.wnf_reidentified above, so logging first omits exactly those from
    # the audit trail this call exists to produce.
    log_wnf_reidentifications(result.wnf_reidentified)  # audit trail only; does not affect verdict or rating

    if result.verdict == "reopened":
        if result.new_findings:  # genuinely new findings remain after cross-check
            apply_new_findings(result.new_findings)
            recalculate_overall_rating()
            update_round_history(round_number, new_overall_rating)  # replace initial 'P' with recalculated rating
            advance_machine(phase, surviving_severities)
            # phase transition per the gate outcome table (qc/SKILL.md § Confirmation Layer):
            #   panel reopen  → adjudicate (materiality gate) + batch fix, then the gate as scheduled
            #   gate C/M      → batch fix → ONE re-lock; re-lock C/M again → paused (relock-erupted)
            #   gate Minor    → fix → ONE delta re-verify (or straight to Deferred (lite) under --lite)
            #   re-lock Minor → the gate-Minor handling (fix → the ONE delta; Deferred (lite) under --lite) — the one legal relock,delta chain
            #   delta C/M     → paused (delta-erupted); delta Minor → WNF deferred-after-bounded-verify (Path 4), exit stands
        else:
            # Reviewer said "reopened" but only WNF re-identifications remain — override to confirmed
            result.verdict = "confirmed"
            # machine phase unchanged — WNF-only reopen is a false alarm
```

> **Minor-only handling (v3.0.0 — the gate outcome table's Minor path; formerly the qualifying-counter carve-out)**: in the `if result.verdict == "reopened":` branch above, inspect the severity of the surviving `new_findings` (after the WNF cross-check) before `advance_machine`. **All Minor** → no eruption: on a **panel** reopen the Minors join the adjudication batch (fixed with the rest; deferred under `--lite`); at the **gate — and identically at the re-lock** (the one legal `relock,delta` chain), standard mode fixes them and runs the ONE delta re-verify round, while `--lite` logs each as `Deferred (lite)` with the exit standing and no delta (`qc/SKILL.md` § Confirmation Layer outcome table); at the **delta** round — no further fix and no second delta: each surviving Minor is recorded as WNF `deferred-after-bounded-verify` (WNF gating Path 4) and the exit stands; update the round's history token to `m`. **Any Critical/Major** among the survivors → the eruption path: recalculate the overall rating and advance per the outcome table (panel → fix + gate; gate → re-lock ≤1; re-lock or delta eruption → `paused`). An optional `notes` array is never inspected here — notes are report-surface only, never gate.

> **Model attestation cross-check (every dispatch)**: after retrieving `result`, check `result.verifier_model` against the requested model (`qc/SKILL.md` § Model Resolution) — **but the match criterion is transport-specific, and this is not a single string comparison for both**. **Claude path**: the subagent self-reports the model; compare against the requested model as specified here. **GPT path**: do NOT string-compare — apply only the three-signal **GPT-family** gate (step 3 of § GPT Cross-Model Dispatch Procedure), under which a granularity difference (banner `gpt-5.6-sol` vs a `MODEL=gpt-5.4` self-report) is **not** a mismatch; take the authoritative `model:` banner value for the source tag. Reading this paragraph as string equality on the GPT path would fail a healthy cross-model round and contradicts step 3. Match → record the attested model in the Counterfactual source tag (`[subagent:<m>]` / `[gpt:<m>]`). Mismatch → `[model drift: requested X, attested Y]` **on the Claude arm**; on the **GPT** arm the tag is `[model drift: gpt requested, attested <X>]` where `<X>` is the **offending non-GPT signal's value, named with its carrier** (e.g. `MODEL=claude-opus-5`) — the banner's authority is scoped to the **successful** `[gpt:<banner>]` source tag and must not supply `<X>`, or a banner-clean drift would report a GPT model as the attested value. (A non-GPT verdict is not a cross-model check; a Claude mismatch keeps the verdict but reports the attested model.) **The fallback action on a GPT mismatch is the caller's degradation policy, not a property of this shared gate**: qc applies the Panel-arm degradation ladder — surviving arms continue; 0 arms usable → the Opus substitute (`qc/SKILL.md` § Degradation). Never record the requested model as the one used.

The four edge-case blockquotes (`Confirmed + severity_adjustments`, `Confirmed + wnf_reidentified`, `Confirmed + new_findings`, `Anti-downgrade self-check`) remain in `qc/SKILL.md` § Dispatch Logic as per-round rule statements. Since qc v3.4.0 that section's body lives in `qc/references/sub-mode.md` (SKILL.md keeps the heading and a pointer).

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

**Materiality rubric (applies to every `new_findings` element)**:
- Every finding MUST state a **concrete consequence scenario** in its `issue` field — what observable difference occurs if it is left unfixed (wrong output, broken command, a reader misled into acting on a false value, a drifted contract). A finding whose consequence you cannot state is NOT a finding: put it in `notes` instead.
- Wording/style/hedging/formatting preferences with no observable consequence belong in the optional `notes` array, never in `new_findings`. Notes are recorded for the report but do not gate, reset, or rate anything.
- **Zero material findings is a legitimate, common, and correct outcome for a clean target.** Returning `confirmed` with an empty `new_findings` (with or without notes) needs no justification beyond your `reasoning` field — do NOT manufacture a finding to demonstrate diligence.

## Severity Definitions
- **Critical**: factually wrong, dangerous, or fundamentally broken
- **Major**: significant functional gap or risk, with a concrete failure scenario
- **Minor**: small but real defect with an observable consequence (edge case, genuine inaccuracy, small gap)
- **note (non-gating)**: wording/style/hedging/formatting preference with no observable consequence — goes in the optional `notes` array, never in `new_findings`

## Output Format (subagent verdict — file transport)
Do NOT put your verdict in your final chat message. Instead, **Write your verdict to the file `{{QC_SUB_DIR}}/verdict_temp.json`** using the Write tool (use the path exactly as given — do not reformat it). The file content must be a single raw JSON object — no markdown wrapping (do NOT surround the JSON with triple-backtick fences), no commentary before or after the JSON. Expected schema (shown unfenced intentionally — the file content must also be unfenced raw JSON):

{
  "verdict": "[exactly one bare word — confirmed OR reopened. Emit the single word only: never this instruction text, never both words, never a phrase containing them.]",
  "verifier_model": "[the exact model you are actually running as — read it from your system context's 'You are powered by the model named X' line. This is a model-routing attestation; do NOT guess or omit.]",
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

Every one of the seven required keys (`verdict`, `verifier_model`, `area_examined`, `reasoning`, `severity_adjustments`, `new_findings`, `wnf_reidentified`) MUST be present in every verdict; write an array with nothing in it as `[]`, never omit it. `notes` is the only key you may leave out.

After writing the file, end your turn with the final message `done` — nothing else. The main agent reads ONLY `verdict_temp.json`; any analysis, summary, or JSON placed in your final chat message is ignored.
````

> **GPT cross-model variant (GPT panel arms)**: for the Codex/GPT dispatch path the verdict travels via **stdout, not the file** (Codex runs read-only and cannot Write). The main agent replaces the "Output Format" section above with the **verbatim stdout-contract block in § GPT Cross-Model Dispatch Procedure step 1 below** — a literal copy-paste block, not a description to paraphrase. (Do NOT chase this contract through `qc/SKILL.md`: that section holds the behavior rules and points back here, so the round trip yields no pasteable text.) In summary: a `MODEL=<name>` line, then the same JSON schema (including `verifier_model`) between `QC_VERDICT_BEGIN` / `QC_VERDICT_END` on their own lines, nothing after. **Packet size — measured and recorded, NOT trimmed (v3.1.1)**: **the measured object is each arm's own `gpt_input_<suffix>.txt` as written to disk immediately before dispatch** — defined here once, and § Panel Dispatch's clause points at this definition rather than restating it. Record one `[packet size: <N> KB]` **per arm** in the round report. Do NOT report a single figure "for the shared packet": a panel's arms are not byte-identical (each carries its own lens block, so they differ by design — measured 2026-08-04: 52.7 KB vs 52.8 KB on a 2-arm panel), and the pre-transformation canonical packet is never the dispatched artifact at all, since it still carries the file *pointers* that transformations (i)/(ii) replace. Do **NOT** trim the packet, and do **NOT** mark Coverage Partial, on size alone. This supersedes the v2.9.0 trim rule, whose stated basis — "52KB packets were observed to hit the 10-minute wrapper timeout" (2026-08-01 diagnosis, RC8) — is **falsified**: the *observation* was real but the *attribution* was not, because the **observed** hang discriminator is **tool-call presence** — the source's own word is "observed", and packet size was "tested and ruled out"; do not upgrade either to "measured" — and shrinking that 52KB packet did not fix the hang (`skills/codex-exec-hangs-when-prompt-permits-tool-calls/SKILL.md` v1.3.1, `:35`-`:36` / `:172`; that skill is a sibling install — if absent, the claim stands on this paragraph's own summary and the line refs will have drifted). The one measured **size** failure is the Windows/MSYS2 **argv ceiling** — a **37 KB** packet dying *immediately* with `Argument list too long`, exit 126, no timeout (`:278`-`:281` there — the figure is the measured packet that died, quoted bare as the source states it; it is not an estimate of where the ceiling sits) — and it is **structurally unreachable on this path**, because step 2 below pipes the packet through **stdin** (`codex exec … -` with `< …/gpt_input.txt`), never as an argv element; a size rule anchored on it would therefore guard nothing here. The figure is still recorded so that a future size-linked failure remains attributable, and because the trim it replaces cost real review coverage while averting nothing — and note that asymmetry precisely: the **cost is measured** (2026-08-04, a recorded 49.1→38.7KB trim on a round recorded Coverage Partial), while **"averted nothing" is INFERRED** from the falsification above, because a non-event cannot be measured. Do not restate the pair as jointly measured. If a packet ever *does* fail in a way size explains, that is a new finding to diagnose — not a licence to reinstate a bound whose only evidence was refuted. Every other heading and behavioural instruction is used **verbatim**, with exactly **three** defined transformations (Codex reads stdin and has no access to the Agent-tool temp files, so the two file-read pointers cannot survive as written): (i) the Target Information `**Content**: Read the file …` pointer becomes the delimited target content inline; (ii) the `## Initial Review Findings` file pointer becomes the delimited findings inline; (iii) the file-transport Output Format section is replaced by the stdout-contract block. Nothing else is rewritten.

## Panel Dispatch (confirmation layer, v3.0.0)

The drain-confirm machine's confirmation layer (`qc/SKILL.md` § Confirmation Layer) dispatches through this file's template and transports; this section holds the panel-specific mechanics.

**Arms, packets, per-arm artifacts**: all arms of one panel receive the SAME packet — the canonical template with identical fill-ins, built once per panel round (for GPT arms the § GPT procedure's three transformations apply, and the packet-size measurement is taken per arm on its own dispatched file, per the definition in that note — arms are not byte-identical, so there is no single "shared packet" size to record). Each arm's copy differs ONLY by its lens block (below), inserted immediately BEFORE the Output Format section. Arms dispatch **in parallel** with arm-suffixed artifacts so they never collide in `QC_SUB_DIR`:

- GPT arms: `gpt_input_a.txt` / `gpt_out_a.txt` / `gpt_err_a.txt` / `rc_a.txt` (and `_b`, `_c`) — the § GPT procedure's verbatim command substitutes the suffixed filenames alongside `<id>`; every other constraint (path form, read-before-wipe, salvage) applies per arm unchanged.
- DeepSeek arms (v3.5.0): the packet is built in `QC_SUB_DIR` as `ds_packet_<suffix>.md`, then copied by `dsh_verify.py prepare` into the arm's own dispatch directory under `C:/tmp/dsh-xm/`, where its `out.txt` / `err.txt` / `rc.txt` / `attest.json` live — outside `QC_SUB_DIR`, so the per-round wipe never races them (§ DeepSeek Cross-Model Dispatch Procedure).
- Claude arms: arm-suffixed verdict files `verdict_temp_a.json` / `verdict_temp_b.json` (the template's `verdict_temp.json` filename is substituted accordingly). Single-arm dispatches — the gate, re-lock, delta, substitute, a non-loop `--sub`, or an L3/bare-`--sub` single panel arm — keep the unsuffixed `verdict_temp.json`.

Each arm's verdict independently passes § Verdict semantic validation and its transport's attestation gate; then the arms are **aggregated** before the Post-Dispatch pseudocode runs once on the union: merge all arms' `new_findings` / `severity_adjustments` / `wnf_reidentified`, applying **site-level dedup** — two findings match when they cite the same site (file:line / section) AND make the same claim; a merged finding keeps the **higher** severity and both arms' evidence. One arm's silence never lowers or removes the other's finding — disagreement is not a vote. The aggregate's verdict is `reopened` if ANY arm reopened. Adjudication of the aggregate (materiality gate → batch fix, or decline → `Path: n/a` anchor) is specified in `qc/SKILL.md` § Confirmation Layer.

### Lens blocks (verbatim — sanctioned exception 1)

Spec-versioned sanctioned additions (§ Additional Context Constraint): a lens **widens an arm's emphasis**; it never narrows scope, skips a dimension, or lowers rigor — every arm still reviews the full packet across all five dimensions. Insert the arm's block verbatim as its own section; never extend or paraphrase it.

Lens A (correctness/consequence):

```
## Panel Lens (sanctioned, spec-versioned — qc v3.0.0)
You are one arm of a multi-reviewer panel; other arms review the same target through different emphases. Your complementary EMPHASIS — in addition to, never instead of, the full five-dimension review above — is CORRECTNESS AND CONSEQUENCES: factual accuracy, logical soundness, failure scenarios, and what observably breaks if a defect ships. This emphasis directs extra attention; it does NOT narrow your scope, skip any dimension, or lower rigor elsewhere.
```

Lens B (consistency/blast-radius):

```
## Panel Lens (sanctioned, spec-versioned — qc v3.0.0)
You are one arm of a multi-reviewer panel; other arms review the same target through different emphases. Your complementary EMPHASIS — in addition to, never instead of, the full five-dimension review above — is CONSISTENCY AND BLAST RADIUS: contract drift between documentation and implementation, cross-file and cross-section agreement, and references elsewhere that the reviewed change silently breaks. This emphasis directs extra attention; it does NOT narrow your scope, skip any dimension, or lower rigor elsewhere.
```

Lens C (edge-case/adversarial — the `--gpt` extra arm):

```
## Panel Lens (sanctioned, spec-versioned — qc v3.0.0)
You are one arm of a multi-reviewer panel; other arms review the same target through different emphases. Your complementary EMPHASIS — in addition to, never instead of, the full five-dimension review above — is EDGE CASES AND ADVERSARIAL READINGS: boundary inputs, degenerate states, misuse paths, and readings under which the target's claims fail. This emphasis directs extra attention; it does NOT narrow your scope, skip any dimension, or lower rigor elsewhere.
```

**Assignment (fixed)**: L3 shape's single arm → Lens A. L4 shape → first arm Lens A, second arm Lens B. The `--gpt` extra arm → Lens C. Bare `--sub`'s single Opus panel arm → Lens A. **The `--ds` extra arm (v3.5.0)** → Lens B when no other arm of the panel carries Lens B (the single-arm shapes: L3, bare `--sub`), otherwise Lens C — shared with a `--gpt` arm when both are present, which is lawful because lenses complement and never partition. **A DS fallback arm** takes the lens of the Opus arm it replaces (Lens A). The gate / re-lock / substitute / non-loop dispatches carry **NO lens block** (they are full independent reviews, not panel arms); the delta round carries the delta packet instead (below).

### Gate packet & overrule notice

The gate (and the re-lock) dispatches the FULL canonical packet rebuilt from the **post-fix on-disk target** — never a delta — with the complete WNF register including every declined-observation anchor. When the register is non-empty, the gate round's `## Additional Context` SHOULD append, after the standard register wording (§ Additional Context Constraint), this overrule notice:

```
Entries marked `Path: n/a` are main-session adjudication declines, not user-consented won't-fix items. If your independent review finds one of them has a concrete consequence scenario the recorded decline reason does not answer, report it in `new_findings` with that scenario — you may overrule the decline. Restatements without new evidence still go under `wnf_reidentified`.
```

Post-dispatch, a gate/re-lock finding matching a `Path: n/a` anchor **with independent evidence** is treated as live (the overrule — see the cross-check exception in § Post-Dispatch Logic); consent-gated WNF entries (Path 1/2/3) are NEVER overruled — user consent stands.

### Delta re-verify packet (sanctioned exception 2 — the gate outcome table's Minor-only path)

The delta round is a bounded fix-verification dispatch — Opus, at most ONE per run (`qc/SKILL.md` § Confirmation Layer). Its packet replaces the full target inline with a small payload:

1. **Fix diff** — each gate-raised Minor finding (verbatim) plus the exact edit applied for it (old → new). Head each finding with an id, `[F1]`, `[F2]`, … in the order written, as `qc_input_temp.md` does (v3.9.0), so a delta verdict's `finding_ref` can name one.
2. **Blast-radius slice** — the edited regions with surrounding context, plus any site the fixes' own blast-radius scan flagged (references to the edited material elsewhere). Nothing else of the target.
3. **WNF register** — complete, unchanged rule.

The dispatch reuses the canonical template's framing and Output Format contract, with the Target Information content pointer replaced by the delta payload and `## Your Task` replaced by this verbatim task statement (its narrowed task IS the documented purpose — the one place a narrowed dispatch is by-design):

```
## Your Task (delta re-verify — bounded)
The gate review raised the Minor findings above; fixes were applied. Verify, for each fix: (a) it correctly and completely resolves its finding; (b) it introduces no new defect within the blast-radius slice provided. Report any NEW defect you find in this material at its true severity — a Critical or Major here pauses the loop. Do not re-review material outside this packet; the full-scope review was the gate's job and is already complete.
```

A delta verdict's severities route per the gate outcome table: C/M → `paused` (`delta-erupted`); Minor → WNF `deferred-after-bounded-verify`, exit stands.

> **The parenthesis is a REASON, not the path — do not collapse the pair when writing the round-log** (v3.3.3). `paused` (`delta-erupted`) is two facts: the terminal `exit_path` is **`paused`**, and `delta-erupted` is why. The round-log row records the first in `exit_path` and the second in `events[]`; a row reading `"exit_path":"delta-erupted"` has thrown away the only fact that field exists to carry, and it is out of the seven-value enum besides. This is the measured cause of every such row in the live corpus rather than a hypothetical: `delta-erupted`, `delta-confirmed`, `delta-exhausted`, `gate-confirmed`, `confirmed` and `delta-deferred-after-bounded-verify` are all this notation collapsed, the last one straight from the `deferred-after-bounded-verify` in the line above. **Every one** was written after `qc/SKILL.md` § Round-Effectiveness Logging already forbade them — that enum shipped in v2.0.0 on 2026-07-06 and the earliest of these rows is dated 2026-08-02 — which is why the fix is stated **here**, beside the notation that mints them, and not only there — that bullet was correct and unread at the moment of writing. `tests/exit_path_taxonomy_ratchet.py` fails on the next new one **within the corpus it can see** — a new value, a higher count of a known one, a count that has dropped below the pin, an unreadable row, or a drifted taxonomy copy. It does not see a log written to a third location, a replacement that leaves the counts unchanged, a lawful-only file disappearing, or a row in a file whose extension is not `.jsonl`; these are stated in that file's own docstring, and this sentence carried the unqualified form until a cross-model panel arm read it against them — after which it said "both" beside an enumeration the docstring gave as three, which the Opus gate caught the next day, so it now carries no count at all.

## GPT Cross-Model Dispatch Procedure (GPT panel arms)

→ Moved verbatim to `references/gpt-procedure.md` (same heading) in qc v3.10.0. Read that file in full, to its end-of-file line, before any GPT or DeepSeek dispatch is built; if it cannot be read, that dispatch fails and degrades per `references/sub-mode.md` § Degradation. Never reconstruct the procedure from memory or from this line (`SKILL.md` § Load map).

## DeepSeek Cross-Model Dispatch Procedure (DeepSeek panel arms — v3.5.0)

→ Moved verbatim to `references/ds-procedure.md` (same heading) in qc v3.10.0. Under `--ds`, or when the bare-`--sub` Opus panel arm falls back to a DeepSeek arm, read that file and `references/gpt-procedure.md` in full, each to its end-of-file line, before the DeepSeek dispatch is built; if either cannot be read, that dispatch fails and degrades per `references/sub-mode.md` § Degradation. Never reconstruct the procedure from memory or from this line (`SKILL.md` § Load map).

## qc-only: panel-phase discrimination & GPT-failure fallback (does NOT apply to ask-gpt)

→ Moved verbatim to `references/gpt-procedure.md` (same heading) in qc v3.10.0, under the same read rule as § GPT Cross-Model Dispatch Procedure above (`SKILL.md` § Load map).

## Fill-in Field Definitions

- `{{TARGET_TYPE}}`: the target type from Parameter Parsing (Code / Plan / Document / Data / Advice / Skill/Prompt)
- `{{DOMAIN_CONTEXT}}`: 1-2 sentence description of the domain (e.g., "R tidyverse data processing script for epidemiological analysis" / "academic manuscript following STROBE guidelines")
- `{{TARGET_OVERLAYS}}`: copy the full overlay checklist for the target type from `qc/SKILL.md` § Target-Specific Overlays (e.g., for Code: "+Security vulnerabilities +Performance +Error handling +Readability +Dependency reasonableness +Test coverage")
- `{{ORIGINAL_FILE_PATH}}`: for file-based targets, the original file path on disk (e.g., `~/project/analysis.R`); for in-context content, write "N/A — in-context content"
- `{{QC_SUB_DIR}}`: the session-unique working directory path generated in the Session directory step (e.g., `/c/tmp/qc_sub_1776000000_4321_12345`) — Git Bash MSYS form; do NOT use Windows uppercase `C:/tmp/...` form (empirical drift cause through v1.7.8, fixed in v1.7.9)

## Additional Context Constraint

If the main agent needs to provide additional context (e.g., round number, what previous rounds found), it may add a `## Additional Context` section AFTER the template content. **Stdout transports place it differently (v3.5.3)**: a GPT or DeepSeek packet must end with the stdout contract block (§ GPT Cross-Model Dispatch Procedure step 1, pre-dispatch construction check), so on those arms the section goes after the template body and BEFORE the arm's lens block, if any, so that the lens block and (on a DeepSeek arm) the transport block stay between this section and the stdout contract, and the contract stays the packet's final content. In every transport this section MUST NOT override, narrow, or prioritize any dimension over others. Violations — such as "focus on Completeness" or "particularly check blast radius" — are prohibited. **Exactly two spec-versioned exceptions are sanctioned (v3.0.0), and only these**: (1) the panel **lens blocks** (§ Panel Dispatch → Lens blocks — fixed verbatim blocks that widen an arm's emphasis without narrowing scope); (2) the **delta re-verify packet** (§ Panel Dispatch → Delta re-verify packet — the gate-Minor path's bounded fix-verification dispatch, whose narrowed task is its documented purpose). Both are verbatim-only: extending, paraphrasing, or improvising on either is a violation of this constraint, not a third exception. When the register is non-empty (WNF items or declined-observation entries), Additional Context SHOULD include: "The WNF Register in qc_input_temp.md lists items the user has marked as won't-fix and any declined-observation anchors (`Path: n/a` — observations previously adjudicated and declined with a recorded reason; audit-only, rating-neutral). Review these areas independently, but classify re-identifications under `wnf_reidentified`, not `new_findings`."

<!-- END OF qc references/subagent-spec.md: a reader that has not seen this line has not read the whole file -->
