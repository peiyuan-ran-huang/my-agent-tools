---
name: qc
description: Use when the user's message starts with ---qc to request a structured five-dimensional review of code, plans, documents, data, advice, or skills/prompts. Do not activate on natural-language check/review/audit, Unicode dash variants (—/–/——), or ---qc inside code fences or quotes.
---

<!-- version: 1.14.0 -->

# QC: Deep Review

## Trigger

Activate ONLY when `---qc` (case-insensitive) appears as the **first token** of the user message.
Tokenization ignores leading whitespace and blank lines before the sentinel. Unicode dash variants (em-dash `—`, en-dash `–`, Chinese full-width dashes `——` / `―`) do NOT match the ASCII `---` sentinel — they're literal text, not triggers.
Ignore `---qc` occurring inside code fences, blockquotes, quotes, or inline examples.
Do NOT activate on natural language: check / review / verify / inspect / audit / 检查 / 审阅 / 复核 / 审计 or similar.
If the user clearly wants QC but uses no sentinel, do nothing — they may use `---qc` to invoke.

You now assume the role of **strict reviewer**. Conduct a thorough, meticulous, comprehensive, in-depth, and critical examination of the specified target.

## Parameter Parsing

1. Read args after `---qc`: the first non-flag semantic unit is the review target (single word, quoted phrase, or file path); the rest are additional criteria. Flag tokens (`--` prefix matching known flags below) are excluded from target/criteria regardless of position.
   - **Quoting**: paths with spaces MUST use double quotes (e.g., `---qc "my project/analysis.R"`). Single quotes and backslash-escaped spaces are not supported; unquoted path-like tokens with spaces → ask user to re-invoke with quotes. Empty quoted string → falls through to auto-detect step 3.
   - `--loop`/`--循环` [N]: activate **Loop Mode**. N defaults to 3 (aligns with L2/L4 in `ref_verification_depth_ladder.md`; use `--loop 2` for L1/L3). The immediately-following token is consumed as N ONLY if it is a positive integer; otherwise (non-numeric) it re-enters the token stream. Explicit non-positive integer literals (`--loop 0`, `--loop -1`, etc.) → treat as user error, prompt for clarification rather than silent fallthrough. Ambiguous result → prompt user.
   - `--sub`/`--子代理`: activate **Subagent Counterfactual Mode** (see below).
   - `--lite`/`--省流`: activate **Lite Mode** (token-economical). Effects apply **only when active**: (1) the `--sub` counterfactual subagent model → **sonnet** (default opus; an explicit `--sonnet`/`--haiku`/`--gpt` override wins — see Model Resolution); (2) the loop exit criterion relaxes to "consecutive rounds with no Critical/Major" — Minor findings are reported but NOT fixed and do NOT block exit; (3) under `--loop --sub`, the subagent counterfactual dispatches only **once**, on the prospective exit round; (4) the Evolution Protocol (and its `/necess --3` gate) is skipped. Lite does NOT change `--loop [N]`, the round cap, Blast Radius Scan, the five-dimension main review, per-round disk re-read, WNF semantics, or depth checkpoints. Lever conditionality: the sonnet-model swap fires whenever `--sub` is present; the relaxed exit whenever `--loop` is present; the once-at-exit dispatch only when both `--loop` and `--sub` are present; skip-Evolution always under lite.
   - `--sonnet` / `--haiku` / `--gpt`: **Subagent Model Override** — set which model runs the `--sub` counterfactual (no effect without `--sub`). `--sonnet`/`--haiku` swap the isolated Claude subagent's model (default opus → that model); `--gpt` routes the counterfactual to a real GPT model via the Codex CLI — a genuine **cross-model** check, not an in-harness Claude (see Subagent Counterfactual Mode → Model Resolution + GPT Cross-Model Dispatch). Position-independent. **Overrides `--lite`'s implicit sonnet** (explicit > implicit; `--lite`'s other levers — relaxed exit, once-at-exit dispatch, skip-Evolution — still apply). **Validation order**: if `--sub` is absent, model-overrides are inert → emit `[model-override ignored: no --sub]` and proceed (counterfactual stays inline; multiplicity not checked — moot). If `--sub` is present, enforce **at most one** model-override (`--sonnet --gpt` etc. → user error, prompt for clarification). Model names are proper nouns — English only, no Chinese aliases.
   - `--loop`, `--sub`, `--lite`, and the model-override flags (`--sonnet`/`--haiku`/`--gpt`) are independent switches and combine without conflict; a model-override requires `--sub` to have any effect.
2. Target mapping: 代码/code → Code | 方案/plan → Plan | 文档/doc → Document | 数据/data → Data | 建议/advice → Advice | skill/prompt/技能/提示词 → Skill/Prompt | diff/changeset/directory/目录 → Code overlay (blast-radius scope = diff/directory); for mixed content → select the primary type based on the user's question focus or content proportion; overlay checks from secondary types
3. No arguments → auto-detect in this priority order:
   1. File path mentioned in the user's current message
   2. Most recent substantive assistant output — must satisfy BOTH: (a) size: code block ≥3 lines, numbered plan ≥5 items, or prose ≥5 lines (excludes tables, data dumps, single-line answers); (b) type: classifiable as code/plan/document/data/advice/skill/prompt (excludes tool-status, errors). If uncertain, skip.
   3. Most recently edited or read file in the session
   4. Fallback: prompt user
4. If target content is not in context but a file path or recently edited file exists → Read it first (segment oversized files, prioritising core logic). Read failure → report in Coverage; fall back to in-context content if available (`[degraded: context fallback]`), else prompt user to verify path.

## Loop Mode (activated by `--loop [N]` / `--循环 [N]`)

When `--loop` is present, execute a review-fix-review cycle:

1. Run standard QC review on the target.
2. **Pass** → increment consecutive pass counter (may be overridden by `--sub` subagent; see Subagent Counterfactual Mode). **Not Pass** → reset counter to 0, fix all non-WNF findings (Critical → Major → Minor; **under `--lite`: Critical/Major only** — Minors are deferred, not fixed; see Lite Mode exit below), then re-review. Recurrence: if the same finding (same dimension + location) reappears after a prior-round fix, note in history as `M(recur)`; after 3 recurrences, pause and prompt user per WNF Path 2.
3. Exit when consecutive passes ≥ N (default 3) or total rounds ≥ 15. If cap is hit while the latest rating is non-Pass (e.g., subagent reopened), report: `[Loop cap reached: X/15 rounds completed. Final rating: [rating]. Unresolved findings remain — see last round above.]`
4. Each round header: `🔄 Round X/15 | Passes: Y/N | History: [P, M, m, P, ...]` (P=Pass, C=Critical, M=Major, m=Minor; decorators: `(recur)` = finding recurred after prior-round fix; `(N WNF)` = N won't-fix items; `(N C-WNF)` = N Critical won't-fix items; `P(N def-m)` = a lite qualifying round that deferred N Minor findings; a round's rating may be retroactively replaced in history after subagent reopening per L107). **Under `--lite`**: append ` | lite` to the header; the `Passes: Y/N` field then reads as "consecutive no-Critical/Major rounds: Y/N" (the ` | lite` tag signals this reinterpretation — no separate counter field is added).  <!-- emoji is part of this template's format spec; overrides default no-emoji rule -->
5. Target is resolved once at invocation; subsequent rounds re-review the same target — files: re-read from disk; in-context content: review the latest corrected version Claude output. Re-read failure → degrade per Parameter Parsing step 4 (`[degraded: context fallback]`); 2 consecutive failures → terminate with `[Loop terminated: target unreadable since round X]`. If target was auto-detected, confirm with user before entering the loop; if rejected, prompt for explicit target (step 3.4). Non-loop `---qc` with auto-detected target proceeds without confirmation by design — a single-round review is cheap to re-run, while loop mode's multi-round commitment on the wrong target is expensive.
6. Calibration files (examples.md, pitfalls.md): read once at start. Evolution Protocol fires on **loop exit round only** (skipped entirely when `--lite` is active — see Evolution Protocol).

**Lite Mode exit (when `--lite` active)**: a round **qualifies** if it has no Critical/Major finding (rating Pass or Minor). Increment the consecutive counter on qualifying rounds; reset to 0 only when a Critical or Major appears. Between rounds, fix **Critical/Major only** — Minor findings are reported and left unfixed (collected as `Deferred (lite)` in the final Summary), and never reset the counter. Exit when consecutive qualifying rounds ≥ N (N from `--loop [N]`, default 3). WNF, round cap, and depth checkpoints are unchanged.

In loop mode, "review only" is suspended: Claude fixes findings between rounds. Pause the loop if a fix needs user input or if tool failure blocks application (e.g., Write unavailable). Pauses (including WNF paths) follow normal session timeout; the loop does not auto-resume.

**Fix-report brevity (D2)**: Between rounds, summarize each fix in ONE line: `- [dim] loc: what changed` (no re-explanation of why). Verbose multi-paragraph fix rationales → prohibited unless the fix was non-obvious AND triggered a WNF path, in which case include a **Why:** line limited to one sentence.

**WNF gating rule**: A finding may only be marked won't-fix (WNF) via one of these paths:
1. **User rejects fix**: user explicitly rejects Claude's fix (e.g., "don't change that", "这个别改") — must be directed at the specific fix, not general acknowledgment. Ambiguous responses → retry next round; after 3 consecutive ambiguous responses, escalate to Path 3 format (recorded as path:3).
2. **Recurrence**: finding recurs 3 times after fixes → prompt per Loop Mode step 2. User confirms WNF → mark WNF; user provides guidance → re-enter fix cycle.
3. **Infeasible fix**: Claude determines auto-fix is infeasible (constraint conflict, capability limit, disproportionate cost) → issue WNF proposal:
   `⚠️ WNF proposal: [finding ref] — [reason infeasible]`  <!-- emoji is part of this template's format spec; overrides default no-emoji rule -->
   and wait. **Consent keywords**: `WNF` / `skip` / `跳过` / `不修`. Unambiguous non-keyword expressions (e.g., "不用管了", "leave it") accepted but MUST record the user's exact words in the round report for audit. Ambiguous responses ("继续", "好", "OK") → re-prompt once; still unclear → pause loop with: "WNF consent unclear for [ref] — confirm with WNF/skip/跳过/不修 or provide fix guidance."

Path 1 counter (3 ambiguous) and Path 2 counter (3 recurrences) measure different things and are mutually exclusive (ambiguity means no fix was applied, so it cannot recur). Path 3 has the strictest consent because it originates from Claude's judgment, not user behavior. Claude MUST NOT silently mark findings as WNF based on inferred preferences — the "cannot auto-fix" judgment is Claude's; the "skip it" decision is the user's.

WNF items are excluded from subsequent round severity (a round whose only remaining findings are WNF rates as Pass). Track in header for audit (e.g., `History: [M, P(1 WNF), P, P]`). **Critical-severity WNF**: require explicit confirmation prompt and tag as `P(1 C-WNF)`.

**WNF retraction**: user explicit request ("还是修一下", "fix that after all") → remove from WNF register, re-enter fix cycle next round, reset consecutive pass counter to 0.

**No-shortcut rule (pass rounds)**: Every pass round (even consecutive) MUST:
1. **Re-read** target from disk (use Read tool; do not rely on memory; in-context targets → re-examine latest version).
2. Produce a genuine **five-dimension assessment**. Compact format (one line per verdict) is fine, but each verdict must reflect fresh examination — never copy prior round.
3. In the **counterfactual**, cite an area **different** from the prior round — prefer rotating across angle dimensions (see `references/llm-audit-antipatterns.md` §Meta-4 for a candidate rotation list). For small targets, revisiting is OK only from a different angle (e.g., correctness vs performance vs edge cases).

A pass round that copies prior output without evidence of fresh examination is a protocol violation.

**Depth checkpoint rounds** (round_number is a multiple of 5: rounds 5/10/15): produce a **full five-dimension report** with expanded reasoning, regardless of rating or pass streak. Treat as round 1 — fresh eyes, maximum rigor. Checkpoints and subagent counterfactual are independent; when both apply, produce both the full report AND the subagent dispatch. **Interaction with Pass-round gating**: the full-report requirement always applies at a checkpoint, but subagent dispatch still respects the loop-mode Pass-round gate in Dispatch Logic — a non-Pass checkpoint round produces the full inline report AND runs inline counterfactual (no subagent), per the `if this_round_rating == "Pass"` branch in Dispatch Logic below. **Under `--lite`**: subagent dispatch additionally respects lite's once-at-exit gate — a checkpoint round that is **not** the prospective exit round produces the full report with an **inline** counterfactual (no subagent dispatch); only a checkpoint coinciding with the prospective exit round dispatches the subagent (model per § Model Resolution; sonnet by lite default).

**Context pressure management**: In long loops (round ≥ 6, non-checkpoint), if summarizing earlier rounds becomes cheaper than carrying them in full (Claude's operational judgment — no fixed % threshold), summarize rounds 1 through (current_round - 4) into single-line records (round + rating + finding IDs). WNF tracking state (Path 1 ambiguity counter, Path 2 recurrence counter, WNF register) MUST NOT be summarized — keep in a dedicated block. Report `[degraded: context pressure]` in Coverage. Context limit reached → terminate with `[Loop terminated: context limit reached at round X]`.

**Adversarial re-framing**: In rounds 2+, before reviewing, adopt: "This was written by someone else. My job is to find problems, not confirm correctness." Counteracts the tendency to validate own fixes.

## Subagent Counterfactual Mode (activated by `--sub` / `--子代理`)

When `--sub` is present, the counterfactual test (see meta-calibration principle in Key Principles) is delegated to a physically isolated subagent instead of running inline. This provides genuine context isolation — the subagent has never seen the generation or review process, eliminating self-review bias. In loop mode, dispatch is gated to Pass rounds only — non-Pass rounds already have surfaced findings to fix, so inline counterfactual suffices there (see Dispatch Logic below).

### Model Resolution

The counterfactual subagent's model is resolved once per dispatch (highest precedence first):
1. Explicit model-override flag — `--gpt` → GPT (Codex CLI); `--sonnet` → Claude Sonnet; `--haiku` → Claude Haiku.
2. Else `--lite` active → Claude Sonnet.
3. Else (default) → Claude Opus.

Dispatch target by resolved model:
- **opus / sonnet / haiku** → in-harness Claude subagent via the Agent tool (`general-purpose`) with an explicit `model:` parameter. File-transport verdict (`verdict_temp.json`) — the existing flow, only the `model:` value changes.
- **gpt** → out-of-harness **Codex CLI** (`codex exec`), a genuinely different model family — NEVER the Agent tool (Claude-only) and NEVER the `codex:codex-rescue` agent (it runs in-harness Claude — a documented non-cross-model trap). Stdout-transport verdict. See § GPT Cross-Model Dispatch.

**Model attestation (anti-silent-drift — MANDATORY every dispatch)**: the verdict JSON carries a `verifier_model` field (the subagent/GPT self-reports the model it actually ran as), and the main agent cross-checks it against the requested model. **Comparison is family-level** (opus / sonnet / haiku / gpt): a requested `opus` matches an attested `claude-opus-4-6[1m]` (same family → no drift); a requested `sonnet` attested as `claude-opus-4-6` is a family mismatch → drift. Record the **exact** attested model string in the tag (e.g. `[subagent:claude-opus-4-6[1m]]`), not only the family. A global `CLAUDE_CODE_SUBAGENT_MODEL` env var may take precedence over the per-call `model:` (per `~/.claude/rules/token-economy.md`), so a per-call `model: "sonnet"` can be silently overridden to the env model — **attestation is what surfaces this instead of letting it pass as the requested model**. On mismatch → tag the round `[model drift: requested X, attested Y]` and treat per § Degradation; always report the **attested** model, never the requested one. **If the attestation source is absent** (Claude: `verifier_model` empty/missing; GPT: no Codex `model:` header) → attestation is **inconclusive**: tag `[model unconfirmed]`, report the requested model as *unverified*, and do not assert it ran. The GPT path adds a **stronger, external** attestation (Codex's own `model:` header line) — see § GPT Cross-Model Dispatch. The attested model appears in every Counterfactual line (see Output Format Change).

### Dispatch Logic

> *Loop interaction: see the **Loop Mode** section above for how Pass/Non-Pass gating, WNF register, and checkpoint rounds feed the `this_round_rating` branch below.*

```python
# After five-dimension review, before writing Summary:
if --sub active:
    if --loop active:
        if --lite active:
            # Lite: ONE isolated check, on the prospective exit round only.
            if round_qualifies (no Critical/Major) and consecutive_qualifying + 1 >= N:
                result = dispatch_subagent_counterfactual()   # final independent gate (model per § Model Resolution; sonnet by lite default)
            else:
                result = inline_counterfactual()              # designed behavior, NOT a degradation
        elif this_round_rating == "Pass":
            result = dispatch_subagent_counterfactual()
        else:
            result = inline_counterfactual()    # non-Pass: issues already surfaced; inline sufficient
    else:
        result = dispatch_subagent_counterfactual()

    # Post-dispatch cross-check + WNF protection + rating recalculation.
    # See references/subagent-spec.md § Post-Dispatch Logic for full pseudocode.
```

> Note: `dispatch_subagent_counterfactual()` dispatches the **resolved** counterfactual per § Model Resolution — a Claude Agent (opus/sonnet/haiku) or, under `--gpt`, a Codex GPT call (§ GPT Cross-Model Dispatch). The Pass-round / lite gating above is identical regardless of model/target; only the dispatch mechanism and verdict transport differ.

> Note: `consecutive_qualifying` is the **same** Loop-Mode consecutive-pass counter, with its increment criterion relaxed from "Pass" to "no Critical/Major" — NOT a new variable.

> Lite exit-gate reopen handling: if the exit-gate subagent reopens with a genuine new **Critical/Major** → reset the counter and continue (it may re-dispatch at the next prospective exit). If it reopens with **Minor only** → under lite that does not gate; log the Minor as `Deferred (lite)`, do not reset. The round remains **qualifying** (no C/M), so the counter **increments normally** → `consecutive_qualifying` reaches N → loop exits; a Minor-only reopen neither blocks exit nor re-fires the subagent. (Reset/recalc behavior is the lite carve-out added to `references/subagent-spec.md` § Post-Dispatch Logic.)

> **Confirmed + severity_adjustments**: A `confirmed` verdict may still include non-empty `severity_adjustments` (e.g., the subagent agrees no new issues were missed but recommends re-rating an existing finding). These adjustments are applied to the main report regardless of verdict.

> **Confirmed + wnf_reidentified**: A `confirmed` verdict may include non-empty `wnf_reidentified` — the subagent found no genuinely new issues but re-identified known WNF items. These are logged for audit trail but do not affect rating or pass counter. If the subagent returns verdict `reopened` with `new_findings` empty after cross-check (all items matched WNF register), the verdict is overridden to `confirmed`.

> **Confirmed + new_findings**: If a subagent returns `confirmed` with non-empty `new_findings` (self-contradictory output), the verdict takes precedence — `new_findings` are not processed (the `if result.verdict == "reopened"` branch is never entered). Log a warning in the round report if this occurs.

> **Anti-downgrade self-check**: Before writing the `**Counterfactual**:` line, verify: "Is `--sub` active AND is this round rated Pass (loop mode) or any rating (non-loop)?" If YES, you MUST dispatch a subagent — if you find yourself about to write an inline counterfactual when the condition is met, STOP and dispatch the subagent instead. Never silently downgrade to inline without reporting `[degraded: inline fallback]` and the specific failure reason. If NO (i.e., loop mode + non-Pass round), inline counterfactual is the **designed behavior** — no degradation tag needed. **Under `--lite` (loop+sub)**: the dispatch condition is narrower — you MUST dispatch only on the **prospective exit round** (the qualifying round reaching `consecutive_qualifying == N`); inline counterfactual on every earlier round (including qualifying ones) is the **designed** behavior, not a degradation (no tag). The `[degraded: inline fallback]` tag still applies if a genuine dispatch failure occurs on the exit-gate round itself.

### Subagent Specification

- **Agent type / model**: `general-purpose`; `model:` resolved per § Model Resolution (opus default; sonnet under `--lite`; sonnet/haiku per `--sonnet`/`--haiku`). The `--gpt` path does NOT use the Agent tool — see § GPT Cross-Model Dispatch. The subagent self-reports `verifier_model` in its verdict for attestation (§ Model Resolution → Model attestation). (latest model per runtime conventions; see Degradation below if unavailable)
- **Session directory**: At the first subagent dispatch in a session, generate a session-unique working directory: run `echo "$(date +%s)_${BASHPID}_${RANDOM}"` via Bash to obtain a unique ID (includes PID to prevent same-second collisions across parallel Claude Code sessions), then use `/c/tmp/qc_sub_<id>/` as the working directory (Git Bash MSYS form, e.g., `/c/tmp/qc_sub_1776000000_4321_12345/`). Runtime scope: Windows with Git Bash (this skill's personal-use environment — `/c/tmp/` (MSYS form of Windows `C:\tmp\`) is Windows-specific; if porting to a non-Windows runtime, replace path root with `/tmp/` and verify `${BASHPID}` support, substituting `$$` if unavailable). Store this path as `QC_SUB_DIR` and reuse it for all subsequent subagent dispatches within the session. In loop mode, each round's cleanup and next round's write use the same `QC_SUB_DIR`. **Inline the literal expanded path** (e.g., `/c/tmp/qc_sub_1776000000_4321_12345/`) in all subsequent `rm -rf` / `mkdir -p` / `cp` calls — do NOT reuse `$QC_SUB_DIR` variable in those commands. The literal-path form lets the user's `Bash(rm -rf /c/tmp/*)` allow rule prefix-match the command, avoiding Claude Code's internal dangerous-rm trigger on `$VAR/*` glob patterns.
- **Startup cleanup**: Before writing temp files, **wipe and recreate** the directory using this command **verbatim** (substitute only `<id>` with the actual session ID — this is a literal copy-paste template, not a description of intent):

    ```bash
    rm -rf /c/tmp/qc_sub_<id> && mkdir -p /c/tmp/qc_sub_<id>
    ```

    This clears stale files from crashed sessions and stays within the `Bash(rm -rf /c/tmp/*)` allow-rule fast path. **Forbidden forms** (each independently triggers a permission popup; do NOT use any of these even when "they look equivalent" — empirical N≥3 across parallel sessions through v1.7.8):

    - **Path form**: `C:/tmp/...` / `c:/tmp/...` / `C:\tmp\...` / `~/tmp/...` / `$TMP/...` / `$TEMP/...` / `\\?\C:\tmp\...` / `\\.\C:\tmp\...` — only `/c/tmp/...` (Git Bash MSYS lowercase forward-slash form) matches the allow rule's literal string prefix. Windows uppercase form is the most common drift.
    - **Suffix glob**: trailing `/*`, `/.*`, `/**`, `/{a,b}` — Claude Code's internal dangerous-rm hook fires on any `<path>/*`-style pattern regardless of allow rules.
    - **Variable indirection**: `$QC_SUB_DIR`, `${QC_SUB_DIR}`, `"$QC_SUB_DIR"`, `$(echo /c/tmp/...)` — allow rule matches by literal string prefix; unexpanded variables fail.
    - **Command position**: `rm` must be the first token. No `cd /c/tmp && rm ...`, no `QC_SUB_DIR=... && rm ...` assignment prefix, no `pushd && rm`. If you need `$QC_SUB_DIR` elsewhere in the same flow, separate into two Bash calls.
    - **Command mode**: `rm -rf <dir>/*` (keeps dir + glob — most common drift), `rm -f <dir>/*` (file-only + glob), `find <dir> -delete` (different binary, fails allow rule). Only the wipe-and-recreate template above is permitted; do not "improve" it.

    These constraints apply to ALL Bash commands referencing `QC_SUB_DIR` — `rm`, `mkdir`, `cp`, `echo`, `find`, `ls`, `cat`, etc. Always inline the literal `/c/tmp/qc_sub_<id>` path; do not invent variants because they "should be equivalent".
- **Input**: Write two temp files to `QC_SUB_DIR` (create the directory if it doesn't exist):
  - `target_temp.md` — the review target content (for file targets, copy the file content; for in-context content, write it to temp)
  - `findings_temp.md` — five-dimension findings in QC report format (each finding headed by `#### [Dimension] — [Severity]`); for Pass-rated rounds with no findings, write the following two lines **verbatim as two actual lines separated by a blank line** (NOT as a single-line string containing the literal characters `\n\n`):

    ```
    ✓ Correctness / Completeness / Optimality / Consistency / Standards: No issues

    **Overall Rating**: Pass
    ```

    In loop mode, if any WNF items have accumulated, append a `## WNF Register` section after the findings (before Matched Pitfalls) listing all won't-fix items so the subagent can distinguish re-identifications from genuinely new findings. Format:
    ```
    ## WNF Register
    Items below were marked won't-fix by the reviewer/user. If your independent review
    re-identifies these same issues, report them under `wnf_reidentified` (not `new_findings`).
    Only genuinely new issues (not matching any WNF entry) belong in `new_findings`.
    - [WNF-1] Dimension: one-line description (Reason: reason) (Path: 1|2|3)
    - [WNF-2] Dimension: one-line description (Reason: reason) (Path: 1|2|3)
    ```
    If the WNF register exceeds 20 items, write a summary header (`N WNF items total; top 5 by severity:`) followed by the 5 highest-severity entries (Critical > Major > Minor). At the end of findings_temp.md, append a `## Matched Pitfalls` section listing the pitfall entries that matched the current target context (so the subagent has access to user-specific check items)
- **Prompt**: Must use the canonical template from `references/subagent-spec.md` § Canonical Subagent Prompt Template **verbatim**. Only the 5 `{{...}}` fields may be filled in (see references § Fill-in Field Definitions). Do NOT add dimension-focusing instructions, narrow the review scope, or skip any aspect. Main-agent `## Additional Context` may be appended per references § Additional Context Constraint.
- **Output (verdict transport — v1.11.0)**: the subagent does NOT return its verdict in its final chat message. Per the canonical template's Output Format section, it Writes the verdict JSON to `QC_SUB_DIR`/`verdict_temp.json` and ends with the final message `done`. After the subagent returns, **Read and parse `verdict_temp.json` BEFORE Cleanup** (the cleanup wipe deletes it); ignore the final chat message as a verdict channel regardless of its content. Rationale: message transport was empirically unreliable — prose-preamble / fence-wrap violations persisted despite strengthened byte-level anchors (pitfalls "Subagent JSON markdown-wrap despite explicit fence-ban" entry; 2026-06-10 evidence: 4/4 message-transport violations across two L4 loops vs 2/2 file-transport compliance), and each violation wastes a full opus dispatch via the no-retry degraded path.
- **Cleanup**: After integrating each subagent result, **wipe and recreate** the directory using the same verbatim template as Startup cleanup:

    ```bash
    rm -rf /c/tmp/qc_sub_<id> && mkdir -p /c/tmp/qc_sub_<id>
    ```

    In loop mode, run after each subagent round, not just at loop exit. **All Forbidden forms listed under Startup cleanup apply identically here** — path form / suffix glob / variable indirection / command position / command mode. In particular, do NOT emit `rm -rf C:/tmp/qc_sub_<id>/*` (Windows uppercase + `/*` glob) or `rm -rf /c/tmp/qc_sub_<id>/*` (MSYS form + `/*` glob); the former is the most common observed drift (empirical N≥3 across pre-v1.7.9 sessions).

### GPT Cross-Model Dispatch (resolved model = gpt, via `--gpt`)

The `--gpt` counterfactual runs on a real GPT model through the **Codex CLI** — the only path that reaches a different model family. The Agent tool cannot (Claude-only); the `codex:codex-rescue` agent MUST NOT be used (it runs in-harness Claude — a documented trap, see the `cross-model-fact-check-via-codex-cli` skill). Reuses `QC_SUB_DIR`; verdict travels via **stdout** (Codex runs `-s read-only` and cannot write the file-transport JSON).

**Prerequisite**: `codex` on PATH (`codex --version` → `codex-cli …`). Absent/unconfigured → degrade per § Degradation (`[degraded: gpt unavailable → inline]`).

1. **Build `gpt_input.txt`** in `QC_SUB_DIR` (Write tool): the canonical subagent prompt (`references/subagent-spec.md`, 5 fill-ins) with the **target content and findings inlined** (Codex reads stdin, not the Agent-tool temp files); then **replace the file-transport Output Format** with the **stdout contract** — "Print, as the FINAL lines, a `MODEL=<your model>` line, then the verdict JSON (same schema, including `verifier_model`) between `QC_VERDICT_BEGIN` / `QC_VERDICT_END` on their own lines; nothing after `QC_VERDICT_END`."
2. **Dispatch** — model inherited from `~/.codex/config.toml` default (the user's configured strongest; do **NOT** pass `-m`). `--gpt` tracks that config default **by design** (user-chosen inherit-config); the exact model is always recorded in the `[gpt:<exact model>]` tag, so a config-default change is *visible, never silent*. Run **verbatim** (substitute only `<id>`):

    ```bash
    codex exec -C C:/tmp -s read-only --skip-git-repo-check - < /c/tmp/qc_sub_<id>/gpt_input.txt > /c/tmp/qc_sub_<id>/gpt_out.txt 2> /c/tmp/qc_sub_<id>/gpt_err.txt
    ```

   Foreground (returns when GPT finishes). `-s read-only` = no writes; `--skip-git-repo-check` = skip the trust guard; `-C C:/tmp` = a config-trusted working dir (Windows form, empirically required by Codex `-C`); `-` = prompt from stdin. **stdout** (`gpt_out.txt`) carries the clean final answer (the `MODEL=` line + verdict block); **stderr** (`gpt_err.txt`) carries Codex's run header + `tokens used`.
3. **Attestation (anti-drift gate — MANDATORY, before parsing)**: Read `gpt_err.txt` — its header has an authoritative `model: <id>` line (the model Codex actually loaded; empirically verified). Confirm all **THREE** model signals agree (all GPT family, case-insensitive `GPT`): (a) `gpt_err.txt` `model:` (authoritative), (b) `gpt_out.txt` `MODEL=`, and (c) the parsed verdict's `verifier_model`. Any signal naming a Claude/non-GPT model, or the three disagreeing → **NOT confirmed cross-model** → tag `[model drift: gpt requested, attested <X>]`, degrade to inline, do **not** emit `[gpt:*]`; a signal merely *absent* → `[model unconfirmed]`. **Exit code**: gate on *content* (exit 0 alone can be a refusal — the trusted-directory-refusal-exits-0 failure mode in the cross-model skill), **and** treat a **nonzero exit** as failure → require exit 0 *and* valid content (do not accept partial output). An absent `model:` header = the run never happened. The `model:` header is authoritative; `MODEL=`/`verifier_model` corroborate.
4. **Parse verdict** from `gpt_out.txt`: extract the JSON between the **last** `QC_VERDICT_BEGIN` / `QC_VERDICT_END` pair (robust to any prompt echo), parse as `result`, then run the standard Post-Dispatch Logic (`references/subagent-spec.md`). Treat any non-whitespace **after** that final `QC_VERDICT_END` as malformed/contaminated output → `[degraded: subagent JSON invalid]`. Read `gpt_out.txt` + `gpt_err.txt` **before** the per-round cleanup wipe. Missing/unparseable JSON → `[degraded: subagent JSON invalid]` per § Degradation.

Notes: each dispatch is a real OpenAI API call (cost + latency) — in `--loop --sub --gpt` (non-lite) that is one GPT call per Pass round; under `--lite` it dispatches once, on the prospective exit round. Codex enforces the same non-C-drive isolation as Claude Code (config + hook), so a GPT verifier is drive-safe; never pass a non-C path to Codex (`-C` and all I/O stay on C:). Stdin must be UTF-8 (the Write tool emits UTF-8); on `input is not valid UTF-8`, scrub per the `cross-model-fact-check-via-codex-cli` skill.

### Degradation

If subagent dispatch fails (tool error — including Write tool failure when creating temp files —, timeout, unavailable model, etc.) → fall back to inline counterfactual. Report line shows `[degraded: inline fallback]`.

Invalid subagent response (`verdict_temp.json` missing after the subagent returns, unreadable or unparseable JSON, missing required fields such as `verdict`, or markdown wrapping inside the file despite the raw-JSON instruction) → treat as dispatch failure: fall back to inline counterfactual with `[degraded: subagent JSON invalid]` tag and include a one-line excerpt of the malformed file content (or note the file's absence) in the round report for user audit. The subagent's final chat message is NOT a fallback verdict channel — do not attempt to parse a verdict out of it.

If `references/subagent-spec.md` is unreadable (file missing, permission denied, encoding error) → the canonical subagent prompt template is unavailable; `--sub` cannot dispatch correctly. Fall back to inline counterfactual and tag `[degraded: subagent-spec unavailable]` with the specific file-read failure reason. Do NOT attempt to reconstruct the template from memory — it is intentionally versioned separately to avoid drift.

Model-override degradation: if `--gpt` is active but Codex is unavailable (no `codex` on PATH, CLI error / non-zero exit, empty `gpt_out.txt`) → fall back to inline counterfactual, tag `[degraded: gpt unavailable → inline]`. **The requested cross-model GPT check did NOT run** — this is a *prominent* degradation, not a silent substitution: the round's counterfactual is inline Claude (NOT cross-model), so state it explicitly in the report, record the degradation in the round-log, do **not** emit a `[gpt:*]` tag, and do **not** represent the round as cross-model-verified. In loop mode the loop continues (inline preserves progress). If the GPT attestation gate fails (the Codex `model:` header or the `MODEL=` line is absent or names a non-GPT/Claude model) → the run is NOT cross-model; do NOT use its verdict as a GPT check — tag `[model drift: gpt requested, attested <X>]` and fall back to inline. For Claude `--sonnet`/`--haiku`: if the `verifier_model` attestation disagrees with the requested model (e.g. a `CLAUDE_CODE_SUBAGENT_MODEL` env override) → tag `[model drift: requested X, attested Y]`; the verdict still stands as an independent isolated check (no inline fallback needed), but report the **attested** model, never the requested one.

### Output Format Change

The `**Counterfactual**:` line in Summary gains a source tag:

- `[subagent:<attested model>] Confirmed — ...` / `[subagent:<attested model>] Reopened — ...` (Claude subagent; `<attested model>` = the **exact** `verifier_model` self-report, e.g. `[subagent:claude-opus-4-6[1m]]`, `[subagent:claude-sonnet-4-6]` — the exact id, not just the family, so version drift like opus-4-6 vs opus-4-8 is visible)
- `[gpt:<attested model>] Confirmed — ...` / `[gpt:<attested model>] Reopened — ...` (cross-model GPT via Codex; `<attested model>` from the Codex `model:` header, e.g. `[gpt:gpt-5.5]`)
- `[degraded: inline fallback] Confirmed — ...` (subagent dispatch failed — tool error, timeout, unavailable model)
- `[degraded: gpt unavailable → inline] Confirmed — ...` (`--gpt` requested but Codex unavailable/errored)
- `[model drift: requested X, attested Y] ...` (attested model ≠ requested; for `--gpt` this also degrades to inline — see Degradation)
- `[model unconfirmed] ...` (attestation source absent — Claude `verifier_model` empty or GPT `model:` header missing; the requested model is reported as unverified)
- `[degraded: subagent JSON invalid] Confirmed — ...` (subagent verdict file missing or unparseable — missing fields, invalid syntax, or markdown-wrapped)
- (no tag) = inline counterfactual (default, when `--sub` is not active)
- Under `--lite`, the model tag carries the attested model (`[subagent:claude-sonnet-4-6]` in the convergent case); lite is additionally signalled by the ` | lite` round-header tag and the `Deferred (lite)` list in the Summary.

## Blast Radius Scan (file modifications only)

When the review target includes file modifications (including `directory`/`目录` targets, which are treated as multi-file change sets), perform this pre-scan before the five dimensions:

1. Identify the change set: if a diff/changeset is available, use it; otherwise list session-modified files **relevant to the review target** (not the entire session indiscriminately)
2. **Declare scan boundary explicitly** in the report (see template below): state which files are in scope and which directories were searched
3. For each changed file, search for other files that reference it — use Grep for the filename/path; check import/require/source statements; search index files (MEMORY.md, CLAUDE.md, AGENTS.md, README.md, package manifests, repo-local instruction files) for references. Scope: current working directory; also `~/.claude/` if config files are involved. This scan does not automatically reach fixed paths outside the workspace; for known external dependencies, encode them as pitfalls entries.
4. For each reference found, assess whether it is a substantive dependency (not just a passing mention) and whether it needs updating
5. Feed findings into the Completeness dimension below
6. For config files (`.bashrc`, `settings.json`, `mcp.json`, `MEMORY.md`, `rules/*`, `scripts/*`), also verify against any workspace instruction file that defines linked-update rules (e.g., `CLAUDE.md`, `AGENTS.md`, repo-local policy files) if present
7. **Version-bump consistency scan** (fires when target file contains a version marker — `<!-- version: X.Y.Z -->`, `**Version**: vX.Y.Z`, `"version": "X.Y.Z"`, or similar conventional patterns): Grep the old version string across the repo-level anchor files (README.md, CHANGELOG.md, MEMORY.md, AGENTS.md, package manifests, plugin-details.md) and `~/.claude/` if this is a skill/plugin config. Report all stale matches as Completeness findings. Scope note: this is **value-consistency dependency** (different axis from step 3's reference dependency); run both.

**Boundary rule**: If the user provides only a file path (e.g., `---qc file.R`) without a diff/changeset and no session modifications exist for that file, treat it as a **standalone content review** — skip blast radius. Only perform blast radius when (a) a diff/changeset is explicitly provided, (b) the file was modified in the current session, or (c) the user explicitly asks to review modification impact.

Skip this step **only** when the review target is entirely standalone content with no file dependencies (this includes the file-path-only scenario described in the boundary rule above, as well as freestanding advice, unsaved document drafts, or plans not tied to existing files).

If Grep is unavailable during blast radius scanning, report `[degraded: no blast radius]` in the Blast Radius output line and note the limitation in Coverage.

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
- **Skill/Prompt**: +Trigger/activation boundary clarity +Parameter parsing edge cases (spaces, quotes, empty input) +Consistency between instruction text and examples +Token cost awareness (mandatory pre-reads, growing reference files) +Portability assumptions (which runtime features are required?) +Degradation path coverage (does the skill define behavior when tools are unavailable or context is insufficient? — missing → Major) +Self-review bias risk (does the same agent both generate and review output without isolation? — Minor, design limitation) +Runtime vs development material boundary (are files clearly marked as runtime-loaded vs development-only reference? — Minor, cognitive burden) +LLM audit anti-patterns (on-demand reference: `references/llm-audit-antipatterns.md` §A 7 runtime patterns / §B 3 completeness principles / §C 4 LLM-as-auditor meta patterns — consult when the Skill/Prompt target is itself an LLM-facing prompt or audit harness; not a mandatory checklist)

## Output Format

> **Severity definitions**: Critical = factually wrong, dangerous, or fundamentally broken; Major = significant functional gap or risk; Minor = style, edge case, or non-blocking improvement.
>
> **Overall Rating Rule**: any Critical finding → Critical; no Critical but any Major → Major; all Minor only → Minor; no findings → Pass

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

### Open Questions

[Optional. List items where evidence is ambiguous or context insufficient to confirm/deny. Each item states what would resolve it. Omit this section entirely if there are no uncertain items.]

- **Question**: [description of the ambiguity]
- **Would resolve if**: [what information or check would settle it]

### Summary
- **Overall Rating**: [Critical / Major / Minor / Pass]
- **Counterfactual**: [Confirmed — [cite the specific area re-examined and why it holds up] | Reopened — [area re-examined, finding added above]]
- Overall assessment (1–2 sentences)
- Improvement checklist (if any)
- Evolution check: [no new patterns discovered | see Evolution Proposal below]
```

## Tool Priority

When multiple tool options exist for a QC operation, use the preferred tool first and degrade per the table below. Degradation triggers are **consecutive failures** (not first-time errors). Transient failures do not trigger fallback.

| Operation | Preferred tool | Degradation trigger | Fallback path |
|-----------|----------------|---------------------|---------------|
| Read target | Read | Read returns error 2 consecutive times | `ctx_execute cat` or `Bash cat` |
| Subagent dispatch | Agent (`general-purpose`, model per § Model Resolution) | First dispatch yields missing/invalid `verdict_temp.json` (Meta-3) → no retry | inline counterfactual + `[degraded: subagent JSON invalid]` tag |
| GPT cross-model dispatch (`--gpt`) | Codex CLI (`codex exec`, config-default model) | `codex` absent / non-zero exit / attestation gate fails (no GPT `model:`/`MODEL=`) | inline counterfactual + `[degraded: gpt unavailable → inline]` or `[model drift: …]` tag |
| Blast radius Grep | Grep | Grep 2 consecutive failures | `Bash grep` via `ctx_execute` sandbox |
| Anchor re-verify (pre-edit) | Grep (content mode, exact keyword) | Grep 2 consecutive failures | `Bash grep` via `ctx_execute` sandbox |
| Checkpoint report | Inline generation | Exceeds token budget | Compact wrap + `[degraded: context pressure]` tag |

## Key Principles

- **Output calibration**: Before writing the report, read `examples.md` (format/severity calibration) and `pitfalls.md` (user-specified check items) from this skill's directory (`~/.claude/skills/qc/`). For each pitfall entry, first assess whether its trigger tag (if present) matches the current review target type and context; only apply matching entries. In the Pitfalls Check output line, report: checked X entries; Y matched context; Z triggered findings. Scan tags/headings first and read only matching sections in full. If either file is unavailable or empty, proceed without it.
- **Pitfalls tag matching rules**: `[tag1/tag2]` — `/` means OR; an entry applies if ANY listed tag matches the current context. No tag = always applicable (same as `[all]`). Matching is contextual (AI judges applicability), not a literal string comparison against the target type name. Suggested tags: `[all]`, `[code]`, `[academic]`, `[academic/statistics]`, `[file-modification]`, `[file-path]`, `[code/R/Python]`, `[skill/prompt]`. Keep tags within a single dimension (object type OR action context OR language); avoid mixing dimensions in one OR group.
- **Review only — no auto-fixes**: Output the review report only. Do not modify any content automatically. Fixes are the user's decision. (This principle is suspended when `--loop` is active — see **Loop Mode** above.)
- **Evidence-led, not suspicion-led**: Every finding in the Findings section must have concrete evidence (direct quote, file:line, code snippet, or explicit absence citation). Uncertain items without sufficient evidence → place in the **Open Questions** section instead. Goal: zero missed real issues — but suspicions without evidence are questions, not findings.
- **Reference project-level academic rules**: If academic workflow rules (e.g., citation verification, numerical reporting standards) are present in the current context, prioritise them.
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
- **WNF state loss under compaction**: WNF tracking state in conversation context can be lost during summarization, re-raising dismissed findings. *Mitigation*: anchor WNF state in findings file, not conversation alone; verify WNF register survives compaction. (Historical: v1.3.0 added `## WNF Register` to findings_temp.md + `wnf_reidentified` JSON field + dispatch-logic cross-check to fix **Subagent WNF blindness**.)
- **Subagent temp file race**: target can change between temp write and subagent read; external processes can overwrite `findings_temp.md`. *Mitigation*: subagent cross-validates temp copy vs disk original (authoritative); session-unique `QC_SUB_DIR`; verify temp file timestamp before dispatch. (Historical: v1.2.0 fixed **concurrent `--sub` temp collision** on the shared `C:/tmp/qc_sub/`.)
- **MCP tool name environment drift**: hardcoded MCP tool names silently fail after env changes. *Mitigation*: "tool not found" → degrade gracefully; log missing tool for user.
- **Pass-round no-shortcut degradation**: pass rounds silently degrade to copy-previous without fresh re-read. Distinct from confirmation bias — affects the core five-dimension assessment, not the counterfactual. *Mitigation*: no-shortcut rule (re-read from disk, fresh verdicts, rotating counterfactual focus); copy-previous without evidence is a protocol violation.
- **Depth checkpoint skipping under context pressure**: checkpoint rounds may produce compact format under context pressure, negating the anti-degradation purpose. *Mitigation*: checkpoints are mandatory regardless of context; cannot produce full report → flag `[degraded: checkpoint abbreviated]` in Coverage.
- **Adversarial re-framing fatigue**: "written by someone else" stance decays over many rounds as agent identifies with own fixes. Distinct from confirmation bias — affects the full review posture, not just the counterfactual. *Mitigation*: depth checkpoints at rounds 5/10/15 force fresh-eyes pass; round cap (15) limits cumulative fatigue.
- **Category dispatch coverage gap**: dispatch logic (pitfalls tag matching, overlay selection) may handle one category but silently skip others. *Mitigation*: assert dispatch coverage matches reference file categories before review; flag unrouted categories.

## Round-Effectiveness Logging (token-economy instrumentation, v1.10.0)

At **loop exit** (Loop Mode only; skip for single-round `---qc`), append ONE line to `/c/tmp/qc-round-log/qc-rounds.jsonl` (create the dir first: `mkdir -p /c/tmp/qc-round-log`), then proceed to Evolution Protocol. Purpose: gather cross-session evidence on whether later rounds and `--sub` subagent dispatches actually change the verdict — the input to `~/.claude/rules/token-economy.md` C4 (deciding whether L3/L4 verification rounds can be safely downgraded).

Write via Bash `echo '<json>' >> /c/tmp/qc-round-log/qc-rounds.jsonl`. Use **multi-character JSON keys only** (a single-letter key before `:` — e.g. `"N":` — trips the BV-9 drive-letter false-positive hook; see CLAUDE.md § Programming):

`{"date":"<YYYY-MM-DD>","level":"<L1-L4 if the user/context stated one, else null>","npass":<N>,"sub":<true|false>,"lite":<true|false>,"rounds":<total rounds>,"history":"<History array verbatim, e.g. M,P,P,P>","sub_model":"<attested model of the --sub dispatches: opus|sonnet|haiku|gpt-<ver>; null if no --sub; first-attested if mixed>","sub_dispatches":<count>,"sub_reopens":<rounds where the --sub subagent reopened a would-be Pass>,"sub_reopen_preexit":<of those reopens, how many were on a pre-exit Pass round (not the prospective-exit round) — raw position data for the exit-only-dispatch token-economy lever (can L3 dispatch --sub only at the prospective-exit round?); see Key metrics #3 below for interpretation + the lite:false caveat; 0 if no reopen>,"final":"<final rating>"}`

**Populating `sub_reopen_preexit`**: during the loop, when a `--sub` dispatch reopens a would-be Pass, note whether this round's Pass would bring consecutive passes to ≥ N (the prospective-exit round) or leave them < N (an earlier, pre-exit round); tally the pre-exit ones. Pure observation — it does not change dispatch, rating, or the loop (per the Non-blocking note below).

**Key metrics** (read three ways, all on evidence not assumption):
1. **Opus-gate value** (resolved 2026-06-25, KEEP): the **per-run** reopen rate — (L3/L4 Opus runs with `sub_reopens`>0) ÷ (runs with `sub:true`) — is empirically ~28% (L3) / ~42% (L4), so the Opus gate is non-redundant (token-economy C4, whose denominator is *runs* not dispatches; the pooled Σ`sub_reopens`/Σ`sub_dispatches` is a distinct, smaller per-dispatch rate).
2. **Model-downgrade question** (open): stratify the same reopen-rate **by `sub_model`** — a cheaper model (`sonnet`/`haiku`/`gpt-<ver>`) is a safe substitute only if its reopen-rate matches Opus's **and its reopens are validated as real** (a weaker model may match the rate at lower precision — more false reopens; the log records reopen *count*, not *validity*). So this needs deliberate comparison runs **with human / cross-model validation of the cheaper model's reopens**, not the log alone — and non-Opus rows accrue only under 省流 or an explicit `--sonnet`/`--haiku`/`--gpt`.
3. **Exit-only-dispatch question** (open — a token-economy downgrade lever): read `sub_reopen_preexit` as a **conservative** signal, **over `lite:false` L3 runs only** (`lite:true` runs already dispatch once at exit, so their `sub_reopen_preexit` is structurally 0 and would bias the pooled signal toward "exit-only is free") — ≈ 0 across those runs ⇒ dispatching `--sub` only on the prospective-exit round loses nothing → L3 drops to one dispatch/loop; > 0 is inconclusive (check whether those issues recur at the exit round before concluding). The clean answer is an explicit every-round-vs-exit-only A/B.

**Non-blocking**: if the dir is unwritable or the echo fails, **skip silently** — note `[degraded: round-log skipped]` in Coverage at most once. This logging NEVER alters review logic, ratings, fixes, or the loop; it is pure observation.

## Evolution Protocol

After completing the QC report (in Loop Mode: loop exit round only — see Loop Mode section; skipped on abnormal terminations such as target-unreadable, context-limit, or loop-cap-without-convergence exits where unresolved findings remain), self-reflect on whether the review surfaced knowledge worth preserving. This is a **post-review** step — never let it interfere with the review itself. **Skipped entirely when `--lite` is active** — emit `Evolution check: skipped (lite mode)` in place of the Evolution check line, and do not run the `/necess --3` gate.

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

**Necessity gate (mandatory)** — before presenting this proposal, apply the `/necess --3` review (3 independent passes of the 5-gate necessity filter) to the draft, then act on necess's aggregated verdict: converged **KEEP** → present as-is; **REFINE** → present the revised version; **RETRACT** → **suppress** the proposal (emit `Evolution check: proposal retracted by /necess --3` instead of the block); **mixed verdicts across passes** → surface necess's divergence report to the user and let them decide (per necess Strategy A — no majority vote). Run the gate **once**; necess output is final — do not re-gate it. **Outcome tag (auditability)** — a surviving proposal (KEEP/REFINE) presented to the user must carry a one-line `necess --3: KEEP` / `necess --3: REFINE` tag in the Evolution Proposal block; a *missing* tag is the visible signal that the gate was skipped. (RETRACT already emits its suppress line above; mixed-verdict already surfaces the divergence report — neither needs an extra tag.)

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
- Before writing, scan existing entries for semantic overlap; if found, warn user and suggest merging instead of adding
- If the Write/Edit tool fails after user approval, output the complete entry (with provenance comment) as a fenced code block in the conversation for manual insertion, and report the tool failure

### Constraints

- **Max 1 proposal per QC review** — for `--loop` all rounds share one proposal budget (if 2+ novel patterns surface, pick the highest-value one).
- Never auto-write to any file; always wait for user confirmation.
- Never propose changes to the 5 core dimensions or severity definitions.
- SKILL.md structural changes (new overlays, new dimensions) → flag only, defer to dedicated review session.
