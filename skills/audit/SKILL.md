---
name: audit
description: Use when the user explicitly invokes ---audit for a high-stakes paper, codebase, plan, data analysis, or mixed multi-component target where missed issues would be costly. Do not use for routine scans (prefer ---qc) or when the task is to fix rather than audit.
---

# AUDIT

## Trigger

Activate only when the user explicitly invokes `---audit` in any letter case.
Tokenization ignores leading whitespace and blank lines before the sentinel. Unicode dash variants (em-dash `—`, en-dash `–`, Chinese full-width dashes `——` / `―`) do NOT match the ASCII `---` sentinel — they're literal text, not triggers.

Do not activate on:
- `检查`
- `审查`
- `审计`
- `复核`
- `audit this`
- any other natural-language phrasing that does not use the explicit trigger

## When To Use

Use for high-stakes deliverables where missing issues would be costly, such as:
- submission-bound papers or reports
- production or safety-relevant code
- mixed targets that combine multiple high-risk components
- major plans or decision documents
- consequential data analyses

If the user is unsure whether a deep audit is necessary, a lighter pre-scan such as `---qc` is often a better first step.

## When Not To Use

Do not use when:
- the user did not explicitly trigger `---audit`
- a quick lightweight scan is sufficient
- the task is to modify or fix the target rather than audit it

## Core Architecture

This skill uses a parallel subagent architecture.

- Each big round is executed by an independent subagent.
- Big round independence is guaranteed primarily by physical isolation, not by natural-language reminders.
- The main agent acts as orchestrator for planning, dispatch, merge, and degradation handling.
- Subagents must use `model: "opus"` regardless of the orchestrator model.

## Parameter Parsing

Read arguments after `---audit`.

- First capture arguments with quote-aware grouping. Any substring enclosed in matching quotes is one raw argument before further interpretation.
- When quoted arguments are present or path parsing is ambiguous, you must feed the raw args after `---audit` to `python scripts/parse-audit-args.py` via stdin or a single string argument, then treat its JSON output as the canonical parse before further heuristics.
- The first token may identify the audit target, a target type, or a file path.
- If the first token matches both a type keyword and an existing file path, file path takes priority.
- Quoted target paths that contain spaces must remain a single path argument during target identification.
- If a type keyword is followed by a quoted path, strip only the outer quotes and validate the full path string; do not probe internal fragments such as `C:/Users/jdoe/OneDrive` as standalone targets.
- Example: `---audit paper "C:/Users/jdoe/OneDrive - Example Org/Desktop/paper_target.md"` means `paper` is the type and the full quoted string is the single target path.
- The exact raw substring inside those quotes is the authoritative target path; do not rewrite it to a shorter existing prefix directory during validation.
- For any quoted target or output path containing spaces, emit a short parse preflight line before target validation, for example: `Parsed Args: type=paper | target=C:/.../paper_target.md | out=C:/.../paper_report.md`.
- If that parse preflight does not preserve the exact quoted target substring, stop and re-parse instead of diagnosing path fragments.
- Supported type keywords are:
  - `paper` / `论文`
  - `code` / `代码`
  - `plan` / `方案`
  - `data` / `数据`
  - `mixed` / `混合`
- If no argument is provided, identify the most recent substantive deliverable in the current conversation.
- If the first token is a type identifier, subsequent non-`--` arguments are treated as file paths.
- `--focus [theme]` adds one focus topic at a time and may be repeated.
- If focus additions exceed the mode cap, retain user-specified focus rounds before trimming lower-priority auto-selected themes; if focus topics alone exceed the cap, retain the earliest user-specified topics and warn about dropped extras.
- `--out [path]` sets the report path. If omitted, use the default relative report path. If the path already exists, append `_2`, `_3`, and so on.
- `--lang [zh/en]` forces report language. Without it, report language auto-matches the audit target language.
- `--lite` reduces round limits but must not skip critical verification:
  - critical checks include citation authenticity for papers, security vulnerability queries for code, and numerical consistency verification
  - non-critical auxiliary checks may be skipped in lite mode
- If the target content is not already in context, read it before audit execution.
- If no audit target can be identified, stop and prompt the user to specify one.

