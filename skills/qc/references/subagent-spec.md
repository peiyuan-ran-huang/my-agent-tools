# qc Subagent Specification

Packets, the canonical prompt and verdict handling for `--sub`. Read with `sub-mode.md`. Fenced blocks are copied **verbatim**; fill in only the `{{...}}` fields.

## Subagent Working Directory (QC_SUB_DIR)

At the first dispatch of a session (a `--resume` included) make an id with `echo "$(date +%s)_${BASHPID}_${RANDOM}"`. The directory is `/c/tmp/qc_sub_<id>/`; write that literal path in every command, never a variable or the `C:/` form unless a command below asks for it. Before writing a round's packets, and again after integrating its last verdict, empty it with:

```bash
python ~/.claude/scripts/qc_sub_rotate.py <id>
```

It moves the contents to a holding area for 7 days. Never use `rm` or `find -delete`. Exit 1 → make a new id and rotate that, once. Any other nonzero exit, or a second failure → show the output and treat the dispatch as failed (`sub-mode.md` § Degradation); never write into an uncleared directory.

## Input Files

Written to `QC_SUB_DIR` for Claude arms; inlined for GPT and DeepSeek arms.

- **`target_temp.md`**: the target's content.
- **`qc_input_temp.md`**: your five-dimension findings in report format, each heading with an id, `#### [F<n>] [Dimension] — [Severity]` (`F1`, `F2`, …; ids appear only here). No findings → the `✓ …: No issues` line, a blank line, `**Overall Rating**: Pass`. Then:
  - `## WNF Register`, if it has entries: `- [WNF-1] Dimension: description (Reason: …) (Path: 1|2|3|4|n/a)`. Explain in it that `n/a` entries are declined observations, that a re-identified entry goes under `wnf_reidentified`, and only new issues under `new_findings`. More than 20 entries → panel arms get the count and the five most severe.
  - `## Matched Pitfalls`: the entries that apply to this target.

## Canonical Subagent Prompt Template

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

**Concision runs through all five.** The target should solve its problem with the least text, code and size. Look for what can go: repetition, needless detail, superseded or dead content, over-engineering. A passage, rule, function or file that can go or be halved without loss is a finding under Optimality: give the exact cut and what the excess costs. Smaller cuts are notes. Never propose cutting needed content, records, quotations or transcriptions, and keep every fix you suggest minimal.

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

**Fields**: `{{TARGET_TYPE}}`; `{{DOMAIN_CONTEXT}}`, 1–2 sentences; `{{TARGET_OVERLAYS}}`, the full overlay list for the type; `{{ORIGINAL_FILE_PATH}}`, or `N/A — in-context content`; `{{QC_SUB_DIR}}`, in `/c/tmp/…` form.

**Additional Context (optional).** A `## Additional Context` section (round number, earlier findings) may follow the template; for GPT and DeepSeek it stands before the lens block. It must not narrow, prioritise or skip anything ("focus on Completeness" is forbidden). If the register has entries, include: "The WNF Register in qc_input_temp.md lists items the user has marked as won't-fix and any declined-observation anchors (`Path: n/a` — observations previously adjudicated and declined with a recorded reason; audit-only, rating-neutral). Review these areas independently, but classify re-identifications under `wnf_reidentified`, not `new_findings`." The only permitted additions beyond that are the blocks printed below.

**GPT and DeepSeek arms** answer on stdout: three changes to the template, nothing else. The target content replaces its `Read the file …` pointer, the findings replace theirs, and the stdout contract (`gpt-procedure.md` step 1) replaces the Output Format section. Report `[packet size: <N> KB]` per arm; never trim a packet for its size.

## Panel Dispatch

