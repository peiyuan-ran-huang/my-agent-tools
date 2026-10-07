# LLM-Facing Skill/Prompt Audit Anti-Patterns

> **Portable distillation — bundled with qc skill (ship-ready, cross-machine portable).**
> Snapshot from user-private memory ref `ref_llm_audit_antipatterns.md` at 2026-04-30. The memory copy may accumulate additional audit notes over time; **this bundled copy is the canonical reference for qc skill operations** (e.g., `/qc --loop --sub` consulting Skill/Prompt target overlay). Two-source separation is by design: memory = user-private append-only audit log, qc/references = portable snapshot for ship/share. Re-snapshot when the memory file's substantive content drifts.

> **Use when**: auditing any skill/prompt/agent designed for LLM consumption, running `/qc --loop --sub` on skill quality, stress-testing skill design before release, or filling rubric gaps when other audit skills omit a failure mode.
>
> **Sources**: Section A/B distilled from `~/.claude/skills/skill-craft/references/quality-standards.md` (2026-04-19 snapshot); Section C codifies LLM-as-auditor-specific failure modes learned from the 2026-04-19 qc v1.6.0 `---qc --loop --sub` audit.

---

## Section A — 7 Runtime Anti-Patterns (target-skill defects)

Framework: for each pattern, check whether the target skill exhibits **defense indicators** (low risk) or **vulnerability indicators** (high risk). Indicator absence ≠ defense; only explicit protections count.

### 1. 约束衰减 (Instruction Decay)
- **根因**: context 压缩时 SKILL 指令位于 system prompt 不被压缩，但中间大量工具输出稀释其 attention 权重；长对话导致规则"权重"逐渐降低
- **防御**: ≤3 条 ❗ 核心规则标记；"每次输出前自检"机制；"整个会话期间有效"显式声明
- **脆弱性**: 关键规则埋在长文本无突出标记；无自检机制；❗ 标记 >3 条（过多等于没标）

### 2. 工具选择漂移 (Tool Selection Drift)
- **根因**: 两因素叠加——(a) LLM 熟悉度偏好（训练数据中 grep/cat 远多于 MCP 专用工具）；(b) 单次失败过度泛化（一次 timeout 被误读为"工具不可用"）
- **防御**: 工具优先级表（表格格式）；具体降级条件（"连续 N 次失败"而非"失败时"）；禁止未经确认的自行降级；"单次超时 ≠ 工具不可用"规则
- **脆弱性**: 无工具优先级表；模糊的"优先使用 X"表述；无降级协议

### 3. 输出膨胀 (Output Bloat)
- **根因**: LLM 训练数据中"详细解释"比"简洁回答"获更高人类评分；无明确长度约束时默认策略是"多说总比少说好"；冗余输出消耗 context window，加速约束衰减
- **防御**: "禁止输出"列表 ≥3 条具体项；明确长度/格式限制；"不输出过渡句""不复述已知信息"等具体禁令
- **脆弱性**: 仅有"保持简洁"等笼统要求；禁止项 <3 条；无领域相关输出限制
- **链式影响**: 输出膨胀 → context 填满 → 约束衰减(1) → 工具漂移(2)。**控制输出量是阻断整条链的最有效位置**

### 4. 依赖链断裂 (Dependency Chain Break)
- **根因**: LLM 每次生成本质是"基于当前 context 的独立预测"，不会主动回溯前序输出验证一致性；前序产出被 context 压缩后，后续步骤基于"模糊印象"而非精确数据生成
- **防御**: 显式数据传递声明（"Step N 输入 = Step M 产出"）；禁止重新搜索/重新生成；Checkpoint 计数链（后步引用前步计数）；写入前交叉验证
- **脆弱性**: 步骤间无显式数据流；无计数传递；无写入前验证

### 5. 并行孤岛 (Parallel Agent Isolation)
- **根因**: 并行 agent 间无通信机制，每个只看到自己的 prompt 和工具返回；主 agent 合并时倾向"把两份结果都放进去"而非"检查矛盾并选正确的"
- **防御**: 明确分工边界（"你只负责 X"）；数据依赖任务标记为不可并行；合并检查清单（去重 + 一致性 + 计数验证）；矛盾处理规则
- **脆弱性**: 职责重叠；无合并协议；简单拼接而非整合
- **N/A criterion**: 仅当 Skill **不使用子 agent** 时标 N/A（源: `quality-standards.md` L108，verbatim distillation）。**扩展**（编辑性注释，非源文）: 若使用**串行**子 agent（非并行）→ 模式仍适用但"并行特定风险"不适用，需在评估中显式说明

