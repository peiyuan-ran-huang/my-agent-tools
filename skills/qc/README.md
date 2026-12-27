# QC: Five-Dimensional Deep Review / 五维深度审查

**Version**: v4.1.0
**Last Updated**: 2026-12-26

> History, batch by batch: `CHANGELOG.md`. / 逐版历史见 `CHANGELOG.md`。

---

## What is this? / 这是什么？

A lightweight prompt template that runs five-dimensional structured review (Correctness, Completeness, Optimality, Consistency, Standards) on any output. The core inline review is a prompt — no package dependency; its `tests/` regression harness is **stdlib-only** Python (no third-party packages). Built for Claude Code; what each mode needs is listed under Prerequisites.

轻量 prompt 模板，对任何产出物做五维结构化审查（正确性、完整性、最优性、一致性、规范性）。核心 inline 审查是 prompt、无包依赖；其 `tests/` 回归 harness为**纯标准库** Python（无第三方包）。为 Claude Code 设计；各模式所需工具见“前置条件”。

### Main features / 主要功能

Blast radius scan · personal pitfalls list · evolution proposals · loop with drain, panel and Opus gate · subagent review by Claude, GPT or DeepSeek · won't-fix register · lite mode · resumable loop state · round log · concision as a principle across all five dimensions (v3.13.0).
影响范围扫描 · 错题本 · 进化提案 · 循环（清空、评审组、Opus 终审） · Claude/GPT/DeepSeek 子代理复核 · 不修登记 · 省流模式 · 循环可续跑 · 轮次日志 · 贯穿五个维度的简洁性原则（v3.13.0）。

## Why? / 为什么做这个？

Too lazy to manually double-check every time, so I automated my laziness into a framework. / 每次自己核查太累了，于是把"懒"系统化成了审查框架。

## Disclaimers / 免责声明

I'm a biomedical researcher, not a programmer — this is prompt engineering with extra steps, not code. This project does **not** represent my employer's views. Do **not** use it for academic misconduct.

我是生物医学研究者——这是 prompt engineering，不是 code。本项目**不**代表所属机构立场。请**勿**用于学术不端。

**Important / 重要**: AI provides suggestions only. Final decisions and responsibility are yours. / AI 只提供建议。最终决策和责任在你。

## Files / 文件说明

| File | Role |
|------|------|
| `SKILL.md` | The core; § Load map says when each reference file is read |
| `references/loop-mode.md` | `--loop`: rounds, exits, won't-fix rules, state file, round log |
| `references/loop-resume.md` | `--resume` |
| `references/sub-mode.md` | `--sub`: models, panel, Opus gate, roster, degradation |
| `references/subagent-spec.md` | The reviewer's prompt, packets, verdict handling |
| `references/gpt-procedure.md`, `references/ds-procedure.md` | Building and running a GPT or DeepSeek arm |
| `references/overlays.md` | Checks for rare target types |
| `references/evolution.md` | Presenting and writing an approved proposal |
| `references/llm-audit-antipatterns.md` | Anti-patterns for auditing prompts and skills |
| `examples.md`, `pitfalls.md`, `pitfalls-id-map.md` | Sample reports; the user's checklist; its id registry |
| `CHANGELOG.md` | Version history |
| `test-prompts.json` | Prompts with the expected behaviour |
| `tests/qc_spec_contract.py` | The rules and strings that must stay in the specification |
| `tests/spec_text.py` | The specification as one text; the tests and, at run time, `scripts/qc_roster_append.py` need it |
| `tests/qc_v280_invariants.py` | Structure, version pin and round-log contract |
| `tests/validate_fixtures.py`, `tests/tests.yaml` | Fixtures for reports, tags, log rows and state files |
| `tests/qc_v337_roster_conformance.py` | Checks the panel roster on file against the specification |
| `tests/exit_path_taxonomy_ratchet.py`, `tests/ratchet_mutants.py` | No new `exit_path` values in the logs; and the proof that this check works |
| `tests/codex_arm_faults.py`, `tests/mock_codex.py`, `tests/f8scope_probe.py` | Fault injection for the GPT arm and for the fixtures |
| `tests/hybrid_monitor.py` | Read-only report on GPT arms in the log |

