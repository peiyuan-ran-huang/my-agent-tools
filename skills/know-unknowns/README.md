# know-unknowns — Quiz-Based Blindspot Diagnosis / 测出你“未知的未知”

**Version**: v1.4.0
**Last Updated**: 2026-12-26

---

## What is this? / 这是什么？

A skill (a prompt, plus one small script for its run log) that quizzes **you** on a work artifact you specify (a plan, spec, script, config, skill, manuscript section, wiki page, directory, or something discussed in the conversation) to locate your blindspots: the things you don't know you don't know. It samples the artifact's knowledge points deterministically, administers a small multiple-choice quiz, explains every gap thoroughly, and, as a by-product, flags suspicious points in the artifact itself (a QC aid, never a QC replacement).

一个 skill（prompt，加一个写运行日志的小脚本）：对你指定的工作产物（计划、spec、脚本、配置、skill、手稿章节、wiki 页面、目录、或会话中讨论的产物）向**你本人**出题，定位盲区：那些你不知道自己不知道的点。它按确定性规则抽样知识点、出一小组选择题、逐题深入讲解，并顺带把产物本身的可疑点标记出来（QC 辅助，不是 QC 替代）。

### Changelog / 版本历史

v1.4.0 — rewritten for brevity; the run log is written by `scripts/ku_log.py`. / 精简重写；运行日志改由 `scripts/ku_log.py` 写入。

v1.3.1–v1.3.4 — progressive disclosure into `references/`; three-dot range and small-inventory fixes; a referral to a model-building session for high-stakes blindspots that no single focus phrase covers; "administered" defined as answered; an atomic claim step for the run-log archive. Details in `CHANGELOG.md`. / 规则按需拆入 `references/`；修正三点范围与小清单问题；新增转介：高风险盲区无法被单一 focus 短语覆盖时，建议做一次建模会话；「已施测」定义为已作答；run-log 归档增加原子认领步骤。详见 `CHANGELOG.md`。

v1.3.0 — new `--change [<range>]` flag: quiz a git change set instead of a whole artifact (bare = `git diff HEAD`; a token containing `..` is read as a range). / 新增 `--change [<range>]`：对 git 改动集出题，而非整个产物（裸用 = `git diff HEAD`；含 `..` 的 token 视为范围）。

v1.2.0 — "When to run" guidance and clarified boundaries against interview-style and brainstorming skills. / 新增"何时运行"指引，并厘清与访谈类、头脑风暴类 skill 的边界。

v1.1.0 — first public release. / 首个公开发布版。

## Why? / 为什么做这个？

The trigger was Thariq's essay ["A Field Guide to Fable: Finding Your Unknowns"](https://x.com/trq212/article/2073100352921215386) (X, 2026-07-03). He frames AI-assisted work as a map-and-territory problem: the map is what you hand the model (prompts, skills, context), the territory is where the work actually lands (the codebase, the real world), and the difference between the two is your unknowns. Fable, he writes, is the first model where the quality of the work is bottlenecked by his own ability to clarify those unknowns. So he asks Claude to interview him about unknowns and ambiguities, and to quiz him on a finished change; he merges only after passing the quiz perfectly.