### 6. 触发条件模糊 (Trigger Ambiguity)
- **根因** (**扩展**：编辑性补齐，非源文——upstream `quality-standards.md` L112-120 Pattern 6 仅有 问题/防御指标/脆弱性指标，缺 根因 字段；为恢复本 ref Section A 3-field schema 一致性而编辑性补): LLM 对关键词做模式匹配而非意图区分（执行意图 vs 讨论意图 vs 引用 vs 元指涉）；training 偏好"立即行动"胜过"先澄清"，模糊场景下单一触发词默认激活
- **防御**: 多条件 AND 组合触发（非单一关键词）；"不触发"反例 ≥2 个场景；歧义澄清问题；区分全链路触发 vs 单点触发
- **脆弱性**: 单关键词触发；无"不触发"定义；无歧义处理；讨论/引用意图可能误触发执行

### 7. 幻觉填充 (Hallucination Padding)
- **根因**: LLM 训练目标是"流畅且有帮助"，不是"忠实反映工具返回"。空结果时两选择：(a) 输出"未发现"——简短、看起来没做事；(b) 基于领域知识推测——详细、看起来深入。训练偏好倾向 (b)
- **防御**: "所有结论必须引用来源"规则；零结果处理表（场景→正确输出→禁止输出）；结果分级标注（确认 / 降级 / 通用建议）；"无来源 = 不输出"规则
- **脆弱性**: 无来源引用要求；无零结果处理；允许"基于经验推测"作为结论

### 链式触发升级规则 (来源: `quality-standards.md` L166–168)

```text
输出膨胀(3) → context 填满 → 约束衰减(1) → 工具漂移(2)
                                            ↓
并行孤岛(5) → 矛盾数据 → 依赖链断裂(4) → 幻觉填充(7)
```

- Pattern 3 (输出膨胀) 为 High → Pattern 1 和 2 的实际风险自动上调一级
- Pattern 5 (并行孤岛) 为 High → Pattern 4 和 7 的实际风险自动上调一级

---

## Section B — 3 Completeness Principles (design-level)

**Framework**: 对每条原则按 Pass / Partial / Fail 评级 target skill，按下方评分公式汇总为完整性维度得分（在 skill-craft 100 分制中映射为 15% 权重）。

**核心问题**: LLM 读到"逐个处理"理解的是意图，不是约束。需要的不是描述意图，而是定义验收条件。

### 1. 可计数验收条件替代动词描述
- **Pass**: 所有可数步骤都有显式等式验收 (`X == Y`)，如"已处理数 == 列表总数"、"各结果计数之和 == N"
- **Partial**: 部分步骤有等式，部分仍用"逐个处理"/"提取所有"等动词描述
- **Fail**: 无等式验收，全部动词描述
- **检测方法**: 列出所有可数产物步骤 → 逐步查 `X == Y` 验收条件

### 2. Checkpoint 切断"跳到结尾"路径
- **Pass**: 每步有 ✅ Checkpoint + 量化指标（"Step N 完成: X 项"），标注"不可跳过"
- **Partial**: 部分步骤有 Checkpoint，部分直接跳到下一步
- **Fail**: 无 Checkpoint
- **关键理解**: Checkpoint 不是给人看，是给 LLM 制造"不得不执行中间步骤的 token 生成义务"。无中间输出 → LLM 无锚点确认执行到哪一步 → 压缩或跳过

### 3. 失败路径定义 (无默默跳过空间)
- **Pass**: 每步有失败降级路径——`操作A 失败 → 操作B → B 也失败 → 记录原因，不允许跳过`
- **Partial**: 部分步骤有失败处理，部分只有正常路径
- **Fail**: 无失败路径
- **关键理解**: 任何没有显式 `else` 的步骤，LLM 的隐含 `else` 都是 `skip`

### 评分公式 (来源: `quality-standards.md` L243–251)

| 原则 | Pass | Partial | Fail |
|------|------|---------|------|
| 1. 可计数验收 | 1.0 | 0.5 | 0 |
| 2. Checkpoint | 1.0 | 0.5 | 0 |
| 3. 失败路径 | 1.0 | 0.5 | 0 |

**总分 / 3 × 1.5 → 完整性维度得分**（满分 1.5 绝对值；在 skill-craft 100 分制中映射为 15% 权重）

---

## Section C — LLM-as-Auditor Meta-Antipatterns (session-learned, 2026-04-19)

**Framework**: audit 过程中或结束后，检查 auditor 本身是否表现出以下失效模式。