Each test explains itself in its header; run the file for its current figures. The public repository publishes neither `tests/` nor `pitfalls-id-map.md`; without the map, leave the `id:` out of a new entry. / 公共仓库不发布 `tests/` 和 `pitfalls-id-map.md`；没有编号表时，新条目不写 `id:`。

**Reading the round log.** Role: `sub_gpt_reopens`, `sub_ds_reopens` and `sub_opus_reopens` count by family, the last one gate, re-lock, delta, substitute and Opus panel arm together. Position: the panel's intercepts are `sub_reopen_preexit`, the gate's are `sub_reopens` minus that; never use a role field for a question about position. Rows that share a state-file stem are one run: only the latest counts. Leave runs with a `flag-change` event out of comparisons between arms, and older rows that lack a field are missing, not zero. Recompute rates from the log; targets were not assigned at random, so figures describe and do not rank models.

## Prerequisites / 前置条件

**Required / 必需**: [Claude Code](https://claude.ai/claude-code) (or similar AI agent with Read/Grep). Core framework usable by any markdown-reading agent; blast radius + auto-detect need Claude Code tools. Core review + `tests/` harness: no third-party packages. `--loop` keeps its state files in `C:/tmp`; `--sub` needs Claude Code Agent/Write/Bash; GPT panel arms (`--hybrid`/`--gpt`) additionally need the Codex CLI (`verify` profile, Windows Git Bash/MSYS) and `~/.claude/scripts/codex_arm.py`, which the GPT procedure runs at each arm's construction check, poll, attestation and confirmation. The public repository does not publish that script: without it no GPT arm gets past its construction check, so `--gpt` and `--hybrid` give no GPT verdict; qc continues on a surviving `--ds` arm if there is one, and otherwise runs one Opus substitute review in the panel's place (`[degraded: gpt check failed → opus]`).
**必需**：Claude Code（或类似 AI agent）。核心框架适用于任何能读 markdown 的 agent；影响范围扫描+自动检测需 Claude Code。核心审查与 `tests/` harness 无第三方包；`--loop` 的状态文件在 `C:/tmp`；`--sub` 需 Agent/Write/Bash 工具；GPT panel 臂（`--hybrid`/`--gpt`）另需 Codex CLI（`verify` profile，Windows Git Bash/MSYS）和 `~/.claude/scripts/codex_arm.py`（GPT 流程在每个臂的构造检查、轮询、模型核验和确认时运行它）。公共仓库不发布该脚本：缺了它，没有一个 GPT 臂能通过构造检查，`--gpt` / `--hybrid` 因此给不出 GPT 结论；若有存活的 `--ds` 臂，qc 继续用它，否则改派一次 Opus 替补评审顶替 panel（`[degraded: gpt check failed → opus]`）。

**Customisable / 可自定义**: `examples.md` (severity calibration) · `pitfalls.md` (domain-specific checks — add your own over time).
**Optional / 可选增强**: Project-level `rules/*.md` auto-applied when in context. / 项目级规则文件已在上下文时自动应用。

## Trigger / 触发方式

```
/qc [target] [criteria] [--loop [N]] [--sub] [--lite] [--sonnet|--haiku|--gpt|--hybrid] [--ds] [--resume]
```

Three entry points (v2.0.0): (a) `/qc` as the **first token** of a message; (b) invoking the skill directly with the same args, no `/qc` prefix (the dominant path); (c) an embedded `/qc …` inside prose (parsed, then echoed back before running). Paths with spaces need double quotes (`/qc "path/file.R"`); bare natural language (review/check/审查) with no `/qc` still won't trigger. Target: word, quoted phrase, or file path.

**`--lite` / `--省流`** — token-economical mode (two levers, v3.0.0): (1) Minors are reported but **deferred, not fixed** (`Deferred (lite)` in the Summary; a Minor-only gate verdict goes straight to deferral — no fix, no delta round); (2) the **Evolution Protocol is skipped**. The retired levers are gone: lite no longer downgrades any reviewer model and no longer changes when dispatch happens. You control when to use it; `--loop [N]`, the round cap, panel/gate dispatch, and the Opus gate are unchanged.

**`--sonnet` / `--haiku` / `--gpt`** — panel-arm modifiers (only with `--sub`; at most one of the three): `--sonnet`/`--haiku` run the confirmation **panel's arms** (and a non-loop single check) on that Claude model — a 省流-only cost tier that never touches the Opus gate; `--gpt` adds one **extra GPT panel arm** (breadth augmentation; `--gpt` implies the GPT family, so it composes with `--hybrid` rather than conflicting), and on a non-loop single check routes that one dispatch to a real **GPT** model via the Codex CLI (`codex exec --profile verify`, pinning the verification-tier model independently of the daily-driver base config) — a genuine cross-model second opinion, not an in-harness Claude. Every dispatch **attests** the model actually used (the subagent's `verifier_model`; the GPT path adds the external Codex `model:` header) and flags `[model drift: …]` if it differs from the request — so a fall-back to the default is *surfaced, not silent* (Claude paths: self-report-based detection; GPT: a stronger external check).

