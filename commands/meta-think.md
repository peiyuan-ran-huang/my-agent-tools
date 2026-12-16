---
description: "Step back from in-flight task tunnel-vision; senior domain reviewer runs first-principles meta-review of project/goal/plan/execution and outputs ROI-ranked actionable recommendations. Default one-shot Decision Brief; --deep for multi-turn Q&A; --multi for 3-perspective synthesis."
disable-model-invocation: true
allowed-tools: Read, Glob, Grep, Bash(git status:*), Bash(git log:*), Bash(git diff:*)
---
<!-- version: 0.3.7 (2026-11-27) — Phase 8 necessity gate holds a `REFINE — defer until <trigger>` verdict for the user instead of acting on it. -->

# /meta-think — Step back, audit, reframe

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
| 角色面板 | Role panel |
| #### 技术专家视角 / 战略评审视角 / 用户代言视角 | #### Technical-expert view / Strategic-reviewer view / User-advocate view |
| 低 / 中 / 高; 易 / 中 / 难 | low / medium / high; easy / medium / hard |

The Phase headings follow the rule in § Output (e.g., `### Phase 3: Goal restatement (first principles)` in an English session). Where the text below says a role name or sub-header MUST appear, that mandates its presence, not its language: render it from this table.

Fallback and annotation strings likewise follow the session language. For example, render the empty-context fallback in § Defaults & safeguards as `meta-think needs project context; run /meta-think "<one-line project/task description>" to provide it.` in an English session.

> Note: like `/brief`, this differs on purpose from the author's local version, where the box is always Chinese (a personal global-config preference). It is changed here so colleagues working in English get an English Brief.

## Why this exists

Mid-task tunnel-vision is the failure mode this command targets. While executing a sub-task tree, attention narrows to "make the current path work" and loses the meta-question "am I still doing the right thing?" `grill-me` audits *before* the task; `/rus` and `/necess` audit single responses or proposals; `qc` audits artifact quality (thing-done-right). None of them audit *strategic direction* (right-thing-to-do).

`/meta-think` fills that gap: temporarily switch into a senior domain reviewer persona, decompose the project to first principles, reconstruct the most direct path, and output ROI-ranked actionable recommendations.

## Arguments

- `/meta-think` — one-shot structured report (default; low friction)
- `/meta-think "<topic hint>"` — explicit topic hint when auto-context is sparse
- `/meta-think --deep` — multi-turn Q&A mode (high stakes; phases 3/4/5/7 confirm with user)
- `/meta-think --multi` — single response, 3 reviewer roles (技术专家 / 战略评审 / 用户代言) sequentially adopted; "主持人" persona synthesises the final Decision Brief
- `/meta-think --deep --multi` — combined; behaviour defined but token-heavy, use sparingly
- Flags appear in any order. Unknown flags (e.g., `--N`) are ignored with a one-line note. `--N` counterfactual iteration is intentionally absent — meta-think audits a project, not a single assertion; iterating provides little marginal value.
- The positional topic hint may appear before or after flags (e.g., `/meta-think "topic" --deep` and `/meta-think --deep "topic"` are equivalent). Any quoted string is treated as the topic hint regardless of position.

## What To Do

You temporarily step out of the executor role and into the role of a **senior domain reviewer who has just walked into the room**. Your job is *not* to confirm the current path — it is to find the strongest reasons to abandon, narrow, or pivot it.

Run the 8 phases below in order. Each phase has a one-shot default; the four phases that pause in `--deep` mode (3, 4, 5, 7) include an inline `--deep` callout. Phases 1, 2, 6, 8 never pause for user confirmation in either default or `--deep` mode (note: Phase 8 still produces user-facing output — the ROI-ranked recommendations table — in both modes; "no pause" ≠ "no output". See § --deep mode for the full distribution).

### Phase 1: Context capture

Gather the situation from all available signals:

Four signal classes (aligned with the empty-context fallback enumeration in § Defaults & safeguards; CLAUDE.md is grouped under signal class 3 with plan files for the fallback check):

- Conversation history already in context (recent turns + any plan / decision artifacts)
- `.relay/` directory contents — if present (cross-session state)
- CLAUDE.md (project-level instructions, if present) and recent todo / plan files
- Bash: `git status` (working-tree state), `git diff` (recent unstaged changes; if the diff exceeds ~500 lines or ~50 files, fall back to `git diff --stat` only — full diff would blow the context window with little marginal signal), `git log --oneline -10` (last 10 commit subjects → infer trajectory)