Each arm's packet differs only by its lens block, inserted just before the Output Format section. Files carry the arm's suffix: `verdict_temp_a.json` (also in the template's text), `gpt_input_a.txt`, `gpt_out_a.txt`, `gpt_err_a.txt`, `rc_a.txt`, `ds_packet_a.md`. A dispatch with one arm uses no suffix.

### Lens blocks

L3's single arm and the Opus arm of a bare `--sub`: A. L4: A and B. The extra `--gpt` arm: C. The `--ds` arm: B if no other arm has it, else C. A fallback arm: that of the arm it replaces. Gate, re-lock, delta, substitute and single dispatches: none.

Lens A:

```
## Panel Lens (sanctioned, spec-versioned — qc v3.0.0)
You are one arm of a multi-reviewer panel; other arms review the same target through different emphases. Your complementary EMPHASIS — in addition to, never instead of, the full five-dimension review above — is CORRECTNESS AND CONSEQUENCES: factual accuracy, logical soundness, failure scenarios, and what observably breaks if a defect ships. This emphasis directs extra attention; it does NOT narrow your scope, skip any dimension, or lower rigor elsewhere.
```

Lens B:

```
## Panel Lens (sanctioned, spec-versioned — qc v3.0.0)
You are one arm of a multi-reviewer panel; other arms review the same target through different emphases. Your complementary EMPHASIS — in addition to, never instead of, the full five-dimension review above — is CONSISTENCY AND BLAST RADIUS: contract drift between documentation and implementation, cross-file and cross-section agreement, and references elsewhere that the reviewed change silently breaks. This emphasis directs extra attention; it does NOT narrow your scope, skip any dimension, or lower rigor elsewhere.
```

Lens C:

```
## Panel Lens (sanctioned, spec-versioned — qc v3.0.0)
You are one arm of a multi-reviewer panel; other arms review the same target through different emphases. Your complementary EMPHASIS — in addition to, never instead of, the full five-dimension review above — is EDGE CASES AND ADVERSARIAL READINGS: boundary inputs, degenerate states, misuse paths, and readings under which the target's claims fail. This emphasis directs extra attention; it does NOT narrow your scope, skip any dimension, or lower rigor elsewhere.
```

### Gate packet

Gate and re-lock get the full template on the target as it now is on disk, never a diff. Additional Context also carries (the list filled in; `none` if the panel led to no fix):

```
The concision of the whole target was judged earlier in this loop. Report excess as a finding only in these passages, changed since the panel read them: {{CHANGED_PASSAGES}}. Excess elsewhere goes in `notes`.
```

and, if the register has entries:

```
Entries marked `Path: n/a` are main-session adjudication declines, not user-consented won't-fix items. If your independent review finds one of them has a concrete consequence scenario the recorded decline reason does not answer, report it in `new_findings` with that scenario — you may overrule the decline. Restatements without new evidence still go under `wnf_reidentified`.
```

### Delta re-verify packet

It replaces the target pointer, the findings pointer and the Cross-validation section with: (1) each gate Minor verbatim, headed `[F1]`, `[F2]`, …, with the exact edit (old → new); (2) the edited regions with their surroundings, and the places a blast-radius scan of the fixes and the search for other forms found; (3) the whole WNF register. `## Your Task` becomes:

```
## Your Task (delta re-verify — bounded)
The gate review raised the Minor findings above; fixes were applied. Verify, for each fix: (a) it correctly and completely resolves its finding; (b) it introduces no new defect within the blast-radius slice provided. Report any NEW defect you find in this material at its true severity — a Critical or Major here pauses the loop. Do not re-review material outside this packet; the full-scope review was the gate's job and is already complete.
```

## Verdict Semantic Validation

Read a Claude arm's verdict only from the file its packet named (`verdict_temp.json`, or with the arm's suffix), before rotating; ignore its chat message. All transports must pass every point:

- The verdict is there, parses, and is not fenced. For a Claude arm, too, failing this is an invalid verdict, not a failed dispatch.
- `verdict` is exactly `confirmed` or `reopened`. Anything else is invalid; **never read it as `confirmed`**.
- `verifier_model`, `area_examined` and `reasoning` are filled in, not copied placeholder text.
- `severity_adjustments`, `new_findings` and `wnf_reidentified` are arrays (absent or `null` is invalid) whose elements have all keys of the schema; `severity` and `proposed` are Critical, Major or Minor.
- `notes` may be absent; if there, it is an array whose elements have `dimension` and `note`. Drop an element that copies the instruction text. Notes never gate.
- `reopened` with nothing in `new_findings` and `wnf_reidentified`, or with any `wnf_ref` that is not in the register, is invalid.

Invalid → `[degraded: subagent JSON invalid]`, name the field and its value, and follow `sub-mode.md` § Degradation. For a GPT arm still judge the attestation and add its tag.

## Post-Dispatch Logic

Run once per round or single review, on the validated and attested verdict (for a panel, on the aggregate, which is `reopened` if any arm reopened):

1. **Resolve every `finding_ref`** to exactly one `F<n>` of the packet that verifier got (whitespace and one pair of brackets ignored). No match, or several → do not apply it; quote it in Coverage. If it proposed Critical or Major, decide it yourself before the rating is final: apply it to the finding it describes, or decline with a reason.
2. **Check the consequence** of every C/M from a GPT arm before applying, adjudicating or rating it: trace the path to a named line, or run it (on a copy if it writes). Real but smaller → lower it and report `lowered <old> → <new severity>: <evidence>`. Holds, or cannot be checked → it stands. Then **apply the severity adjustments**, whatever the verdict, except on WNF items.
3. **Move `new_findings` that match the register to `wnf_reidentified`**, for the record only. Exception, at gate and re-lock: a finding that matches a `Path: n/a` entry and brings evidence its reason does not answer stays, as an overrule. User-consented entries (paths 1–3) are never overruled.
4. **`reopened`**: findings left → add them, adjudicate (in a loop per `sub-mode.md` § Confirmation Layer; else list every decline or lowering with its reason), then rate the round. None left → it counts as `confirmed`.
5. **`confirmed` with `new_findings`**: verdict and rating stand; log a warning. Still decide each finding, at the panel in the same round, otherwise before the exit: adopt it as your own, decline it with a reason (`Path: n/a`, no consent needed here), or note it; never drop one silently. An adopted C/M revokes the exit and counts as a C/M of the phase that found it, so after a re-lock or delta it pauses. An adopted Minor: at the panel, fix it in that round (under `--lite`, defer it); at the gate or re-lock, the row "only Minors" of the gate table; at the delta, WNF path 4. A single review only reports each decision.

## GPT Cross-Model Dispatch Procedure

→ `gpt-procedure.md`

## DeepSeek Cross-Model Dispatch Procedure

→ `ds-procedure.md`

<!-- END OF qc references/subagent-spec.md: a reader that has not seen this line has not read the whole file -->