**注意** (false-negative guard): meta-pattern 匹配 ≠ 自动否决发现——匹配后仍需独立判断该发现是否为 auditor artifact 还是真实问题，避免误夹真实信号。Meta-N 协议描述的是 auditor 失效模式的诊断过滤器，非发现排除规则。

**Section A/B** 描述 target skill 的缺陷；**Section C** 描述 auditor 自身的失效模式。这些来自 2026-04-19 qc v1.6.0 做 skill-craft audit 时 `---qc --loop --sub` 4 轮循环中的实际发现，未在 skill-craft quality-standards.md 中编码。

### Meta-1: Fabricated Bonus / 无源评分膨胀
- **现象**: 自评总分超过 rubric 最高可能分（本轮实例: 76.25/100 → 84.25/100，通过添加"结构附加 +0.8"行，该类目在 rubric 中不存在）
- **根因**: 误读文本修饰词（中文"附加" / 英文"supplemental" / "bonus"）为量化奖励类目；rubric 中的修饰语被自评转为权重
- **防御**: 每项评分必须 **cite rubric 明文权重定义**（章节 / 行号 / 权重数字）；找不到 rubric 来源的加减分 = fabricated
- **检测规则**: 若 rubric 权重相加 = 100%，则任何"附加"描述性词语 **必为修饰而非量化**；若自评总分 > rubric 最大可能分 → 必有 fabricated 项
- **本轮实例**: skill-craft rubric = 60% 模块 + 25% 反模式 + 15% 完整性 = 100%；"实战检查为附加"是对检查项的描述性修饰，被误读为 +0.8 额外奖励。**只有独立 rubric re-read（非复用第一轮摘要）能捕获**

### Meta-2: Self-Contradiction / Subagent 自相矛盾 (v1.6.0 历史 anchor: L122 Self-Contradiction)
- **现象**: subagent 返回 `verdict=confirmed` + `new_findings` 非空（本轮 R2/R3 连续触发 2 次）
- **根因**: LLM 内部目标冲突——既想遵守 verdict 合约（"确认原评估"），又想展示"认真审核了有额外发现"；训练偏好让 LLM 倾向"更勤勉"输出
- **协议补丁** (qc SKILL.md § Confirmed + new_findings — content anchor; v1.6.0 历史 L122 / v1.7.6 现行 L103): 丢弃 `new_findings`，保留 verdict，日志警告
- **实战增强**: **透明面向用户展示被丢弃项**，让用户决策是否纳入未来修复。协议严格 + signal 保留并存，二者不矛盾
- **适用范围**: 任何 subagent-based review/counterfactual protocol 都需要此规则；未防御 → signal 混乱或 protocol 违背
- **交叉引用**: qc SKILL.md § Confirmed + new_findings 是当前已编码规则，其他 review skill 可参考此规则设计

### Meta-3: Subagent JSON Invalid / Subagent 输出非 JSON
- **现象**: 期望 subagent 返回 `{"verdict": ..., "new_findings": [...]}` 结构化 JSON，实际返回纯文本计划陈述（本轮 R4 实例: "Now let me read the skill-craft rubric reference files to verify the audit's scoring claims."）
- **根因**: LLM plan-and-execute 模式下"计划"阶段返回前中断；长任务 + 不确定性较高时更常见；subagent 输出不稳定
- **协议补丁** (qc SKILL.md § Invalid subagent response — content anchor; v1.6.0 历史 L226 / v1.7.6 现行 L139): 降级为 inline counterfactual，标签 `[degraded: subagent JSON invalid]`；**不重试**（避免 loop 卡死；inline counterfactual 是强制降级路径，非"跳过 counterfactual"的借口——主代理须自行产出 fresh 5-dim 补偿，不牺牲评级）
- **通用原则**: 任何依赖 subagent 结构化输出的协议必须有降级路径，且**降级不能静默**——用户/日志必须能看到降级发生
- **交叉引用**: qc SKILL.md § Invalid subagent response 是当前编码规则

### Meta-4: Counterfactual Angle Rotation / 反事实轮次角度轮换
- **现象**: 若 R1/R2/R3 用同一审计角度，R3 Pass 可能只是"同样盲点重复通过"而非"确认无问题"。多轮验证失去独立性
- **根因**: LLM 会针对已见审计角度优化后续输出；同角度重复审计 = overfit to tested dimension
- **防御**: 多轮 counterfactual 必须 **rotating angles**，每轮聚焦不同维度；角度候选如下
- **本轮实例矩阵**:
  - R1: arithmetic/scoring consistency (caught fabricated bonus)
  - R2: line-reference/citation fidelity (caught version field schema)
  - R3: methodology/rubric-source fidelity (caught Pattern 5 N/A reasoning)
  - R4: actionability/fix-specificity (caught P1-1 extraction risks)
