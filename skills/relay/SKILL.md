---
name: relay
description: "Cross-session project state management for multi-session academic projects. Invoke with ---relay followed by a command (init, status, work, done, log) to track tasks, contracts, and decisions across sessions via file-based state (.relay/ directory). Supports paper, revision, analysis, proposal, and code project types with config-driven domain adaptation."
---

# Relay: Cross-Session Project State Manager

## Trigger

Activate ONLY when `---relay` (case-insensitive) appears as the **first token** of the user message.
Tokenization ignores leading whitespace and blank lines before the sentinel. Unicode dash variants (em-dash `—`, en-dash `–`, Chinese full-width dashes `——` / `―`) do NOT match the ASCII `---` sentinel — they're literal text, not triggers.
Ignore `---relay` inside code fences, blockquotes, or examples.
Do NOT activate on natural language: relay / track / project / status or similar.

## Language

All user-facing display strings in this file (drift warnings, verification-failure messages, prompts) are shown in Chinese as the author's working-language examples. **Render them in the session's language** — in an English session, output the English equivalent; in a Chinese session, the Chinese as written is fine. The technical tokens inside them (`tasks.json`, `log.md`, `[list]`, task IDs, `§ reopen`, etc.) stay verbatim regardless of language.

## File Map

| File | Purpose | When consulted |
|------|---------|----------------|
| `SKILL.md` | Core workflow (this file) | Always loaded on trigger |
| `references/defense-checks.md` | Defense line Grep/Read patterns | At `done` command |
| `references/improvement-roadmap.md` | Phase 2/3 development planning (P0-P3 prioritized) | Reference; not consulted at runtime |
| `configs/*.json` | 5 preset config templates | At `init` command |

## Commands

`---relay <command> [args]`

Parse first token after `---relay` as the command. Unrecognized command -> show available commands.

---

### init [project-root] [--type paper|revision|analysis|proposal|code|custom]

Initialize a relay project. If `project-root` is omitted, use cwd. Paths with spaces must be quoted. If `--type` is omitted, present the 6 options and ask the user to choose.

**If `.relay/` already exists (Archive-and-Reinit):**
1. Read existing `config.json` for type; read `tasks.json` for progress summary, including count K of tasks with `status == "in_progress"`
2. Prompt: "Existing relay (type: X, N/M done; K in_progress). Archive and start new Y relay? [Y/N]". If K > 0, prefix the prompt with: `⚠️ Active in_progress task(s) will be archived without completion (contract.md + contract_history/ moved to archive dir). Confirm before proceeding.` This parallels the work step 0 in_progress gate — archive-and-reinit must not silently close a mid-flight task.
3. On Y: create archive directory (`mkdir -p .relay/archive/<type>_<YYYYMMDD>/`), then use Bash `mv` to move `config.json`, `tasks.json`, `contract.md`, `review.md` (if exists), `contract_history/` (if exists), and any `log_archive_*.md` files to `.relay/archive/<type>_<YYYYMMDD>/` (append `_2`, `_3` on name collision; abort if `_9` exists). Read of these files in step 1 satisfies Read-before-Write. Move log_archive files only if any exist (check via Glob first). **log.md stays** (intentionally cross-phase — Phase transition markers serve as boundaries). **Auto-append Phase transition row + archived-tasks summary**: from the tasks.json read in step 1, compute `done_count` / `total_count` and the ID range (e.g., `T1-T6`); append to log.md via Bash `printf` with absolute path:<br>&nbsp;&nbsp;&nbsp;&nbsp;`## Phase transition: <old-type> -> <new-type>, <date>`<br>&nbsp;&nbsp;&nbsp;&nbsp;`Archived logs: .relay/archive/<type>_<YYYYMMDD>/`<br>&nbsp;&nbsp;&nbsp;&nbsp;`Archived tasks: <id-range> (<done>/<total> done)`<br>The user/agent does NOT hand-write these rows — automation closes the manual-step gap (T6 era required hand append, easy to miss).
4. On N: abort

