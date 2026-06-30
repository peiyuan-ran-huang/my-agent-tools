---
description: "Enhanced Decision Brief — detect explicit or implicit decision-points, self-review with /rus-style multi-pass (default 3, configurable via --N), and translate to plain language; outputs a Brief the user can decide on painlessly"
allowed-tools: ""
---
<!-- version: 0.1.7 (2026-06-01) — TODO cleanup + /explain inline-drift reconciliation (user /brief --5 → /days A). (1) Removed stale TODO #1 (drift-management for inline-replicated /rus + /explain): its v0.2.0 candidate mitigation — an audit-cross-file.py dimension comparing the version-pinned anchor here vs upstream — ALREADY SHIPPED as Dim 10 (`dim_brief_inline_drift`, implemented 2026-05-08), so the marker was a resolved orphan. (2) Reconciled /explain inline drift: canonical /explain.md advanced v1.0.0 → v1.0.1 (2026-06-01); ported its 2 additions into Phase 4 — a §Post-rewrite fidelity-check item "No silent error correction" (operationalizes the existing §Core-principle rule) + a §Style-rules bullet on keeping code/commands verbatim with adjacent gloss — and bumped the inline pin /explain.md@v1.0.0 → @v1.0.1 (content-honest, not number-only). (3) Repointed the 2 orphaned "see top-of-file TODO marker" references (Phase 3 /rus note + Phase 4 /explain note) to audit-cross-file.py Dim 10, the live mitigation. (4) /rus.md pin unchanged @v1.4.0 (verified no upstream drift). TODO #2 (-N out-of-range UX) + TODO #3 (审查摘要 conditional-emit reminder) KEPT — intentional roadmap markers, real-world frequency data still pending. L4 edit; verified ---qc --loop --sub against on-disk file.

version: 0.1.6 (2026-05-09) — surgical follow-up to v0.1.5 subagent counterfactual review (feature-dev:code-reviewer). Two issues folded in: (a) Q3b position swap (confidence 82, deferred in v0.1.5 for scope cascading) — §Phase 3 splice mechanism subsection moved from after §Negative-assertion scope-evidence check to immediately after §Three-dimension check, before §Factual-assertion hard-gate, mirroring its semantic role as the primary "what to do with findings" mechanism rather than a tail addendum after Correctness sub-checks; (b) below-threshold (A) L4 hard-override / splice timing orthogonality (confidence 78) — explicit note appended to §Phase 3 splice mechanism clarifying the two operate on orthogonal axes (pass count vs field content) and may co-emit annotations without interaction. v0.2.0 still reserved for TODO #2 (-N out-of-range UX) + TODO #3 (审查摘要 conditional-emit reminder) pending real-world frequency data.

version: 0.1.5 (2026-05-09) — Tests 4(1)/4(2)/5/6 fresh-session canonicalize Phase 3 splice mechanism. Three n≥3 / boundary-safety findings packaged: (a) "Phase 3 splice" named as canonical extension of v0.1.0's implicit "Phase 3 augments fields" right — observed across Tests 4(1)/4(2)/5 splicing into 🎯 (do-nothing option, mixed-strategy option), ❓ (necessity-question follow-up), and 🎚️ (escalation-path correction); two sub-mechanisms (新增内容 / 修正现有内容). (b) Detection-scoped boundary — splice does NOT fire on zero-decision context (Test 6 confirmed model emits Degradation row 1 string verbatim, no synthesis). (c) Layer B suppression caveat — splice-synthesized superior options can suppress letter-level divergence (Test 5: A/B/C → splice D → 3-pass converge on D); by-design but spec now explicitly notes substantive trade-offs should remain visible in ⚖️ 核心权衡. v0.2.0 still reserved for TODO #2 (-N out-of-range UX) + TODO #3 (审查摘要 conditional-emit reminder).

version: 0.1.4 (2026-05-09) — patch fixing emit-bias surfaced by 2026-05-09 fresh-session Test 3 (`/brief --1` on L1 cohort_summary vs cs_df fixture): §Output Template line 326's `/days` anchor still showed the bare placeholder `/days [选项字母]` form, while v0.1.3's Footer enumeration rule (≤3 options enumerate per-option) only existed in rule text below the template. LLMs continued rendering the bare form despite the rule being unambiguous, because the visual template anchor was the load-bearing default. v0.1.4 promotes the enumerated form to the template default; ≥4 options fall back to bare form via inline footer note. v0.2.0 still reserved for TODO #2 (-N out-of-range UX) + TODO #3 (审查摘要 conditional-emit reminder).

version: 0.1.3 (2026-05-09) — patch canonicalizing 3 spec-improvement signals from 2026-05-09 fresh-session Test 2 (`/brief "data.table"` on Test 1 fixture): (a) Phase 4 §Graduated depth allows 🎚️等级 letter-range form (e.g., `L0–L2`) when options span ≥1 tier in stakes, with mandatory per-option mapping inline; (b) new Footer enumeration rule — for ≤3 options, replace bare `/days [letter]` with per-option enumerated entries `\`/days A\`（[8-字动作]）` (≥4 options keeps bare form); (c) Phase 2 §Phase-3 補入 annotation — when Phase 3 Completeness check adds new content not in original conversation, 原文映射 entry uses `← Phase 3 完整性审查补入（原文未列）` for trust calibration.

