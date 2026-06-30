# QC: Five-Dimensional Deep Review / 五维深度审查

**Version**: v1.14.0
**Last Updated**: 2026-06-25

---

## What is this? / 这是什么？

A lightweight prompt template that runs five-dimensional structured review (Correctness, Completeness, Optimality, Consistency, Standards) on any output. No code, no dependencies — built for Claude Code (Read, Grep, session-aware context). Core framework usable by any markdown-reading AI agent; blast radius scan and auto-detect require Claude Code-compatible tools.

轻量 prompt 模板，对任何产出物做五维结构化审查（正确性、完整性、最优性、一致性、规范性）。无代码无依赖——为 Claude Code 设计（Read、Grep、会话感知上下文检测）。核心框架可被任何能读 markdown 的 AI agent 使用；影响范围扫描和自动检测需 Claude Code 兼容工具。

### Changelog / 版本历史

Key features: Blast Radius Scan (v0.3), Pitfalls (v0.4), Evolution Protocol (v0.6), Loop Mode (v0.8), Subagent Counterfactual (v0.9), Anti-Drift Hardening (v1.0), WNF Register (v1.3), Lite Mode (v1.9), Round-Effectiveness Logging (v1.10), File-Transport Verdict (v1.11), Reviewer-prompt integrity (v1.12), Subagent Model Override (v1.13). Full history: `CHANGELOG.md`.

## Why? / 为什么做这个？

Too lazy to manually double-check every time, so I automated my laziness into a framework. / 每次自己核查太累了，于是把"懒"系统化成了审查框架。

## Disclaimers / 免责声明

I'm a biomedical researcher, not a programmer — this is prompt engineering with extra steps, not code. This project does **not** represent my employer's views. Do **not** use it for academic misconduct.

我是生物医学研究者——这是 prompt engineering，不是 code。本项目**不**代表所属机构立场。请**勿**用于学术不端。

**Important / 重要**: AI provides suggestions only. Final decisions and responsibility are yours. / AI 只提供建议。最终决策和责任在你。

## Files / 文件说明

| File | Language | Role |
|------|----------|------|
| `SKILL.md` | English | Primary (loaded by Claude Code; core framework adaptable to other agents) |
| `examples.md` | EN/ZH | Output calibration: good example + anti-patterns |
| `pitfalls.md` | Any | User pitfalls ("错题本"); ships with starter entries (active during reviews) |
| `CHANGELOG.md` | EN/ZH | Version history (0.1+ increments only) |
| `README.md` | EN/ZH | This file; project overview and usage guide |

## Prerequisites / 前置条件

**Required / 必需**: [Claude Code](https://claude.ai/claude-code) (or similar AI agent with Read/Grep). Core framework usable by any markdown-reading agent; blast radius + auto-detect need Claude Code tools. Zero external dependencies.
**必需**：Claude Code（或类似 AI agent）。核心框架适用于任何能读 markdown 的 agent；影响范围扫描+自动检测需 Claude Code。零外部依赖。

**Customisable / 可自定义**: `examples.md` (severity calibration) · `pitfalls.md` (domain-specific checks — add your own over time).
**Optional / 可选增强**: Project-level `rules/*.md` auto-applied when in context. / 项目级规则文件已在上下文时自动应用。

## Trigger / 触发方式

```
---qc [target] [criteria] [--loop [N]] [--sub] [--lite] [--sonnet|--haiku|--gpt]
```

`---qc` must be **first token**; paths with spaces need double quotes (`---qc "path/file.R"`); natural language (review/check/审查) won't trigger. Target: word, quoted phrase, or file path.

**`--lite` / `--省流`** — token-economical "make-do" mode: the `--sub` reviewer drops to sonnet, the loop exits on "consecutive rounds with no Critical/Major" (Minors reported but deferred, not fixed), the isolated subagent check fires only once at the exit round under `--loop --sub`, and the Evolution Protocol is skipped. You control when to use it; `--loop [N]` and the round cap are unchanged.

**`--sonnet` / `--haiku` / `--gpt`** — subagent model override (only with `--sub`): `--sonnet`/`--haiku` run the isolated counterfactual on that Claude model instead of opus; `--gpt` routes it to a real **GPT** model via the Codex CLI — a genuine cross-model second opinion, not an in-harness Claude. Every dispatch **attests** the model actually used (the subagent's `verifier_model`; the GPT path adds the external Codex `model:` header) and flags `[model drift: …]` if it differs from the request — so a fall-back to the default is *surfaced, not silent* (Claude paths: self-report-based detection; GPT: a stronger external check). At most one model flag; it overrides `--lite`'s implicit sonnet.

## Example Output / 输出示例

```text
## QC Review Report
**Review Target**: analysis.R
**Target Type**: Code
**Coverage**: Full — all 95 lines reviewed
**Blast Radius**: N/A — standalone content
**Pitfalls Check**: checked N entries; 2 matched context; 0 triggered findings

### Findings
#### Consistency — Minor
- **Evidence**: Line 12 uses `read.csv()` but line 45 uses `read_csv()` (mixed base R and tidyverse)
- **Issue**: Inconsistent data import functions within the same script
- **Suggested fix**: Standardise to `read_csv()` throughout for tidyverse consistency

✓ Correctness / Completeness / Optimality / Standards: No issues

### Summary
- **Overall Rating**: Minor
- **Counterfactual**: Confirmed — re-examined the regression model at lines 60-75 (most complex analytical path); covariates and outcome variable are correctly specified. The finding is a style inconsistency only.
- One style inconsistency found; analysis logic is sound.
```

## Pitfalls / 错题本

`pitfalls.md` — personal mistake log; entries become extra QC check items. Ships with starter entries; add your own in any language. Repo sync never overwrites local `pitfalls.md` or `examples.md`.
`pitfalls.md`——个人错题本；每条成为 QC 额外检查项。附带初始条目；可用任意语言添加。Repo 同步不覆盖本地版本。

## See Also / 相关

*Heavier multi-round audits: `audit` skill (`---audit`). qc = quick scan; audit = deep dive. / 更重审计：`audit`（`---audit`）。qc = 快速扫描；audit = 深度审计。*

## Acknowledgements / 致谢

Thanks to [Codex](https://chatgpt.com/codex) for reviewing this skill — v0.2 improved from its initial feedback; v0.5 based on its comprehensive second review (2026-03-16, 4 subagents + deep pass, 17 issues).
感谢 [Codex](https://chatgpt.com/codex) 审查本 skill——v0.2 受益于初审反馈；v0.5 基于第二次全面审查（2026-03-16，4 subagent + 深度二审，17 issues）。

---

*Built with ☕, 🧠, and Claude Code. Peer review, but instant and free. / 用 ☕、🧠 和 Claude Code 打造。同行评审，秒出免费。*