**Fresh init:**
1. Create `.relay/` directory
2. Copy preset config: if `--type custom`, create skeleton `config.json` with empty fields and prompt user to fill in `reviewers`, `evaluation_dimensions`, `defense_lines`, `task_structure`; otherwise read `configs/<type>.json` from this skill directory -> write `.relay/config.json`. For custom: show recognized defense line names from `references/defense-checks.md` so user knows which names will be actionable at `done` time (unrecognized names are reported and skipped)
3. Read config's `task_structure` field -> generate initial task list via dialog with user -> user confirms -> write `.relay/tasks.json` conforming to the tasks.json Schema section (including `schema_version: 1`). For custom type: ensure user has provided `task_structure` before generating tasks; if empty, ask user to describe the project's task breakdown first. **Read-back guard**: re-Read `tasks.json` and verify (a) `schema_version` field exists and equals `1`, (b) `tasks` array length ≥ 1. Verification failure (missing fields, JSON parse failure on re-read, or empty tasks array) -> abort the init command and report; user must re-run `---relay init` after manual cleanup. See § Mutation discipline.
4. Create empty `.relay/contract.md` and `.relay/log.md`
5. If `.git/` exists at project root -> offer to append `.relay/` to `.gitignore`

---

### status

Four-step session orientation:

1. Read `.relay/tasks.json` -> progress overview (N/M complete, blocked, current in_progress)
2. **Drift detection (tasks.json ↔ log.md cross-check).** This step MUST run on every `status` invocation to catch silent Step-3 skips in prior `done` executions.
   - From tasks.json already read in step 1, collect the set of task IDs whose `status == "done"` -> `S_json`
   - **Phase boundary detection**: Grep `.relay/log.md` for `^## Phase transition:` to find the LAST occurrence and record its line number `L_phase`. If found, the drift scan input on log.md is restricted to lines AFTER `L_phase` (content before the marker is prior-phase by design; see init Archive-and-Reinit). If no marker exists, scan the full log.md. `log_archive_*.md` files are scanned in full — they are current-phase by Archive-and-Reinit invariant (prior-phase archives are moved to `.relay/archive/<type>_<YYYYMMDD>/` at reinit, see § init).
   - Grep the in-scope log.md range plus any `.relay/log_archive_*.md` files (use Glob first to enumerate archives, then Grep each) for `### `-prefixed lines. **Sequence is mandatory**: for each `^### ` line, FIRST test the Channel B pattern `^### .* -- \{[a-z]+\}` (note/phase/backlog/amend/wnf); if it matches, skip the line (Channel B is free-form audit and carries no drift signal). ELSE apply the Channel A regex `^### .* -- \[([^\]]+)\] (completed|reopened):` to extract the bracketed task ID -> raw extracted IDs. The Channel B pre-filter is required because Channel B bodies may contain ` -- [...]` substrings that would otherwise spuriously match Channel A.
   - **ID-membership filter (defensive)**: restrict raw extracted IDs to those present in current `tasks.json` (any status) -> `S_log`. With Phase boundary detection above, cross-phase ID reuse no longer leaks into S_log (prior-phase entries were excluded by boundary). The ID filter remains as a defensive layer for hand-edited lines or unknown IDs.
   - `S_log - S_json` non-empty -> display: `⚠️ 检测到状态漂移：以下任务在 log.md 标记为 completed，但 tasks.json 仍为非 done 状态：[列表]。建议人工核对后手动修正 tasks.json。（若该任务近期被 reopen 至 in_progress，此为算法预期行为——见 § reopen 末段。）`
   - `S_json - S_log` non-empty -> display: `ℹ️ 以下 done 任务在 log.md 缺失完成记录：[列表]。（次要提示，不阻塞）`
   - Both sets equal -> no output (silent pass)
3. Read `.relay/log.md` tail (~30 lines) -> recent decisions and context
4. If step 1 found an `in_progress` task, read `.relay/contract.md` -> display current contract; if `.relay/contract_history/contract-<task-id>-*.md` files exist (Glob), append a one-line indicator: `amends: <count>` (count = number of history files for this task ID; 0 history files -> indicator omitted). Otherwise skip (contract is stale or empty).

---

### work

Select and execute next task.

**Step 0 -- In_progress gate:** Read `tasks.json`. If any task is `in_progress` -> display `contract.md` -> ask user: **resume** (continue working) / **done** (mark complete) / **blocked** (set to blocked). Do NOT proceed to step 1 until resolved.