## Target-Content Sanity Gate

Run before the Phase 0 planning announcement, on each resolved target path (post parameter parsing, L59's authoritative substring).

### HARD HALT (abort audit, no dispatch)

Abort with a refusal message and do not proceed to planning when any of:
- target path does not exist, is unreadable, or resolves to an empty directory
- target file is empty (0 bytes) while `--focus` is non-empty
- target file is structurally orthogonal to focus topics — operational rule: `file --mime-type` command reports non-text MIME (image/*, audio/*, video/*, application/octet-stream, application/x-executable, application/x-sharedlib, application/zip, application/x-tar, application/gzip, application/x-7z-compressed, application/wasm, application/vnd.microsoft.portable-executable) AND any `--focus` topic falls in the text-domain enumerated set {PMID verification, citation authenticity, prose review, reference-list consistency, statistical-reporting phrasing, code style, security vulnerability, data numerical consistency}

Refusal message format: `[AUDIT HALT] Target sanity gate failed: <trigger-name>. Suggested remediation: <hint>. Skill did not dispatch subagents.`

### SOFT WARN (append to Preflight Manifest, continue)

Continue to planning and dispatch; append an entry to the Phase 0 announcement's `Preflight Manifest` section when any of:
- `--focus` is non-empty AND every `--focus` topic has zero grep-matches in the target's textual content
- target size is small (< 500 bytes for `paper`/`plan`, < 200 lines for `code`) while `--focus` contains ≥ 3 topics
- mixed target where one component's size is < 10% of the total

Manifest entry format: `[WARN] <trigger-name>: <one-line context>`. Entries flow through three surfaces: (1) the inline sanity-gate output emitted before the Phase 0 announcement box is the primary audit surface (users inspect before the announcement), (2) the Phase 0 announcement box renders the manifest as a `Preflight Manifest:` field per `references/phase-0-planning.md § 0.5`, and (3) the Phase 2 final report reproduces the manifest under `### Preflight Manifest (optional)` per `templates/report-template.md`. Omit all three surfaces (inline emission, announcement box field, report-template subsection) when no entries exist.

This gate is an async audit-trail checkpoint, not a blocking mid-run HITL — the autonomy contract (Workflow Skeleton § Phase 0, "do not wait for user confirmation") remains in force: HARD HALT aborts immediately without user wait; SOFT WARN logs and continues.

## Workflow Skeleton

> Per-phase support-file load order lives in `## Support File Load Order` below; this section covers behaviour only.

### Phase 0

- Run `scripts/config-check.sh` in a bash environment where `jq` is available and `$HOME/.claude/settings.json` resolves to the active Claude profile
- On Windows, prefer Git Bash; treat `C:/Windows/system32/bash.exe` or a WSL bash that cannot see the active `~/.claude` profile as incompatible and route that branch to the documented script-error fallback. Before routing, emit a one-line alert `[ALERT] Incompatible bash environment detected: <which bash> cannot read ~/.claude/settings.json; routing to script-error fallback.` and append a `[WARN] env-incompat: <bash path>` entry to the Preflight Manifest.
- detect and guide on configuration without modifying settings mid-session
- run the `## Target-Content Sanity Gate` before analysing themes; HARD HALT aborts with refusal message; SOFT WARN emits the Preflight Manifest inline (before the Phase 0 announcement box)
- analyse target, select themes, batch rounds, verify MCP availability, announce plan
- do not wait for user confirmation after the planning announcement; proceed directly to Phase 1
- ✅ Checkpoint: emit the Phase 0 planning announcement per `references/phase-0-planning.md` § 0.5 (fixed `━━━` box structure); this is the canonical Phase 0 completion signal

### Phase 1

- populate the template and dispatch subagents in parallel
- ✅ Checkpoint: per batch, emit the `Batch [b] dispatched` line before execution and the one-line-per-subagent `Batch [b] Complete` block after completion, per `references/phase-1-dispatch.md` §§ 1.2–1.3

### Phase 2

- collect results, deduplicate, renumber, write final output, clean up, and summarise
- ✅ Checkpoint: emit the `AUDIT Complete` success summary per `references/phase-2-merge.md` § 2.7 (or the `AUDIT Partial Report` / `AUDIT Output Verification Warning` degraded summaries per `references/degradation-and-limitations.md` when applicable)

## Hard Invariants

These invariants remain active throughout the session and must be self-checked before each substantive output — do not relax under long-conversation pressure. The ❗-marked rules are the highest-priority invariants.

- ❗ Audit only, no modifications: do not modify the audit target; only produce the audit output.
- Exhaustiveness over speed: better to run extra rounds than to miss a substantive issue.
- ❗ Tool verification first: if something can be verified with a tool, do not rely on memory or inference.
- Strict standards: better to over-report suspected issues than to miss a real risk.
- ❗ Precise location: issue locators must identify section, paragraph, line number, or variable name.
- ❗ Pre-flight sanity gate enforcement: HARD HALT triggers from `## Target-Content Sanity Gate` must abort the audit before the Phase 0 planning announcement; SOFT WARN triggers must append a `[WARN]` entry to the Preflight Manifest and continue.
- Actionable suggestions: preliminary suggestions must be specific enough for direct user action.
- Big round physical isolation is the primary independence guarantee; sequential fallback downgrades independence to protocol-level.
- If `~/.claude/rules/academic-workflow.md` or equivalent project-level academic rules exist in context, reference them during audit execution, especially for citation verification and numerical reporting standards.
- Severity classification:
  - Critical = factual error, security vulnerability, data loss risk, or fundamental defect
  - Major = substantive issue affecting conclusions or functionality
  - Minor = style, format, documentation precision, or defensive improvement
- Canonical runtime limits:
  - Standard mode = `3-8` big rounds, maximum `5` subagents per batch, maximum `2` batches
  - Lite mode = `2-4` big rounds, maximum `4` subagents, maximum `1` batch
  - Discovery-round caps = `7 / 3`; total sub-round caps = `14 / 6`
  - Subagent retry limit = `1`
- Configuration detection is detect-and-guide only. Because `model`, `effortLevel`, `fastMode`, and `alwaysThinkingEnabled` are cached at session start, do not auto-modify settings mid-session.
- Subagents use `model: "opus"` explicitly on every Agent call.

## Support File Load Order

### Normal Execution

- Phase 0: `references/phase-0-planning.md`
- Phase 1: `references/phase-1-dispatch.md`, then `templates/subagent-template.md`
- Phase 2: `references/phase-2-merge.md`, then `templates/report-template.md`

### Exceptional Execution

- Any failure, degradation, or platform-limitation branch: `references/degradation-and-limitations.md`

### Output Calibration

- When output examples are needed, consult `examples.md`
- When common execution mistakes need to be avoided, consult `pitfalls.md`

## Output Contract

The final report must follow `templates/report-template.md`.

- `templates/report-template.md` is the canonical source for final report structure.
- Report-language application is a runtime decision handled by parameter parsing plus Phase 2, not by the template itself.
- Simplified all-zero output is an explicit exception handled by Phase 2.

## Failure Modes

- **Discovery-verification conflation**: Verification phase uses discovery prose instead of an independent source or tool path, collapsing the D/V separation that is the skill's core architectural invariant. When the same evidence supports both discovery and verification, confirmation bias is structurally guaranteed. *Mitigation*: Require verification to use a different tool, file, or evidence source than discovery; flag V-round findings that cite the same evidence as their D-round origin.
- **Subagent model silent degradation**: Subagent launched without explicit `model` parameter defaults to a less capable model, reducing audit depth without any visible signal in the output. *Mitigation*: Always specify model explicitly in subagent dispatch; include model name in report metadata.
- **D-round shallow convergence**: The two-consecutive-empty-D-round stop condition can be satisfied when both rounds are shallow due to the same context pressure, incomplete file reads, or LLM variability, causing premature cycle exit despite undiscovered issues. *Mitigation*: Treat two consecutive empties as necessary but not sufficient when context pressure indicators are present; consider a third D round with explicit scope rotation.
- **Temp report write-tool overwrite risk**: The Write tool operates in overwrite mode. Although the protocol compensates with read-append-write (read existing → append in memory → write full content), a Read failure before write would silently destroy prior findings. The abort-on-Read-failure guard mitigates this, but the finding-loss window persists if the abort check itself fails. *Mitigation*: Verify finding count is non-decreasing across rounds; flag any round where the count drops as a potential data-loss event.
- **Cross-round dedup semantic judgment failure**: Dedup requires location + issue type + semantic sameness, but the semantic judgment is performed by the LLM without mechanical verification. Two genuinely distinct issues with overlapping location and similar phrasing can be incorrectly merged, losing one finding. *Mitigation*: When merging, log both the retained and dropped descriptions; flag merges where issue descriptions differ by more than trivial phrasing.
- **Mixed-target verification routing error**: When the target contains both prose and code, Phase 0 theme selection may bias toward the dominant type, under-representing secondary-type issues in big round assignments. At the subagent level, V-round tool path selection defaults to the dominant type when issue-bearing material is ambiguous, applying wrong verification criteria to one component type. *Mitigation*: Ensure Phase 0 allocates at least one theme to each target component type; scrutinize subagent template's mixed routing defaults for correctness.
- **Review entry-point bias**: Reviews start from documentation or prose layers instead of execution code (scripts, validators, config files), leaving implementation bugs in a trust blind spot. Issues visible only in code paths are systematically under-detected. *Mitigation*: Start at least one review pass from the execution layer rather than docs.
- **Sequential fallback independence loss**: When >=50% of first-batch subagents fail, the system degrades to sequential execution within the orchestrator context. Big round independence drops from architecture-guaranteed (physical isolation) to protocol-level (natural-language reminders and clearing protocol only), materially reducing audit reliability. The degradation note appears in the report, but readers may not grasp the severity of the independence downgrade. *Mitigation*: Report degradation status prominently in the report header; consider re-running the full audit under better conditions when sequential fallback triggers.
- **Subagent verification tool runtime failure**: A subagent's V-round verification tool may be structurally correct (name matches environment) but fail at runtime (timeout, rate limit, session break). The subagent marks findings as "could not verify," and Phase 2 aggregates tool degradation data across big rounds. However, the No-MCP supplement protocol only activates for planned MCP unavailability (detected in Phase 0), not for runtime failures; runtime-degraded verification is reported but not supplemented. Distinct from MCP tool name environment drift, which concerns name resolution; this concerns runtime availability of correctly-named tools. *Mitigation*: Subagent should attempt fallback tool paths within the same verification category before marking as unverifiable; orchestrator could extend the No-MCP supplement protocol to cover runtime failures; unverified findings must be explicitly flagged in the final report.
- **Malformed or orthogonal target silent acceptance**: Target path exists syntactically but content is incompatible with focus topics (empty file, binary file under text-analysis focus, zero grep-matches across all focus terms, or scope mismatch between small target and broad focus list). Without a pre-flight check, the audit proceeds to dispatch subagents on an unreviewable target; subagents may produce confident-sounding findings on irrelevant content, wasting budget and polluting the report. *Mitigation*: `## Target-Content Sanity Gate` runs HARD HALT for structural mismatch (missing path, empty + non-empty focus, binary vs text-focus orthogonality) and SOFT WARN + Preflight Manifest entry for content mismatch (zero-match focus, narrow-slice suspicion, mixed-target minority component). The incompatible-bash-environment branch (Workflow Skeleton § Phase 0) is a separate SOFT WARN path — it emits `[ALERT]` + `[WARN] env-incompat` manifest entry and then routes to the documented script-error fallback (not a HARD HALT).

## Degradation Policy

When any normal-path assumption breaks, follow `references/degradation-and-limitations.md`.

If big rounds are `>=6` or the target is large, merge-phase context pressure is likely; prefer Context Mode MCP when available.

Any degraded path must be declared explicitly and must not be presented as equivalent to normal parallel isolated execution.

Sequential fallback lowers the independence guarantee and must be reported as such.

This includes:
- subagent failure
- temp-file failure
- sequential fallback
- merge interruption
- MCP unavailability
- configuration-check script failure
- context pressure
- platform limitations