know-unknowns grew out of that quiz habit. The more work AI does, the more silently a human's understanding of their own project decays; this skill measures the gap before it bites. It keeps the essay's point (your own unknowns are the bottleneck, so hunt them deliberately) and hardens the practice: knowledge points are sampled by deterministic rules instead of whatever the model feels like asking, and misconceptions (you thought you knew) get different treatment from gaps (you knew you didn't).

引子是 Thariq 的短文[《A Field Guide to Fable: Finding Your Unknowns》](https://x.com/trq212/article/2073100352921215386)（X，2026-07-03）。他把 AI 协作看成地图与疆域的问题：地图是你交给模型的东西（prompt、skill、上下文），疆域是活儿真正落地的地方（代码库、真实世界），两者之间的差距就是你的 unknowns。他写道，用 Fable 干活，质量第一次卡在了他自己澄清 unknowns 的能力上。所以他让 Claude 反过来面试自己、问清 unknowns 和歧义，改动完成后再让 Claude 考自己，考满分才合并。

know-unknowns 就是从这个“考我”的习惯长出来的。AI 干得越多，人对自己项目的理解越容易悄悄脱节；这个 skill 在脱节咬人之前把它量出来。它保留短文的要点（瓶颈是你自己的 unknowns，就该主动去找），把做法钉死：知识点按确定性规则抽样，而不是模型想问什么就问什么；误解型盲区（以为自己懂）和空白型盲区（知道自己不懂）分开处理。

## Usage / 用法

```
/know-unknowns [target] [--<coverage%>] [--focus "<topic/section>"] [--change [<range>]] [--save] [--verify]
```

| Flag | Meaning |
|------|---------|
| `target` | File path, directory, or in-conversation reference (`"the plan above"`); auto-detect with confirmation when omitted |
| `--<coverage%>` | Sampling coverage as a literal integer flag, e.g. `--50` (default 30) |
| `--focus` | Restrict inventory and sampling to a named topic/section |
| `--change` | Quiz a git change set: bare = `git diff HEAD` (worktree incl. staged vs the last commit); an optional range such as `main..HEAD`; a positional target restricts the diff to that path |
| `--save` | Write the post-test report to a file |
| `--verify` | Blind-review the question set with an isolated subagent before administration |

Explicit invocation only: it never auto-activates on generic "quiz me / test me" phrasing.

仅显式调用——不会因泛泛的“考考我”措辞自动触发。

## Files / 文件说明

| File | Language | Role |
|------|----------|------|
| `SKILL.md` | English | Core workflow (10 steps; quality floor; NEVER red lines; degradation table) |
| `references/object-type-lenses.md` | English | 7 type-specific enumeration lens tables |
| `references/change-targets.md`, `references/verify-protocol.md`, `references/run-log.md` | English | Rules for `--change`, for `--verify` and for the run log |
| `scripts/ku_log.py` | English | Checks and writes the run-log entry (Python standard library, no network) |
| `pitfalls.md` | Any | User-local calibration ("错题本"); ships with starter entries; grows only via the user-approved Evolution protocol |
| `examples.md` | English | Question-quality calibration: one good / one bad rendering of the same point |
| `README.md` | EN/ZH | This file |

`pitfalls.md` and `examples.md` are user-extensible and are preserved by this repo's `sync.sh` no-clobber list.

## Prerequisites / 前置条件

Built for Claude Code (AskUserQuestion for the quiz UI, Read, Python for the run log, an optional subagent for `--verify`). The core protocol adapts to any runtime that can present multiple-choice questions; a text-mode degradation path is built in. Optional integrations degrade gracefully when absent: the `/necess` command (Evolution necessity gate — shipped in this repo's `commands/`) has its definition run inline, and nothing is proposed if that cannot be read; the `--verify` model-routing rule falls back to a built-in default.

为 Claude Code 设计（AskUserQuestion 出题界面、Read、写运行日志用的 Python、`--verify` 可选子代理）。核心协议可适配任何能呈现选择题的 runtime；内置文字模式降级路径。可选集成缺失时优雅降级：`/necess` 命令（Evolution 必要性闸，见本仓库 `commands/`）缺失时按其定义内联执行，定义也读不到就不提建议；`--verify` 的模型路由规则缺失时回落内置默认值。

## Disclaimers / 免责声明

Quiz results are diagnostic aids for your own understanding; the object-defect candidates it surfaces are leads, not verdicts — run a proper review for the artifact itself. AI provides suggestions only; final decisions and responsibility are yours.

测验结果是对你自身理解的诊断辅助；顺带标出的产物可疑点是线索，不是结论——产物本身请另行正式审查。AI 只提供建议，最终决策和责任在你。

## Attribution / 来源

The known/unknown four-quadrant framing applied to AI-assisted work follows Thariq Shihipar's ["A Field Guide to Fable: Finding Your Unknowns"](https://x.com/trq212/article/2073100352921215386) (X article, 2026-07-03), which inspired this skill; the framework itself is generic and predates that article.
