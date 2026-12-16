---
description: "5-gate necessity review of Claude's own proposals — KEEP / REFINE / RETRACT per proposal; default 5 passes, --N to override; user-set goals and prior rulings are out of scope; read-only checks allowed"
allowed-tools: Read Grep Glob
---
<!-- version: 1.2.2 (2026-11-27) — § Multi-pass Mode no longer calls the passes independent or says a pass sees only its inputs; § Output counts REFINE versions whose wording differs as 分歧 and tags a version the user picks `(user-picked)`. -->

# /necess — Is this actually necessary?

Against action bias and the drilldown trap. Shared gates follow `/rus.md@v1.5.0`.

## Arguments

- `/necess` ≡ `/necess --5`; `--N` (N ∈ 1–5) sets passes.
- **Format rule**: only `--<digit>` is accepted. `--0`, `--6+`, `--abc`, positional `3`, `-3` and `--N=3` are malformed: print this block and refuse; for N > 5 point to the ladder's current L4 `--sub` form (CLAUDE.md § Workflow). Text after a valid `--N` is user annotation and is ignored.

## What To Do

Review every **proposal** (a Claude-initiated recommendation to add, change or remove code, config, docs, scope or approach, `/necess` itself included) in the last substantive Claude response, unless the user widens the scope. Tool output, status and direct answers are not proposals.

**Scope rule**: goals the user set and matters the user already ruled on are **not** under review; the means Claude chose to reach them are. A proposal contradicting a user ruling or standing rule in context **fails Gate 1**; quote the ruling. A rulings file named in context but unread: read it if one Read can, else write `<path> 未读` and assume no direction. This session's own logs (`/auto-run` decision log, qc round-log) are not user rulings.

Run each proposal through all five gates:

1. **Necessity** — is the status quo genuinely broken, or does proposing just feel like progress? Does the Null option (do nothing) fail the user's need?
2. **Mechanism** — what concrete mechanism makes it work, run by whom, when? Hard (hook, config key) or soft (text), and is the gap acceptable? The shared gates run here.
3. **Proportionality** — does the complexity match the problem? Is there a simpler 80%-effect version, or a layer of complexity theatre?
4. **Counterfactual** — without drilldown momentum ("how to implement X" mode), would I still recommend X? Is this sunk cost?
5. **Reversibility / blast radius** — how hard to undo, how wide the damage; is confidence calibrated to the stakes (L0–L4)?

**Read-only checks**: if one read-only call answers 便宜 (Read, Grep, Glob, or Bash that writes nothing, keeps git state and stays offline, e.g. `git check-ignore`), run it and cite the answer. Never Edit, Write or AskUserQuestion; mark a multi-step or writing check `交调用方核`.

### Shared gates (Gate 2 conditionals)

**Five-question gate** — fires when the target asserts a PMID/DOI/citation; a product, feature or config-key attribution; a historical or empirical claim; or a negative claim ("X is not Y", "X does not exist").

1. **候选** — what other answers exist besides the one claimed?
2. **权威** — what is the first-party source (Anthropic docs, PubMed, DOI, WHO ATC, the tool's own docs)?
3. **便宜** — what is the cheapest check available now (one grep, one fetch, one doc page)?
4. **独立** — is the check independent of the claim's own source?
5. **置信** — after the check, is the confidence calibrated and the hedge right?

Any question without a clean answer → hedge the claim; if it cannot be checked cheaply, flag it under Correctness.

**Negative-assertion scope gate** — fires on a negative claim in confident tone, the highest-risk combination (`ref_real_time_attribution_detection.md`):

- Was the search space complete? (empty grep ≠ absent; missing file ≠ missing feature)
- Absence of evidence, or evidence of absence?
- A broader scope (directories, branches, versions) left unchecked?
- Current state confused with permanent state?

Any concern unresolved → hedged wording ("I did not find X in Y"), never "X does not exist".

**Here**: the block above is rus's text verbatim (Dim 10 diffs it with rus's text at an unchanged pin). "Flag it under Correctness" = Gate 2 fails, the user adjudicates; "hedged wording" = the verdict's reason is hedged. A five-question answer not clean → Gate 2 fails (KEEP → REFINE; a REFINE gets a stronger hedge). The scope gate also covers a RETRACT or REFINE's own reasoning ("not broken", "no mechanism"); unresolved → RETRACT → REFINE, KEEP unaffected.