- **通用角度候选**: 算术一致性 · 引用/行号核对 · 方法学 / rubric 源保真 · 可执行性 / fix 具体性 · blast radius · 零结果处理 · 降级路径 · 边界 case · 触发条件反例 · 输出膨胀抑制
- **当前状态**: qc SKILL.md § No-shortcut rule (qualifying rounds; pre-v2.9.0 title: pass rounds) point 3 — content anchor; v1.6.0 历史 L63-68 / v1.7.6 现行 L63 已编码基础形式——"cite an area **different** from the prior round"。本 ref 在此基础上新增 **rotating angle matrix + explicit candidate dimensions** 作为扩展（基础规则仅要求"不同区域"，扩展提出显式角度维度轮转以避免同一 meta-dimension 重复审视）
- **单角度深挖例外**: rotation 是 *防止 overfit* 的指导原则，非 *禁止重访*。对复杂发现做多轮同角度深入探查仍有效（e.g., Major finding 需多轮验证 fix 完整性 → 重访"surgical-fix verification"角度合理；新增 rule 需跨会话反复 stress-test 同一 edge case → 重访"边界 case"角度合理）

---

## Cross-reference to qc SKILL.md edge-case rules

本文件各 meta-antipattern 与 qc SKILL.md (v1.7.6 现行) 的编码对应关系如下（用 § 内容锚点引用以抗 line-number 漂移；历史版本 line 号附后供审计）：Meta-2 / Meta-3 对应已编码明文规则（§ Confirmed + new_findings / § Invalid subagent response）；Meta-4 在 § No-shortcut rule (qualifying rounds; pre-v2.9.0 title: pass rounds) point 3 有**基础版**编码（"cite different area"），本 ref 提出的 rotating angle matrix 为扩展；Meta-1 目前无对应编码，属候选新增（详见下表与 Section C 各 meta 条目）：

| Meta | qc SKILL.md anchor (v1.7.6 现行) | Status | Evidence (n-obs, as of 2026-04-20) |
|------|---------------------|--------|--------------|
| Meta-1 (Fabricated Bonus) | 无 | 候选新增 (arithmetic consistency self-check for self-scored rubrics — 超出 qc 当前 review-only scope) | n=1 (机制可泛化：rubric-权重误读是 well-understood LLM failure mode) |
| Meta-2 (Self-Contradiction) | § Confirmed + new_findings 已编码 (v1.6.0 历史 L122 / v1.7.6 现行 L103) | 已编码 | n=6 (累积 file lifetime；本 ref audit 最强实证支持) |
| Meta-3 (JSON Invalid) | § Invalid subagent response 已编码 (v1.6.0 历史 L226 / v1.7.6 现行 L139) | 已编码 | n=2 (含 2026-04-20 post-compact L4 R5 dogfooding event) |
| Meta-4 (Angle Rotation) | § No-shortcut rule (qualifying rounds; pre-v2.9.0 title: pass rounds) point 3 部分编码 (v1.6.0 历史 L63-68 / v1.7.6 现行 L63) | 候选扩展（基础版: "cite different area"；本 ref 扩展: rotating angle matrix + explicit candidate dimensions） | prescriptive (无 counter-example 记录；R2 2026-04-20 实证其 value：发现了 9 轮 vertical-source-fidelity 角度皆漏的 lateral cross-ref error) |

未来 qc skill fix branch 可考虑：将 Meta-1 作为新增规则纳入（若 qc 扩展到自评 rubric 场景），或将 Meta-4 基础版升级为显式 angle matrix 要求。

---

## Staleness & Upstream Drift

Snapshot dates per upstream:
- `~/.claude/skills/skill-craft/references/quality-standards.md` — **2026-04-19** (Section A/B source)
- `~/.claude/skills/qc/SKILL.md` — **v1.7.6 verified 2026-05-01** (Section C cross-reference source; lineage: v1.6.0 2026-04-19 → v1.7.3 2026-04-27 → v1.7.6 2026-05-01 path-migration release)

This file uses **content anchors** (markdown `§ heading` form) as the primary cross-reference convention; historical line numbers are retained for audit only and silently drift when upstream is edited. Readers MUST re-verify before relying on any specific line number.

