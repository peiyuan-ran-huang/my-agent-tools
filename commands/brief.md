---
description: "Enhanced Decision Brief — detect explicit or implicit decision-points, check standing rulings, self-review with /rus-style multi-pass (default 5, --N to override), translate to plain language; --batch emits AskUserQuestion fields, --map restores verbatim source quotes"
allowed-tools: ""
---
<!-- version: 0.2.0 (2026-10-12) — slimmed; default 5 passes, L4 auto-upgrade removed; pointer-style 原文映射 (--map restores quotes); standing-ruling scan (Phase 1.5); --batch; 反方 in 💡建议; consistency line always printed; Word Cap measures the box and only tags an overrun. -->

# /brief — Enhanced Decision Brief

The Decision Brief of `~/.claude/CLAUDE.md` § Workflow, plus multi-pass self-review and a plain-language pass, so the user decides **painlessly** — fully informed and fully understanding. Phase 3 follows `/rus.md@v1.5.0`; Phase 4 follows `/explain.md@v1.0.1`. Where this file and a source disagree, the source is canonical.

## Language

This published version renders the **entire Decision-Brief box in the session's language** — mirror whatever language the user is working in (English session → English box; Chinese session → Chinese box; mixed → majority language). This applies to the box title, all six field labels, the conditional sections (原文映射 / 自审分歧 / 审查摘要), the footer, and every degradation / annotation string in this file.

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

## Trigger

Only an explicit `/brief` invocation; never natural language ("give me a brief"). Ignore `/brief` inside code fences or blockquotes.

## Arguments

| Input | Meaning |
|---|---|
| `/brief` | Most recent decision-point, 5 passes |
| `"<hint>"` / `'<hint>'` | Restrict detection to turns matching the hint (Phase 1). Empty or whitespace-only → as bare |
| `-N` | Nth-most-recent **decision-point** (counted per decision, not per message or turn); pure digits |
| `--N`, N ∈ {1,2,3,4,5} | Pass count override; default 5 |
| `--map` | Print 原文映射 with verbatim quotes |
| `--batch` | Every detected decision-point → AskUserQuestion fields, no boxes (§ Batch mode) |

Any subset combines, in any order. **Each class appears at most once**: two hints, two `-N` (`-1 -2`) or two `--N` (`--2 --5`) → print this table and refuse with 「同类参数只能出现一次」. Malformed → print this table and refuse: `--0`, `--6+`, `--abc`, `-0`, positional `3`, `--N=3`.

## Detection

**Scan window**: the ~10 most recent assistant turns (user turns excluded), widened to 20 before falling to the no-decision-point row of § Degradation.

**Stage 0 (precedence)**: a turn carrying `决策简报（增强版）`, or its rendering in any session language (§ Language, e.g. `Decision Brief (Enhanced)`), is removed from the candidate sequence before anything is counted, so it never consumes a `-N` slot. Exception: a `/brief` with no hint, `-N`, `--map` or `--batch` whose most recent decision-bearing turn is an enhanced Brief takes the "already enhanced" row of § Degradation instead of skipping back past it.

**Stage 1 — explicit Brief**: a literal `决策简报` header or its session-language rendering, e.g. `Decision Brief` (not the enhanced one), or `━━━` box markers.

**Stage 2 — explicit signals** (2+ in one turn = a decision-point): option enumeration (option／选项／approach／方案); trade-off language (on one hand…／一方面…另一方面／tradeoff／权衡／pro/con); recommendation (I recommend／建议／最好／preferred approach); decision request (which approach／你怎么看／需要你决定); conditional framing (if you want X, A; if Y, B).

**Stage 3 — implicit signals** (only when Stages 1–2 find nothing): hedged comparison (X 更简洁但 Y 更安全); unresolved tension between two approaches; a user question answered with analysis but no recommendation; X described as done with Y mentioned but not chosen.

**Several decision-points**, no `-N` and no `--batch` → print, replacing every placeholder:

```
检测到 N 个决策点：

(a) [一句话描述]
(b) [一句话描述]

请指定要 brief 哪一个：
- /brief -1 → ([最新那项的字母])
- /brief -2 → ([次新那项的字母])
- 或 /brief "<具体话题>"
```

One line and one `-N` per candidate; letters follow source order ((a) = first mentioned); `-1` = newest = highest letter. With 3+ candidates add the line `若需项目层统筹审视（这些决策是否相互依赖、顺序如何）→ /meta-think`.

## Internal Phases

### Phase 1 — Resolve target

Apply Detection. `-N` counts back N decision-points; if only M < N exist (M ≥ 1; M = 0 is the no-decision-point row), use `-M` and print `只检测到 M 个决策点，已按 -M 处理`. A hint matches a turn iff `hint.lower()` is a contiguous substring of the turn's full text, lower-cased: literal, no fuzzy or regex matching; several matching turns → the several-decision-points path, scoped to them.

