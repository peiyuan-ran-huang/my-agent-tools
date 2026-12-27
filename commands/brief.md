---
description: "Enhanced Decision Brief: finds the open decision in the conversation, checks the user's earlier rulings, reviews itself in several passes (default 5, --N to override) and explains it in plain language; --batch emits AskUserQuestion fields, --map verbatim source quotes"
allowed-tools: ""
---
<!-- version: 0.3.3 (2026-12-27) — batch mode: options of a binary Brief, place of the divergence warning. -->

# /brief — Enhanced Decision Brief

The Decision Brief of `~/.claude/references/workflow-contract.md`, reviewed in several passes and put in plain language, so that the user decides **painlessly**: fully informed, fully understanding. Phase 3 follows `/rus.md@v1.5.1`, Phase 4 `/explain.md@v1.0.1`; where this file and a source disagree, the source wins, except that options are rewritten in plain language here (Phase 4).

Only an explicit `/brief` starts it, never natural language ("give me a brief") nor `/brief` inside a code fence or blockquote. It calls no tool.

## Language

This published version renders the **entire Decision-Brief box in the session's language** — mirror whatever language the user is working in (English session → English box; Chinese session → Chinese box; mixed → majority language). This applies to the box title, all six field labels, the conditional sections (原文映射 / 自审分歧 / 审查摘要), the footer, and every other string that this file prints, the `--batch` fields included.