**Drift-resilient fallback**: anchor names below are stable across structural patches; line numbers are the historical/current pair pinned to v1.6.0 → v1.7.6 transition (v1.7.3 → v1.7.6 path-migration patch left these line numbers unchanged):
- Pattern 5 N/A criterion: grep `"N/A 条件"` in quality-standards.md
- Chain escalation rules: grep `"评估规则"` in quality-standards.md
- Completeness scoring: grep `"评分汇总"` in quality-standards.md
- Meta-2 protocol — `§ Confirmed + new_findings` (v1.6.0 L122 / v1.7.6 L103): grep `"Confirmed + new_findings"` in qc SKILL.md
- Meta-3 degradation — `§ Invalid subagent response` (v1.6.0 L226 / v1.7.6 L139): grep `"Invalid subagent response"` in qc SKILL.md
- Meta-4 basic form — `§ No-shortcut rule (qualifying rounds; pre-v2.9.0 title: pass rounds)` (v1.6.0 L63-68 / v1.7.6 L63): grep `"No-shortcut rule"` in qc SKILL.md

**Upstream dependency list**:
- `quality-standards.md` path: `~/.claude/skills/skill-craft/references/quality-standards.md`
- `qc SKILL.md` path: `~/.claude/skills/qc/SKILL.md` (current version pin: v1.7.6, verified 2026-05-01)
- If both upstream files are uninstalled / renamed / moved → Section A/B requires re-derivation from a new canonical source; Section C (4 meta-antipatterns) remains valid as LLM-as-auditor patterns generalize independently from specific skill

**Re-verification cadence**: re-check line anchors when either source is explicitly modified (git log / source changelog evidence of edits) **or** every 3 months, whichever comes first. On detected drift → update this file's line anchors + snapshot date + bump this file's changelog.

---

## See also

Complementary references in the user's `~/.claude/` ecosystem:

- `ref_verification_depth_ladder.md` — L0-L4 QC depth calibration (governs **WHEN** `/qc --loop --sub` fires on a target; this ref governs **WHAT** to check when it does)
- `ref_skill_evaluation_gold_standard.md` — 7-dimension quantitative skill scoring framework (complementary at quantitative layer; this ref provides qualitative failure-mode catalog)
- `references/skill-evaluation-routing.md` §3-§5 — routing disambiguation when multiple skill-audit tools could apply (skill-vetter / skill-craft / skill-reviewer（已禁用 2026-07-10，见该规则 § 1 availability note）/ darwin-skill / skill-creator)
- `~/.claude/skills/qc/pitfalls.md` — concrete fail-case entries at skill-specific operational layer (complementary to this ref's cross-skill conceptual taxonomy; e.g., #40 canonical-site cascade, #48 count aggregation, #50/#52 subagent format issues surface here at meta-level as Meta-3)

---

## Triggers for use

- Auditing any LLM-facing skill/prompt/agent (primary)
- Stress-testing skill design before release
- Running `/qc --loop --sub` on skill/prompt quality
- Evaluating whether target skill has all 3 completeness principles before production
- Identifying which anti-patterns a skill is most vulnerable to (via defense/vulnerability indicator grep)
- Filling rubric gaps when other audit frameworks (darwin-skill rubric / skill-reviewer compliance checklist) omit a failure mode

**NOT triggered for** (≥2 negative scenarios per ref's own Section A Pattern 6 defense principle — dogfooding applied):
- **NOT for**: auditing non-LLM-facing code (R scripts, data pipelines, compiled binaries — i.e., code **not consumed by an LLM at runtime**, regardless of whether generated by an LLM) — failure modes differ fundamentally (numeric overflow, memory leaks, race conditions) and do not map to LLM-specific patterns like instruction decay or output bloat
- **NOT for**: evaluating end-user LLM chatbot products or application-layer prompt engineering — scope is meta-level skill/agent/prompt design within the Claude Code ecosystem, not production LLM app quality assurance

---

## Changelog

(See user-private memory `_archive/ref_llm_audit_antipatterns.md` for full historical changelog of v0.1 → v0.5 (moved there verbatim on 2026-10-05 from `ref_llm_audit_antipatterns.md` § Changelog). This portable copy carries the same content as memory v0.5 snapshot @ 2026-04-30, forked when qc skill `§ Skill/Prompt overlay → LLM audit anti-patterns` on-demand pointer was migrated from a hardcoded user-specific path to this bundled reference. Future memory updates require manual re-snapshot here; the two copies are intentionally allowed to diverge as memory accumulates user-private audit notes.)