version: 0.1.2 (2026-05-08) — same-day patch canonicalizing the candidate-list output format observed in 2026-05-08 Test 1 fresh-session run: lettered-prefix format (each on own line), explicit `-N → (letter)` reverse mapping bullets, ≥3 candidates append `/meta-think` project-level extension line.

version: 0.1.1 (2026-05-08) — patch bump applying 3 hardening edits identified by /brief test-fixture desk-walk: (a) Phase 1 hint match algorithm anchored to case-insensitive substring; (b) Phase 4 Post-rewrite fidelity check adds first-use term gloss self-check (treats observed v0.1.0 LLM execution drift); (c) fixture file documents Test 1 multi-decision detection's dependence on Claude response shape. Plus audit-cross-file.py Dim 10 (/brief inline-drift vs canonical /rus + /explain).

v0.1.0 (2026-05-08) — initial release; combines Decision Brief format + /rus --N self-review (inline-replicated) + /explain plain-language pass (inline-replicated). Three failure modes targeted: (1) implicit decision points, (2) execution drift, (3) Brief too cryptic. Choice C v0.1.0: TODO markers below; v1.0.0 promotion after 1-2 week real-world testing. -->

<!--
TODO (v0.2.0): -N out-of-range UX (e.g., `/brief -10` when only 3 decision-points
  exist; `/brief -0`; mixed `-2 --3` partial-validity).
  v0.1.0 behavior: refuse with `上下文中只检测到 N 个决策点` message.
  v0.2.0 candidate alternative: fall back to max-available with warning.
  Deferred pending observation of whether users hit this and what they want.

TODO (v0.2.0): `### 审查摘要` conditional-emit reminder.
  Test 3 (2026-05-08 v0.1.0 verification) surfaced emergent emit-bias: an
  Opus-class subagent reading this spec still emitted `### 审查摘要` when
  all three dimensions (Correctness/Completeness/Confidence) verdicted OK,
  violating the "appears when Layer A has any non-OK verdict" rule
  (defined at §Phase 3 §Aggregation rules).
  Risk: spec text is unambiguous but default-emit bias persists in practice.
  v0.2.0 candidate mitigation: add inline reminder at the `### 审查摘要`
  template line — e.g., `(omit if all three dimensions verdict OK)` — to
  raise visual salience of the conditional emit.
  Deferred pending 1-2 week real-world observation of bias frequency in
  actual sessions; if rare → hardening unnecessary; if common → apply.
-->

# /brief — Enhanced Decision Brief

Combine the Decision Brief format from `~/.claude/CLAUDE.md` § Workflow with multi-pass self-review (inline-replicated from `/rus`) and plain-language translation (inline-replicated from `/explain`). Output a Brief the user can decide on **painlessly** — fully informed AND fully understanding.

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

Degradation/annotation strings likewise follow the session language — e.g., render `L4 决策已自动升级为 3-pass 审查（原 --N → --3）` as `L4 decision auto-upgraded to 3-pass review (--N → --3)` in an English session.

> Note: this is the one intentional behavioral difference from the author's local version, where the box is always Chinese (a personal global-config preference). It is changed here so colleagues working in English get an English Brief.

## Trigger

Activate ONLY when invoked via `/brief`. Do not activate on natural language such as "give me a brief", "summarize the decision", or similar. Ignore `/brief` appearing inside code fences or blockquotes.

## Arguments

| Input | Meaning |
|---|---|
| `/brief` | Default — detect most recent decision-point in context |
| `/brief "<topic hint>"` or `/brief '<topic hint>'` | Quoted hint narrows detection scope; double and single quotes accepted equivalently. Empty quoted string (`""` / `''`) falls through to bare `/brief` behavior (auto-detect most recent) |
| `/brief -N` | Nth-most-recent **decision-point** (not Nth message); pure digits only. Indexing skips Stage 0-rejected turns: enhanced Briefs (`决策简报（增强版）`) do not consume index slots |
| `/brief --N` (N ∈ {1,2,3,4,5}) | Counterfactual depth override; default = 3; `--1` is hard-upgraded to `--3` on L4 stakes |
| `/brief -N --M` / `/brief "<hint>" --M` / `/brief "<hint>" -N --M` | Mixed forms valid; any subset of {hint, -N, --M} may be combined; order irrelevant |
| `/brief --0` / `--6+` / `--abc` / `/brief -0` | Malformed: print syntax block, refuse (`-0` is semantically meaningless: zeroth-most-recent decision-point does not exist) |

**Arg format rule** (mirrors `/rus` and `/necess`): only `--<digit>` accepted; positional `3` / single-dash `-3` / equals-form `--N=3` are malformed for depth override.

**Note**: `/brief`'s `--N` set ({1,2,3,4,5}) is intentionally broader than `/rus`'s ({2,3,4,5}). `--1` invokes single-pass review and is hard-upgraded to `--3` on L4 stakes (see Phase 3). Do not "align" by removing 1.

