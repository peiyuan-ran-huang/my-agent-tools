---
description: "5-gate necessity review of Claude's own proposals — KEEP / REFINE / RETRACT per proposal; default 5 passes, --N to override; user-set goals and prior rulings are out of scope; read-only checks allowed"
allowed-tools: Read Grep Glob
---
<!-- version: 1.3.0 (2026-12-26) — slimmed, same behaviour. -->

# /necess — is this actually necessary?

Against action bias. Shared gates follow `/rus.md@v1.5.1`.

**Arguments.** `/necess` = `/necess --5`; `--N`, N from 1 to 5, sets the passes. Only `--<digit>` is accepted: for `--0`, `--6` and above, `--abc`, `3`, `-3` or `--N=3` print this paragraph and refuse; above 5 also point to the `--sub` form for L4 (`~/.claude/references/workflow-contract.md` ④). Text after a valid `--N` is the user's note; ignore it.

## What is reviewed

Every **proposal** in your last substantive response, unless the user widens the scope: a recommendation of yours to add, change or remove code, configuration, documents, scope or approach, `/necess` itself included. Tool output, status and direct answers are not proposals. None → "no proposals to evaluate, skipping", and stop.

Goals the user set and matters they already ruled on are **not** under review; the means you chose are. A proposal that contradicts a ruling or standing rule **fails Gate 1**: quote the ruling. A rulings file that is named but unread: read it if one Read does it, else write `<path> 未读` and assume nothing. This session's own logs (`/auto-run` decisions, qc rounds) are not rulings.

## The five gates

Read each proposal as a stranger's and look for reasons not to do it.

1. **Necessity**: is the status quo broken, or does proposing feel like progress? Does doing nothing fail the user's need?
2. **Mechanism**: what makes it work, run by whom, when? Hard (hook, config key) or soft (text), and is the gap acceptable? The shared gates run here.
3. **Proportionality**: a simpler version with 80% of the effect? Complexity for show?
4. **Counterfactual**: without the momentum of "how do I implement X", would I still recommend X? Sunk cost?
5. **Reversibility and blast radius**: how hard to undo, how wide the damage, is the confidence right for the stakes?

**Checks**: if one read-only call answers 便宜 (Read, Grep, Glob, or Bash that writes nothing, keeps git state and stays offline), make it and cite the result. Never Edit, Write or AskUserQuestion; a check with several steps or a write is marked `交调用方核`.

### Shared gates (within Gate 2)

**Five-question gate** — fires when the target asserts a PMID/DOI/citation; a product, feature or config-key attribution; a historical or empirical claim; or a negative claim ("X is not Y", "X does not exist"). **候选**: what other answers exist? **权威**: what is the first-party source? **便宜**: what is the cheapest check available now? **独立**: is it independent of the claim's own source? **置信**: after it, is the confidence calibrated and the hedge right? Any question without a clean answer → hedge the claim; if it cannot be checked cheaply, flag it under Correctness.

**Negative-assertion scope gate** — fires on a negative claim in confident tone, the highest-risk combination (`ref_real_time_attribution_detection.md`). Was the search space complete (empty grep ≠ absent; missing file ≠ missing feature)? Absence of evidence, or evidence of absence? A broader scope (directories, branches, versions) left unchecked? Current state confused with permanent state?

Any concern unresolved → hedged wording ("I did not find X in Y"), never "X does not exist".

**Here**: the block is rus's text verbatim. "Flag it under Correctness" = Gate 2 fails and the user adjudicates; "hedged wording" = the reason of the verdict is hedged. A five-question answer that is not clean → Gate 2 fails (KEEP becomes REFINE; a REFINE gets a stronger hedge). The scope gate also covers the reasoning of a RETRACT or REFINE ("not broken", "no mechanism"): unresolved → RETRACT becomes REFINE, KEEP unaffected.

### Verdicts

- No gate failed → **KEEP**.
- 1–2 failed → **REFINE**: a simpler, narrower or better justified version. "Not now" is `REFINE — defer until <trigger>`; there is no DEFER.
- 3 or more → **RETRACT**: do nothing, a first-class outcome. If it rests on mere caution and no particular gate → REFINE.
- Every failed gate cites its evidence.

## Several passes

**Every pass runs all five gates on every proposal**; spreading the gates over the passes is a deviation (2026-10-10), not N passes. Each pass starts afresh from the user's question, the proposals and the rulings and standing rules in context, decides anew which gates fire, disregards the earlier reasoning and verdicts, and neither agrees nor disagrees with them on purpose. Aggregate only after all N:

| Across N passes | Output |
|---|---|
| All RETRACT | RETRACT N/N + doing nothing |
| All KEEP | KEEP N/N + merged notes |
| All REFINE, identical wording | REFINE N/N + that version |
| All REFINE, any other wording | every version side by side; the user picks |
| Mixed, 2 against 1 included | **divergence report**: every pass's verdict and reasoning in full; the user adjudicates |

Never vote or average (Strategy A): the divergence is the finding.

## Output

First line, always: `**🔁 必要性 1 遍：A KEEP · B REFINE · C RETRACT**`, or for several passes `**🔁 必要性 N 遍：A KEEP 5/5 · B REFINE 5/5 · C KEEP 3/5 REFINE 2/5 → 分歧**` (k/N = passes with that verdict; two verdicts, or REFINE versions in different words → 分歧, set out in full below).

**One pass**: second line 「本块即终答，未列出的 KEEP 项以原文为准」. Then KEEP items by name only, a REFINE with its full new version, a RETRACT in one line: doing nothing + the failed gates. All KEEP → 2–3 sentences on the gate that came closest to failing.

**Several passes**: besides the first line, which never replaces them, a section per pass with a verdict and one-line reasons for every proposal (findings of the shared gates inline), never a table. Under Convergence Analysis one tag line per converged proposal, which callers copy as its outcome tag; a diverging one gets none, and if the user then picks a version, the caller tags it `necess --5: <verdict> (user-picked)`.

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

Run once: the result is final and is not gated again. After a compaction review what is left, and say so. No severity labels.

The passes share one context, so their independence is only approximated. High-stakes or meta-tool proposals, or divergence that persists → the current L3 or L4 `--sub` form (`~/.claude/references/workflow-contract.md` ④).
