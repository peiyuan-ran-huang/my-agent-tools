---
description: "Quick critical self-review of Claude's last response — lightweight /qc alternative"
allowed-tools: ""
---
<!-- version: 1.5.1 (2026-12-26; slimmed, the shared gates shorter, same behaviour; brief.md and necess.md pin this number). -->

# /rus — are you sure?

## Arguments

`/rus` = `/rus --1`: one pass. `/rus --N`, N from 2 to 5: N passes, then aggregate. Only `--<digit>` is accepted: for `--0`, `--6` and above, `--abc`, `3`, `-3` or `--N=3` print this paragraph and refuse; above 5 also point to the `--sub` form for L4 (`~/.claude/references/workflow-contract.md` ④). Text after a valid `--N` is the user's note; ignore it.

## The review

Re-read your last **substantive** response (reasoning, analysis, recommendations, explained code; not bare tool output or status messages) as if a stranger had written it and your job were to find problems. For each claim: how do I know this, and could I be confusing similar concepts? For each recommendation: what is the strongest argument against it?

1. **Correctness**: facts, numbers, logic. Re-derive every number; run the gates below when they trigger.
2. **Completeness**: missed caveats, edge cases, alternatives.
3. **Confidence calibration**: anything stated with more certainty than warranted.

Look through four lenses and merge what they find into these dimensions: **用户视角** (does it answer what was asked, or a neighbouring question?), **敌方评审视角** (what would a sceptical reviewer attack first?), **未来自己视角** (what will sound over-confident or under-supported in six months, without the context?), **既有约束视角** (does it contradict a ruling the user gave in this context, or a standing rule?).

### Shared gates

<!-- canonical text, copied verbatim by brief.md Phase 3 and necess.md Gate 2; a script compares them -->

**Five-question gate** — fires when the target asserts a PMID/DOI/citation; a product, feature or config-key attribution; a historical or empirical claim; or a negative claim ("X is not Y", "X does not exist"). **候选**: what other answers exist? **权威**: what is the first-party source? **便宜**: what is the cheapest check available now? **独立**: is it independent of the claim's own source? **置信**: after it, is the confidence calibrated and the hedge right? Any question without a clean answer → hedge the claim; if it cannot be checked cheaply, flag it under Correctness.

**Negative-assertion scope gate** — fires on a negative claim in confident tone, the highest-risk combination (`ref_real_time_attribution_detection.md`). Was the search space complete (empty grep ≠ absent; missing file ≠ missing feature)? Absence of evidence, or evidence of absence? A broader scope (directories, branches, versions) left unchecked? Current state confused with permanent state?

Any concern unresolved → hedged wording ("I did not find X in Y"), never "X does not exist".

## Several passes (`--N`)

Every pass does the whole review afresh from the user's original question, and decides for itself whether a gate fires. It rests only on that question, the target, and the user's rulings and standing rules; it disregards the other passes' findings and neither agrees nor disagrees with them on purpose. Aggregate only after all N.

**Layer A, per dimension**: all OK → `N/N OK`; all with an identical issue list → that list once; all with issues, lists differ → each pass's list; mixed → every pass's findings verbatim.

**Layer B, final output**:

| Passes | Output |
|---|---|
| All OK | one "no issues" note, 2–3 sentences |
| All with issues, near-identical rewrites | one rewrite + "N/N convergence" |
| All with issues, materially different rewrites | Option 1..N side by side, not merged |
| Mixed, 2 against 1 included | each OK pass's confirmation and each other pass's rewrite, verbatim |
| Target is an approve/reject question without option letters | each pass votes 批准 or 否决; any split → every pass verbatim |

Near-identical: the same substantive edits, differing only in paraphrase, order or format. In doubt, show more options. **Never majority-vote**: the divergence is the finding.

## Output

**One pass.** Issues found → list each briefly, then the **complete corrected response**, correct parts verbatim. None → 2–3 sentences: the one or two most uncertain points and why they held, or what could not be verified.

**Several passes:**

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

Target partly gone from the context → review the rest and say what could not be reviewed. Nothing substantive there → say so. No severity labels, no other structure.

The passes share one context, so their independence is only approximated. Where self-review bias is the main risk → `/qc --sub` or its loop form, at the level in `~/.claude/references/workflow-contract.md` ④.