## Detection — multi-stage heuristic on recent assistant turns

**Scan window**: ~10 most-recent assistant turns (assistant-only; user turns excluded). Sliding window from latest assistant turn backward. If no decision-point found within initial 10, expand to 20 before falling through to the "No decision-point in context" Degradation row.

**Stage 0 (precedence)**: if a candidate header matches `决策简报（增强版）`, do NOT treat as a normal Brief detection. Route to the "Target already `/brief`-enhanced (re-invoke)" Degradation row instead.

**Stage 1 — Explicit Brief detection**: scan for literal `决策简报` header (excluding the `（增强版）` variant caught at Stage 0) or `━━━` box markers.

**Stage 2 — Explicit decision signals** (a turn with 2+ signals = decision-point):
- Option enumeration (numbered/lettered lists with "option" / "选项" / "approach" / "方案")
- Trade-off language ("on one hand…on the other" / "一方面…另一方面" / "tradeoff" / "权衡" / "pro/con")
- Recommendation language ("I recommend" / "建议" / "I think we should" / "最好" / "preferred approach")
- Decision-request language ("what would you prefer" / "你怎么看" / "which approach" / "需要你决定")
- Conditional framing ("if you want X, then A; if you want Y, then B")

**Stage 3 — Implicit decision signals** (when Stages 1–2 find nothing):
- Hedged comparison ("X would be cleaner but Y is safer" / "X 更简洁但 Y 更安全")
- Unresolved tension (paragraph discussing two approaches without concluding)
- Question left hanging (user asked "should we…?", Claude answered with analysis but no recommendation)
- Config/approach divergence (Claude described doing X but mentioned Y as alternative without choosing)

**Multiple decision-points** → candidate list (canonicalized v0.1.2 from 2026-05-08 fresh-session test; supersedes prior `/explain`-style slash-separated form):

```
检测到 N 个决策点：

(a) [一句话描述]
(b) [一句话描述]
(c) [一句话描述]

请指定要 brief 哪一个：
- /brief -1 → ([letter for newest-in-source])
- /brief -2 → ([letter for second-newest])
- /brief -3 → ([letter for oldest])
- 或 /brief "<具体话题>"
```

**Letter-to-N mapping rule**: candidate letters assigned in source-text order ((a) = first mentioned in target assistant turn, last letter = last mentioned). `-N` per Arguments table is "Nth-most-recent" so `-1` = newest = highest letter; the explicit per-candidate mapping in the output removes user mental overhead. Replace placeholders verbatim — do NOT output `[letter for newest-in-source]` literally.

**N ≥ 3 candidates**: append a final line offering project-level review:

```
若需项目层统筹审视（这些决策是否相互依赖、顺序如何）→ /meta-think
```

**N = 2 candidates**: omit the `/meta-think` line (binary case rarely benefits from project-level rethink). Mapping section still uses the bulleted `-N → (letter)` form for consistency, even though only 2 entries.

**Zero decision-points** → degradation message (see Degradation table).

## Internal Phases

### Phase 1 — Resolve target

Apply detection heuristic above. If `-N` is provided, count back N decision-points (not N messages). If a quoted hint is provided, restrict detection to turns matching the hint. Fail to Degradation if target cannot be resolved.

**Hint match algorithm** (锚定 v0.1.1): case-insensitive substring match against the assistant turn's full text. The hint matches a turn iff `hint.lower()` is a contiguous substring of `turn_text.lower()`. No semantic / fuzzy / token-level matching. Rationale: simplest predictable behavior; user can always quote a more specific phrase if substring is too loose. Edge cases: (a) hint matches multiple turns → apply Detection's standard "multiple decision-points" path scoped to hint-matching turns only; (b) hint is whitespace-only after strip → treat as empty, fall through to bare `/brief` behavior per Arguments table; (c) hint contains regex metacharacters (`.` `*` etc.) → treated as literal, not regex.

### Phase 2 — Draft Brief construction

Assemble the standard 6-field Brief from the resolved decision-point. Record source-turn pointers per field for the 原文映射 audit trail (which conversation turn each field was extracted from).

**Phase-3 補入 annotation** (canonicalized v0.1.3 from 2026-05-09 fresh-session Test 2): when Phase 3's Completeness check adds content not in the original conversation, the 原文映射 entry annotates the source. Two forms:

- **Entirely new** (Phase 3 created a field that had no upstream source): `← Phase 3 完整性审查补入（原文未列）` instead of a turn pointer.
- **Augmented** (Phase 3 added a caveat / consideration to a field that DID have an upstream source): hybrid form `← 第 K 条回复："[引用片段]" + Phase 3 完整性审查补入（追加考量）` — preserves both upstream attribution and the augmentation marker, lets the user see exactly what the upstream said vs what Phase 3 added.

Trust calibration: lets the user distinguish upstream-conversation content from self-review augmentation, and within augmentation, distinguish "Phase 3 created this from nothing" vs "Phase 3 layered on top of upstream". Apply equally to other 6 fields (背景 / 等级 / 核心权衡 / 选项 / 建议 / 请决定) when Phase 3 augments them. The underlying mechanism that produces this annotation is named at §Phase 3 splice mechanism (canonicalized v0.1.5).

