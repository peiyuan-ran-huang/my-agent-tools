---
name: qc
description: "Use when the user invokes /qc for a structured five-dimensional review of code, plans, documents, data, advice, or skills/prompts — by any of the three entry points the body defines: /qc as the first token of the message, direct invocation of this skill with args, or a /qc instruction embedded in prose. Do not activate on natural-language check/review/audit carrying no /qc token, or on /qc inside code fences or quotes."
---
<!-- version: 3.12.8 (2026-11-27) — patch: the necessity gate in § When to Propose holds a `REFINE — defer until <trigger>` verdict for the user instead of acting on it. History: CHANGELOG.md -->
<!-- Older version history: header comments moved VERBATIM to CHANGELOG.md § "SKILL.md header-comment archive" (2026-08-02); per-version entries remain in CHANGELOG.md as before. -->

# QC: Deep Review

## Trigger

This skill is reached through **three first-class entry points**. All three resolve target / criteria / flags through the *same* Parameter Parsing grammar (below) — only how the invocation arrives differs. The sentinel form (a) is the original; (b) and (c) are pure-increment additions (v2.0.0) that do not change (a)'s semantics or the flag set.

**(a) Sentinel `/qc` — first token of the user message** (original form; semantics unchanged):
Activate ONLY when `/qc` (case-insensitive) appears as the **first token** of the user message. Tokenization ignores leading whitespace and blank lines before the sentinel. Ignore `/qc` occurring inside code fences, blockquotes, quotes, or inline examples. Do NOT activate on natural language: check / review / verify / inspect / audit / 检查 / 审阅 / 复核 / 审计 or similar. If the user clearly wants QC but uses no sentinel **and** did not invoke the skill directly, do nothing — they may use `/qc` to invoke.

**(b) Skill-tool args — the skill is invoked directly** (the dominant real path: in the retention-window usage snapshot, ~420 Skill-tool invocations vs 0 raw first-token sentinels — (b)+(c) together are ~100% of real activations). The args string carries the **same grammar as the text after `/qc`**, but WITHOUT the `/qc` prefix (activation is already done by the tool call). Parse args identically: first non-flag semantic unit = target, the rest = additional criteria, `--`-prefixed known flags = flags (position-independent). Empty args → auto-detect (Parameter Parsing step 3).

**(c) Prose-embedded `/qc …`** — the user's message is natural-language prose containing an embedded `/qc <target> <flags>` instruction that is NOT the first token: parse the embedded sentinel-and-args by the same grammar, then **echo the parsed result** (resolved target / criteria / flags) before executing, so a mis-parse is catchable. This does NOT relax (a)'s no-natural-language guard — a bare "please review X" with no `/qc` token is still not a trigger; only an explicit embedded `/qc` is.

You now assume the role of **strict reviewer**. Conduct a thorough, meticulous, comprehensive, in-depth, and critical examination of the specified target.

## Parameter Parsing