### Verdicts

- Passes all five → **KEEP** (substance stands).
- Fails 1–2 → **REFINE**: a simpler, narrower or better-justified version. "Not now" is `REFINE — defer until <trigger>`; there is no DEFER label.
- Fails 3+ → **RETRACT**: the Null option, a first-class outcome, not a retreat. A RETRACT resting on pure conservatism, not a specific gate failure → REFINE.
- Each gate failure cites its evidence (the claim, mechanism gap or complexity layer).

**No rubber stamp**: read each proposal as a stranger's, hunting for reasons not to do it.

## Multi-pass Mode

`/necess --5` = 5 passes of the 5-gate necessity filter. **Every pass runs all five gates on every proposal**; one gate per pass, or gates spread over passes, is a deviation (2026-10-10), not N passes. Each pass opens with this internal prompt:

> "This is Pass {k}/{N}. Pretend you have never seen Pass 1..{k-1}. Re-read the proposals from scratch, ignore prior verdicts, and run all five gates plus the shared gates (where they trigger) on every proposal. Do not reference prior conclusions; do not intentionally agree or disagree with them."

Pass k bases its verdict only on the user's question, the proposals, and the rulings and standing rules in context (earlier passes stay visible in that context, and it disregards them), and decides for itself whether a gate fires; aggregation waits for all N. **Independence is approximated, not enforced** (one shared context; § Escalation).

### Aggregation — Strategy A — no majority vote

| Across N passes | Output |
|---|---|
| All RETRACT | RETRACT N/N + the Null option |
| All KEEP | KEEP N/N + merged refinement notes |
| All REFINE, identical wording | REFINE N/N + the refined version |
| All REFINE, wording differs (near-identical included) | every version side by side; the user picks |
| Any mix (2-vs-1 included) | **divergence report**: every pass's verdict and reasoning in full; the user adjudicates |

Never vote, pick a majority or average: the divergence is the finding.

## Output

The first line is always the consistency line — single pass `**🔁 必要性 1 遍：A KEEP · B REFINE · C RETRACT**`; multi-pass `**🔁 必要性 N 遍：A KEEP 5/5 · B REFINE 5/5 · C KEEP 3/5 REFINE 2/5 → 分歧**` (k/N = passes holding that verdict; two or more verdicts, or REFINE versions whose wording differs, → 分歧, expanded in full below). It never replaces the Pass sections.

**Single pass** (pointer style; the block is the final answer): KEEP items named only; a REFINE prints its full revised version; a RETRACT one line, Null option + failed gates. Second line: 「本块即终答，未列出的 KEEP 项以原文为准」. All KEEP → 2–3 sentences on the gate that came closest to failing.

**Multi-pass**: N `### Pass k Verdict` sections (the skeleton below is elided), each giving every proposal a verdict + one-line gate reasons (shared-gate findings inline); never a table. Convergence Analysis gives each converged proposal one tag-form line, a caller's Outcome tag; a diverging one gets none, and when the user then picks one of its versions, the caller tags that version `necess --5: <verdict> (user-picked)`.

```
**🔁 必要性 N 遍：…**

## /necess --N Review

### Pass 1 Verdict
- A: REFINE — fails Proportionality (reason)

### Pass N Verdict
- …

### Convergence Analysis
- A — necess --N: REFINE (N/N)

### Integrated Revised Response
[pointer style; divergence reports in full]
```

Run once; necess output is final — do not re-gate it. No proposals → "no proposals to evaluate, skipping", exit. After compaction, review what remains and say so. No severity labels.

## Escalation

High-stakes or meta-tool proposals, or persistent divergence → the ladder's current L3/L4 `--sub` form (CLAUDE.md § Workflow), a real subagent; `/necess --N` only approximates isolation.