The Draft uses the Decision Brief format from `~/.claude/CLAUDE.md` § Workflow, but with the relaxed word cap defined in §Word Cap below.

### Phase 3 — Multi-pass self-review (inline-replicated from `/rus --N`)

> **Source-of-truth note**: This phase inlines the `/rus.md@v1.4.0` protocol. If `/rus.md` is updated upstream, this section may drift — drift between this pin and the canonical file is detected by `audit-cross-file.py` Dim 10 (version-pin vs canonical comparison). Any divergence reported by users → `/rus.md` is canonical; reconcile here.

#### N selection

- Default `--N` = 3.
- `--1` / `--2` permitted; on L4 stakes, hard-upgrade per below.
- `--4` / `--5` permitted (more rigorous, slower).

#### L4 escalation (hard override)

**Trigger**: the decision under review touches any L4-protected scope per `~/.claude/CLAUDE.md` § Workflow ladder definition (e.g., `~/.claude/settings.json`, `~/.claude/CLAUDE.md`, `rules/*`, `commands/*`, agents, hook scripts, MEMORY.md, submission-ready manuscripts, R2+ revisions, etc.).

**Action**: hard-upgrade any `--N` where N < 3 → `--3`. Rationale: L4's defining property per CLAUDE.md ladder is "3 passes minimum"; any user override below 3 violates the ladder regardless of source value.

**Output annotation** (must appear in final output): `L4 决策已自动升级为 3-pass 审查（原 --N → --3）`

**Detection mechanism**: L4 classification uses Claude's existing knowledge of the verification ladder, loaded automatically via CLAUDE.md § Workflow at session start. No file access needed — `allowed-tools: ""` is sufficient.

#### Per-pass protocol

Each pass begins with this counterfactual self-deception prompt (internal, not output):

> "This is Pass {k}/{N}. Pretend you have never seen Pass 1..{k-1}. Re-read the Draft Brief from scratch, ignore prior findings, run angle rotation + three-dimension check + 五问 mantra (if applicable per trigger conditions) + negative-assertion scope check (if applicable per trigger conditions) again. Do not reference prior conclusions; do not intentionally agree or disagree with them."

Each pass independently decides whether conditional triggers fire based on its own fresh read of the Brief — do not carry forward Pass (k-1)'s trigger-firing state into Pass k.

**Independence is approximated, not enforced**: passes share Claude's context (prior passes are visible despite the "pretend unseen" instruction); effectiveness degrades with higher N. For genuine context isolation, see §Escalation (`---qc --loop --sub`).

#### Angle rotation (always-on, single-pass input lens)

Walk the Draft Brief from three perspectives, letting each surface different weak spots:

- **用户视角** (user): Does this Brief actually let the user decide painlessly? Are options exhaustive? Is the recommendation explicit?
- **敌方评审视角** (adversarial reviewer): What's the strongest argument against the recommended option? Is the 核心权衡 a strawman? Is the 等级 calibrated correctly?
- **未来自己视角** (future self): If the user re-reads this Brief in six months without conversation context, what claims would sound over-confident or under-supported? Is it standalone-comprehensible?

Merge findings from all three perspectives into the three-dimension check below. Perspectives are audit *lenses*, not separate output sections.

#### Three-dimension check

1. **Correctness** — Are all facts, numbers, logic, and reasoning in the Brief actually right? Are the option utilities/disutilities correctly attributed?
2. **Completeness** — Did the Brief miss important caveats, edge cases, alternatives, or considerations the user should know? Are there options not listed?
3. **Confidence calibration** — Did anything in the Brief state more certainty than warranted? Are claims hedged appropriately?

#### Phase 3 splice mechanism (canonicalized v0.1.5 from 2026-05-09 fresh-session Tests 4(1)/4(2)/5/6; position swapped v0.1.6 to follow Three-dimension check before Correctness conditionals)

When Phase 3's Three-dimension check finds an *actionable* gap (missing option, unstated escalation path, conflated risk), Phase 3 may directly modify the relevant Brief field rather than only flagging in 审查摘要. Two sub-mechanisms observed:

- **新增内容**: a missing 选项 (do-nothing / mixed-strategy) added to 🎯; a missing follow-up question added to ❓ 请决定.
- **修正现有内容**: 等级 字段 conditional escalation path 精确化 (e.g., "L2，升 L3" → "L2，downstream submission 升 L4 per CLAUDE.md submission-ready manuscripts").

All splice modifications MUST be annotated per §Phase 2 §Phase-3 補入 annotation rule (Entirely new vs Augmented forms). Splice is an extension of the implicit "Phase 3 augments fields" right since v0.1.0 — v0.1.5 names and bounds it.

**Detection-scoped boundary** (Test 6 confirmed): splice fires only when Detection Stages 1-3 have already identified ≥1 decision-point. On zero-decision context (Degradation row 1), splice does NOT fire — the Degradation string emits verbatim. Prevents synthesis-prone failures where review fabricates decision-points from non-decision conversation.

