# Relay Improvement Roadmap

> Generated 2026-04-04. Source: harness engineering architecture analysis + 8-round QC --loop --sub.
> This file is a reference for planning; it does NOT change relay behavior.

## P0 — Phase 2 Anchor

### #1 Review command + type-aware evaluator
- **Maps to**: Phase 2 `review` (SKILL.md L96-98)
- **What**: Implement `/relay review` command that dispatches reviewer agents per `config.json` `reviewers[]`
- **Type-aware**: Code/Analysis types use automated evaluator loops (r-reviewer; verifier if added to config). Paper/Revision/Proposal types use single-pass advisory review with user final decision
- **evaluation_dimensions weights** (e.g., methods_compliance: 0.35) serve as attention allocation guides for reviewers, not quantitative scoring
- **Prerequisite**: Add `verifier` to analysis.json and code.json `reviewers[]` arrays (currently absent from all 5 presets)

## P1 — Infrastructure Gaps

### #4 Task dependency resolution
- **Maps to**: Phase 1 enhancement (schema exists, logic missing)
- **What**: `depends_on` field already defined in tasks.json schema (SKILL.md L130, analysis type extension). Implement resolution logic in `work` command step 1: when selecting next pending task, check `depends_on` task IDs are all in `done` status; skip if not

### #5 Reopen command
- **Maps to**: New command
- **What**: `/relay reopen <task-id>`: transition `done` → `in_progress`, log reason in log.md. Simple state transition for state machine completeness

### #8 QC/reviewer agents integration
- **Maps to**: Phase 2 `review` implementation detail
- **What**: `review` dispatches per config's `reviewers[]`: r-reviewer, domain-reviewer, proofreader. Results written to `.relay/review.md`. If reviewer agent unavailable, degrades to manual suggestion (existing degradation path, SKILL.md L156)

## P2 — Phase 1 Enhancements

### #2 Done advisory warning ✅ DONE (2026-04-05, dogfooding session)
- **Maps to**: Phase 1 enhancement
- **What**: After defense checks in `done` step 2, if any FAIL items, display advisory warning + suggest fix. User can choose to continue `done` or return to fix. Preserves "informational, not blocking" principle (SKILL.md done step 2). User always has override authority

### #7 Log task-id tag — DONE (2026-04-05, dogfooding session)
- **Maps to**: Phase 1 enhancement
- **What**: Change `log` command format (SKILL.md log section) from `### <date> -- <summary>` to `### <date> -- [<task-id>] <summary>`. Task-id is optional in parsing (backward compatible). Note: `done` command (L80) already includes task-id in its log format

### #11 Defense lines Complex→Execution downgrade — DONE (2026-04-05, dogfooding session)
- **Maps to**: Phase 1 enhancement
- **What**: Before Phase 2 `review` is implemented, add Execution-check fallbacks (user confirmation prompts) for Complex defense_lines in affected types:
  - **Revision (3/3 Complex)**: point-by-point-complete → "Confirm all reviewer comments addressed?"; track-changes-match → "Confirm track changes match modifications?"; no-orphan-comments → "Confirm no orphan comments?"
  - **Paper (2/4 Complex)**: results-reproducible → "Confirm results reproducible?"; STROBE-checked → "Confirm STROBE compliance?"
  - Analysis (0/3), Proposal (0/4), Code (0/3): no Complex checks, no action needed

## P3 — Polish & UX

### #3 Brainstorming pre-step for init
- **Maps to**: Phase 1 enhancement
- **What**: During `init` task decomposition, invoke existing brainstorming skill as a pre-step to encourage divergent thinking before converging into a task list. Lightweight alternative to independent Planner agent

### #6 Switch command for blocked UX
- **Maps to**: New command
- **What**: `/relay switch` shortcut: block current `in_progress` task → auto-select next `pending` task. Optimizes blocked workflow without introducing concurrent slots (single `in_progress` limit preserved). Complements SKILL.md work step 0 `blocked` option

### #9 Git light-touch integration
- **Maps to**: Phase 1 enhancement
- **What**: At `done` time only, check `git status` and remind user if uncommitted changes exist. No auto-commit, no auto-tag. Consistent with security.md "AI never runs git push — no authorization unlocks it; the user runs it"

### #10 Orchestrator integration doc
- **Maps to**: Phase 1 enhancement
- **What**: Document in SKILL.md how `work` step 5's contract passes to the task lifecycle contract (`CLAUDE.md` § Workflow) for execution governance. Currently only a one-line comment (L69). *(Note: `rules/orchestrator-protocol.md` was retired 2026-08-05; its loop and limits are inlined in `commands/auto-run.md` §4.)*

### #12 Progress overview bar
- **Maps to**: Phase 1 enhancement
- **What**: `status` output adds text-based completion bar: `[████░░░░░░] 3/10 (30%)`. Pure text, zero external dependencies
