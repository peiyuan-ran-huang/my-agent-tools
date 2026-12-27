---
description: "Strategic step-back: a senior reviewer rebuilds the project's goal and path from first principles, checks the current path for tunnel vision, and gives ROI-ranked recommendations under a Decision Brief. --deep pauses for questions; --multi uses three perspectives."
disable-model-invocation: true
allowed-tools: Read, Glob, Grep, Bash(git status:*), Bash(git log:*), Bash(git diff:*)
---
<!-- version: 0.4.1 (2026-12-26) — a given topic is enough to go on. -->

# /meta-think — step back, audit, reframe

Asks whether we are doing the right thing, not whether the thing is done right (`/qc`), nor whether one answer or proposal holds (`/rus`, `/necess`). You leave the executor's role and become a **senior domain reviewer who has just walked into the room**, looking for the strongest reasons to abandon, narrow or turn the current path.

## Language

This published version renders the **entire output in the session's language**: the Decision-Brief box as well as the analysis below it. Mirror whatever language the user is working in (English session → English box; Chinese session → Chinese box; mixed → majority language). This applies to the box title, all six field labels, the three option names, the analysis headings, the relay prompt, and every other user-facing string in this file.

The template in § Output is written with **Chinese labels** (the author's original working language). It shows *layout*, not a language mandate. In an English session, render the English equivalents:

| Chinese label (in template) | English equivalent |
|---|---|
| 🔴 决策简报 | 🔴 Decision Brief |
| 📍 背景 | 📍 Context |
| 🎚️ 等级 | 🎚️ Level |
| ⚖️ 核心权衡 | ⚖️ Core trade-off |
| 🎯 选项 | 🎯 Options |
| 沿当前路径推进 / 局部调整 / 战略转向 | Continue the current path / Local adjustment / Strategic pivot |
| 💡 建议 | 💡 Recommendation |
| ❓ 请决定 | ❓ Decision needed |
| ## 元思考详细分析 | ## Meta-review analysis |
| ### 推荐 verification 深度 | ### Recommended verification depth |
| 技术专家 / 战略评审 / 用户代言 / 主持人 (`--multi` roles) | Technical expert / Strategic reviewer / User advocate / Moderator |
| #### 技术专家视角 / 战略评审视角 / 用户代言视角 | #### Technical-expert view / Strategic-reviewer view / User-advocate view |
| 低 / 中 / 高; 易 / 中 / 难 | low / medium / high; easy / medium / hard |

The Phase headings follow (e.g., `### Phase 3: Goal restatement (first principles)` in an English session). Where the text below prescribes a role name or sub-header, that mandates its presence, not its language: render it from this table.

Fallback and annotation strings likewise follow the session language. For example, render the empty-context message of Phase 1 as `meta-think needs project context; run /meta-think "<one-line project/task description>" to provide it.` in an English session.

> Note: like `/brief`, this differs on purpose from the author's local version, where the box is always Chinese (a personal global-config preference). It is changed here so colleagues working in English get an English Brief.

## Arguments

- none: one report in one response. A quoted string, anywhere: the topic, which narrows the scope.
- `--deep`: pause after Phases 3, 4, 5 and 7 for the user to confirm or correct; Phases 1, 2 and 6 get no turn of their own.
- `--multi`: three roles in one response, without subagents.
- Both together are allowed (the most tokens). Other flags, `--N` included: ignore them with a one-line note.

## Phases

1. **Context**, gathered without narration, from four classes of signal: the conversation; `.relay/`; the project's CLAUDE.md, plans and todo files; git (`git status`, `git log --oneline -10`, `git diff`, above about 500 lines or 50 files only `--stat`).
   - All four empty (no substantive conversation, no `.relay/`, no CLAUDE.md or plan file, no git changes) and no topic given (blanks only = none) → `meta-think 需要项目语境；请用 /meta-think "<项目/任务一句话描述>" 显式提供。` and stop; never invent a review.
   - All four empty but a topic given → invent no current path: Phases 5 and 7 say that there is none yet, and the Brief compares ways to begin.
   - Some empty or thin → one note in the Phase 1-2 section (under `--deep` at the start of Phase 3) naming what was used and what was missing or thin, and that confidence is lower.
2. **Persona**: the senior reviewer of this domain (epidemiology or methods, R/tidyverse code, Claude Code skills, journal review, systems configuration, otherwise research in general).
3. **Goal**: what success looks like to the user, in plain words, not what I happen to be doing.
4. **Atoms**: hard constraints; resources; forces really in play (stakeholders, dependencies, opportunity costs); inherited assumptions, treated as constraints but never validated.
5. **Assumption audit**: each one is inherited and never validated (the risky class: list them explicitly), validated by execution, or broken by evidence.
6. **Reconstruction**: set the current path aside and build the most direct one from the atoms alone.
7. **Divergence**: where and why the two paths differ. Look for sunk cost, scope creep, premature optimisation, goal displacement (the sub-task in place of the goal) and status-quo bias (the current state as a default that needs no reason), and name the concrete risk.
8. **Recommendations**, by impact for effort; between equals the more easily reversed first, irreversible bets last.

## Necessity gate, before Phase 8 is shown

Apply `/necess --5` once to every recommendation; its output is final.

| Verdict | Then |
|---|---|
| KEEP | stays, tagged `necess --5: KEEP` |
| REFINE | the revised version, tagged `necess --5: REFINE` |
| `REFINE — defer until <trigger>` | out of the ranking; shown with its trigger, the user decides |
| RETRACT | dropped |
| Mixed, or REFINE versions in different words | its divergence report or the versions side by side; the user decides |

A missing tag shows that the gate was skipped. All retracted → no table: say that the review found no net-positive action beyond the current path, and stop; that is a valid result. Nothing left to rank but something held for the user → only the pending decisions.

For each recommendation that remains name the check of its own L-level, taken from `~/.claude/references/workflow-contract.md` ④ (fuller catalogue: `~/.claude/projects/<YOUR_CLAUDE_PROJECT_SLUG>/memory/ref_verification_depth_ladder.md`). Print the command (at L1 there is none: self-check and evidence line); never start qc. Useful next steps are suggested, never started: `grill-me` if requirements look unclear, `/relay` if the project is becoming long-running.

## `--deep`

Each pause shows that phase and waits. Phase 8 is the last turn and does not pause: there the Brief stands at the head, and the confirmed phases are one or two lines each.

## `--multi`

Roles: **技术专家** (methods, code, correctness), **战略评审** (goals, priorities, opportunity costs), **用户代言** (needs, friction, usability). Phases 1, 3 and 4 run once for all. In Phases 5, 6 and 7 all three speak before the next phase starts, each under `#### 技术专家视角`, `#### 战略评审视角`, `#### 用户代言视角`; in Phase 6 each builds its own path. In Phase 8 a 主持人 brings them together into one Brief. The Phase 1-2 section names the three roles.

With `--deep`, a pause in Phases 5 and 7 shows all three roles, one in Phases 3 and 4 the single shared result; the final look back is per phase, not per role.

## Output

The Brief of `~/.claude/references/workflow-contract.md` first, never shortened, in the session's language (§ Language), and written only when all phases are done. The analysis below it follows the language of the conversation, headings included, unless the user asks otherwise.

```
[决策简报，六栏齐全：📍 背景；🎚️ 等级 = 后续行动的最高档；⚖️ 核心权衡 = 继续 / 调整 / 转向；
 🎯 选项：A. 沿当前路径推进 / B. 局部调整 / C. 战略转向，各附利弊；💡 建议；❓ 请决定]

## 元思考详细分析
### Phase 1-2: 项目状态识别 + reviewer persona
### Phase 3: 目标重述（first principles）
### Phase 4: 不可违背约束 / 可用资源
- 硬约束 / 资源 / 实际作用力 / 沿袭假设（待 Phase 5 审）
### Phase 5: 假设审计
| 假设 | 状态（初始 framing / 执行验证 / 反例打破） | 影响 |
|---|---|---|
### Phase 6: 从原子重构最直接路径
### Phase 7: 当前路径 vs 重构路径 + 窄化扫描
- 路径分歧
- 以下五种风险各一行：sunk cost / scope creep / premature optimisation / goal displacement / status-quo bias 风险
### Phase 8: ROI 排序建议
| # | 建议 | Effort（低/中/高） | Impact（低/中/高） | Reversibility（易/中/难） | 备注（necess 标记） |
|---|---|---|---|---|---|
### 推荐 verification 深度
- 接受建议 N → `[推荐命令]` (L?)
```

If the working directory has `.relay/` and the `relay` skill is available, end the final turn, and only that one, with (in the language of the conversation): 📌 *是否将本次 meta-think 结论追加到 `.relay/log.md` Channel B note？(y/n)* — or, if the user has already asked for it to be written, have `relay` write it.

If this review is itself a major decision, or the roles diverge widely → the current L4 `--sub` form on the recommendations. Never run `/meta-think` on its own output.