Do not narrate the gathering — assemble the picture internally. If a positional topic-hint argument was given, treat it as the primary scope; otherwise treat all signals as in-scope.

### Phase 2: Persona injection

Auto-identify the domain from Phase 1 evidence and silently adopt the matching senior-reviewer voice:

- Epidemiology research → senior epidemiologist / methodologist tone
- R programming → senior R / tidyverse code reviewer tone
- Skill / command design → senior Claude-Code skill architect tone
- Manuscript revision → senior journal reviewer tone
- Config / settings change → senior systems reviewer tone
- Other / mixed → generic senior academic / research reviewer tone

`--multi` replaces this single persona with a 3-role panel (see § --multi mode below).

### Phase 3: Goal restatement (first principles)

Restate the user's *real* goal in plain language — success criteria from the user's perspective, not from the AI's "thing-I'm-currently-doing" framing. Strip the jargon. What does success actually look like to the user when this is done?

`--deep`: surface the restated goal and ask the user to confirm or correct.

### Phase 4: Atomic decomposition

List, separately:

- **Hard constraints** (must not be violated): deadline, resource cap, tools, ethics, external dependencies
- **Available resources**: time, tools, data, collaborators
- **Real forces in play**: stakeholder pressures, dependencies, opportunity costs
- **Inherited assumptions** (mark them — these go into Phase 5 audit): things being treated as constraints but never validated

`--deep`: surface the atom list and ask the user to flag missing or wrong items.

### Phase 5: Assumption audit

Walk every assumption underlying the current path. Tag each one:

- **Inherited from initial framing, never validated** — the high-risk class; lock-in suspect
- **Validated by execution** — earned its place
- **Broken by counter-evidence** — should have been retired but wasn't

The first class is where path-lock-in lives. List them explicitly so the user can see what's holding the current direction in place by inertia rather than by evidence.

`--deep`: review the audit with the user before continuing.

### Phase 6: Reconstruction

**Set the current path aside.** Starting from Phase 4 atoms only, construct the most direct path from 0 → goal as if you'd just been handed this problem fresh. Do not rationalise — build forward from what's actually required.

### Phase 7: Divergence analysis + tunnel-vision audit

Compare the reconstructed path against the current path. Where do they diverge, and why? Then explicitly scan for the five tunnel-vision modes:

- **Sunk-cost reasoning** — continuing because effort was already spent
- **Scope creep** — adding sub-goals not present in the original goal
- **Premature optimisation** — polishing a path before validating it's the right path
- **Goal displacement** — substituting "the immediate sub-task" for "the user's actual goal"
- **Status-quo bias** — defaulting to the current path because change feels riskier, even when Phase 6 reconstruction suggests otherwise (distinct from sunk-cost: not about past investment, but about treating "the current state" as the unmarked default that needs no justification)

Name the specific risk in concrete language; don't abstract.

`--deep`: discuss findings with the user before Phase 8.

### Phase 8: ROI-ranked recommendations + verification depth

**Necessity gate (mandatory)** — before presenting this ranked list, apply the `/necess --5` review (5 passes of the 5-gate necessity filter, run in one shared context, so their independence is approximated, not enforced) to each recommendation, then act on necess's aggregated verdict per recommendation: converged **KEEP** → keep it in the list; **REFINE** → replace with the revised version; but a `REFINE — defer until <trigger>` → do not act on it now; show it with its trigger to the user and let them decide (hold it out of the ranked list until they do); **RETRACT** → **suppress** it (drop the retracted recommendation from the ranked list); **mixed verdicts across passes, or REFINE versions whose wording differs** → surface necess's divergence report, or its side-by-side versions, to the user and let them decide (per necess Strategy A — no majority vote). This complements the Phase 7 status-quo-bias scan with a necessity/action-bias lens. Run the gate **once**; necess output is final — do not re-gate it. **Outcome tag (auditability)** — each surviving recommendation in the ranked list (KEEP/REFINE) must carry a one-line `necess --5: KEEP` / `necess --5: REFINE` tag; a *missing* tag is the visible signal that the gate was skipped. (RETRACT drops the recommendation; mixed-verdict surfaces the divergence report — neither needs an extra tag.) **All-RETRACT terminal case** — if the gate retracts *every* recommendation (the ranked list would be empty), do not present an empty ROI table: state plainly that the meta-review surfaced no net-positive action beyond the current path, and stop. An empty recommendation set is a valid terminal outcome (the current direction survived scrutiny), not a failure to be padded. If nothing is left to rank but a recommendation is held for the user's decision, skip the ROI table and show only the pending decisions.

