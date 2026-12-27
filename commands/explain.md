---
description: "Plain-language re-explanation of technical Claude output for non-technical audiences — preserves all substance, swaps jargon for everyday terms"
allowed-tools: ""
---
<!-- version: 1.0.1 (2026-06-01; slimmed 2026-12-26, same behaviour; brief.md pins this number). -->

# /explain — plain-language translator

One answer in text, no tools, no research.

## Target (`$ARGUMENTS`)

| Input | Target |
|---|---|
| nothing | the last substantive response (reasoning, analysis, recommendations, explained code; not bare tool output or status) |
| `"…"` or `'…'` | that exact snippet; empty quotes → a concept |
| `-N`, `倒数第N条` | the N-th last response of mine |
| `第N项` (also `第 1 项`), `item N`, `N` | that item of a list in the target; no such item → a concept |
| other text, `-omics` and the like included | a concept |

Not found → 「你可能是指: (a) X / (b) Y / (c) Z」 with the 2–3 likeliest, and ask the user to specify in the next message; no candidate → say that nothing matched. Several responses at once (e.g., `-3..-1`) → 「`/explain` v1 仅支持单 target；请分次调用」. Nothing substantive yet → 「当前上下文中没有可解释的实质性回复。请指定具体目标或先让 Claude 给出一段分析。」 No longer in context → 「原回复已压缩出上下文，无法精确解释；请粘贴需要解释的片段」.

## Translate, do not transform

- Every number, path, file name and technical name stays; at its first use a term gets a plain gloss in brackets: `matcher（针对某类操作的拦截规则）`. Glosses must explain (「hook = 每次执行某类动作时自动跑的一段小脚本，类似邮件过滤规则」), not repeat the word. No plain equivalent → best approximation + the term + one line, and 「此概念无完整白话替代，供参考」.
- Code and commands stay verbatim, each with its gloss right beside it.
- No new claims. The same confidence: hedged stays hedged. The options of a Decision Brief stay word for word.
- **Never correct silently.** An apparent error, overclaim or unclear point goes under `⚠️ 原文注意事项`; judging the content is `/rus`'s job.
- The explanation, slot labels included, is in the language of the target, never translated; the heading, your own remarks and all fixed messages here in that of the session.
- As dense as the original, at most 3–5 lines per slot: 3 bullets become 3–4 short paragraphs, a 200-word brief 250–350 words.
- Check silently before answering: no number, path or file name lost, no claim added, no error mended, a needed decision explicit under ❓.

## Output

```
## 白话解释

**🎯 这条说的是什么**：[一句话核心 + 用户为什么需要关注]

**🔧 技术点拆解**：
- **[术语]**: [类比/定义]

**📍 实际影响**：[对用户工作流/决策/风险的影响]

**❓ 需要你做什么**（仅当原文是决策请求或含待办）：
- [具体行动]

**⚠️ 原文注意事项**（仅当原文有事实问题、overclaim 或不清晰处）：
- [具体问题]
```

Leave out empty slots; keep the emojis. Only a few terms are hard → rewrite those paragraphs and keep the rest of its structure. Already plain → 「此内容已接近白话，无需大幅改动。」 and at most 2 suggestions, without the slots, except ❓ and ⚠️ where due.

Is it **correct**? → `/rus`. Is it **necessary**? → `/necess`. A whole session → `/work` first. A full lesson on a term → just ask.
