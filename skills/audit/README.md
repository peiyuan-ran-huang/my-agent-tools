# AUDIT

**Rewritten / 重写**: 2026-12-26 (after v0.4.0 / 在 v0.4.0 之后)

Deep audit of a high-stakes paper, codebase, plan, data analysis or mixed target by several independent subagents, with a written report. It never changes the target. The rules are in [SKILL.md](SKILL.md); where this file differs, SKILL.md wins.

由多个相互独立的子代理对高风险的论文、代码库、计划、数据分析或混合目标做深度审计，并写出报告；从不修改目标。规则以 [SKILL.md](SKILL.md) 为准，本文件与它不一致时以它为准。

## When to use it / 何时使用

- `/qc` first, for quick triage. / 先用 `/qc` 快速分诊。
- `/audit --lite [target]` when the target matters and a cheaper audit will do. / 目标较重要、但低成本审计已够用时，用 `/audit --lite`。
- `/audit [target]` when a missed issue would be costly, or `/qc` has already found Major issues. / 遗漏代价高昂，或 `/qc` 已发现 Major 问题时，用 `/audit`。

It costs far more than `/qc`: every big round is a subagent of its own. / 成本远高于 `/qc`：每个大轮次都是一个单独的子代理。

```text
/audit [type] [paths …] [--focus "topic"]… [--out path] [--lang zh|en] [--lite]

/audit --lite analysis/model.py
/audit paper "C:/my papers/manuscript.md"
/audit mixed src/app.py docs/design.md
```

Types / 类型: `paper`, `code`, `plan`, `data`, `mixed`. Quote a path with spaces. / 路径含空格时请加引号。

## How it works / 工作方式

1. The session checks the target and plans 3 to 8 themes (2 to 4 with `--lite`). / 主会话检查目标，规划 3–8 个主题（`--lite` 为 2–4 个）。
2. Each theme goes to its own Opus subagent, which alternates discovery and verification and does not see the other rounds. / 每个主题交给一个单独的 Opus 子代理，它交替做发现与验证，看不到其他轮次。
3. The session merges the results: duplicates across rounds are joined and marked as found independently, numbers are unified, and gaps left by missing tools are filled. A script then checks the report. / 主会话汇总：合并跨轮重复并标记为独立发现，统一编号，补上因工具缺失而未核实的部分，再由脚本检查报告。

Any departure from this path, such as a failed subagent, is stated in the report. / 任何偏离（如子代理失败）都会写进报告。

## Files / 文件

| File | Role |
|---|---|
| `SKILL.md` | The whole workflow / 完整流程 |
| `references/degradation.md` | What to do when a run does not go as planned / 运行不按计划进行时的处理 |
| `templates/subagent-template.md` | What each subagent does / 子代理的执行协议 |
| `templates/report-template.md` | Form of the report / 报告格式 |
| `scripts/parse-audit-args.py` | Splits arguments with quotes and spaces / 解析带引号和空格的参数 |
| `scripts/check_report.py` | Checks references, marks, counts and sums of a finished report / 检查成稿报告的引用、标记与计数 |
| `scripts/validate-report.sh`, `scripts/execution-test.sh`, `scripts/test-golden.sh` | Maintenance tests / 维护用测试 |

`execution-test.sh`, `test-golden.sh` and `check_report.py --selftest` need the author's sample reports in `goldens/`, which are not published here; without them they fail. The audit itself does not need them.

`execution-test.sh`、`test-golden.sh` 和 `check_report.py --selftest` 需要作者放在 `goldens/` 的样例报告，本仓库未发布，缺了会报错；审计本身不需要它们。

## Prerequisites / 前提条件

- Claude Code with the Agent tool and access to an Opus model. Without the Agent tool it runs the themes one after another and says so. / Claude Code，带 Agent 工具，可使用 Opus 模型；没有 Agent 工具时逐个主题顺序执行，并注明。
- Python and a Bash shell (Git Bash on Windows). / Python 与 Bash（Windows 上用 Git Bash）。
- Optional: PubMed tools for citation checks; `~/.claude/rules/academic-workflow.md` or your project's own academic rules. / 可选：用于核对文献的 PubMed 工具；你自己的学术规则文件。

Install with this repository's `sync.sh`. / 用本仓库的 `sync.sh` 安装。

Known limit: in some sessions a quoted path with spaces is still cut short. SKILL.md § 1 says how to notice it and work round it. / 已知限制：个别会话仍会截断带空格的引号路径，识别与绕开办法见 SKILL.md § 1。

## History / 历史

- 2026-12-26: rewritten for brevity. Phase files, configuration scripts, maintenance contracts and self-check documents removed; `check_report.py` and `references/degradation.md` new. It no longer reads or changes a settings file. / 精简重写：移除分阶段文件、配置脚本、维护合约与自检文档；新增 `check_report.py` 与 `references/degradation.md`；不再读取或修改设置文件。
- `v0.4.0` (2026-04-04), `v0.3.0` to `v0.3.2` (March 2026): see the git history. / 见 git 历史。

**Credits / 致谢**: the structural refactor of 2026-03-20, the maintenance system of that time, the Windows and script compatibility work and the first release acceptance were contributed by Codex. / 2026-03-20 的结构性重构、当时的维护系统、Windows 与脚本兼容性工作以及首次发布验收由 Codex 贡献。