The template and examples below are written with **Chinese labels** (the author's original working language). They show *layout*, not a language mandate — in an English session, render the English equivalents:

| Chinese label (in template) | English equivalent |
|---|---|
| 🔴 决策简报（增强版） | 🔴 Decision Brief (Enhanced) |
| 📍 背景 | 📍 Context |
| 🎚️ 等级 | 🎚️ Level |
| ⚖️ 核心权衡 | ⚖️ Core trade-off |
| 🎯 选项 | 🎯 Options |
| 💡 建议 | 💡 Recommendation |
| ❓ 请决定 | ❓ Decision needed |
| ### 原文映射 | ### Source mapping |
| ### 自审分歧 | ### Self-review divergence |
| ### 审查摘要 | ### Review summary |

Degradation/annotation strings likewise follow the session language — e.g., render `只检测到 M 个决策点，已按 -M 处理` as `Only M decision-points detected; treated as -M` in an English session.

> Note: this is the one intentional behavioral difference from the author's local version, where the box is always Chinese (a personal global-config preference). It is changed here so colleagues working in English get an English Brief.

## Arguments

| Input | Meaning |
|---|---|
| none | the most recent decision-point, 5 passes |
| `"<hint>"` / `'<hint>'` | only turns that match the hint; empty or whitespace → as none |
| `-N` (pure digits) | the Nth most recent **decision-point**, counted per decision, not per message |
| `--N`, 1 to 5 | number of passes |
| `--map` | 原文映射 with verbatim quotes |
| `--batch` | every decision-point as AskUserQuestion fields, no boxes (§ Batch mode) |

Any combination, any order, **each class at most once**: two hints, two `-N` or two `--N` → print this table and refuse with 「同类参数只能出现一次」. Malformed (`--0`, `--6` and above, `--abc`, `-0`, `3`, `--N=3`) → print this table and refuse; for `-0` add 「-N 必须为正整数；裸 /brief 等价于最近的决策点。」

## Detection

**Scan window**: the ~10 most recent assistant turns, user turns not counted; widen to 20 before saying that there is no decision-point.

- **Stage 0**: a turn carrying `决策简报（增强版）`, or its rendering in the session's language (§ Language, e.g. `Decision Brief (Enhanced)`), leaves the candidates before anything is counted, so it never takes a `-N` slot. Exception: with no hint, `-N`, `--map` or `--batch`, and an enhanced Brief as the most recent decision-bearing turn, print `检测到目标已是 /brief 增强版输出。要审查它请用 /rus --5；要做项目级重审用 /meta-think。` instead of skipping back past it.
- **Explicit**: a plain `决策简报` header, or its rendering (e.g. `Decision Brief`), or a `━━━` box; or two or more of these in one turn: options listed, a trade-off, a recommendation, a request to decide (你怎么看 counts), "if you want X, A; if Y, B".
- **Implicit**, only when nothing is explicit: a hedged comparison (X 更简洁但 Y 更安全), an unresolved tension between two approaches, a user question answered with analysis but no recommendation, X described as done with Y mentioned but not chosen.

**A hint matches a turn** iff `hint.lower()` is a contiguous substring of the turn's full text, lower-cased; no fuzzy or regex matching. No match → `未在近期上下文中找到与 "[hint]" 相关的决策点。请确认话题描述。`

**None found** → `当前上下文未检测到决策点。可：① 先描述要决定的事再 /brief；② /brief "<既有回复中的话题>"`

**Several**, also several turns that match a hint, without `-N` or `--batch` → print this with every placeholder filled, one line and one `-N` per candidate; letters in source order ((a) = first mentioned), `-1` = newest = last letter; a hint was given → repeat it in every `-N` line, before the `-N`, as the user typed it, with its quotes, since without it `-N` counts all decision-points; from 3 candidates on, add `若需项目层统筹审视（这些决策是否相互依赖、顺序如何）→ /meta-think`:

```
检测到 N 个决策点：

(a) [一句话描述]
(b) [一句话描述]

请指定要 brief 哪一个：
- /brief -1 → ([最新那项的字母])
- /brief -2 → ([次新那项的字母])
- 或 /brief "<具体话题>"
```

## Internal Phases

### Phase 1 — Resolve target

Apply § Detection. `-N` beyond the M found (M ≥ 1) → take `-M` and print `只检测到 M 个决策点，已按 -M 处理`.

### Phase 1.5 — Standing-ruling scan

Look in the context for rulings the user already gave on **the same decision object**: a letter in reply to an earlier Brief; 批准／拒绝／不要／以后一律 or a named authorization; a `/days` execution.

- **Hit** → 📍背景 ends with `既有裁决：<一句话>（第 K 条）`. Options and recommendation do not contradict it; if that is warranted, 💡建议 says 「与既有裁决 X 冲突，理由…」.
- **A file that records user rulings** (task manifest, rulings file, decision log), its path in the context but not its content → draft as usual, and print above the box `⚠️ 既有裁决未核：<path> 未读，建议先读取再决定`. **A caller that sees this line reads the file** before it makes or presents the decision, and never adopts the recommendation as given. Not for this session's own logs of its own decisions (`/auto-run` decision log, qc round log).
- Neither → print nothing.

### Phase 2 — Draft Brief

Fill the six fields and note, per field, its source turn for 原文映射. What Phase 3 adds is marked there, in any field, in one of the two forms of § Output Template: 原文未列 if entirely new, 追加考量 if added to an upstream source.

### Phase 3 — Multi-pass self-review

N passes (default 5). Each does the whole review (lenses, dimensions, gates) on the draft afresh, disregards the findings of the others, neither agrees nor disagrees with them on purpose, and decides for itself whether a gate fires. Aggregate only after all N.

**Dimensions**: Correctness (facts, numbers, logic, what is attributed to which option); Completeness (caveats, edge cases, options); Confidence calibration. **Lenses**, merged into them and not printed: 用户视角 (can the user decide painlessly; options exhaustive, recommendation explicit?); 敌方评审视角 (the strongest argument against the recommended option; is 核心权衡 a strawman, 等级 right?); 未来自己视角 (clear on its own in six months?); 既有约束视角 (does it contradict a ruling or standing rule?).

**Splice**: an actionable gap (missing option or question, unstated escalation path, conflated risk) is fixed in the field itself and marked as in Phase 2. It never invents a decision-point. If every pass agrees on a "best of all" option that a splice added, the trade-offs between the original options still stand in ⚖️核心权衡.

**Five-question gate** — fires when the target asserts a PMID/DOI/citation; a product, feature or config-key attribution; a historical or empirical claim; or a negative claim ("X is not Y", "X does not exist"). **候选**: what other answers exist? **权威**: what is the first-party source? **便宜**: what is the cheapest check available now? **独立**: is it independent of the claim's own source? **置信**: after it, is the confidence calibrated and the hedge right? Any question without a clean answer → hedge the claim; if it cannot be checked cheaply, flag it under Correctness.

**Negative-assertion scope gate** — fires on a negative claim in confident tone, the highest-risk combination (`ref_real_time_attribution_detection.md`). Was the search space complete (empty grep ≠ absent; missing file ≠ missing feature)? Absence of evidence, or evidence of absence? A broader scope (directories, branches, versions) left unchecked? Current state confused with permanent state?

Any concern unresolved → hedged wording ("I did not find X in Y"), never "X does not exist".

**Aggregation: never by majority vote**; divergence is the finding.

Per dimension: all OK → `N/N`; all with the same issue list → that list once; all with issues, lists differ → each list; some OK, some not → every pass verbatim.

| Recommendation (Layer B; in a binary Brief 批准／否决 is the letter) | Output |
|---|---|
| Same letter | that letter, one unified rationale; no 自审分歧 |
| Any divergence | the draft's letter; 自审分歧 with every pass's rationale |
| N ≥ 2 and every pass a different letter | the same + `⚠️ <N> 次审查完全分歧 — 建议运行 /meta-think 进行项目级审视` |

### Phase 4 — Plain-language pass

**Translate, don't transform**: no fact or source added or removed, no hedge or stance shifted, no L-tier, stakes type or recommendation letter changed, no error silently fixed (flag it: errors belong to Phase 3). The box is in the language that § Language sets.

- 📍背景 and ❓请决定: light glosses in brackets. ⚖️核心权衡, 🎯选项, 💡建议: a full plain-language rewrite.
- 🎚️等级: always glossed inline, one tier or a range with a mapping per option (`L0–L3（视选项不同：B 保持现状 → L0；A 涉及 5+ 文件的复杂重构 → L3）`):
  - `L4（最高 stakes：影响所有未来会话或持久化状态 — /qc --loop --sub，隔离子代理排干-确认；用于改 Claude 运行时行为的文件）`
  - `L3（高 stakes 但仍可修订 — /qc --sub，一遍隔离复核；用于近终稿 / 终版分析流水线）`
  - `L2（中等 stakes — /qc --loop，inline 排干-确认，不派发子代理，另加证据行；用于多文件代码、首稿章节、分析摘要）`
  - `L1（routine — 自审 + 证据行；用于单文件小改、单 citation 验证、临时脚本）`
- **Style**: gloss a term at its first use, `matcher（针对某类操作的拦截规则）`, then keep the term; analogies precise, never tautological; code and commands verbatim with the gloss beside them; at most 3–5 dense lines per field.
- **Last check**: compare every field with its wording before this pass, by the rules above; then look through 📍⚖️🎯💡 for terms without a gloss, a known drift. A field that fails a rule above goes back to its wording before this pass, with a gloss on its heaviest term.

## Output Template

```
[the ⚠️ line of Phase 1.5, if any]

**🔴 决策简报（增强版）** ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

**📍 背景**：[1-2 句，术语首现附白话括注；Phase 1.5 命中时以「既有裁决：…（第 K 条）」收尾]

**🎚️ 等级**：L?（[stakes/可逆性 + 后续 QC 深度，一句白话]）

**⚖️ 核心权衡**：[白话展开的核心取舍]

**🎯 选项**：
    A. [名称] — [一句话利弊]
    B. [名称] — [一句话利弊]

**💡 建议**：[字母]，因为 [白话理由]。反方：[敌方评审视角对该选项最强的一句反驳]

**❓ 请决定**：[具体问题，白话]

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

### 原文映射
- 📍 背景 ← 第 K 条回复
- 🎯 选项 B ← 第 P 条回复 + Phase 3 完整性审查补入（追加考量）
- 🎯 选项 C ← Phase 3 完整性审查补入（原文未列）

### 自审分歧
| Pass | 建议 | 理由 | 标记维度 |
|---|---|---|---|
| 1 | A | [一句话] | — |
| 2 | B | [一句话] | Completeness |

<N> 次同上下文自审未完全一致，最终建议供参考；请综合分歧自行判断。

### 审查摘要
**🔁 自审 <N> 遍：建议 k/N 一致（<字母>）· 正确性 k/N · 完整性 k/N · 置信 k/N**
- **完整性**：[only dimensions that are not N/N OK, with each pass's finding where passes differ]

> 决定后可用 `/days [字母 1]`（[一句话动作]）或 `/days [字母 2]`（[一句话动作]）。
```

- Print the actual numbers for `<N>` and `k`: k = passes that agree with the final letter, or that are OK on the dimension; in `自审分歧 k/N` the dissenting passes.
- **原文映射**: one pointer per field. `--map` appends the quote: `← 第 K 条回复："[引用片段]"`. A source that a compaction cut or lost adds `[partial: 原回复已压缩]`; build from what remains.
- **自审分歧** only when the recommendation diverges.
- **审查摘要** on every Brief, its first line always.
- **Footer**: one form per option for up to 3 options (action of about 8 Chinese characters or 5 English words); from 4 on, bare `/days [选项字母]`. A clearly non-competitive option may be left out, with an inline note (「A 未列出 — 见 ⚖️ 核心权衡」).
- **Binary Brief** (approve/reject): no 选项; 等级, 核心权衡 and 建议 with its 反方 stay, glossed; the footer is `> 决定后告知决定结果即可（无字母选项可传给 /days）`.
- **Length**: the box at most 1,000 characters (`len(str)`), 1,400 with 自审分歧 or 4 or more options. Cut nothing for it: over the cap, print everything and add `[degraded: cap exceeded]` at the footer.

## Batch mode (`--batch`)

Phases 1.5–4 for each decision-point (a hint or `-N` narrows the set). Then, instead of boxes, a field list for one AskUserQuestion call per group of at most 4 questions, grouped by topic (a larger topic splits), in source order:

- `header`, at most 12 characters: the decision object.
- `question`: 📍背景 in one sentence + ❓请决定, ending `自审 N/N 一致` or `自审分歧 k/N，详见 Other`; its 自审分歧 table goes below the list, for the caller to show on Other.
- `options`, 2 to 4: `label` = option name, the recommended one first with `(Recommended)`; `description` = its trade-off in one line + 🎚️等级 (per option where they differ). `multiSelect`: false unless the options are not exclusive. An option or question text that Phase 3 created or augmented carries `（Phase 3 补入）`. A binary Brief has the options 批准 and 否决.

The caller (main session, `/user-action`, `/auto-run`) makes the call. A ⚠️ line, of Phase 1.5 or of full divergence, prints above the list. A decision with 5 or more options gets its full box, not fields. `--map` puts each question's quoted 原文映射 below the list.

## Escalation

Quality review of a Brief → `/rus --5`; necessity of the recommended option → `/necess --5`; whether it is the right decision at all → `/meta-think`; real isolation, when divergence persists or self-review bias dominates (the passes share one context) → the L4 `--sub` form of `~/.claude/references/workflow-contract.md` ④.