**Layer B suppression caveat** (Test 5 observed): when splice introduces a "best-of-all-worlds" synthesized option (e.g., D = mixed strategy combining A/B/C), all subsequent passes typically agree on it → Layer B converges and 自审分歧 omits. This is by-design (painless decision goal) but Layer B convergence does NOT necessarily indicate that original options A/B/C had no substantive disagreement. Substantive trade-offs between original options should still surface in ⚖️ 核心权衡, not be absorbed silently into the synthesized option.

**L4 hard-override / splice timing orthogonality** (clarification, v0.1.6): L4 hard-override (§L4 escalation, raises N from <3 to 3) fires once at Phase 3 entry — *before* any pass runs, setting pass count for the cycle. Splice fires *within* each pass on field modification when Three-dimension check finds an actionable gap. Two orthogonal axes (pass count vs field content) — both may fire on the same Brief without interaction; L4-upgraded pass count does not affect splice's per-pass behavior, and splice does not affect the L4-upgraded N. Annotation outputs (§Phase 2 §Phase-3 補入 + §Output Template L4 annotation) are independent and may co-emit.

#### Factual-assertion hard-gate (Correctness conditional)

**Trigger**: the Draft Brief contains a factual assertion of any of these types:
- PMID/DOI/citation claim
- Product / feature / config-key attribution ("this comes from X", "feature Y is provided by Z")
- Historical/empirical claim ("X happened in year Y", "study Z found W")
- Negative assertion ("X is not Y", "X does not exist", "feature F was never shipped")

**Run the five-question mantra** (operationalizes CLAUDE.md § Workflow factual-attribution hard gate):
1. **候选** (candidates): What alternative answers exist besides the one claimed?
2. **权威** (authority): What is the first-party canonical source — Anthropic docs / PubMed / DOI / WHO ATC / target tool's official docs?
3. **便宜** (cheap check): What is the lowest-cost verification available right now (a single grep, a WebFetch, a single doc page)?
4. **独立** (independence): Is my verification path independent of the claim's own source?
5. **置信** (confidence): After the check, what is my calibrated confidence — and am I hedging appropriately?

If any of the five lacks a clean answer → **hedge the claim** in the Brief, do not assert confidently. If unverifiable cheaply → flag in Correctness.

#### Negative-assertion scope-evidence check (Correctness conditional)

Fires when the Draft Brief contains a **negative assertion in confident tone** (no hedging words like "appears", "seems", "likely", "as far as I can tell"). Highest-risk combination per `ref_real_time_attribution_detection.md`:

- Was my search space complete? (grep empty ≠ doesn't exist; file missing ≠ feature absent)
- Did I distinguish absence-of-evidence from evidence-of-absence?
- Is there a broader scope (other directories, branches, versions) I didn't check?
- Am I confusing the current state with the permanent state?

If any scope concern is unresolved → downgrade to hedged wording.

#### Aggregation rules — Strategy A strict (no auto-majority-vote)

Two layers, applied independently across N passes.

**Layer A — Per-dimension verdict**:

| N-pass outcome | Output |
|---|---|
| All N OK | "D: N/N OK" |
| All N issue, lists identical | unified issue list |
| All N issue, lists differ | show each pass's list separately |
| Mixed (any OK + any issue, including 2-vs-1) | show every pass's finding verbatim, no vote |

**Layer B — Brief-level recommendation letter**:

| N-pass outcome | Output |
|---|---|
| All N pass agree on letter | use that letter; no 自审分歧 section |
| All N pass agree on letter but differ on rationale | use that letter + brief unified rationale |
| Letters diverge (any divergence at all) | use Draft Brief's original letter; emit 自审分歧 section with full per-pass rationale |
| 3 distinct letters in a 3-pass run | use Draft Brief's original letter; emit 自审分歧 + warning footer `⚠️ 三次审查完全分歧 — 建议运行 /meta-think 进行项目级审视` |

**Why no auto-majority-vote**: N "independent" passes aggregated as majority gives a false sense of objectivity. Divergence is the finding — surface it, let the user decide.

**Section emission criteria** (template at §Output Template):
- **自审分歧** section appears when **Layer B** (recommendation letter) has any divergence across passes — the table's `建议` column captures the divergence and `标记维度` column annotates which Layer A dimension flagged each pass.
- **审查摘要** section appears when **Layer A** (per-dimension) has any non-OK verdict, regardless of Layer B convergence.
- Both can co-exist (letters diverge AND dimensions flagged); both can be absent (all passes Pass + agree on letter).

### Phase 4 — Plain-language pass (inline-replicated from `/explain`)

> **Source-of-truth note**: This phase inlines the `/explain.md@v1.0.1` protocol. If `/explain.md` is updated upstream, this section may drift — drift between this pin and the canonical file is detected by `audit-cross-file.py` Dim 10 (version-pin vs canonical comparison).

#### Core principle — Translate, Don't Transform

- **No new factual claims** (no research / no extra sources / no online lookup)
- **No shift in stance** (confidence calibration matches the post-`/rus` Brief — hedged stays hedged)
- **No silent error correction** — Phase 3 already surfaced errors via 审查摘要; Phase 4 only translates language
- **No language translation** (Phase 4 does not itself flip the box's language mid-pipeline; the box language is set by the session from the start, per the §Language section near the top — English session → English box, Chinese → Chinese box)

#### Graduated depth across the 6 fields

- **Light gloss** (parenthetical only): 📍背景, ❓请决定
- **Inline gloss (always)**: 🎚️等级 — must include either a single L-tier letter OR a letter range (when options differ in stakes), AND a one-clause plain-language explanation. Examples:
  - Single tier (use when all options trigger the same downstream verification depth):
    - `L4（最高 stakes：影响所有未来会话或持久化状态 — 3 轮复核 + 子代理反向审；用于改 Claude 运行时行为的文件）`
    - `L3（高 stakes 但仍可修订 — 2 轮复核 + 子代理反向审；用于近终稿 / 终版分析流水线）`
    - `L2（中等 stakes — 3 轮复核；用于多文件代码、首稿章节、分析摘要）`
    - `L1（routine — 2 轮复核；用于单文件小改、单 citation 验证、临时脚本）`
  - Letter range (canonicalized v0.1.3 from 2026-05-09 fresh-session Test 2 — use when options span ≥1 tier; must enumerate per-option mapping inline to avoid ambiguity): `L0–L2（视选项不同：B 保持现状无代码改动 → L0；A 切到 data.table 通常涉及 5+ 文件 → L2 多文件 refactor；C 选择性混合视影响范围 L1–L2）`
- **Full treatment** (full plain-language rewrite): ⚖️核心权衡, 🎯选项, 💡建议

#### Style rules

- First use of a technical term: `matcher（针对某类操作的拦截规则）` — plain-language gloss in parentheses; subsequent uses keep the technical term.
- Analogies must be precise — avoid tautological translations like "hook 是钩子". Use: `hook = "每次执行某类动作时自动跑的一段小脚本，类似邮件过滤规则"`.
- Code / commands: keep the literal code or command verbatim and place its plain-language gloss immediately adjacent (interleaved, or right after the block), not in a separate distant paragraph — the reader sees code and meaning together (e.g., `` `/days A`（动作：执行建议选项） ``). (ported from `/explain.md` v1.0.1 Style rules)
- Each slot: 3–5 lines of dense content max. Do NOT inflate.

#### Post-rewrite fidelity check (internal, not output)

After plain-language rewriting of each field, verify:
- No factual claims added or removed (referent preservation)
- No L-tier renaming (L3 stays L3, never collapses to "中等风险")
- No recommendation letter substitution (Phase 4 cannot change the letter — Phase 3 owns that)
- No 等级 stakes type swap
- **No silent error correction** (ported from `/explain.md` v1.0.1 Phase 4 post-check): did I silently fix or rewrite an apparent error while translating, instead of leaving it for Phase 3's 审查摘要? If yes, revert — Phase 4 only translates; error surfacing belongs to Phase 3 (per §Core principle "No silent error correction"). Phase 4 may flag, never patch.
- **First-use term gloss self-check** (锚定 v0.1.1): re-scan 📍背景 / ⚖️核心权衡 / 🎯选项 / 💡建议 fields. For every technical term that appears for the first time in the Brief output (terms a non-specialist reader might not know — e.g., `session`, `matcher`, `hook`, `inline-replicate`, `audit dim`, etc.), verify it has a parenthetical gloss on first use per §Style rules. Missed glosses: append the gloss inline. **This check is mandatory because LLM execution drift on §Style rules is an observed v0.1.0 failure mode** (the 2026-05-08 verification fixture run surfaced it in the same response that was *delivering* a Brief — n=1 within that session, but the failure pattern is intrinsic to the LLM honoring conditional textual rules without explicit checkpoints). Do not skip even when the term feels common.

If a gloss fails the check, **revert that field** to original wording with a parenthetical-only gloss for the most jargon-heavy term.

## Output Template

```
[L4 annotation, prepended above the box only when Phase 3 hard-upgraded --N: `L4 决策已自动升级为 3-pass 审查（原 --N → --3）`]

**🔴 决策简报（增强版）** ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

**📍 背景**：[1-2 句 + 技术术语首次出现附白话括注]

**🎚️ 等级**：L?（[本级别对应的 stakes/可逆性 + 后续 QC 深度，一句话白话]）

**⚖️ 核心权衡**：[白话展开的核心取舍，类比/日常语言替代专业术语]

**🎯 选项**：
    A. [名称] — [一句话利弊，术语已替换为白话]
    B. [名称] — [一句话利弊，术语已替换为白话]

**💡 建议**：[字母]，因为 [白话理由]

**❓ 请决定**：[具体问题，白话措辞]

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

### 原文映射
- 📍 背景 ← 第 K 条回复："[引用片段]"
- ⚖️ 核心权衡 ← 第 M 条回复："[引用片段]"
- 🎯 选项 A ← 第 N 条回复："[引用片段]"
- 🎯 选项 B ← 第 P 条回复："[引用片段]" + Phase 3 完整性审查补入（追加考量）   ← v0.1.3 hybrid 例：原文有此选项，Phase 3 追加考量
- 🎯 选项 C ← Phase 3 完整性审查补入（原文未列）   ← v0.1.3 例：原文未提此选项，由完整性审查补入
- ...

### 自审分歧（仅当 /rus 多 pass 检测到分歧时出现）
| Pass | 建议 | 理由 | 标记维度 |
|---|---|---|---|
| 1 | A | [一句话] | — |
| 2 | B | [一句话] | Completeness |
| 3 | A | [一句话] | — |

三次独立审查未完全一致，最终建议供参考；请综合分歧自行判断。

### 审查摘要（仅当审查发现实质问题时出现）
- **正确性**：[OK / 问题描述 — 若多 pass 维度判定分歧，展开为：Pass 1 [OK / 描述] / Pass 2 [OK / 描述] / Pass 3 [OK / 描述]]
- **完整性**：[同上]
- **置信校准**：[同上]

> 决定后可用 `/days [字母 1]`（[一句话动作]）或 `/days [字母 2]`（[一句话动作]）。

[footer note: the line above is the **default** form (per-option enumeration for ≤3 options) per §Footer enumeration rule below; for ≥4 options fall back to bare `/days [选项字母]` form (per-option enumeration becomes verbose noise above 3); for binary decisions (approve/reject) replace per the Binary decision footer rule below; the L4 annotation at the top is emitted only when Phase 3 hard-upgraded --N — all three overrides are state-dependent, see rules immediately after this template.]
```

Sections 原文映射 / 自审分歧 / 审查摘要 are conditional — empty cases collapsed to keep output lean.

**Binary decision footer**: when the decision is binary (approve/reject) and the Brief omits 选项 listing per CLAUDE.md spec, replace the trailing `/days` line with: `> 决定后告知决定结果即可（无字母选项可传给 /days）`.

**Footer enumeration rule** (canonicalized v0.1.3 from 2026-05-09 fresh-session Test 2; **promoted to template default in v0.1.4** from 2026-05-09 fresh-session Test 3 emit-bias — LLMs continued rendering the bare `/days [选项字母]` placeholder despite the rule text being unambiguous, because the §Output Template anchor still showed the bare form; visual default and rule are now aligned): the §Output Template line uses the per-option enumerated form **by default** for ≤3 options:

```
> 决定后可用 `/days [字母 1]`（[一句话动作]）或 `/days [字母 2]`（[一句话动作]）。
```

Each action description should distill "what happens if user picks this" in approximately ≤8 Chinese chars OR ≤5 English words (Chinese chars ~1.5–2× more dense per token than English words; treat as soft target, not hard cap). **For ≥4 options, fall back to the bare-letter form** `/days [选项字母]` (per-option enumeration becomes verbose noise above 3). When recommendation is clear-cut and 1-2 options are non-competitive (clearly outweighed by trade-off analysis), the footer may list only the recommended + competitive options, omitting non-competitive ones — annotate the omission inline if useful (e.g., "（A 未列出 — 见 ⚖️ 核心权衡 中的取舍）") to retain transparency.

**L4 annotation**: when Phase 3 hard-upgraded `--N` to `--3`, prepend the output (above the Brief box) with the annotation `L4 决策已自动升级为 3-pass 审查（原 --N → --3）`.

## Word Cap

- **Standard**: ~500 units (vs Brief baseline ~200; 1 Chinese character ≈ 1 unit, 1 English word ≈ 1 unit)
- **Complex / divergence-laden**: ~700 units (vs Brief baseline ~350)

Component analysis: jargon glosses ~80–120, 等级 inline gloss ~20–30, 自审分歧 footnote ~60–100, plain-language expansion of 核心权衡 + 选项 ~100–140.

### Cap-overrun prioritization

When content + structure exceed cap, trim in this order — lowest priority first:

1. **审查摘要** — collapse to a single line if all dimensions OK; omit entirely if no findings.
2. **自审分歧** — replace the per-pass table with a single-sentence summary inline; users wanting the full table re-run `/rus --3` (already in Escalation paths). No "moves to bottom" — the template has no separate footnote section, so suppress the table entirely under cap pressure.
3. **plain-language expansion of 选项 utility/disutility** — keep names + one-clause utility, drop secondary nuance.
4. **原文映射** — drop quoted snippets, keep only "字段 ← 第 K 条" pointers.
5. **The *added* plain-language expansion of 核心权衡** — last to trim (load-bearing for "painless decision"). Original 核心权衡 field content stays per item 7; only the additional explanatory expansion may be cut back.
6. **等级 inline gloss** — never trim (stakes mapping is highest-info-density per unit).
7. **Brief box itself** (背景/等级/核心权衡/选项/建议/请决定) — never trim; if cap still exceeded, output anyway and tag `[degraded: cap exceeded]` at footer.

## Degradation Table

| Failure | Behavior |
|---|---|
| No decision-point in context | `当前上下文中未检测到需要决策的内容。请用 /brief "<具体问题>" 显式指定。` |
| Multiple decision-points | Candidate list `(a) X / (b) Y / (c) Z` + ask user to specify or use `/brief -N` |
| Context compacted | Construct from remaining; 原文映射 notes incompleteness with `[partial: 原回复已压缩]` |
| L4 stakes + `--N` where N < 3 | Auto-upgrade to `--3` with annotation `L4 决策已自动升级为 3-pass 审查（原 --N → --3）` |
| 3 passes diverge on recommendation letter | Use Draft Brief's original; expand 自审分歧 with full per-pass rationale; warn `⚠️ 三次审查完全分歧 — 建议运行 /meta-think 进行项目级审视` |
| Target already `/brief`-enhanced (re-invoke) | Detect `决策简报（增强版）` label; output: `检测到目标已是 /brief 增强版输出。要审查它请用 /rus --3；要做项目级重审用 /meta-think。` |
| Binary decision (approve/reject) | Collapse 选项 listing per CLAUDE.md spec; keep 等级; still gloss 核心权衡 + 建议; rewrite footer to `决定后告知决定结果即可（无字母选项可传给 /days）` |
| Topic hint matches nothing | `未在近期上下文中找到与 "[hint]" 相关的决策点。请确认话题描述。` |
| `-N` out of range (only M < N decision-points exist) | Refuse: `上下文中只检测到 M 个决策点，无法定位 -N。请用更小的 N 或裸 /brief。` (v0.1.0 conservative; see top-of-file TODO for v0.2.0) |
| `-0` (zero index, semantically meaningless) | Refuse: `-N 必须为正整数；裸 /brief 等价于最近的决策点。` |
| Malformed `--N` (`--0` / `--6+` / `--abc`) | Print Arguments table, refuse |
| Word cap exceeded after all trim attempts | Output anyway, tag `[degraded: cap exceeded]` at footer |

## Escalation Paths

- Want quality review of the Brief without language transformation → `/rus --3`
- Want necessity audit of the recommended option → `/necess --3`
- Want strategic re-frame of whether the decision itself is right → `/meta-think`
- Want execution after deciding → `/days [字母]`
- Want truly-isolated review (3-pass divergence persistent, or self-review bias is the dominant concern) → `---qc --loop --sub`

## Version

`v0.1.7 (2026-06-01)` — TODO cleanup + /explain drift reconciliation (user /brief --5 → /days A): removed stale TODO #1 (its mitigation shipped as audit-cross-file.py Dim 10, 2026-05-08); ported /explain v1.0.1's 2 additions into Phase 4 + bumped inline pin v1.0.0 → v1.0.1; repointed 2 orphaned TODO references to Dim 10; /rus pin unchanged @v1.4.0; TODO #2/#3 kept. See top-of-file version comment for details.

`v0.1.6 (2026-05-09)` — surgical follow-up to v0.1.5 subagent counterfactual review: Q3b position swap (splice subsection moved to follow Three-dimension check, before Correctness conditionals) + (A) L4 hard-override / splice timing orthogonality explicit note (two orthogonal axes, co-emit-safe). No new spec rules; both fixes are clarifications of v0.1.5 mechanism. See top-of-file version comment for details.

`v0.1.5 (2026-05-09)` — Tests 4(1)/4(2)/5/6 fresh-session canonicalize Phase 3 splice mechanism (n=3 sub-mechanism observation across 🎯/❓/🎚️ fields + n=1 detection-scoped boundary confirmed by Test 6 + concept-level Layer B suppression caveat from Test 5). New §Phase 3 splice mechanism subsection names the previously-implicit field-modification right, scopes it to detection-found decision-points only, and notes that splice-synthesized superior options can suppress letter-level divergence. See top-of-file version comment for details.

`v0.1.4 (2026-05-09)` — Test 3 fresh-session emit-bias fix: Footer enumeration rule (added in v0.1.3) was rule-text-only; LLM continued rendering bare `/days [选项字母]` placeholder because the §Output Template visual anchor was unchanged. v0.1.4 promotes enumerated form to template default; ≥4 options fallback documented inline. See top-of-file version comment for details.

`v0.1.3 (2026-05-09)` — Test 2 fresh-session canonicalizes 3 spec improvements: 🎚️等级 letter-range form, per-option `/days` footer enumeration (≤3 options), 原文映射 Phase-3 補入 transparency annotation. See top-of-file version comment for details.

`v0.1.2 (2026-05-08)` — same-day patch canonicalizing candidate-list output (lettered-prefix + `-N → (letter)` mapping + N≥3 `/meta-think` extension). See top-of-file version comment for details.

`v0.1.1 (2026-05-08)` — patch bump from desk-walk fixture verification: hint-match algorithm anchored, Phase 4 first-use term gloss self-check added, fixture Test 1 caveat documented. See top-of-file version comment for details.

`v0.1.0 (2026-05-08)` — initial release. Detection heuristic is novel; promote to v1.0.0 after 1-2 week real-world testing per the existing `/days` v0.1.0 precedent. v1.0.0 promotion requires all top-of-file TODOs resolved.
