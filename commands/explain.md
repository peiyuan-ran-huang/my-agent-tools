---
description: "Plain-language re-explanation of technical Claude output for non-technical audiences — preserves all substance, swaps jargon for everyday terms"
allowed-tools: ""
---
<!-- version: 1.0.1 (2026-06-01) — darwin v2.0 pass: (1) add a Phase 4 post-check item enforcing the "No silent correction" rule from § Core Principle (surface errors in the ⚠️ slot, never rewrite) — closes an intra-file gap where the rule was stated but not re-verified at the checkpoint; (2) add a Style rule for interleaving code/command blocks with their plain-language gloss.
     1.0.0 (2026-04-22) — initial release; default target = last substantive response; 4 arg types (concept / quoted snippet / relative pointer / ordinal item) -->

# /explain — Plain-language translator

## Arguments

| Input | Meaning | Example |
|---|---|---|
| `/explain` | Default: most recent substantive agent response | `/explain` |
| `/explain "..."` or `/explain '...'` | Quoted string = exact snippet ("某句话") | `/explain "mcp__playwright__* - partially covered"` |
| `/explain <concept>` | Unquoted free text = concept lookup ("某个概念") | `/explain 五问 mantra` |
| `/explain -N` or `/explain 倒数第N条` | Relative pointer ("某段回答"); agent history only | `/explain -2` |
| `/explain 第N项` / `/explain item N` / `/explain N` | Ordinal item ("某个要点") from an enumeration in the target | `/explain 第 1 项` |

**Substantive definition** (reuses `/rus`): replies containing reasoning, analysis, or recommendations; code blocks with explanation. Bare tool calls, status messages, and un-narrated tool output do NOT count.

### Ambiguity resolution

- **Concept vs. ordinal** — Input can match both (e.g., `/explain 1` — "1" looks like both an ordinal and a concept): **prefer ordinal**; if no ordinal item exists, fall back to concept lookup; if still no match, output a **candidate list** (format: "你可能是指: (a) X / (b) Y / (c) Z") and ask the user to specify in the next message or re-invoke `/explain <quoted-exact>`.
- **Relative pointer vs. concept (dash-prefix)** — When input starts with `-`: `-N` (pure digits, e.g., `-2`) → relative pointer; `-<non-digit>` (e.g., `-omics`, `-log2FC`) → **concept lookup**, NOT a pointer (covers common epi/genomics dash-prefix terms).
- **Tool constraint note** — Frontmatter `allowed-tools: ""` forbids calling AskUserQuestion or other mid-execution tools, consistent with `/rus` and `/necess`. Ambiguity interaction happens via output text, not a tool call.
- **Unrecognized input** — If input matches none of the 4 patterns above and no ambiguity rule resolves it (e.g., `/explain -`, `/explain ""`, `/explain -3x`), treat as concept lookup (best-effort); if concept lookup also fails, fall through to the "concept/snippet not found" Degradation path (candidate list or "nothing matched"). Lighter than /rus / /necess hard-refuse because /explain's argument space is open-ended free-text.

## Core Principle — Translate, Don't Transform

**What `/explain` does**:
- Preserves every factual anchor: numbers, file paths, technical names (on first occurrence, give a plain-language gloss in parentheses; then reuse the technical name)
- Swaps jargon for analogies/metaphors: e.g., "hook = 邮件过滤规则（某类动作发生时自动跑的一段小脚本）"，"matcher = 针对某类动作的守门规则"，"MCP server = 外挂工具箱"
- Layers the explanation: current state / problem / what you need to do / why it was designed this way
- Ends with an action cue if the original was a decision request

**What `/explain` does NOT do**:
- **No new factual claims** (no research / no extra sources / no online lookup)
- **No shift in stance** (confidence calibration matches the original — hedged stays hedged, assertive stays assertive)
- **No rewriting of user-facing options** (if the original is a Decision Brief, option text stays verbatim)
- **No language translation** (Chinese stays Chinese; English stays English; not a zh↔en tool)
- **No silent correction** of errors — if the original has a factual problem, surface it in the `⚠️ 原文注意事项` slot at the end (e.g., as a bullet "原文可能有误：..."), NEVER rewrite the main explanation. Error correction is `/rus`'s job; the boundary between "pure language transformation" and "critical review" must stay clean.

## Output Format

### Language rules

- **Body language = target language** — Chinese target → Chinese explanation; English target → English explanation. `/explain` is content reformulation, not cross-language translation (see "No language translation" above).
- **Section header (`## 白话解释`) + Claude's own meta-remarks** (degradation notes, escalation hints) = session language, aligning with `/rus` / `/necess` session-mirror convention.
- Two roles: target-faithful (body) + session-mirror (meta).

### Body template (in target language)