1. Read the args (the text after `/qc` for entry (a)/(c), or the Skill-tool args string for entry (b) — same grammar): the first non-flag semantic unit is the review target (single word, quoted phrase, or file path); the rest are additional criteria. Flag tokens (`--` prefix matching known flags below) are excluded from target/criteria regardless of position. **An unrecognized `--`-prefixed token is never the target**: it is excluded from target resolution **and from the criteria span alike, regardless of position**, and reported as `[unknown flag ignored: --X]`, so resolution continues to the next semantic unit. (Excluding it from criteria too is what keeps this rule self-consistent: the criteria span is defined as everything *after* the target, so a token appearing *before* the target — the `/qc --typo file.md` case — could not have been retained in it anyway.) Without this rule a mistyped flag becomes the *first non-flag semantic unit* and is silently adopted as the review target — `/qc --typo file.md` would review the string `--typo` and never open `file.md`, a wrong-target review that reads as a successful one. When the unrecognized token is a **near-miss of a known flag** (differs by one or two characters — `--sonet`, `--gtp`, `--sb`), do **not** take the ignore path: prompt for clarification, because silently dropping the intended flag changes the review regime (a dropped `--sub` removes the counterfactual gate outright, and the user would have no signal that the gate never ran). **Long criteria**: the criteria span is everything from after the target token to end-of-args (interspersed flags removed); it may be long (median ~408 chars in usage) — pass the full span to the review, never truncate.
   - **Quoting**: paths with spaces MUST use double quotes (e.g., `/qc "my project/analysis.R"`). Single quotes and backslash-escaped spaces are not supported; unquoted path-like tokens with spaces → ask user to re-invoke with quotes. Empty quoted string → falls through to auto-detect step 3.
   - `--loop`/`--循环` [N]: activate **Loop Mode** (the drain-confirm machine, v3.0.0). **N is a level selector, not a round count** — its former meaning (required consecutive qualifying rounds) is retired; the numeral is retained only so existing invocation shapes keep selecting the same ladder level (`ref_verification_depth_ladder.md`): with `--sub`, `--loop 2` selects the **L3 shape** (single-arm panel), and bare `--loop` / `--loop 3` — or any N ≥ 3 (N ≥ 4 has no stricter shape to select; map to L4 and note the mapping in the report) — the **L4 shape** (two-arm panel); `--loop 1` with `--sub` → user error, prompt for clarification (a single-qualifying-round request has no v3 shape to map to); without `--sub`, N has no effect (L1≡L2 — one inline shape; document the equivalence, do not invent a difference). Token consumption unchanged: the immediately-following token is consumed as N ONLY if it is a positive integer; otherwise (non-numeric) it re-enters the token stream. Explicit non-positive integer literals (`--loop 0`, `--loop -1`, etc.) → treat as user error, prompt for clarification rather than silent fallthrough. Ambiguous result → prompt user.
   - `--sub`/`--子代理`: activate **Subagent Counterfactual Mode** (see below).
   - `--lite`/`--省流`: activate the **efficiency preset (Lite Mode)** — token-economical. Its two levers (defer-Minors, skip-Evolution) and their conditionality are defined once in § Loop Mode → **Lite Mode (efficiency preset)**; this entry does not restate them (single-definition-point convergence; the former subagent→sonnet and once-at-exit levers are retired in v3.0.0 — see that section's retirement note).
   - `--sonnet` / `--haiku` / `--gpt`: **Panel-Arm Modifiers** (v3.0.0 — no effect without `--sub`). `--sonnet`/`--haiku` = a **panel-arm cost tier** (省流-only per the ladder's Verifier-model dial): the confirmation panel's arms run that Claude model instead of their default family — **the Opus gate is never touched** (red line). `--gpt` = **add one extra GPT arm** to the panel (breadth augmentation: L3 shape → 2 arms, L4 shape → 3 arms; the added arm is GPT-family and **`--gpt` therefore implies the GPT arm family** — with or without an explicit `--hybrid`, the base arms are GPT — so it never combines with a Claude cost tier). Position-independent. **Validation order**: if `--sub` is absent, these are inert → emit `[model-override ignored: no --sub]` and proceed (multiplicity not checked — moot). If `--sub` is present, enforce **at most one** member of the modifier set `{--sonnet, --haiku, --gpt}` (`--sonnet --gpt` etc. → user error, prompt for clarification — a Claude cost tier contradicts the GPT extra arm). `--hybrid` is a **family selector, not a member of that set**: `--hybrid --gpt` is legal and canonical (the explicit spelling of the 3-arm L4 / 2-arm L3 breadth shape — § Degradation's circuit-break names it as the 3-arm case; `--sub --gpt` alone is its equivalent, since `--gpt` implies the family), while `--hybrid` with a Claude cost tier (`--hybrid --sonnet`) IS a user error — family contradiction, prompt for clarification. Model names are proper nouns — English only, no Chinese aliases (this governs model *names*; the flags `--hybrid`/`--混合`, like `--loop`/`--循环`, legitimately carry Chinese aliases).
   - `--hybrid` / `--混合`: **GPT panel arms** (v3.0.0) — needs `--sub`; sets the confirmation panel's arm family to **GPT** (cross-model, offloaded to Codex capacity), while the **Opus gate always follows** (the quality lock is structural, not scheduled). It is the intended **L3/L4 default**, carried by the ladder's L3/L4 definition lines (a convention default, not a code default — a bare `--sub` with no `--hybrid` runs the **pure-Opus dual track**: the panel role is a single Opus review before the Opus gate, the C4-evidenced legacy `--sub` shape). Mechanically it requires `--sub`, composes with `--gpt` (which already implies it), and contradicts the Claude cost tiers (`--hybrid --sonnet`/`--haiku` → user error, per the Validation order above); it selects an arm *family*, never a single model (attestation still records exact per-arm models). Without `--sub` → inert, emit `[model-override ignored: no --sub]` and proceed.
   - `--ds`: **DeepSeek panel arm** (v3.5.0) — needs `--sub` **and** `--loop`. Adds ONE extra DeepSeek arm (DeepSeek Harness headless, `deepseek-flash` at effort `max`, pinned by `~/.claude/dsh-verify/`) to whatever panel the other flags select: bare `--sub` → Opus arm + DS arm; `--hybrid`/`--gpt` → the GPT arms + DS arm; `--sonnet`/`--haiku` → that tier's arms + DS arm. It is **not** a member of the at-most-one modifier set and **not** a family selector, so it composes with every flag above; the Opus gate is untouched. **Validation**: without `--sub` → inert, emit `[model-override ignored: no --sub]` and proceed. **`--sub --ds` without `--loop` → user error, prompt for clarification**: a non-loop DS dispatch would be a single external check with no Opus gate, and the user ruled on 2026-09-24 that this is refused outright rather than warned about (stricter than `--gpt`'s preserved single-dispatch surface). The DS arm sends the packet to the DeepSeek API, so an out-of-class target prompts before dispatch (§ DeepSeek Cross-Model Dispatch → egress gate). `--ds` is **not** an autonomous-ratchet move: § Exit protocols' three-move enumeration is closed, and adding a model family changes the panel's composition, which needs the user's instruction. Separately from this flag, the bare-`--sub` Opus panel arm falls back to a DS arm when its dispatch fails (§ Degradation → Opus-panel-arm DS fallback).
   - `--resume`: **resume an interrupted loop** from its on-disk state file (§ Loop State Persistence & Resume; the procedure itself is in `references/loop-resume.md`, § Load map). Implies Loop Mode. Target, level, and the full flag regime are restored from the state-file header, so a bare `/qc --resume` needs no target argument; any explicit target/flags given alongside `--resume` **override** the restored values and MUST each be announced in the resume confirmation block. No resumable state file found → error (see candidate discovery). `--resume` combined with a fresh (non-interrupted) invocation intent is a user error — it never starts a new loop.
   - `--loop`, `--sub`, `--lite`, and the panel-arm flags (`--sonnet`/`--haiku`/`--gpt`/`--hybrid`/`--ds`) are independent switches and combine without conflict — **"combine" means one flag from each family, and never relaxes the at-most-one rule *within* the modifier set `{--sonnet, --haiku, --gpt}` or `--hybrid`'s family-contradiction rule** (both stated above and govern; `--sub --sonnet --gpt` and `--sub --hybrid --sonnet` are user errors, while `--sub --hybrid --gpt` is a legal — indeed canonical — combination); a panel-arm flag requires `--sub` to have any effect. `--resume` combines with any of them, where they act as explicit overrides of the restored regime (its flag-regime restore naturally covers the `--hybrid` flag itself; the per-arm tally's cross-session restore is specified in § Round-Effectiveness Logging → loop-state).
2. Target mapping: 代码/code → Code | 方案/plan → Plan | 文档/doc → Document | 数据/data → Data | 建议/advice → Advice | skill/prompt/技能/提示词 → Skill/Prompt | diff/changeset/directory/目录 → Code overlay (blast-radius scope = diff/directory); for mixed content → select the primary type based on the user's question focus or content proportion; overlay checks from secondary types
3. No arguments → auto-detect in this priority order:
   1. A review target named in the user's current message — a file path, or an explicitly-named output/artifact (e.g. "the plan above", "that script"). This is the entry-(b)/(c) branch: args empty but the invoking prose points at a target → use it.
   2. Most recent substantive assistant output — must satisfy BOTH: (a) size: code block ≥3 lines, numbered plan ≥5 items, or prose ≥5 lines (excludes tables, data dumps, single-line answers); (b) type: classifiable as code/plan/document/data/advice/skill/prompt (excludes tool-status, errors). If uncertain, skip.
   3. Most recently edited or read file in the session
   4. Fallback: prompt user
4. If target content is not in context but a file path or recently edited file exists → Read it first (segment oversized files, prioritising core logic). Read failure (persisting per the Tool Priority § Read-target degradation trigger — consecutive, not first-time) → apply its `ctx_execute cat` / `Bash cat` fallback; if that also fails, report in Coverage and fall back to in-context content if available (`[degraded: context fallback]`), else prompt user to verify path.

## Load map (progressive disclosure, v3.4.0)

This file is the core of the skill. Two mode files hold the mechanics that only some invocations need, two procedure files (v3.10.0) hold the dispatch procedures that only some dispatches need, and one resume file (v3.11.0) holds the resume procedure that only `--resume` needs. Their text was moved there verbatim, so every `§` reference in this skill still resolves: the heading stays where it was, here for a mode-file section and in `references/subagent-spec.md` for a procedure section, with a one-line pointer, and the body lives in the file named in that pointer. The resume procedure was a paragraph, not a section, so its pointer line stands where the paragraph stood, in `references/loop-mode.md` § Loop State Persistence & Resume.

| Flag in force | Read in full | Holds |
|---|---|---|
| `--loop` or `--resume` | `references/loop-mode.md` | § Exit protocols (D4), § Per-round output skeleton (D5), § Loop State Persistence & Resume, § Round-Effectiveness Logging |
| `--sub` | `references/sub-mode.md` | § Model Resolution, § Dispatch Logic, § Confirmation Layer, § Subagent Specification, § GPT Cross-Model Dispatch, § DeepSeek Cross-Model Dispatch, § Degradation, § Output Format Change |

- A flag is **in force** when it is on the invocation, when `--resume` restores it from the state-file header, or when a mid-loop flag change adds it, whether instructed or an autonomous ratchet.
- A plain `/qc` with neither flag in force reads neither file.
- **Reading is mandatory, not advisory.** Read the whole file before the first round that runs under the flag: round 1 for a flag on the invocation, the first resumed round for a restored one, and the round a mid-loop change takes effect for an added one. If the file cannot be read, stop and say so. Never reconstruct its rules from memory or from the pointer lines here.
- **Read to the end-of-file line.** Each mode file ends with a line of the form `<!-- END OF qc references/<file>: … -->`. `loop-mode.md` is larger than one Read window, so read it in consecutive offset/limit segments until that line appears. A run that has not seen the line has not read the file, whatever its first window showed.
- Both files are part of this skill's specification. A rule written in them binds exactly as if it were written in this file.
- **After a compaction, re-read before the next qc step.** When the conversation is compacted during a run (a summary stands in for earlier turns), Claude Code re-attaches at most the first 5,000 tokens of this skill, within a combined 25,000 that can drop older skills entirely (`code.claude.com/docs/en/skills`); this file is longer than that, and the files this map names are not re-attached at all. So before the next qc step, the rest of the current round included (adjudicating a verdict that has already returned, applying its fixes, or writing an exit), `Read` this `SKILL.md` in full and every file this map requires for the flags in force, each to its end-of-file line where it has one. If the compaction drops this skill entirely, this bullet is not in context either, and nothing in this file can reach that case.
- **Procedure files (v3.10.0).** `references/gpt-procedure.md` holds § GPT Cross-Model Dispatch Procedure and § qc-only: panel-phase discrimination & GPT-failure fallback; `references/ds-procedure.md` holds § DeepSeek Cross-Model Dispatch Procedure. Their text was moved there verbatim from `references/subagent-spec.md`, which keeps each heading with a pointer line. They are read for a dispatch, not for a flag alone: read `gpt-procedure.md` in full before any GPT or DeepSeek dispatch is built, whether GPT arms are in force from the invocation, are restored by `--resume` or come into force through a mid-loop flag change (this rule licenses no flag change), the run is a non-loop `--sub --gpt`, `--ds` is in force, or the bare-`--sub` Opus panel arm falls back to a DeepSeek arm; read `ds-procedure.md` in full as well under `--ds` or that fallback. If a procedure file cannot be read, the dispatch it serves fails and degrades per `references/sub-mode.md` § Degradation. Never reconstruct a procedure from memory or from a pointer line. A rule written in either file binds exactly as if it were written in this file.
- **End-of-file lines beyond the mode files.** `references/subagent-spec.md` and the two procedure files also end with a line of the form `<!-- END OF qc references/<file>: … -->`. Read `subagent-spec.md` to that line whenever `--sub` is in force, and each procedure file to its line whenever the rule above requires it, in consecutive offset/limit segments where a file exceeds one Read window. A run that has not seen the line has not read the file.
- **Resume file (v3.11.0).** `references/loop-resume.md` holds the resume procedure of § Loop State Persistence & Resume, moved there verbatim from `references/loop-mode.md`, which keeps a pointer line where it stood. It is read for `--resume` and for nothing else: under `--resume`, read it in full, to its end-of-file line (`<!-- END OF qc references/loop-resume.md: … -->`), before acting on the state file, that is, before its step 1, with `references/loop-mode.md` read in full before it, since the procedure relies on that file's state-file layout and exit protocols; a run without `--resume` does not read it. If it cannot be read, stop and say so. Never reconstruct the procedure from memory or from the pointer line. A rule written in it binds exactly as if it were written in this file.

## Loop Mode (activated by `--loop [N]` / `--循环 [N]`)

When `--loop` is present, run the **drain-confirm machine** (v3.0.0): a **drain** phase of inline review→fix rounds, then a **confirmation layer** whose shape is **flag-selected** — the L1/L2 vs L3/L4 names below are the ladder-level SHAPES the flag regime picks (§ Parameter Parsing: no `--sub` → the L1/L2 inline clean-landing; `--sub` + the N selector → the L3/L4 panel + Opus gate), and a row's stated `level` label may lawfully differ from its shape's ladder name. A **round** is one complete review→fix cycle, whoever the reviewer is — a drain self-review, the panel round, the gate round, a re-lock or a delta round each count 1. Hard stop at total rounds ≥ 15 (backstop red line; worst normal path = drain 8 + panel 1 + gate 1 + re-lock 1 + delta 1 = 12). If the cap is hit while unconverged, report: `[Loop cap reached: X/15 rounds completed. Final rating: [rating]. Unresolved findings remain — see last round above.]`

1. **Drain**: run the standard QC review on the target; fix ALL non-WNF findings within the round (Critical → Major → Minor; **under `--lite`: Critical/Major only** — Minors are deferred, not fixed; see Lite Mode below). Repeat. **Drain exits on the first round whose full-coverage review finds zero Critical/Major** — one clean review suffices; NO consecutive requirement (same-session self-reviews are correlated, so repetition adds no independent signal — independence is the confirmation layer's job). The materiality gate applies throughout (notes never block; the non-gating `note` class is defined at § Output Format → Severity definitions). **Drain sub-cap: 8 rounds** — hitting it means the target itself is churning (an RC6 signal, not a verification problem): pause per Exit protocols (`paused`, cause recorded as `drain-overrun`), never grind on. Recurrence: if the same finding (same dimension + location) reappears after a prior-round fix, note in history as `M(recur)`; after 3 recurrences, pause and prompt user per WNF Path 2.
2. **Confirmation — L1/L2 (no dispatch)**: the exit review must itself be **clean-landed**: performed on the from-disk state and applying **zero fixes**. A drain-exit round that fixed anything (Minors included) defers exit — the next round re-reads from disk and re-reviews full-coverage; the first round with zero Critical/Major **and zero fixes applied** is the exit round (`npass`). L1≡L2 in this machine by design — the ladder levels differ in what they apply to, not in loop shape; do not invent a structural difference.
3. **Confirmation — L3/L4 (`--sub`)**: after drain exits, run the **panel round** (parallel independent arms, aggregation, adjudication, batch fix), then the **Opus gate round** — full mechanics and the gate outcome table in § Subagent Counterfactual Mode → Confirmation Layer. Outcomes: gate clean → exit (`npass`); C/M → batch fix → ONE full re-lock round — re-lock clean → exit, re-lock re-erupts C/M → `paused`, re-lock finds Minor-only → the Minor-only handling next (fix → delta; the one legal `relock,delta` chain, and the worst-normal-path shape); Minor-only → fix → ONE delta re-verify round, delta finds C/M → `paused`, delta finds Minor → record as WNF `deferred-after-bounded-verify` (WNF gating rule Path 4) and the exit stands.
4. Each round header: `🔄 Round X/15 | Phase: <drain|panel|gate|relock|delta> | History: [P, M, m, P, ...]` (P=Pass, C=Critical, M=Major, m=Minor; decorators: `(recur)` = finding recurred after prior-round fix; `(N WNF)` = N won't-fix items; `(N C-WNF)` = N Critical won't-fix items; `P(N def-m)` = a lite round that deferred N Minor findings; a round's rating may be retroactively replaced in history after a panel/gate reopen — per the Post-Dispatch Logic `update_round_history` step, `references/subagent-spec.md` § Post-Dispatch Logic). The former `Passes: Y/N` counter field is **retired** with the npass machine (v3.0.0); the legacy `P(prop-close)` decorator survives only in historical rows. **Under `--lite`**: append ` | lite` to the header.  <!-- emoji is part of this template's format spec; overrides default no-emoji rule -->
5. Target is resolved once at invocation; subsequent rounds re-review the same target — files: re-read from disk; in-context content: review the latest corrected version Claude output. Re-read failure → degrade per Parameter Parsing step 4 (which routes through the Tool Priority `cat` fallback before giving up) (`[degraded: context fallback]`); 2 consecutive failures of that full chain (Read *and* `cat` both fail on two successive rounds) → terminate with `[Loop terminated: target unreadable since round X]`. If target was auto-detected, confirm with user before entering the loop; if rejected, prompt for explicit target (step 3.4). Non-loop `/qc` with auto-detected target proceeds without confirmation by design — a single-round review is cheap to re-run, while loop mode's multi-round commitment on the wrong target is expensive.
6. Calibration files (examples.md, pitfalls.md): loaded once at loop start (= once per session — a `--resume` continuation re-reads them, see § Loop State Persistence & Resume). **Read path** — pitfalls.md exceeds a single Read window (~65–90k tokens, estimator-dependent — several × the cap), so "load it" must be executed deliberately. **All levels (v2.9.0)** → the always-read set (`[all]` / `[protocol]` / untagged entries) + target-type-relevant entries via tag-token **substring** Grep (tag combos vary in order across entries — match individual tokens like `code`, never whole-combo literals like `[code+skill]`). **When `--loop` or `--sub` is active, additionally Grep the cross-cutting process tokens** — `subagent`, `loop-mode`, `verdict-semantics`, `process` — whose entries govern the loop/dispatch machinery rather than any target type and are otherwise unreachable now that the full read is retired (v2.9.0 review: 26 entries, incl. all three `subagent/*` duties, were unloadable at exactly the levels that need them). Grep **locates** matching lines but omits long-line content in its display (`[Omitted long matching line]` — see the pitfalls Grep-truncation entry), and pitfalls entries routinely exceed that cap: **retrieve** the selected entries via targeted Read of the located lines or a scripted line print — never treat Grep's display as the entry content. Segmented full Read of pitfalls.md (sequential token-cap-adaptive windows — 9 measured at v2.2.0 ship; dense mid-file lines cap near ~14 lines/window; verify the final window reaches EOF) is NO LONGER mandated at any level — the former L3/L4 full-read mandate cost ~65–90k tokens at loop start and was a leading cause of context-death terminations (2026-08-01 diagnosis, C:/tmp/qc_diag_20260801/FINAL-DIAGNOSIS.md §1.6); run it only on explicit user request. examples.md fits in one Read. Historical `#N` cross-references: entry-body sites are dual-tracked IN PLACE as 「标题」（旧 #N）(hedged 中/中高 where the map so rated; via-comment sites carry 〔=「标题」〕 annotations; 4 sites carry 〔unresolved，候选见 id-map §6〕 and stay unresolved — 宁缺勿猜), so body refs self-parse by the adjacent title with no lookup. `pitfalls-id-map.md` is a FROZEN appendix: consult it only for EXTERNAL historical refs (changelog / memory files) and for its live §9 new-ID registry; if the map is needed but missing or unreadable, degrade to title-keyword Grep over pitfalls.md (`[degraded: id-map unavailable]`). NEVER resolve any `#N` by line-jump or ordinal arithmetic (two legacy ID eras make both unreliable) — a rare bare un-annotated `#N` in live text resolves by title-keyword Grep, never by arithmetic. Evolution Protocol fires on **loop exit round only** (skipped entirely when `--lite` is active — see Evolution Protocol).
7. **State persistence**: at loop entry create the loop-state file; at each round's end append one self-contained snapshot block (written LAST, after every other disk write of that round); at the terminal exit apply the cleanup rule. Full mechanics: § Loop State Persistence & Resume.

### Lite Mode (efficiency preset) — activated by `--lite` / `--省流`

This is the **single definition point** for all `--lite` behavior — Parameter Parsing and § Output Format Change cross-reference here rather than restating it. `--lite` is a token-economical preset, orthogonal to the drain-confirm machine.

**Two levers** (v3.0.0 — each applies only when `--lite` is active):
1. **Defer Minors** → Minor findings are reported and left unfixed, collected as `Deferred (lite)` in the final Summary. In drain: a zero-C/M round with only deferred Minors applies no fixes, so it is clean-landed as-is and L1/L2 exit stands immediately. At the gate: a Minor-only gate verdict goes **straight to `Deferred (lite)`** — no fix, no delta re-verify round (the delta round exists to re-verify fixes; lite applies none). A reopened **Critical/Major**, by contrast, follows the normal gate outcome table unchanged. *Fires whenever `--loop` is present.*
2. **Skip Evolution** → the Evolution Protocol (and its `/necess --5` gate) is skipped; emit `Evolution check: skipped (lite mode)`. *Always under lite.*

**Retired levers** (v3.0.0): the former lever 1 (subagent → Sonnet) is retired — panel arms follow their own resolution (`--hybrid` GPT default / explicit `--sonnet`/`--haiku` cost tier), and the Opus gate is never cheapened, lite or not; the former lever 3 (once-at-exit dispatch) is subsumed — the machine dispatches once per confirmation stage by design (panel once + gate once), so there is nothing left to skip.

Lite does NOT change `--loop [N]`, the round cap (15), the drain sub-cap (8), Blast Radius Scan, the five-dimension main review, per-round disk re-read, WNF semantics, panel/gate dispatch, or depth checkpoints.

In loop mode, "review only" is suspended: Claude fixes findings between rounds. Pause the loop if a fix needs user input or if tool failure blocks application (e.g., Write unavailable). Pauses (including WNF paths) follow normal session timeout; the loop does not auto-resume.

### Exit protocols (D4)

→ Moved verbatim to `references/loop-mode.md` (same heading). See § Load map.

### Per-round output skeleton (weak-model floor, D5)

→ Moved verbatim to `references/loop-mode.md` (same heading). See § Load map.

### Loop State Persistence & Resume (`--resume`)

→ Moved verbatim to `references/loop-mode.md` (same heading). See § Load map.


## Subagent Counterfactual Mode (activated by `--sub` / `--子代理`)

When `--sub` is present, the counterfactual test (see meta-calibration principle in Key Principles) is delegated to a physically isolated subagent instead of running inline. This provides genuine context isolation — the subagent has never seen the generation or review process, eliminating self-review bias. In loop mode (v3.0.0), dispatch belongs exclusively to the **confirmation layer**: **drain rounds NEVER dispatch** — their counterfactual runs inline (designed behavior, not a degradation; same-session churn is drain's job, independence is the confirmation layer's). Once drain exits, the machine dispatches the **panel round** (independent parallel arms) and then the **Opus gate round**, plus at most one re-lock and at most one delta round per confirmation cycle — see § Confirmation Layer below. A non-loop single `/qc --sub` dispatches once: a single isolated Opus review, any rating (the legacy shape; an explicit `--sonnet`/`--haiku`/`--gpt` re-families that one dispatch — § Model Resolution → Non-loop single dispatch).

### Model Resolution

→ Moved verbatim to `references/sub-mode.md` (same heading). See § Load map.

### Dispatch Logic

→ Moved verbatim to `references/sub-mode.md` (same heading). See § Load map.

### Confirmation Layer (L3/L4: panel → gate, v3.0.0)

→ Moved verbatim to `references/sub-mode.md` (same heading). See § Load map.

### Subagent Specification

→ Moved verbatim to `references/sub-mode.md` (same heading). See § Load map.

### GPT Cross-Model Dispatch (GPT panel arms — the `--hybrid` family default, plus the `--gpt` extra arm)

→ Moved verbatim to `references/sub-mode.md` (same heading). See § Load map.

### DeepSeek Cross-Model Dispatch (the `--ds` extra arm, and the bare-`--sub` Opus arm's fallback — v3.5.0)

→ Written in `references/sub-mode.md` (same heading). See § Load map.

### Degradation

→ Moved verbatim to `references/sub-mode.md` (same heading). See § Load map.

### Output Format Change

→ Moved verbatim to `references/sub-mode.md` (same heading). See § Load map.


## Blast Radius Scan (file modifications only)

When the review target includes file modifications (including `directory`/`目录` targets, which are treated as multi-file change sets), perform this pre-scan before the five dimensions:

1. Identify the change set: if a diff/changeset is available, use it; otherwise list session-modified files **relevant to the review target** (not the entire session indiscriminately)
2. **Declare scan boundary explicitly** in the report (see template below): state which files are in scope and which directories were searched
3. For each changed file, search for other files that reference it — use Grep for the filename/path; check import/require/source statements; search index files (MEMORY.md, CLAUDE.md, AGENTS.md, README.md, package manifests, repo-local instruction files) for references. Scope: current working directory; also `~/.claude/` if config files are involved. This scan does not automatically reach fixed paths outside the workspace; for known external dependencies, encode them as pitfalls entries.
4. For each reference found, assess whether it is a substantive dependency (not just a passing mention) and whether it needs updating
5. Feed findings into the Completeness dimension below
6. For config files (`.bashrc`, `settings.json`, `mcp.json`, `MEMORY.md`, `rules/*`, `scripts/*`), also verify against any workspace instruction file that defines linked-update rules (e.g., `CLAUDE.md`, `AGENTS.md`, repo-local policy files) if present
7. **Version-bump consistency scan** (fires when target file contains a version marker — `<!-- version: X.Y.Z -->`, `**Version**: vX.Y.Z`, `"version": "X.Y.Z"`, or similar conventional patterns): Grep the old version string across the repo-level anchor files (README.md, CHANGELOG.md, MEMORY.md, AGENTS.md, package manifests, plugin-details.md) and `~/.claude/` if this is a skill/plugin config. Report all stale matches as Completeness findings. Scope note: this is **value-consistency dependency** (different axis from step 3's reference dependency); run both.

**Boundary rule**: If the user provides only a file path (e.g., `/qc file.R`) without a diff/changeset and no session modifications exist for that file, treat it as a **standalone content review** — skip blast radius. Only perform blast radius when (a) a diff/changeset is explicitly provided, (b) the file was modified in the current session, or (c) the user explicitly asks to review modification impact.

Skip this step **only** when the review target is entirely standalone content with no file dependencies (this includes the file-path-only scenario described in the boundary rule above, as well as freestanding advice, unsaved document drafts, or plans not tied to existing files).

If Grep fails during blast radius scanning, first apply the Tool Priority § Blast-radius-Grep fallback (`Bash grep` via `ctx_execute`); only if that also fails, report `[degraded: no blast radius]` in the Blast Radius output line and note the limitation in Coverage.

## Review Framework (Five Dimensions)

Examine each dimension and render a verdict:

| Dimension | Core Question |
|-----------|---------------|
| Correctness | Facts accurate? Logic sound? No hallucinations or fabrications? |
| Completeness | All key points covered? Edge cases considered? † |
| Optimality | Is this the best approach? Any simpler or more efficient alternatives? |
| Consistency | Aligned with context / reference text / existing code / user requirements? No self-contradictions? Doc/code contract drift (documented return values, function signatures, schema fields silently mismatched in implementation) routes here, not Completeness. |
| Standards | Compliant with relevant standards? (academic conventions / coding style / security rules) |

> **Routing rule (Consistency vs Completeness)**: any mismatch between **documented behaviour** (docstring, type hint, comment, frontmatter, README claim) and **implemented behaviour** routes to **Consistency**, NOT Completeness. Completeness is reserved for *unaddressed edge cases* where no documentation exists (e.g., NA handling, empty input, NULL paths). Worked example: a docstring promises `$n` (sample size) but the return list omits it → **Consistency Minor** (default; escalate to Major only on demonstrated downstream failure).

> † For file modifications, Completeness includes blast radius — see **Blast Radius Scan** above.

### Target-Specific Overlays

- **Code**: +Security vulnerabilities +Performance +Error handling +Readability +Dependency reasonableness +Test coverage
- **Plan**: +Feasibility (technical / resource / timeline achievability) +Potential risks (list top 3; label each Probability High/Med/Low × Impact High/Med/Low) +Mitigation strategies (1–2 sentences per risk) +Missing steps (list critical omissions) +Resource estimates (personnel / time / tools; quantify)
- **Document**: +Citation authenticity +Fact-checking +Academic standards (STROBE / CONSORT, etc.) +Numerical consistency
- **Data**: +Variable definitions +Missing-value handling +Sample size +Data source hierarchy +Unit / dimensional consistency +Data type reasonableness
- **Advice**: +Does it address the actual question? +Any better alternatives? +Potential side effects or negative consequences +Applicable boundaries and prerequisites
- **Memory/Rules/Config** (high-freq, L4-heavy — apply when the target is a memory file, `rules/*`, `settings.json`, `mcp.json`, `CLAUDE.md`/`AGENTS.md`, or similar runtime/state config; layered on top of the primary type): +Linked-update completeness (every cross-referencing file updated — pairs with Blast Radius Scan) +MEMORY.md pointer consistency (pointer ↔ file existence/name) +three-check rule compliance (sync related sections within the file / update MEMORY.md if it references this config / update dependent files) +version-bump consistency +authorization-scope correctness (L-level matches the edit's blast radius)
- **Handoff/Prompt** (cross-session artifacts — apply when the target is a handoff doc or a continuation/`/prompt` artifact): +Breakpoint completeness (state recoverable without the prior session's context) +Next-step actionability +Critical values/paths/IDs/decisions preserved verbatim (a lossy summary must not drop them) +No dangling references to session-only context
- **Skill/Prompt**: +Trigger/activation boundary clarity +Parameter parsing edge cases (spaces, quotes, empty input) +Consistency between instruction text and examples +Token cost awareness (mandatory pre-reads, growing reference files) +Portability assumptions (which runtime features are required?) +Degradation path coverage (does the skill define behavior when tools are unavailable or context is insufficient? — missing → Major) +Self-review bias risk (does the same agent both generate and review output without isolation? — Minor, design limitation) +Runtime vs development material boundary (are files clearly marked as runtime-loaded vs development-only reference? — Minor, cognitive burden) +LLM audit anti-patterns (on-demand reference: `references/llm-audit-antipatterns.md` §A 7 runtime patterns / §B 3 completeness principles / §C 4 LLM-as-auditor meta patterns — consult when the Skill/Prompt target is itself an LLM-facing prompt or audit harness; not a mandatory checklist)
- **Figure/Table** (low-frequency — apply when the target is a publication figure, table, or its generating code / caption): load the Figure/Table overlay from `references/overlays.md`.
- **Translation** (low-frequency — apply when the target is a translation or bilingual rendering): load the Translation overlay from `references/overlays.md`.
- **Commit/PR text** (low-frequency — apply when the target is a commit message, PR/issue body, or release notes): load the Commit/PR text overlay from `references/overlays.md`.
- **Faithful-transcription/wiki-page** (low-frequency — apply when the target is a verbatim transcription or a wiki/knowledge-base page): load the Faithful-transcription/wiki-page overlay from `references/overlays.md`.

> **Low-frequency overlays are externalized to `references/overlays.md`** (v2.3.0): the four overlays immediately above (Figure/Table, Translation, Commit/PR text, Faithful-transcription/wiki-page) recur rarely, so their `+Check` items live in that file and are **loaded on demand** — read it (small, one Read window) only when the resolved Target Type matches one of the four, then apply the matching overlay's checks on top of the base five dimensions. Do NOT pre-load it for the six base types (Code/Plan/Document/Data/Advice/Skill/Prompt) or the two high-frequency inline overlays (Memory/Rules/Config, Handoff/Prompt), which recur constantly and stay inline. **Degradation**: if `references/overlays.md` cannot be read (missing / unreadable), emit `[degraded: overlays unavailable]` and review with the base five dimensions only — the same coverage these types received before v2.3.0, so this is not a regression.

## Output Format

> **Severity definitions (v2.9.0 materiality gate)**: Critical = factually wrong, dangerous, or fundamentally broken; Major = significant functional gap or risk, with a concrete failure scenario; Minor = small but real defect with an **observable consequence** (edge case, genuine inaccuracy, small gap); **note (non-gating)** = wording/style/hedging/formatting preference with NO observable consequence — recorded in the report's **`### Notes (non-gating)`** section (template below) and counted in the round-log `notes` field, NOT fixed in-loop (fix only on user request, or when already editing that line for a gating finding), never rates the round, never enters the WNF register. **Materiality test**: every Critical/Major/Minor finding MUST state its concrete consequence scenario — what observable difference occurs if it is left unfixed; a finding that cannot state one is a note. **Zero findings is a legitimate, common outcome for a clean target.**
>
> **Overall Rating Rule**: any Critical finding → Critical; no Critical but any Major → Major; all Minor only → Minor; notes only, or no findings → Pass

**Report brevity (D1)**: Default reports to **compact form** — single-line Pass summary, expand only when Critical/Major findings need evidence. Evidence field: `file:line` OR one-line quote (not both). Counterfactual: 1-2 sentences with one concrete area reference (no multi-paragraph rationale). Verbose expansion is reserved for (a) Critical/Major findings, (b) depth checkpoint rounds, (c) explicit user request for detail.

Use the following template:

```
## QC Review Report

**Review Target**: [auto-detected / user-specified]
**Target Type**: [Code / Plan / Document / Data / Advice / Skill/Prompt]
**Additional Criteria**: [user-specified content; omit this line if none]
**Coverage**: [Full | Partial — state which sections/files reviewed and which were skipped, with reason]
**Blast Radius**: [N/A — standalone content | Scope: [boundary declaration]; scanned X files; Y stale references found]
**Pitfalls Check**: [N/A — no pitfalls file | checked X entries; Y matched context; Z triggered findings]

### Findings

[Expand only dimensions with issues; label each Critical / Major / Minor]

#### [Dimension] — [Critical / Major / Minor]
- **Evidence**: [direct quote / file:line / code snippet / "absent: expected X in Y but not found" / "Grep returned 0 results for pattern X"]
- **Issue**: description
- **Suggested fix**: recommendation

[Merge all OK dimensions into one line]
✓ Correctness / Completeness / …: No issues

### Notes (non-gating)

[Optional, v2.9.0. The note class per § Output Format → Severity definitions: wording/style/hedging/formatting observations with no observable consequence. One line each: `- [dim] loc: observation`. These do NOT rate the round, do NOT gate the machine (a drain exit or a gate verdict ignores them), are NOT fixed in-loop, and never enter the WNF register. Their count feeds the round-log `notes` field. Omit this section entirely when there are none — an omitted section and a zero count mean the same thing.]

### Open Questions

[Optional. List items where evidence is ambiguous or context insufficient to confirm/deny. Each item states what would resolve it. Omit this section entirely if there are no uncertain items.]

- **Question**: [description of the ambiguity]
- **Would resolve if**: [what information or check would settle it]

### Summary
- **Overall Rating**: [Critical / Major / Minor / Pass]
- **Counterfactual**: [Confirmed — [cite the specific area re-examined and why it holds up] | Reopened — [area re-examined, finding added above]]
- **Exit basis** *(loop exits only; omit for single-round `/qc`)*: what this exit establishes and what it does not — required by § Exit protocols (D4) path 1.
- **Level correction** *(only when `events` carries a flag-change with `origin: "autonomous"`; omit otherwise — including for an `instructed` one, and for a pre-v3.2.0 event with no `origin`, which reads `instructed`)*: say plainly that the level was misjudged at invocation — the flags the run started with, the flags it **finished under**, and **every** autonomous flag-change in `events` order with the round each took effect. Enumerating them all is required rather than optional (v3.2.1): § Exit protocols permits more than one ratchet in a run — adding `--sub` in one round and raising N in another is lawful — so a bullet naming only the first change, or only the net start-to-finish transition, would state a trajectory the run did not follow. Where a move 2 was taken and the panel nonetheless landed degraded or on the 0-arms Opus substitute, say so here too; it is never reported as added breadth. Required by § Exit protocols (D4), single-direction ratchet. The condition reads the recorded `origin`, not the session's memory of who asked, so it survives a `--resume`.
- Overall assessment (1–2 sentences)
- Improvement checklist (if any)
- Evolution check: [no new patterns discovered | see Evolution Proposal below]
```

## Tool Priority

When multiple tool options exist for a QC operation, use the preferred tool first and degrade per the table below. Degradation triggers are **consecutive failures** (not first-time errors). Transient failures do not trigger fallback. **Exception — the GPT cross-model row degrades on the FIRST failure**: its own § Degradation chain says "fails for any reason" and specifies no retry budget, and a retry would re-incur cross-model dispatch cost; where this preamble and that chain differ, the chain governs the GPT row. **The DeepSeek row takes the same first-failure exception** (v3.5.0), for the same reason: a retry re-sends the packet to an external API, and § DeepSeek Cross-Model Dispatch specifies no retry budget.

| Operation | Preferred tool | Degradation trigger | Fallback path |
|-----------|----------------|---------------------|---------------|
| Read target | Read | Read returns error 2 consecutive times | `ctx_execute cat` or `Bash cat` |
| Subagent dispatch (panel arm / non-loop single) | Agent (`general-purpose`, model per § Model Resolution) | First dispatch yields missing/invalid `verdict_temp.json` (Meta-3) → no retry | inline counterfactual + `[degraded: subagent JSON invalid]` tag. **Gate-role dispatches (gate/re-lock/delta/substitute) are NOT this row**: retry ONCE, then `paused` — § Degradation gate-role carve-out |
| GPT cross-model dispatch (GPT panel arm — `--hybrid` family / `--gpt` extra arm) | Codex CLI (`codex exec --profile verify`, verification-profile model — `~/.codex/verify.config.toml`) | `codex` absent / non-zero exit / attestation gate fails (a carrier unusable, or attested non-GPT) / verdict invalid | **Panel-arm degradation ladder**: surviving arm(s) continue + Coverage Partial; 0 arms usable → ONE **Opus substitute** + `[degraded: gpt check failed → opus]` (optionally preceded by `[model unconfirmed]` / `[model drift: …]` / `[degraded: subagent JSON invalid]` cause tags); a failed substitute is a gate-role dispatch — retry once, then `paused` (§ Degradation gate-role carve-out); without `--loop`, the run reports the failure and ends (`references/gpt-procedure.md`) |
| DeepSeek cross-model dispatch (the `--ds` extra arm / the bare-`--sub` Opus arm's DS fallback) | `~/.claude/scripts/dsh_verify.py` (prepare → background `dsh` → attest) | `dsh` or the overlay absent / `DS_ATTEST` not `ok` / verdict invalid — first failure, no retry | the arm is dead with `[ds dead: <reason>]`: a sibling survives → Coverage Partial; a dead DS fallback → `[degraded: inline fallback]`; never a gate-role path (§ DeepSeek Cross-Model Dispatch) |
| Blast radius Grep | Grep | Grep 2 consecutive failures | `Bash grep` via `ctx_execute` sandbox |
| Anchor re-verify (pre-edit) | Grep (content mode, exact keyword) | Grep 2 consecutive failures | `Bash grep` via `ctx_execute` sandbox |
| Checkpoint report | Inline generation | Exceeds token budget | Compact wrap + `[degraded: checkpoint abbreviated]` tag |

## Key Principles

- **Output calibration**: Before writing the report, read `examples.md` (format/severity calibration) and `pitfalls.md` (user-specified check items) from this skill's directory (`~/.claude/skills/qc/`). For each pitfall entry, first assess whether its trigger tag (if present) matches the current review target type and context; only apply matching entries. In the Pitfalls Check output line, report: checked X entries; Y matched context; Z triggered findings. Scan tags/headings first and read only matching sections in full. If either file is unavailable or empty, proceed without it.
- **Pitfalls tag matching rules**: `[tag1/tag2]` — `/` means OR; an entry applies if ANY listed tag matches the current context. No tag = always applicable (same as `[all]`). Matching is contextual (AI judges applicability), not a literal string comparison against the target type name. Suggested tags: `[all]`, `[code]`, `[academic]`, `[academic/statistics]`, `[file-modification]`, `[file-path]`, `[code/R/Python]`, `[skill/prompt]`. Keep tags within a single dimension (object type OR action context OR language); avoid mixing dimensions in one OR group.
- **Review only — no auto-fixes**: Output the review report only. Do not modify any content automatically. Fixes are the user's decision. (This principle is suspended when `--loop` is active — see **Loop Mode** above.)
- **Evidence-led, not suspicion-led**: Every finding in the Findings section must have concrete evidence (direct quote, file:line, code snippet, or explicit absence citation). Uncertain items without sufficient evidence → place in the **Open Questions** section instead. Goal: zero missed real issues — but suspicions without evidence are questions, not findings.
- That is a **third** cause of a zero-hit citation, beyond the pair the harness already discriminates by backup chain (never existed → fabricated; present when cited, later deleted → self-invalidated): the proposition is present **under different wording**, which neither the backup chain nor any re-run of the same literal probe can ever surface, because a literal probe is the wrong instrument for a semantic question and returns a clean, confident, wrong answer rather than an error. The remedy is to search for the **proposition** — two or three content words from the claim, grepped separately, and the surrounding lines read — before any verdict is written; mandatory where the accusation is headed for an append-only or widely-restated carrier, as this one was, since a false fabrication finding costs far more to retract than a hedge costs to write.
- **Deliberately NOT claimed, and this is the load-bearing limit**: nothing here closes `Panel-6`, or any panel that ran before qc v3.3.7. Those are outside the panel roster by construction; the gap records **stay open and are re-classified rather than deleted** — 「回溯不可闭、前瞻已防」 — and any later write-up calling them 「已闭」 or 「已抹平」 is false.
- **Reference project-level academic rules**: If academic workflow rules (e.g., citation verification, numerical reporting standards) are present in the current context, prioritise them.
- **Language**: this spec's structure and rules are written in English; incident quotes carried in pitfalls/examples keep their **original** language (evidence fidelity — do not translate them); the runtime QC report language **follows the session language**.
- **Additional criteria take priority**: User-specified additional criteria are checked first, on top of the five-dimensional framework.
- **Never skip Blast Radius Scan**: For any review involving file modifications, MUST perform the Blast Radius Scan before the five dimensions. When in doubt about whether it applies, perform it — false negatives are costlier than false positives.
- **Reviewer-prompt integrity (no pre-judging)**: When you construct any dispatched review prompt — the `--sub` subagent's `## Additional Context`, or any reviewer/judge you brief elsewhere — never tell it to ignore, downplay, or pre-rate a finding ("don't flag X", "Minor at most", "this was intentional"); suppressing findings or pre-setting severity defeats the isolation. Treat the generator's own rationale ("kept it simple", "YAGNI") as an **unverified claim**, never as evidence that lowers severity. (Adapted from superpowers v6 task-reviewer; complements **Adversarial re-framing** and the canonical template's Additional Context Constraint.)
- **Meta-calibration before finalizing**: Before writing the Summary section, re-read all findings and ask:
  1. Would I rate this the same severity if it appeared in isolation?
  2. Am I inflating because I found too few issues, or deflating because I found too many?
  3. **Counterfactual test** (mandatory for all ratings): Ask the question matching the current rating — for Pass/Minor: "If this exact target were submitted by a stranger for first-time review, would I still find no Critical or Major issues?"; for Major/Critical: "Am I understating severity — could this be Critical / is this truly Major?". If uncertain, pick the weakest area and re-examine it with adversarial intent before confirming. In Loop Mode rounds 2+, the reasoning must specifically address whether the fixes applied in the previous round are correct and complete.
     **Operational guidance for effective counterfactual execution**:
     - Start from the execution layer (scripts, configs) rather than documentation — docs get covered in normal QC; execution code is the trust blind spot.
     - Verify implementation assumptions — seeing a comment or label (e.g., `<!-- T050 -->`) does not mean the system enforces it; read the enforcement code to confirm.
     - Scan for namespace collisions — ID/key/variable uniqueness is the most common collision point in self-testing code.
     - Trace the root cause chain — after finding a bug, ask "why could this bug exist?" to identify missing guards, registries, or spec coverage.
  Adjust if needed.

## Failure Modes

- **Self-review confirmation bias**: counterfactual test degenerates to mechanical "Confirmed" without re-examination, especially under context pressure or many findings. *Mitigation*: counterfactual MUST articulate a specific alternative interpretation before confirming; flag all-confirmed rounds without substantive reasoning.
- **Loop convergence dependency on WNF protocol**: ambiguous user responses or disengagement from WNF prompts can stall the loop. *Mitigation*: 3-path WNF with explicit consent keywords; ambiguity counter escalates to Path 3 after 3 unclear responses; round cap (15) as hard stop.
- **Subagent context isolation loss**: template drift (rewording, missing sections, stale refs) silently degrades subagent review. *Mitigation*: copy the canonical template literally; verify template version matches SKILL.md.
- **WNF state loss under compaction**: WNF tracking state in conversation context can be lost during summarization, re-raising dismissed findings. *Mitigation*: anchor WNF state in findings file, not conversation alone; verify WNF register survives compaction.
- **Subagent temp file race**: target can change between temp write and subagent read; external processes can overwrite `qc_input_temp.md`. *Mitigation*: subagent cross-validates temp copy vs disk original (authoritative); session-unique `QC_SUB_DIR`; verify temp file timestamp before dispatch.
- **MCP tool name environment drift**: hardcoded MCP tool names silently fail after env changes. *Mitigation*: "tool not found" → degrade gracefully; log missing tool for user.
- **Drain-round no-shortcut degradation**: drain rounds — especially a would-be drain-exit round after a clean-looking history — silently degrade to copy-previous without fresh re-read, letting a hollow "full-coverage clean self-review" exit drain. Distinct from confirmation bias — affects the core five-dimension assessment, not the counterfactual. *Mitigation*: no-shortcut rule (re-read from disk, fresh verdicts, rotating counterfactual focus); copy-previous without evidence is a protocol violation; the gate's reopen rate is the drain-quality watch signal (ADR-0005 §6.1).
- **Depth checkpoint skipping under context pressure**: checkpoint rounds may produce compact format under context pressure, negating the anti-degradation purpose. *Mitigation*: checkpoints are mandatory regardless of context; cannot produce full report → flag `[degraded: checkpoint abbreviated]` in Coverage.
- **Adversarial re-framing fatigue**: "written by someone else" stance decays over many rounds as agent identifies with own fixes. Distinct from confirmation bias — affects the full review posture, not just the counterfactual. *Mitigation*: depth checkpoints at rounds 5/10/15 force fresh-eyes pass; round cap (15) limits cumulative fatigue.
- **Category dispatch coverage gap**: dispatch logic (pitfalls tag matching, overlay selection) may handle one category but silently skip others. *Mitigation*: assert dispatch coverage matches reference file categories before review; flag unrouted categories.

Version-specific history of the WNF-state-loss and temp-file-race bullets: `CHANGELOG.md` § SKILL.md Failure Modes historical-notes archive (maintenance only; not needed at run time).

## Round-Effectiveness Logging (token-economy instrumentation, v1.10.0; round-log schema v2 in v2.0.0)

→ Moved verbatim to `references/loop-mode.md` (same heading). See § Load map.


## Evolution Protocol

After completing the QC report (in Loop Mode: loop exit round only — see Loop Mode section; skipped on abnormal terminations such as target-unreadable, context-limit, or loop-cap-without-convergence exits where unresolved findings remain), self-reflect on whether the review surfaced knowledge worth preserving. This is a **post-review** step — never let it interfere with the review itself. **Skipped entirely when `--lite` is active** — emit `Evolution check: skipped (lite mode)` in place of the Evolution check line, and do not run the `/necess --5` gate.

### When to Propose

**Selectivity (D3) — default to silence**. Proposal bar requires BOTH:
(a) pattern is **not even loosely covered** by any existing pitfall/example/overlay — merely adjacent coverage disqualifies, AND
(b) pattern is likely to **recur** in future reviews (one-off quirks do not qualify).

(a) is satisfied by at least one of these concrete signals:
- Target type encountered with no matching overlay
- Pattern worth capturing not in pitfalls.md (and not a near-duplicate)
- Calibration gap not in examples.md (new anti-pattern / severity edge case)
- Domain knowledge applied that should be formalized

If BOTH (a)+(b) hold → append **Evolution Proposal** after Summary. Otherwise end with `Evolution check: no new patterns` — this is the **expected case**, not a failure.

**Necessity gate (mandatory)** — before presenting this proposal, apply the `/necess --5` review (5 passes of the 5-gate necessity filter, run in one shared context, so their independence is approximated, not enforced) to the draft, then act on necess's aggregated verdict: converged **KEEP** → present as-is; **REFINE** → present the revised version; but a `REFINE — defer until <trigger>` → do not act on it now; show it with its trigger to the user and let them decide; **RETRACT** → **suppress** the proposal (emit `Evolution check: proposal retracted by /necess --5` instead of the block); **mixed verdicts across passes, or REFINE versions whose wording differs** → surface necess's divergence report, or its side-by-side versions, to the user and let them decide (per necess Strategy A — no majority vote). Run the gate **once**; necess output is final — do not re-gate it. **Outcome tag (auditability)** — a surviving proposal (KEEP/REFINE) presented to the user must carry a one-line `necess --5: KEEP` / `necess --5: REFINE` tag in the Evolution Proposal block; a *missing* tag is the visible signal that the gate was skipped. (RETRACT already emits its suppress line above; mixed-verdict already surfaces the divergence report — neither needs an extra tag.)

### Proposal Format

Append this block to the report output:

```
### Evolution Proposal

> 🔄 **Proposed Evolution**  <!-- emoji is part of this template's format spec; overrides default no-emoji rule -->
>
> **Type**: pitfall | example | overlay-gap
> **Draft entry**:
> `- **Title** [tag1/tag2]: One-line description`
> **Rationale**: Why existing rules don't cover this.
> **Action**: "Add to pitfalls.md" / "Add to examples.md" / "Flag for SKILL.md review"
>
> *Approve / modify / reject?*
```

### Write Mechanics (on user approval)

- This applies to **pitfall** and **example** types only. For **overlay-gap** proposals, approval means flagging for a dedicated SKILL.md review session — no file write is performed.
- **pitfalls.md**: Append new entry after the last entry in the Entries section (match on `## Entries` prefix, ignoring any bilingual suffix)
- **examples.md**: Append after the last example block (before any trailing horizontal rule or EOF), following the existing format (section header with bilingual title, brief context, fenced code block with example report)
- Auto-include provenance comment: `<!-- via: evolution-proposal, YYYY-MM-DD -->`
- **ID allocation**: a new pitfalls.md entry claims the next ID in `pitfalls-id-map.md` § 分配登记 (max+1 from #301 — see that file's header rule) and carries `id: #N` inside its tail via-comment. Never derive an ID from the entry's line number or ordinal position (two legacy ID eras made those unreliable; the map owns resolution).
- **Cross-reference & title discipline**: body cross-references to other entries cite by TITLE (「标题」 form, optionally plus a registry ID) — never introduce a new bare `#N`. Historical numbers already in entries live in the dual form 「标题」（旧 #N）; keep both halves intact when editing near them. Entry titles are IMMUTABLE anchors: renaming one requires a same-day full sweep of every citing site (body dual-tracks, via annotations, id-map, changelog/memory refs) — prefer not renaming (meta-rule mirrored in the pitfalls.md header).
- Before writing, scan existing entries for semantic overlap; if found, warn user and suggest merging instead of adding
- If the Write/Edit tool fails after user approval, output the complete entry (with provenance comment) as a fenced code block in the conversation for manual insertion, and report the tool failure

### Constraints

- **Max 1 proposal per QC review** — for `--loop` all rounds share one proposal budget (if 2+ novel patterns surface, pick the highest-value one).
- Never auto-write to any file; always wait for user confirmation.
- Never propose changes to the 5 core dimensions or severity definitions.
- SKILL.md structural changes (new overlays, new dimensions) → flag only, defer to dedicated review session.