**`--hybrid` / `--混合`** (role redefined in v3.0.0) — an **arm-family selector**, not a model and no longer the v2.7.0 per-round dispatch mode. Needs `--sub`; sets the confirmation **panel's arm family to GPT** (Codex CLI; L3 shape = 1 arm, L4 shape = 2 arms in parallel with complementary lenses), and the **Opus gate always follows structurally** (plus its bounded re-lock/delta rounds — all Opus; the gate is never cheapened). **Composes with `--gpt`** (`--sub --hybrid --gpt` = the canonical 3-arm L4 breadth shape); contradicts only the Claude cost tiers `--sonnet`/`--haiku`. Panel degradation: surviving arms continue (Coverage: Partial); 0 arms usable → ONE Opus substitute review, then the gate as normal; per-arm attribution lands in the round-log's `sub_gpt_*` / `sub_opus_*` fields. Combines freely with `--lite`/`--loop`/`--resume`; a non-loop `--sub --hybrid` has no panel — the documented no-op vs plain `--sub`.

**`--resume`** (v2.1.0) — resume an interrupted loop: every `--loop` run serializes its state (History, WNF register, counters, flags) to one per-loop file each round, moved into the `/c/tmp/qc-loop-state/_trash/` holding area on normal completion (never hard-deleted, since v3.5.1) but kept on `paused`/`terminated`. After a `/compact`, crash, or new session, `/qc --resume` restores the loop deterministically from the last snapshot (staleness-checked, user-confirmed) and continues at the next round.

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
- **Evidence**: Line 12 uses `read.csv()`, line 45 `read_csv()`
- **Issue**: `read.csv()` keeps empty text cells as `""`, `read_csv()` makes them `NA`, so the first descriptive table shows an extra blank category
- **Suggested fix**: `read_csv()` in both places

✓ Correctness / Completeness / Optimality / Standards: No issues

### Summary
- **Overall Rating**: Minor
- **Counterfactual**: Confirmed — re-examined the regression model at lines 60-75 (most complex analytical path); covariates and outcome variable are correctly specified.
- **Concision**: lean
- One import inconsistency, which affects a descriptive table only; the analysis logic is sound.
```

## Pitfalls / 错题本

`pitfalls.md` — personal mistake log; entries become extra QC check items. Ships with starter entries; add your own in any language. Repo sync never overwrites local `pitfalls.md` or `examples.md`.
`pitfalls.md`——个人错题本；每条成为 QC 额外检查项。附带初始条目；可用任意语言添加。Repo 同步不覆盖本地版本。

## See Also / 相关

*Heavier multi-round audits: `audit` skill (`/audit`). qc = quick scan; audit = deep dive. / 更重审计：`audit`（`/audit`）。qc = 快速扫描；audit = 深度审计。*

## Acknowledgements / 致谢

Thanks to [Codex](https://chatgpt.com/codex) for reviewing this skill — v0.2 improved from its initial feedback; v0.5 based on its comprehensive second review (2026-03-16, 4 subagents + deep pass, 17 issues).
感谢 [Codex](https://chatgpt.com/codex) 审查本 skill——v0.2 受益于初审反馈；v0.5 基于第二次全面审查（2026-03-16，4 subagent + 深度二审，17 issues）。

---

*Built with ☕, 🧠, and Claude Code. Peer review, but instant and free. / 用 ☕、🧠 和 Claude Code 打造。同行评审，秒出免费。*