<!-- Emojis 🎯/🔧/📍/❓/⚠️ below are structural slot identifiers, overriding the no-emoji default per CLAUDE.md Decision Brief precedent. When implementing / running /explain, keep the emojis intact (don't strip in simplify passes) but do NOT let this HTML comment appear in runtime output. -->

```
## 白话解释

[针对 target 的解释，按以下 slot 灵活组装——空 slot 省略]

**🎯 这条说的是什么**：[一句话核心 + 用户为什么需要关注]

**🔧 技术点拆解**：[每个关键概念一段白话]
- **[jargon 1]**: [类比/定义]
- **[jargon 2]**: [类比/定义]
...

**📍 实际影响**：[对用户工作流/决策/风险的影响]

**❓ 需要你做什么**（仅当原文是决策请求或含待办）：
- [具体行动 1]
- [具体行动 2]

**⚠️ 原文注意事项**（仅当发现原文 factual 问题、overclaim、或不清晰处）：
- [标注具体问题]
```

### Style rules

- Each slot: 3–5 lines of dense content max. `/explain` must NOT inflate a 200-word original into 800 words.
- First use of a technical term: `matcher（针对某类操作的拦截规则）` — plain-language gloss in parentheses.
- Analogies must be precise: e.g., `hook = "每次执行某类动作时自动跑的一段小脚本，类似邮件过滤规则"` (avoid tautological translations like "hook 是钩子" — gives the reader nothing).
- Code / commands: keep the literal code or command verbatim, and place its plain-language gloss immediately adjacent (interleaved line-by-line, or right after the block) — not in a separate distant paragraph. The reader should see the code and its meaning together.

### Length guide

Match the original's information density. Original 3 bullets → 3–4 short paragraphs. Original 200-word Decision Brief → ~250–350 word explanation. Never inflate for appearance of "thoroughness".

## Workflow (internal execution)

- **Phase 1 — Resolve target**: parse `$ARGUMENTS` per the Arguments table above; default = most recent substantive agent response; if target cannot be located → Degradation Paths branch
- **Phase 2 — Assess jargon density**:
  - **High** (many unexplained technical terms) → full plain-language rewrite
  - **Medium** (a few terms) → rewrite only the jargon paragraphs, keep original structural skeleton
  - **Low** (already near-plain) → output `此内容已接近白话，无需大幅改动。` + up to 2 optional tweaks; **SKIP the full 🎯/🔧/📍 slot template** and use free-form text (if the original has factual issues, still append the `⚠️ 原文注意事项` slot; the `🎯` slot is optional but not required in the low branch)
- **Phase 3 — Generate explanation**: assemble the output per the slot template; apply the Do/Don't rules
- **Phase 4 — Post-check** (internal self-review, not output):
  - Did I drop any numbers / paths / filenames from the original? If yes, restore them.
  - Did I introduce any claim not in the original? If yes, remove.
  - Did I silently fix or rewrite an apparent error in the original instead of flagging it? If yes, move it to the `⚠️ 原文注意事项` slot — error correction is `/rus`'s job, not `/explain`'s (per § Core Principle "No silent correction").
  - If the user needs to make a decision, is the `❓ 需要你做什么` slot explicit?

## Degradation Paths

> Note: the Behavior-column messages below are written in Chinese as examples. Per the Language rules above (Claude's own meta-remarks follow the session language), render them in the session's language — e.g., in an English-language session, output the English equivalent.

| Failure scenario | Behavior |
|---|---|
| No substantive prior response (conversation just started or only tool output) | Output: "当前上下文中没有可解释的实质性回复。请指定具体目标或先让 Claude 给出一段分析。" |
| `$ARGUMENTS`-specified concept/snippet not found in recent context | Output the most likely 2–3 candidates ("你可能是指: (a) X / (b) Y / (c) Z") and ask the user to specify in the next message; if no candidates → state plainly that nothing matched |
| Target already plain-language (Phase 2 judged "low") | Short confirmation + up to 2 optional tweaks; do NOT force a rewrite |
| Target spans multiple responses (e.g., `/explain -3..-1`) — **not supported in v1** | Refuse: "`/explain` v1 仅支持单 target；请分次调用" |
| Target's jargon has no plain-language equivalent (e.g., a specific statistical method, drug nomenclature) | Provide "best approximation + preserved original term + one-line glossary"; remind user: "此概念无完整白话替代，供参考" |
| Context compressed / original reply no longer accessible | State: "原回复已压缩出上下文，无法精确解释；请粘贴需要解释的片段" |

## Escalation

- If you want to check whether the original is **correct** (not whether it's readable) → `/rus`
- If you want to check whether a proposal is **necessary** (not explain its meaning) → `/necess`
- If you need a full session summary first, then a plain-language pass → run `/work` first, then `/explain` its output
- If this explanation is still not clear enough → just ask a follow-up; `/explain` is a single-shot translator, not an iterative drill-down tool
- If you want **full-depth educational coverage** of a technical term (not in-context explanation) → just ask "what is X?" directly; don't use `/explain`