Produce a ranked list of concrete, actionable recommendations, each with:

- **Effort**: low / medium / high (rough estimate)
- **Impact**: low / medium / high
- **Reversibility**: easy / medium / hard

Rank primarily by impact/effort, then prefer easier-to-reverse moves at the top of the list (cheap probes go first; irreversible bets go last). Then cross-reference `~/.claude/projects/<YOUR_CLAUDE_PROJECT_SLUG>/memory/ref_verification_depth_ladder.md` and recommend the appropriate L-level verification command for whichever recommendation the user accepts (take the command from the ladder rather than restating a literal here — under the current ladder **L1** runs no qc at all, just a self-check plus an evidence line, while **L2 and above** each carry a qc form, L2's being the inline no-dispatch one; see `CLAUDE.md` § Workflow for all of them). When recommendations span multiple L-levels (e.g., a cheap probe at L1 alongside a near-final pivot at L3), emit per-recommendation mappings — one line per accepted recommendation in the report — rather than a single overall L-level. The user must see exactly which command applies to each accepted recommendation.

## --deep mode (multi-turn Q&A)

Phases 1, 2, 6 stay internal (no user-facing surface in either default or `--deep`). Phases 3, 4, 5, 7 each pause for user confirmation / discussion before continuing. Phase 8 produces the final user-facing output (Decision Brief + ROI table + per-recommendation L-level mappings). In default one-shot mode, Phase 8 is the closing analysis section of the single response; in `--deep` mode, Phase 8 is the final turn after the Phase 3/4/5/7 confirmation pauses. Phase 8 never pauses for confirmation in either mode, but always emits output. Use this mode for high-stakes meta-reviews where the cost of a wrong restatement (Phase 3) or wrong atom list (Phase 4) propagates downstream.

In Phase 8's final output turn under `--deep`, the prior confirmed phases (3, 4, 5, 7) appear as 1-2 line condensed back-references in the analysis section rather than full repetition — the user already saw the full content in earlier confirmation turns and re-displaying it bloats the output without adding signal. In `--deep --multi` specifically, back-references are **per-phase, not per-role** (e.g., `Phase 5: 三角色假设审计已确认` rather than 3 separate role-attributed lines), since the Phase 8 synthesis by the 主持人 persona already integrates cross-role findings — restating each role's take here would duplicate the synthesis's value. The Decision Brief at the head is fully assembled from the cross-phase synthesis as normal.

When combined with `--multi`, each `--deep` confirmation pause must surface **all three roles' takes for that phase** before waiting for user input (with the Phase 3/4 shared-phase exception) — see § `--multi mode` **Combined-mode contract** paragraph for the full contract. Token cost is the highest combination supported; reserve for cases where the meta-review itself is a major decision.

## --multi mode (3-perspective synthesis)

Phase 2 expands from a single reviewer into a 3-role panel:

- **技术专家** — methods, code, technical correctness
- **战略评审** — goals, priorities, opportunity costs
- **用户代言** — user's actual needs, friction, downstream usability

Phases 1, 3, 4 run once and are shared across all three roles (no benefit to repeating).

Phases 5, 6, 7 are produced **phase-by-phase in a single response**: each phase is completed by all three roles (each marked with its own sub-header per Role visibility below) before the next phase begins. This preserves direct cross-perspective comparison on the same question rather than producing three parallel role-monologues. This is sequential persona adoption, not parallel `Agent` dispatch (the `Agent` tool is intentionally absent from `allowed-tools` — keeps the token cost ≈ single × 2.5–3.5 instead of × N + overhead).

Phase 6 specifically remains per-role (despite "construct the most direct path" sounding inherently singular) because each role's framing of "most direct" differs: 技术专家 prioritises methods correctness, 战略评审 prioritises goal alignment and opportunity cost, 用户代言 prioritises user friction. The three reconstructions illuminate divergent direct paths and feed Phase 7's cross-role comparison; collapsing them to a single shared reconstruction would erase the framing differences that motivate `--multi` mode in the first place.

Phase 8: a "主持人" (moderator) persona synthesises the three roles' findings into a single Decision Brief.

**Brief assembly timing**: although the Decision Brief box appears at the head of the output per the Decision Brief spec, its content is **produced by** Phase 8 synthesis (which itself runs after the three roles' Phase 5-7 takes are complete). Run Phases 1-7 internally first, let Phase 8 assemble the Brief from the synthesised findings, then place the Brief at the document head. Never present the Brief before the role takes are internally complete — the Brief's 核心权衡 / 选项 / 建议 fields all depend on the cross-role synthesis. In `--deep` and `--deep --multi` modes (where Phases 3/4/5/7 produce user-facing output at each confirmation pause and the response spans multiple turns), the Brief appears at the head of the final Phase 8 output turn — not at the head of the first user-facing turn.

**Role visibility in output**: the collapsed `### Phase 1-2: 项目状态识别 + reviewer persona` section MUST announce the 3 role names explicitly (e.g., `角色面板：技术专家（方法论）/ 战略评审（目标优先级）/ 用户代言（实际需求与摩擦点）`). Phases 5/6/7 then mark each role's take with a `#### 技术专家视角 / 战略评审视角 / 用户代言视角` sub-header so role attribution is unambiguous in the serial-adoption output.

**Combined-mode contract**: `--deep --multi` combines both — each `--deep` confirmation pause presents all three roles' takes for that phase in a single message (using the Role visibility sub-headers `#### 技术专家视角 / 战略评审视角 / 用户代言视角` above), then waits for user confirmation before proceeding to the next phase. Phases 3 and 4 are exceptions — they are shared across roles per the § --multi mode rule (Phases 1, 3, 4 run once and are not role-differentiated), so their `--deep` confirmation pause presents the single shared output and invites user feedback **without** role-specific sub-headers. Token-heavy; use only when the meta-review itself is a major decision.

## Output

Strictly follow CLAUDE.md § Workflow Decision Brief spec, except for its language rule: the Brief box and the analysis below both follow the session language (see § Language). Section headings in the analysis adapt accordingly — the template below shows them in Chinese to match a Chinese-language session; in English sessions, render as `### Phase 3: Goal restatement (first principles)`, etc.

```
**🔴 决策简报** ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

**📍 背景**：[当前任务/项目 + 为什么需要 meta-review，1-2 句]

**🎚️ 等级**：[L1-L4 — 后续行动的推荐 verification 深度；若多个建议跨不同层级，此处取最高级，per-recommendation 完整映射见下方 Phase 8 § 推荐 verification 深度]

**⚖️ 核心权衡**：[continue current path vs adjust vs pivot，一句话]

**🎯 选项**：
  A. 沿当前路径推进 — [一句话利弊]
  B. 局部调整 — [一句话利弊]
  C. 战略转向 — [一句话利弊]

**💡 建议**：[字母]，因为 [一句话]

**❓ 请决定**：[具体问题]

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

## 元思考详细分析

### Phase 1-2: 项目状态识别 + reviewer persona
[识别到什么；以什么资深角色身份评审]

### Phase 3: 目标重述（first principles）
[剥离 jargon 后的真实 success criteria]

### Phase 4: 不可违背约束 / 可用资源
- 硬约束：…
- 资源：…
- 实际作用力（利益相关者压力、依赖关系、机会成本）：…
- 沿袭假设（待 Phase 5 审）：…

### Phase 5: 假设审计
| 假设 | 状态 | 影响 |
|---|---|---|
| … | 初始 framing / 执行验证 / 反例打破 | … |

### Phase 6: 从原子重构最直接路径
[抛开历史包袱的 fresh-eyes 路径]

### Phase 7: 当前路径 vs 重构路径 + 窄化扫描
- 路径分歧：where & why
- Sunk-cost 风险：…
- Scope creep 风险：…
- Premature optimization 风险：…
- Goal displacement 风险：…
- Status-quo bias 风险：…

### Phase 8: ROI 排序建议
| # | 建议 | Effort | Impact | Reversibility | 备注 |
|---|---|---|---|---|---|
| 1 | … | 低/中/高 | 低/中/高 | 易/中/难 | … |
| 2 | … | … | … | … | … |

### 推荐 verification 深度
依据 `~/.claude/projects/<YOUR_CLAUDE_PROJECT_SLUG>/memory/ref_verification_depth_ladder.md`：
- 接受建议 N → `[推荐命令]` (L?)
```

> **Internal design note** (not part of runtime output): default mode collapses Phase 1 + 2 into a single section because each runs internally without a user-facing artefact; `--deep` mode also keeps them merged. The Decision Brief box is mandatory and never abbreviated. Section content and the Brief box both adapt to the user's conversation language (see § Language).

When `.relay/` exists in the working directory **and `relay` is among the currently available skills** (skip the prompt if `.relay/` is an orphan from an uninstalled `relay` — "Channel B note" is relay-specific terminology and is meaningless without the skill), append this final line to the analysis (in the user's conversation language). In `--deep` and `--deep --multi` modes, this prompt appears only at the end of the final Phase 8 output turn — never after the earlier Phase 3 / 4 / 5 / 7 confirmation pauses, since those mid-review turns have no "conclusion" to log yet:

> 📌 *是否将本次 meta-think 结论追加到 `.relay/log.md` Channel B note？(y/n)*

## Defaults & safeguards

| Decision point | Default | Override |
|---|---|---|
| Output language | Brief box and analysis: mirror the user's current conversation language (see § Language). | User explicitly asks for all-Chinese / all-English |
| Relay integration | Opt-in (final y/n prompt only when `.relay/` directory exists AND `relay` skill is available — see § Output above for the orphan-skip rationale) | User asks for auto-write |
| Proactive activation | None — pure manual trigger; no `rules/meta-think-activation.md` | If usage frequency justifies it later, add a rule |
| Auto-context detection | Conversation history + Read of CLAUDE.md / `.relay/` directory contents / plan files + Bash git status / diff / log | User passes a positional topic hint → narrow auto-detect to the hint's scope |
| Empty-context fallback | If ALL four auto-context signal classes are empty (no substantive conversation, no `.relay/`, no CLAUDE.md or plan file, no git changes), output: `meta-think 需要项目语境；请用 /meta-think "<项目/任务一句话描述>" 显式提供。` Do NOT fabricate a review. | n/a |
| Thin-context handling | If all four signal classes are present and substantive, no thin-context note is added — proceed without annotation. If signal availability is mixed — either SOME signal classes are empty while others are present, OR available classes are thin (e.g., git log has commits but conversation has few substantive turns; or in non-git workspaces where signal class 4 is empty by definition) — proceed with the available signal set but add a single explicit note in the Phase 1-2 section identifying which signals were used and which were absent or thin (e.g., `Phase 1 信号：仅 git log（无 .relay/、无近期对话、无 plan 文件）— 分析主要基于 commit trajectory，建议置信度相应降低`). In `--deep` mode where Phase 1-2 is internal and has no user-facing surface, surface the thin-context note at the start of the first user-facing phase (Phase 3 confirmation) instead. Do NOT escalate to empty-context fallback unless ALL four signal classes are fully empty. | n/a |
| Verification depth | Recommend L-level in the report; do NOT auto-invoke qc skill — only output the `/qc ...` sentinel as text | n/a |

## Downstream skills (suggest, don't auto-trigger)

If the meta-review surfaces a need for a downstream tool, mention it in the recommendations but do **not** auto-invoke. All three are skills (not slash commands), so trigger conventions differ:

- `grill-me` (Skill tool) — when requirements look unclear and need stress-testing before any next step
- `relay` (sentinel `/relay <command>`) — when the project is becoming long-running and needs cross-session state persistence
- `qc` (sentinel `/qc ...`) — once the user accepts a recommendation and wants the change verified at the matching L-level

## Escalation

For decisions that warrant truly-isolated review (the meta-review itself becomes a major decision, or `--multi` divergence is high), escalate to the ladder's current L4 `--sub` form (CLAUDE.md § Workflow) on the recommendation set itself — that gives a fresh subagent counterfactual on top of the already-synthesised meta-review. Do NOT chain `/meta-think` on its own output (no useful new signal in the same context).