1. Find highest-priority `pending` task (lower number = higher; ties by ID). No pending tasks found -> show progress summary, inform user all tasks are complete or blocked, suggest: add new tasks / unblock tasks / finalize project
2. Generate `contract.md`: scope, acceptance criteria, expected outputs. Use config fields (`task_structure`, `evaluation_dimensions`, `defense_lines`) as generation context
3. User confirms or modifies contract
4. Set task to `in_progress` in `tasks.json` (Read -> parse -> modify -> Write). **Read-back guard**: re-Read tasks.json and verify the target task's `status` field equals `"in_progress"`. Failure (status mismatch OR JSON parse failure on re-read) -> abort the work command and report; the task remains in `pending`, user re-runs `---relay work` after manual diagnosis. See § Mutation discipline.
5. Execute task. Relay provides task scope (what); orchestrator-protocol provides execution governance (how) if a plan is approved during execution. `---relay done` is user-triggered after execution completes.

---

### done

Complete current task.

1. Find `in_progress` task in `tasks.json`. None found -> inform user, abort
2. Read `references/defense-checks.md` -> for each entry in `config.json` `defense_lines`, match against the check categories and act accordingly: **Simple Checks** -> run Grep/Read verification automatically; **Execution Checks** (including Complex fallbacks per defense-checks.md precedence rule) -> prompt user for confirmation (e.g., "Has the code been run successfully?"); **Complex Checks** (without Execution fallback) -> note as deferred to `review` command; **Unrecognized** -> report as unrecognized and skip. Report all results. If any checks FAIL: display advisory warning (list failed items + suggested fixes) and ask user **continue** (proceed to step 3) or **fix** (return to address issues before completing). If no FAIL items: proceed normally. Advisory is informational, not blocking — user always has override authority via **continue**
3. Update task to `done` in `tasks.json` (Read -> parse -> modify in memory -> Write. JSON parse failure -> abort + report, never overwrite corrupted data). **Read-back guard: immediately after the Write, Read `tasks.json` again and verify the target task's `status` field equals `"done"`. Verification failure (status mismatch OR JSON parse failure on re-read) -> abort the entire `done` command (do NOT proceed to step 4 or step 5), and report: `tasks.json 写入验证失败：task [id] status 未更新为 done（或 JSON 重读解析失败）。请手动检查 .relay/tasks.json 后重试 ---relay done。` This guard prevents the silent Step-3 skip class of bugs where Step 4 succeeds while Step 3 was effectively no-op.**
4. Append completion record to `log.md` via `printf '\n### <date> -- [<task-id>] completed: <summary>\n' >> <absolute-path>/.relay/log.md` (where `<summary>` = task title from `tasks.json`'s `title` field for this task ID)
5. Show updated progress

---

### log [message]

Append a free-form audit note to `log.md` (Channel B `{note}`; see § log.md Dual-Channel Protocol below).

- Use Bash `printf` with **absolute path** (cwd not persistent between calls)
- Format: `### <date> -- {note} <summary>\n<details>\n` (no `[task-id]` bracket — Channel B is intentionally free-form and ignored by drift detection)
- No message arg -> prompt user for content
- After appending, check log.md line count; if >500 lines, archive older content to `.relay/log_archive_YYYYMMDD.md` per Hard Limits. **Archive procedure**: top-N split — move all but the most-recent ~200 lines to the archive file; retain the last ~200 lines (~ next-archive headroom of 300 lines) in log.md. If the most-recent `## Phase transition:` marker falls outside the retained range and is moved to archive, this is acceptable: per § status Step 2, the boundary regex falls back to "scan the full log.md" when no marker is found — and post-archive log.md content is by-construction current-phase (prior-phase content was already archived at reinit time, see § init Archive-and-Reinit), so full-scan is equivalent to bounded-scan in this case.

---

### note [message]

Alias for `log`. Writes Channel B `{note}` entry. Use when "log" reads ambiguously in conversation (e.g., "log this decision" vs "log file"). Identical behavior to `log`; provided for clarity.

---

### backlog [message]

Append a Channel B `{backlog}` entry — the canonical carrier for **post-completion residual items** that don't merit a new `tasks.json` task (e.g., follow-up cleanup discovered after `done`, deferred items from a closed phase, ad-hoc TODOs).

- Format: `### <date> -- {backlog} <summary>\n<details>\n`
- Same append mechanics as `log` (absolute path printf, archive at 500L)
- Read separately: `Grep '{backlog}' .relay/log.md` returns the active backlog
- Promote to task: when a backlog item gains scope clarity, create a new `tasks.json` task and reference the originating `{backlog}` entry in the new task's contract

---

### amend [reason]

Revise the contract for the **current `in_progress` task**. The need arises when scope changes mid-execution (e.g., off-limits override, acceptance-criteria refinement, dependency surfaced) and the original contract no longer reflects the agreed scope.

1. Find `in_progress` task in `tasks.json`. None found -> abort + suggest using `log` for general note instead
2. Snapshot current contract: copy `.relay/contract.md` to `.relay/contract_history/contract-<task-id>-<YYYYMMDDTHHMMSS>.md` (create dir if missing). Read-before-Write applies — the contract.md Read in this step satisfies the constraint
3. Append Channel B entry: `printf '\n### <date> -- {amend} [<task-id>]: <reason>\n' >> <abs>/.relay/log.md` (square brackets here are part of the free-form body, NOT a Channel A task-id slot — Channel B regex `^### .* -- \{...\}` matches only the leading `{amend}` token, brackets after the colon are inert text)
4. Prompt user to edit `contract.md` (manual edit or LLM-assisted). Skill does NOT auto-rewrite — amend is operator-driven
5. `status` invocation does NOT block on un-edited amend; integrity is on the user

Amend does not change task `status`. No upper limit on amend count (soft ceiling: ~50 history files per task before manual cleanup recommended). See § Hard Limits.

---

### reopen <task-id>

Re-activate a `done` task. Use when post-completion review surfaces work that legitimately belongs to the original task scope (vs. spawning a new task — the latter is preferred when the new work is meaningfully separable).

1. Read `tasks.json`. If `<task-id>` not found OR status != `done` -> abort with explanation
2. If any other task is currently `in_progress` -> abort + suggest completing that one first (single-in_progress invariant, see § Hard Limits)
3. Set target task status `done` -> `in_progress` (Read -> parse -> modify -> Write). **Read-back guard**: re-Read tasks.json, verify target task `status == "in_progress"`; failure (status mismatch OR JSON parse failure on re-read) -> abort the reopen command and report; the task remains `done` (or is in unknown state if the Write itself errored), user manually inspects `.relay/tasks.json` and re-runs `---relay reopen <task-id>` after diagnosis. See § Mutation discipline.
4. Restore contract: copy the most recent file in `.relay/contract_history/contract-<task-id>-*.md` (lexicographic max — timestamp-sortable) back to `.relay/contract.md`. If no history exists (task never amended), inform user that contract.md retains whatever the user/skill last left there; the user may regenerate via `work`-style dialog manually
5. Append Channel A entry: `printf '\n### <date> -- [<task-id>] reopened: <optional reason>\n' >> <abs>/.relay/log.md`
6. Show updated progress (target task back in_progress, prior `completed:` Channel A entry remains as historical record — drift detection will see both `completed:` and `reopened:` for the same ID and merge them into a single ID in `S_log`; this is expected. Authoritative status lives in `tasks.json`, not in log.md verb sequence — the algorithm only checks ID set membership, not entry ordering.)

---

### review [Phase 2 -- not implemented]

Will dispatch reviewers per `config.json` `reviewers[]`. MVP: manually invoke domain-reviewer / r-reviewer / proofreader as needed.

---

## Config Schema

`.relay/config.json`:

| Field | Type | Purpose |
|-------|------|---------|
| `type` | string | paper / revision / analysis / proposal / code / custom |
| `name` | string | Project display name |
| `reviewers` | string[] | Reviewer agents to dispatch (Phase 2) |
| `evaluation_dimensions` | object | Dimension -> weight (sum 1.0); attention guide for reviewers |
| `defense_lines` | string[] | Checks at `done` (see references/defense-checks.md) |
| `task_structure` | string | Task granularity hint for LLM task generation |
| `templates` | object | Optional contract/task template paths |

## tasks.json Schema

```json
{
  "schema_version": 1,
  "tasks": [
    { "id": "paper-T1", "title": "...", "status": "pending", "priority": 1 }
  ]
}
```

- **ID prefix**: use type prefix (e.g., `paper-T1`, `analysis-T1`) for cross-phase clarity
- **status**: `pending` | `in_progress` | `done` | `blocked`
- **priority**: lower = higher; ties by numeric portion of ID (extract N from `<type>-TN`)
- **Extensions** (all optional; skill reads/writes base fields only): type-specific (revision: `manuscript_ref`; analysis: `depends_on`); cross-type `progress: {sessions: [{date, summary}]}` for multi-session tasks (e.g., a slim-down spanning 3 sessions). When `progress` is set, `done` step 4 may include a session count in the completion record summary; tasks without `progress` behave identically to schema v1 base.
- `blocked` can be set via `work` step 0 or manual JSON edit

## log.md Dual-Channel Protocol

`log.md` interleaves two structurally distinct entry types. Drift detection treats them differently.

**Channel A — task progress** (drift-monitored):
- Format: `### <date> -- [<task-id>] <verb>:<\n><details>` where `<verb> ∈ {completed, started, blocked, reopened}` (closed verb set)
- Written exclusively by command machinery: `done` writes `completed:` (Step 4); `reopen` writes `reopened:` (R2). `started:` and `blocked:` are forward-design slots — currently no command writes them; reserved for future `work` step 4 / step 0 hooks. Users do NOT hand-write Channel A entries
- Picked up by `status` Step 2 drift detection regex `^### .* -- \[([^\]]+)\] (completed|reopened):`

**Channel B — audit notes** (drift-ignored, free-form):
- Format: `### <date> -- {<category>} <free-form>` where `<category> ∈ {note, phase, backlog, amend, wnf}` (open free-form text follows)
- Curly braces + category name, **no `[task-id]` bracket** — this is the structural marker that distinguishes Channel B from Channel A
- Written by user-facing commands (`log`/`note`/`backlog`/`amend`); `{phase}` is a forward-design slot — currently no command writes a `### -- {phase}` entry, since `init` archive-and-reinit emits the phase boundary as a heading (`## Phase transition:`, see § init Archive-and-Reinit) consumed directly by § status Step 2 boundary detection — structurally outside the dual-channel protocol; `{wnf}` is an audit-trail event for WNF Register edits (canonical store is `contract.md` § Won't-Fix Register, see § contract.md Won't-Fix Register below)
- Silently skipped by drift detection — these are intentional narrative entries that carry no task-progress signal

**Why two channels**: T4 sharingan slim-down spanned 3 sessions and used free-form `### date -- [code-T4] log: session N/3 done: ...` mid-progress entries. Single-channel drift detection treated `code-T4` as a task ID and reported `S_json - S_log` informational drift (regex required `completed:` verb, but mid-session log used `log:`). The two-channel split makes it structurally impossible to express progress in a way that confuses drift detection: Channel A has a closed verb set; Channel B has a closed brace-category set; arbitrary free-form lives in Channel B body and never collides with task IDs.

**Backward compat**: historical Channel A entries from prior phases (regex match `completed:`) remain valid signals when filtered by current-phase task IDs (per § status Step 2 phase-scope filter). Free-form pre-protocol lines that match neither channel are silently ignored by detection (no false positives, no false negatives — they just don't participate).

## contract.md Won't-Fix Register

When the user accepts a known imperfection within an in-progress task scope (e.g., a brittle line-ref, a known stale literal, a deferred polish), record it inline in `contract.md` under a `## Won't-Fix Register` section. Format aligns with `qc` skill's WNF format:

```
## Won't-Fix Register

- WNF-1 <dim>: <description>. Reason: <rationale>. Path: <1|2|3>
- WNF-2 <dim>: <description>. Reason: <rationale>. Path: <1|2|3>
```

Where `<dim>` references the dimension or area (e.g., "structure", "ref-integrity", "Dim 9"); `<rationale>` cites the source (Off-limits clause, prior decision, etc.); `<path>` mirrors qc's three-path discipline (1=fix later, 2=accept as-is, 3=propagate to upstream issue tracker). The register is **append-only audit trail** — once written, do not silently delete entries even if the underlying issue is later fixed; instead, mark the entry as `[resolved <date>]`. WNF add/remove events are mirrored to `log.md` via Channel B `{wnf}` for cross-task searchability (canonical store remains contract.md).

Not in skill schema — purely a contract.md convention. The skill does not validate WNF format; integrity is on the user.

## File Safety

- **Read-before-Write**: always Read target files before Write/Edit (security.md)
- **OneDrive**: PostToolUse hook handles backup; OneDrive sync issues -> user can symlink `.relay/` to non-OneDrive location (user-managed, skill unaware)
- **log.md**: append-only via Bash `printf >>` with absolute path. Never use Write to overwrite (exception: archiving per Hard Limits, which replaces content after splitting old entries to archive file)
- **tasks.json**: Read -> parse -> modify in memory -> Write. Parse failure -> abort (never silently overwrite)

## Mutation discipline

Four commands mutate `tasks.json`: `init` (Fresh init step 3 — applies to both fresh init and the fresh init flow that follows Archive-and-Reinit step 3, which itself only `mv`s the existing tasks.json into archive), `work` (step 4), `done` (step 3), and `reopen` (step 3). All must follow the same pattern to prevent silent Step-3 skip bugs (the class T1/T2 hit pre-2026-04-25):

1. **Read**: parse current state, locate target task. Parse failure -> abort + report.
2. **Write**: atomic Write with the modified payload.
3. **Read-back guard** (mandatory): immediately re-Read the file and verify the post-condition specific to the command (e.g., `done` -> target.status == `"done"`; `work` -> target.status == `"in_progress"`; `init` -> schema_version == 1 and tasks array non-empty; `reopen` -> target.status == `"in_progress"`). Verification failure (post-condition not met OR JSON parse failure on re-read) -> abort the entire command (do NOT proceed to log.md append or any subsequent steps), and report a command-specific error.

Why command-level abort and not auto-retry: silent partial writes are diagnostic gold — auto-retry masks the underlying issue (file locked, OneDrive sync race, parse-on-write corruption). User intervention is the right escalation.

## Hard Limits

| Limit | Value |
|-------|-------|
| Simultaneous in_progress | 1 (single-unit focus) |
| log.md size cap | ~500 lines -> archive (keeps single-read manageable) |
| Session orientation log.md read | Step 2 drift Grep: log.md (current-phase range — content after the last `## Phase transition:` marker, or full file if none) plus any `log_archive_*.md` files in full; Step 3 tail: ~30 lines (~2.5K chars) |
| tasks.json max tasks | 50 (practical ceiling; split project if exceeded) |
| work->done cycle | Pause after each `done`; user triggers next |
| amend per task | No hard cap; soft ceiling ~50 history files in `contract_history/` per task ID -> user manual cleanup |

## Project Location

Default: assume cwd = project root (VSCode/Claude Code default). Check `.relay/config.json` via Read/Glob. Not found -> prompt `---relay init`.

**Home-directory redirect**: when cwd is **exactly** the user's home directory (on this system: `<your-home>\`), resolve `.relay/` to `~/.claude/.relay/` for all commands (init/status/work/done/log). Rationale: home is not a project; the user's personal meta-project state lives under `~/.claude/` to avoid polluting `$HOME`. Detection: normalize cwd (trim trailing slash, Windows `\` -> `/`) and compare against either `<your-home>` (Claude Code env-var form) OR `<your-home>` (Git Bash POSIX form) — match either exactly, case-insensitive per Windows path semantics. Primary path is the Claude Code environment's Windows form; POSIX form is a fallback for cases where cwd is derived from `Bash pwd`. Descendant paths (e.g., `<your-home>/Desktop/...`) do NOT trigger the redirect — they follow default cwd-based behavior (no `.relay/` -> prompt `---relay init`, never silent-fallback). When the redirect applies, every `.relay/...` path reference in this SKILL.md (`config.json` / `tasks.json` / `log.md` / `contract.md` / `archive/`) resolves under `~/.claude/.relay/`; `log.md` append uses absolute path `<your-home>/.claude/.relay/log.md`.

## Degradation

- **Reviewer agents missing**: `review` degrades to manual suggestion. State management unaffected.
- **JSON corruption**: abort + report. User restores from archive or manual fix.
- **log.md overflow**: archive old content, continue fresh.
- **Core tools unavailable** (Read/Write/Bash denied or failing): skill cannot function; inform user and abort.
- **Home-directory redirect detection mismatch**: if cwd appears home-like but doesn't match either canonical form exactly (e.g., unusual mount like `//wsl$/...`, WSL-side path variant, or symlinked home), redirect does NOT fire and skill falls back to default cwd-based behavior. If cwd ends with `/<your-username>` or `/<your-username>/` (suggesting a home-directory variant) but comparison fails, warn the user explicitly before proceeding with `---relay init` at cwd — user may want to rerun from the canonical `<your-home>\` instead of creating misplaced state.

## Principles

- State in files, not in conversation memory -- so on resume, re-read the on-disk state (`tasks.json` / `log.md`) rather than the conversation, which may be stale after compaction
- Infrastructure only -- no domain knowledge in SKILL.md; domain wisdom in config + reviewer agents
- Contract before execution -- never start without confirmed contract
- Defense checks at `done` are lightweight confirmations; they complement (not replace) orchestrator review
- Build-to-Delete -- `.relay/` is self-contained; delete to clean up entirely
