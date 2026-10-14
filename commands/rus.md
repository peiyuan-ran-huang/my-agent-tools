---
description: "Quick critical self-review of Claude's last response — lightweight /qc alternative"
allowed-tools: ""
---
<!-- version: 1.5.0 (2026-10-12) — slimmed; fourth lens 既有约束视角; binary row in Layer B; multi-pass output opens with a consistency line. -->

# RUS — R U Sure?

## Arguments

- `/rus` (≡ `/rus --1`) — one pass: angle rotation + three-dimension check + conditional deep-checks.
- `/rus --N`, N ∈ {2,3,4,5} — N counterfactual passes, then aggregate (§ Multi-pass).
- **Format rule**: only `--<digit>` is accepted. `--0`, `--6+`, `--abc`, positional `3`, `-3` and `--N=3` are malformed: print this block and refuse; for N > 5 point to the ladder's current L4 `--sub` form (CLAUDE.md § Workflow). Text after a valid `--N` is user annotation and is ignored.

## What To Do

Re-read your last **substantive** response (reasoning, analysis or recommendations; code with explanation counts; bare tool output and status messages do not) and examine it on three dimensions:

1. **Correctness** — are facts, numbers, logic and reasoning right? Would it survive fact-checking? Run the gates below when they trigger.
2. **Completeness** — missed caveats, edge cases, alternatives or considerations the user should know?
3. **Confidence calibration** — anything stated with more certainty than warranted?

### Angle rotation (always on)

Walk the target through four lenses and merge what each finds into the three dimensions; lenses are not output sections.

- **用户视角** — does it answer what was actually asked, or drift to an adjacent topic?
- **敌方评审视角** — what is the strongest argument a skeptical reviewer would raise first?
- **未来自己视角** — reread in six months without context: what sounds over-confident or under-supported?
- **既有约束视角** — does it contradict a ruling the user already gave in this context, or a standing rule?

### Shared gates (Correctness conditionals)

<!-- canonical text; brief.md Phase 3 and necess.md Gate 2 copy this block verbatim (mirrors CLAUDE.md § Workflow factual-attribution hard gate) -->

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

### Re-examine, do not rubber-stamp

- Read it as if a stranger wrote it and your job is to find problems.
- For each claim: how do I know this, and could I be confusing similar concepts? For each recommendation: what is the strongest argument against it?
- Re-derive every number step by step.
- Re-read the user's question: was that what was answered?

## Multi-pass Mode (`--N`)

Each pass runs the full logic above and decides **for itself** whether a conditional gate fires. Each pass opens with this internal prompt:

> "This is Pass {k}/{N}. Pretend you have never seen Pass 1..{k-1}. Re-read the target from scratch, ignore prior findings, and run angle rotation + three-dimension check + the shared gates (where they trigger) again from the user's original question. Do not reference prior conclusions; do not intentionally agree or disagree with them."

Pass k receives only the user's question, the target, and the user's rulings and standing rules in context, never another pass's findings; aggregation happens after all N passes. **Independence is approximated, not enforced** — passes share one context; for real isolation see § Escalation.

### Aggregation — Strategy A strict

**Layer A — per dimension**:

| N-pass outcome | Output |
|---|---|
| All N OK | "D: N/N OK" |
| All N issue, lists identical | unified issue list |
| All N issue, lists differ | each pass's list separately |
| Mixed (any OK + any issue, 2-vs-1 included) | every pass's finding verbatim, no vote |

**Layer B — final output**:

| N-pass outcome | Output |
|---|---|
| All OK | one 2–3 sentence "no issues" note |
| All issue, near-identical rewrites | unified rewrite + "N/N convergence" |
| All issue, materially different rewrites | Option 1..N side by side, no merge |
| Mixed | each OK-pass confirmation + each issue-pass rewrite verbatim |
| Binary target (approve/reject, no letters) | 批准／否决 is the letter each pass votes; any split → show every pass verbatim |

Near-identical = the same substantive edits differing only in paraphrase, order or formatting; any substantive difference (another claim hedged, fact corrected, caveat added, scope changed) is divergence. Err toward showing more options. **Never majority-vote**: the divergence is the finding.

## Output

**Single pass** — issues found: list each briefly (gate findings inline under Correctness), then the **complete corrected response**, keeping correct parts verbatim. No issues: name the 1–2 areas of most uncertainty and why they held, or what could not be verified — 2–3 sentences.

**Multi-pass**:

```
## /rus --N Self-Review

**🔁 自审 N 遍：正确性 k/N · 完整性 k/N · 置信 k/N**（k = OK 遍数；有 Layer B 字母或 批准／否决 时加「结论 k/N 一致（<字母>）」，k = 持该结论的遍数；结论有分歧则逐个列「A k/N · B k/N」）

### Pass k (k=1..N)
- Perspective scan: [user / adversarial / future / constraint notes]
- Correctness / Completeness / Confidence calibration: [OK / issues] (gates inline)
- **Pass k corrected response** (if any dimension flagged): [complete rewrite]

### Convergence Analysis (Layer A)
- [each dimension's k/N verdict, per the Layer A table]

### Final Output (Layer B)
[the Layer B table's row for this outcome]
```

If the target has left context, review what remains and say what could not be reviewed; if only non-substantive content exists, say there is nothing to review. No severity labels and no other structure.

## Escalation

When self-review bias is the dominant risk → `/qc --sub`, or its loop form at the ladder-appropriate depth (CLAUDE.md § Workflow): a physically separate subagent, where `/rus --N` only approximates isolation in one context.