### Phase 1.5 — Standing-ruling scan

Before drafting, scan the context for rulings the user has already given on **the same decision object**: a letter reply to an earlier Brief; 批准／拒绝／不要／以后一律 or a named authorization; a `/days` execution.

- **Hit** → end 📍背景 with `既有裁决：<一句话>（第 K 条）`. Options and recommendation must not contradict it; if contradiction is warranted, 💡建议 says 「与既有裁决 X 冲突，理由…」.
- **Unread ruling carrier**: a file recording user rulings (task manifest, rulings file, decision log) whose path is in context but whose content is not → draft as usual, and print above the box `⚠️ 既有裁决未核：<path> 未读，建议先读取再决定`. **Caller duty**: a caller seeing this line reads that file before making or presenting the decision, and never adopts the recommendation as given. This command does not read it (`allowed-tools: ""`). **Exception**: audit logs this session wrote itself (the `/auto-run` decision log, the qc round-log) record this session's decisions, not the user's, and never trigger the line.
- No hit and no unread carrier → print nothing.

### Phase 2 — Draft Brief

Assemble the six fields of the CLAUDE.md Decision Brief and record, per field, the source turn for 原文映射. When Phase 3 adds content, the mapping entry says so, in one of two forms:

- **Entirely new** (no upstream source): `← Phase 3 完整性审查补入（原文未列）`.
- **Augmented** (upstream source plus Phase 3's addition): `← 第 K 条回复 + Phase 3 完整性审查补入（追加考量）`.

Both forms apply to every field. They separate what the conversation said from what self-review added.

### Phase 3 — Multi-pass self-review

Run N passes (default 5). Each opens with this internal prompt:

> "This is Pass {k}/{N}. Pretend you have never seen Pass 1..{k-1}. Re-read the Draft Brief from scratch, ignore prior findings, and run angle rotation + three-dimension check + the shared gates (where they trigger) again. Do not reference prior conclusions; do not intentionally agree or disagree with them."

Each pass decides for itself whether a gate fires. Independence is approximated, not enforced: passes share one context (§ Escalation for isolation).

**Lenses** (merged into the dimensions, not output): 用户视角 — can the user decide painlessly; are the options exhaustive and the recommendation explicit? 敌方评审视角 — the strongest argument against the recommended option; is 核心权衡 a strawman; is 等级 calibrated? 未来自己视角 — standalone in six months, nothing over-confident? 既有约束视角 — does the Brief contradict a user ruling or standing rule (Phase 1.5)?

**Dimensions**: Correctness (facts, numbers, logic, option attributions); Completeness (missing caveats, edge cases, options); Confidence calibration (certainty beyond the evidence).

**Splice**: an actionable gap (missing option or follow-up question, unstated escalation path, conflated risk) is fixed in the Brief field itself, annotated per Phase 2. Splice fires only when Detection found a decision-point; it never invents one. When a splice adds a synthesized "best of all" option and every pass then agrees on it, the trade-offs between the original options still belong in ⚖️核心权衡, not absorbed into the new option.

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

**Aggregation — Strategy A strict, no majority vote** (divergence is the finding).

Layer A, per dimension: all OK → `N/N`; all issue with identical lists → one list; all issue, lists differ → each list; mixed → every pass verbatim.

| Layer B — recommendation | Output |
|---|---|
| All passes agree on the letter | that letter; no 自审分歧 |
| Same letter, different rationale | that letter + one unified rationale |
| Any divergence | the Draft's letter; 自审分歧 with every pass's rationale |
| Full divergence (N ≥ 2, every pass a different letter) | the Draft's letter; 自审分歧 + `⚠️ <N> 次审查完全分歧 — 建议运行 /meta-think 进行项目级审视` |
| Binary Brief | 批准／否决 is each pass's letter in every row above |

### Phase 4 — Plain-language pass

**Translate, don't transform**: no new facts or sources; no stance shift (hedged stays hedged); no silent error correction (errors belong to Phase 3); no language change (the box stays in the language § Language set).

**Depth by field**: 📍背景 and ❓请决定 get a light parenthetical gloss; ⚖️核心权衡, 🎯选项 and 💡建议 a full plain-language rewrite; 🎚️等级 always an inline gloss naming one tier, or a range with a per-option mapping:

- `L4（最高 stakes：影响所有未来会话或持久化状态 — /qc --loop --sub，隔离子代理排干-确认；用于改 Claude 运行时行为的文件）`
- `L3（高 stakes 但仍可修订 — /qc --sub，一遍隔离复核；用于近终稿 / 终版分析流水线）`
- `L2（中等 stakes — /qc --loop，inline 排干-确认，不派发子代理，另加证据行；用于多文件代码、首稿章节、分析摘要）`
- `L1（routine — 自审 + 证据行；用于单文件小改、单 citation 验证、临时脚本）`
- `L0–L3（视选项不同：B 保持现状无代码改动 → L0；A 切到 data.table 通常涉及 5+ 文件 → L3 复杂 refactor；C 选择性混合视影响范围 L1–L2）`

**Style**: gloss a term on first use, `matcher（针对某类操作的拦截规则）`, then keep the term; analogies precise, never tautological ("hook 是钩子"); code and commands verbatim with the gloss adjacent (`` `/days A`（动作：执行建议选项） ``); 3–5 dense lines per field at most.

**Fidelity check** (internal, every field): no fact added or removed; no L-tier renamed or stakes type swapped; no recommendation letter changed; no error silently fixed (flag it, never patch); every first-use technical term glossed — re-scan 📍⚖️🎯💡 for missed glosses, a known drift. A field that fails reverts to its original wording with a gloss on its heaviest term.

## Output Template

```
[⚠️ 既有裁决未核：<path> 未读，建议先读取再决定 — only per Phase 1.5]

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

- `<N>` and every `k` print the actual numbers, never the placeholder; k counts passes agreeing with the final letter, or OK on that dimension; in `自审分歧 k/N`, k counts dissenting passes.
- **原文映射**: one pointer per field. `--map` appends each quote: `← 第 K 条回复："[引用片段]"`. A compacted source adds `[partial: 原回复已压缩]`.
- **自审分歧** appears only when Layer B diverges.
- **审查摘要** is printed on every Brief. Its first line, the consistency line, is always present; the per-dimension lines follow only for dimensions not N/N OK.
- **Footer**: per-option form for ≤3 options (each action ≈8 Chinese characters or 5 English words); bare `/days [选项字母]` for 4+. A clearly non-competitive option may be omitted from the footer, noted inline (「A 未列出 — 见 ⚖️ 核心权衡」).
- **Binary decision footer**: a binary Brief (approve/reject) omits 选项 per CLAUDE.md, keeps 等级, still glosses 核心权衡 and 建议 (with its 反方), and replaces the `/days` line with `> 决定后告知决定结果即可（无字母选项可传给 /days）`.

## Batch mode (`--batch`)

Run Phases 1.5–4 for each detected decision-point (a hint or `-N` narrows the set), then print, instead of boxes, a field list for one AskUserQuestion call per group of ≤4 questions, grouped by topic (an oversized topic splits), groups in source order:

- `header` ≤ 12 characters: the decision object.
- `question`: 📍背景 in one sentence + ❓请决定, ending with `自审 N/N 一致` or `自审分歧 k/N，详见 Other`; its 自审分歧 table prints below the list for the caller to show on Other.
- `options` (2–4): `label` = option name, the recommended one first with `(Recommended)`; `description` = its one-line trade-off + 🎚️等级 (per option when they differ). `multiSelect`: false unless the options are not exclusive. An option or question text that Phase 3 created or augmented carries `（Phase 3 补入）`.

This command calls no tool: the caller (main session, `/user-action`, `/auto-run`) makes the AskUserQuestion call. A Phase 1.5 ⚠️ line prints above the list. A decision with 5+ options gets its full box, not fields. `--map` adds each question's quoted 原文映射 below the list.

## Word Cap

The box ≤ 1,000 characters, or ≤ 1,400 with 自审分歧 or 4+ options, counted as `len(str)`. The cap trims nothing: the box, its 🎚️等级 gloss, the consistency line, a Phase 1.5 ⚠️ line and every section after the box print whole. Over cap → `[degraded: cap exceeded]` at the footer.

## Degradation

| Failure | Behavior |
|---|---|
| No decision-point in context | `当前上下文未检测到决策点。可：① 先描述要决定的事再 /brief；② /brief "<既有回复中的话题>"` |
| Several decision-points, no `-N`/`--batch` | the candidate list (§ Detection) |
| Context compacted | build from what remains, tagged per § Output Template |
| Full divergence | § Phase 3 Layer B |
| Most recent candidate already enhanced (Stage 0 exception) | `检测到目标已是 /brief 增强版输出。要审查它请用 /rus --5；要做项目级重审用 /meta-think。` |
| Hint matches nothing | `未在近期上下文中找到与 "[hint]" 相关的决策点。请确认话题描述。` |
| `-N` beyond the M found | Phase 1 fallback |
| `-0` | `-N 必须为正整数；裸 /brief 等价于最近的决策点。` |
| Malformed or repeated argument | § Arguments |
| Box over cap | § Word Cap |

## Escalation

- Quality review of a Brief without language change → `/rus --5`
- Necessity audit of the recommended option → `/necess --3`
- Is this the right decision at all → `/meta-think`
- Execute after deciding → `/days [字母]`
- Real isolation (persistent divergence, or self-review bias dominant) → the ladder's current L4 `--sub` form (CLAUDE.md § Workflow)
