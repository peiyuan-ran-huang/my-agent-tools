---
description: "Summarize current session work: completed, incomplete, and remaining items (--mem to recover post-compact)"
allowed-tools: Read, Grep, Glob, TaskList, Bash(git status:*), Bash(git diff:*), Bash(ls:*), Bash(jq:*), Bash(stat:*), Bash(awk:*), Bash(date:*), Bash(head:*), Bash(tail:*), Bash(wc:*), Bash(grep:*)
---
<!-- version: 1.5.0 (2026-05-07) — adds `--mem` flag (current-session JSONL transcript scan + memory-file mtime check + post-output broaden hint) and optional `--broaden` (changelog + transcript-referenced memory files). Base 1.4.0 features unchanged. -->

# Session Work Summary

Review the entire conversation history and produce a structured work summary. Use the following sources and format.

## Trigger

Activate only when invoked via `/work`. Do not activate on natural language such as "summarize session", "what did we do", or similar. Ignore `/work` in code fences or blockquotes.

## Parameter Parsing

`/work` accepts these optional flags (other text ignored):

- **(no flag)** — default. Summarize from conversation context only.
- **`--mem`** — also scan the current session's JSONL transcript and memory-file mtimes within the session window. Use when the session has gone through `/compact` and key earlier work was likely summarized away.
- **`--mem --broaden`** — extend `--mem` scope to include `changelog.md` recent entries plus any `project_*.md` / `feedback_*.md` / `lessons_*.md` / `ref_*.md` files referenced in the transcript but not registered in MEMORY.md's pointer list (i.e., files MEMORY.md does not list by full filename — note these registered files are on-demand pointers, not auto-loaded; goal is to surface unregistered orphans). Heavier token cost; opt-in only.

Flag order is irrelevant. `--broaden` without `--mem` is treated as `--mem --broaden`.

## Information Gathering

Collect from these sources in order:

1. **Conversation context** (primary) — scan for all work performed, decisions made, files touched, and tasks discussed
2. **TaskList** — check tracked tasks. TaskList is workspace-scoped (no session filter); match subjects against session topics, filter by status (in_progress, completed; pending excluded — not yet acted on this session). Skip silently if empty or unavailable
3. **Git status/diff** — if inside a git repo, run `git status` and `git diff --stat` to cross-validate. Skip if not a git repo
4. **File operation records** — from conversation context, compile all files Read/Edited/Written. After context compression these records degrade; note if coverage is uncertain

**Tool usage**: Read to inspect ambiguous file states; Grep to search patterns; Glob to verify paths exist (see Verification).

## Post-Compact Staleness Probe

When the current session shows **post-compact signals** — any of: `<session_knowledge source="compact">` tag, `SessionStart:compact` hook output, "session being continued from a previous conversation" preamble, or explicit `<command-name>/compact</command-name>` in the conversation — the summarized context may list items as "remaining" that were actually completed before the compact.

**Required probe before classifying any 🟢/🟡 Remaining Item** (skip if no post-compact signal present):

1. Extract the concrete artifact named by each candidate item: file path, directory, git branch, scheduled task name, or other filesystem-verifiable target.
2. Probe current state using tools already in /work's allowed-tools: `Glob` for existence/absence checks, `Read` or `Grep` for content-change checks (e.g., "was line Y added to file X?"). Non-file targets (scheduled tasks, git branches beyond `git status`/`git diff`, external API state) fall outside /work's default tool permissions — either request approval at runtime for a one-off check, or fall through to step 4. For staging dirs (`/c/tmp/to_delete/`, `.claude/_trash/<subdir>/`): empty or absent = already executed pre-compact.
3. Reclassify confirmed-done items under **Completed Work** with tag `[done pre-compact]`.
4. Items not filesystem-verifiable (e.g., external API state, in-app toggle) → tag `[unverified post-compact]` in the original tier; do NOT silently promote to Completed.

**Rationale**: summary-derived conversation context does not always reflect pre-compact execution. Cheap filesystem probe prevents giving the user a stale checklist.

## Memory Augmentation (--mem)

Activate only if `--mem` (or `--broaden`) is in args. Run **before** assembling the Output sections so recovered items can flow into Completed/Incomplete/Remaining classification. Complements the Post-Compact Staleness Probe (filesystem-state checks) by recovering pre-compact **conversation content** that may not have left filesystem traces.

### Step 1 — Locate current session JSONL transcript

JSONL transcripts live at `~/.claude/projects/<project-slug>/<session-uuid>.jsonl`. The session UUID is **not exposed** to slash-command bash subprocesses, so derive heuristically:

1. The slug for this user's primary cwd `<your-home>` is `<YOUR_CLAUDE_PROJECT_SLUG>` (path with `:`/`/`/`\`/space replaced by `-`). For a non-default cwd, derive analogously. **Fallback**: if the derived slug has no matching project dir (Claude Code's path-canonicalization sometimes lowercases initial drive letter for OneDrive-rooted cwds, expands `space-dash-space` to triple-dashes, etc.), Glob `~/.claude/projects/*/*.jsonl`, sort by mtime, and apply the two-part sanity check below to the top candidate; accept regardless of slug form if both checks pass.
2. `ls -t ~/.claude/projects/<YOUR_CLAUDE_PROJECT_SLUG>/*.jsonl | head -1` — most recent by mtime (or the fallback Glob result above).
3. **Two-part sanity check** (both must pass; otherwise abort `--mem` per Degradation Paths):
   - **Recency**: the final entry's `timestamp` should be within ~30 min of "now". A larger gap means the candidate is stale or from another session.
   - **Self-anchor**: the last `type:"user"` entry's `message.content` (string) should contain the literal token `/work` — i.e., the very invocation that triggered this command. This rules out concurrent-session misidentification when multiple Claude Code instances write to the same project dir. Pattern: `jq -r 'select(.type=="user" and (.message.content|type)=="string") | .message.content' "$JSONL" | tail -1 | grep -qE '(^|[^/[:alnum:]])/work($|[[:space:]])'` (require `/work` as a discrete token at message start or word boundary, not as a substring of `/working`/`/workflow` etc.; full-file jq scan is O(n) but ~5MB completes in <1s).

### Step 2 — Extract text-only content via jq

To control token cost, project the JSONL to user prompts + assistant text only (drop tool I/O, thinking blocks, system reminders). Cap output at 200KB:

```bash
JSONL=$(ls -t ~/.claude/projects/<YOUR_CLAUDE_PROJECT_SLUG>/*.jsonl | head -1)
jq -r '
  select(.type=="user" or .type=="assistant") |
  . as $o | $o.message |
  if .role=="user" and (.content|type)=="string" then
    "[" + ($o.timestamp // "?") + "] USER: " + .content
  elif .role=="user" and (.content|type)=="array" then
    .content[] | select(.type=="text" and .text != null and (.text | length) > 0) | "[" + ($o.timestamp // "?") + "] USER: " + .text
  elif .role=="assistant" and (.content|type)=="array" then
    .content[] | select(.type=="text" and .text != null and (.text | length) > 0) | "[" + ($o.timestamp // "?") + "] ASSIST: " + .text
  else empty end
' "$JSONL" \
  | awk '/<system-reminder>/{if(/<\/system-reminder>/) next; flag=1; next} /<\/system-reminder>/{flag=0; next} !flag' \
  | head -c 200000 > C:/tmp/work-mem-extract.md
```

(awk drops both same-line and multi-line `<system-reminder>` blocks: same-line case is detected by the inner `if(/<\/.../)` check and skipped without setting the flag; multi-line case uses the open/close flag toggle. jq null/empty `.text` guard prevents empty `[<ts>] ASSIST: ` lines from wasting the 200KB cap. **Known limitation (meta-circularity)**: if assistant text literally discusses or quotes `<system-reminder>` strings as prose — e.g., a QC session reviewing this very spec — the awk filter may false-positive on those lines and over-strip them. Empirical: ~76% line loss on a self-referential QC session vs 0% on a normal work session. Acceptable for production use; if invoking `/work --mem` on a meta-QC session, expect a thinner extract.)

Then `Read C:/tmp/work-mem-extract.md` (Windows forward-slash form; bash redirect and Read tool both accept this; non-protected dir per `security.md` § File Safety; safe to overwrite each call). Sanity-check size before reading: `wc -c C:/tmp/work-mem-extract.md` — if zero bytes, the jq pipeline silently failed (degrade per the consolidated `--mem` tool-unavailability row in Degradation Paths).

### Step 3 — Memory file mtime scan

Compute session start as the earliest timestamp in the extract (first `[<ts>] USER:` line). The timestamp is ISO 8601 (`2026-05-06T19:26:51.407Z`); convert to epoch via `date -d "$ts" +%s` (Git Bash GNU date) or jq `(split(".")[0] | sub("Z$"; "")) + "Z" | strptime("%Y-%m-%dT%H:%M:%SZ") | mktime` (the `.<ms>` fractional-seconds suffix must be stripped first — jq/C `strptime` does not support `%f`; the inner `sub("Z$"; "")` handles the corner case where the timestamp lacks fractional seconds, preventing a double-`Z` after re-appending). For each file matching `~/.claude/projects/<YOUR_CLAUDE_PROJECT_SLUG>/memory/*.md`, compare `stat -c %Y` (epoch seconds) against session-start epoch. Files modified during the session window → list under "Memory/Knowledge Updates" output section with one-line description (use the file's first non-frontmatter heading or `description:` field if present).

### Step 4 — Cross-reference + recovery

Scan the extract for:
- **File paths** — extract two patterns to cover the user's actual filesystem layout (OneDrive folder redirection ON per CLAUDE.md, so paths often contain spaces): (a) backtick-quoted refs `` `<path>.<ext>` `` (greedy capture of anything between backticks ending in a known extension; handles e.g., `` `<your-home>/<your-cloud-folder>/Desktop/file.R` ``); (b) bare paths starting with a known prefix `(C:[/\\]|~/|/c/)` followed by non-quote/bracket characters ending in `.(R|md|py|json|sh|ps1|toml|yml|yaml|tex|qmd|Rmd)\b`. Glob-verify each captured path; if path was Read/Edit/Write target in the transcript but is missing from current conversation context, surface under Completed/Incomplete/Remaining with `[recovered from transcript]` tag.
- **TaskCreate / TaskUpdate** events (search literal `"name":"TaskCreate"` / `"TaskUpdate"` in raw JSONL via Grep on the `.jsonl` file directly, since jq stripped tool_use entries) — recover task lifecycle if TaskList is degraded or empty.
- **Memory file references** — names matching `project_*.md` / `feedback_*.md` / `lessons_*.md` / `ref_*.md` that are **not registered in MEMORY.md's pointer list** (i.e., not listed by full filename anywhere in `MEMORY.md`'s body — those listed entries are on-demand pointers, *not* auto-loaded; the goal is to surface unregistered orphans for the user's awareness). Save as `(filename, mention_count)` tuples (count = total case-sensitive occurrences in the extract); deduped, descending by `mention_count`. The list feeds the broaden hint and `--broaden`'s top-5 selection.

### Step 5 — Output augmentation

- Recovered items get `[recovered from transcript]` tag inside their tier (Completed/Incomplete/Remaining).
- After standard tier output, emit a **Memory/Knowledge Updates** section if Step 3 found mtime-modified memory files.
- Emit a **💡 Broaden hint** line at the end if Step 4 found ≥1 unloaded memory file:
  > 💡 Broaden hint: transcript references `<file1.md>`, `<file2.md>` not registered in MEMORY.md. Re-run `/work --mem --broaden` to load these for fuller context.

### --broaden behavior

If `--broaden` is set, additionally:
- Read **head -30 of `~/.claude/projects/<YOUR_CLAUDE_PROJECT_SLUG>/memory/changelog.md`** (recent variance log; path is user-global, not cwd-derived — safe to hardcode). The user's changelog has a dual structure (a self-described preamble at L1-14, then bullet-format reverse-chronological 前段 with new entries prepended at the top, then H2 chronological 后段 with new entries appended at the bottom). `head -30` covers preamble + ~9 most recent prepend-zone entries (entries are separated by blank lines, so substantive-line count exceeds entry count; varies with spacing — operationally the byte budget in the **Token budget** section below is the relevant figure). If you also want to catch chronological 后段's tail entries, additionally read `tail -30` and dedup; the head-30-only path is the default budget-conserving choice.
- Read each transcript-referenced memory file from Step 4 (cap at **5** by mention frequency; if more, list the rest in the broaden hint as "and N more, not loaded due to budget cap"). If a Read fails for any of the 5 (path typo, permission), skip that file and continue with the remaining; record the skip in the broaden hint.
- Items further enriched by these reads get `[broadened]` tag (combinable with `[recovered from transcript]`).

**Token budget**: extract cap 200KB + up to 5 memory files (~50KB total typical) + changelog head (~36KB typical, varies with entry length — bullet entries can be 1-2KB each on this user's changelog) → bounded ~290KB extra context. If actual extract truncates at the 200KB cap, prepend "[Note: transcript truncated at 200KB; oldest content may be missing]" to the recovered-items section.

## Output Format

Write in the **session's conversation language** (Chinese → Chinese, English → English), including headers. Mixed-language sessions: use the majority language; if roughly equal, default to English.

**Short session** (1-2 exchanges): one-paragraph summary covering what was discussed, files touched, and any actionable outcome. Skip the full template.

**Standard session**: use the template below. **Omit any empty section.**

If context was compressed, prepend: "[Note: earlier context was compressed — coverage may be incomplete]"

```
## Completed Work
- [description] (`file path`)

## Incomplete Work
- [description] (`file path`) — [reason / blocker]

## Remaining Items
### 🟢 Doable — can handle now in this session
1. [item] (`file path`)
2. [user action] [item] (`file path`)

### 🟡 Next Session — needs a dedicated session
3. [item] (`file path`) — [brief reason]
4. [restart] [user action] [item] (`file path`) — [brief reason]

### 🔴 Deferred — cannot act on now
5. [item] (`file path`) — [reason]

(Numbering is continuous across all tiers — user can reference items by number, e.g., "do 1, 3, 5"; if a tier is empty, subsequent tiers continue from the last used number, e.g., 0 green + 2 yellow → number them 1, 2)
(empty tiers omitted; >=3 items in a tier -> group by category)
(If >=2 🟢 items: append "Tip: run `/compact` before continuing to free up context")
(Note: [bracketed tags] are literal output; [bracketed placeholders] are filled in)
```

**With `--mem` flag**, items recovered from JSONL transcript get `[recovered from transcript]`; items further enriched by `--broaden` memory reads get `[broadened]`. Tags stack (e.g., `[recovered from transcript] [broadened]`).

**Optional sections (only with `--mem`):**
```
## Memory/Knowledge Updates
- `<filename>.md` — [first heading or description] (modified during session)

💡 Broaden hint: transcript references `<file1>`, `<file2>` not registered in MEMORY.md. Re-run `/work --mem --broaden` to load these for fuller context.
```

## Classification Rules

- **Completed** = explicitly finished this session (user confirmed, file written, task completed)
- **Incomplete** = started but not finished (task-oriented: "what was started but not done")
- **Remaining** = follow-up work for objects handled this session, including work surfaced but not attempted (object-oriented: "what does this thing still need")
- **Overlap**: fits both Incomplete and Remaining -> put in Incomplete. Remaining may cross-reference but not repeat

## Remaining Items Triage

Place each item into one tier:

- **🟢 Doable** = default tier. Anything that can be done in this session at reasonable quality. Includes multi-step tasks if the current session already has relevant context. Simple user actions (single-step, no judgment/research — e.g., toggle setting, click button) -> tag `[user action]`
- **🟡 Next Session** = only when a hard criterion applies: (1) restart-dependent (`[restart]` tag — e.g., config/hook changes needing reload), (2) external info gap (user must provide data, wait for a reply, or do research first), (3) orthogonal to current session (completely different topic/codebase area, no shared context). Complex user actions (multi-step or requires judgment/research) -> `[user action]`
- **🔴 Deferred** = cannot resolve now — needs more thought, reproduction, external deps, or real-world validation

**Bias rule**: when in doubt between 🟢 and 🟡, prefer 🟢. Context continuity from the current session is valuable; deferring has its own cost (context rebuild, user overhead).

Tags: `[restart]`, `[user action]`. May combine (e.g., `[restart] [user action]`). Within each tier, group by category (Skills / Config / Code...) only if >=3 items.

**Numbering**: Use sequential numbers (1, 2, 3...) that continue across all tiers (🟢→🟡→🔴). Do NOT restart numbering within each tier. This enables the user to reference items by number (e.g., "do 1, 3, 5").

## Formatting Rules

- Each item: one sentence + key file path in backticks (applies to all sections including Incomplete)
- Preserve file path format from session (including full OneDrive paths)
- Read-only report: do not modify files, memory, or task tracking

## Verification

After generating the report, use Glob to spot-check file paths exist on disk (paths with spaces, e.g., OneDrive paths, work correctly with the Glob tool). Annotate non-existent paths with `[path not found]`. (Glob verifies existence only, not session attribution; for git-tracked files, source 3 confirms modifications.)

**Self-review note**: this summary is generated by the same agent that performed the work. For independent review, use `/rus` or `---qc --sub`.

## Degradation Paths

| Failure | Behavior |
|---------|----------|
| TaskList unavailable or empty | Skip, proceed with other sources |
| Not a git repository | Skip git commands |
| Very short session (1-2 exchanges) | One-paragraph summary (see Output Format) |
| Context compressed (long session) | Prepend note per Output Format section |
| File records incomplete after compression | Note `[file records may be incomplete]` |
| No completed or incomplete work | Omit those sections |
| Bash unavailable | Skip git commands; proceed with other sources |
| Glob unavailable | Skip path verification |
| Read unavailable | Skip file state inspection; rely on conversation context and git diff |
| Grep unavailable | Skip pattern search; rely on conversation context |
| `--mem` set but Bash / Read / `jq` / `awk` / `stat` unavailable | Skip `--mem`; emit `[--mem unavailable: <tool> not installed]` and proceed with standard output (the base-tool unavailability rows above already cover non-`--mem` paths; this row is the union for `--mem`'s extra dependencies) |
| `--mem` set but no JSONL match for cwd's project slug | Skip `--mem`; emit `[--mem unavailable: no transcript dir for current cwd]` |
| `--mem` JSONL last-entry timestamp >30 min from "now" | Skip `--mem`; emit `[--mem unavailable: stale or wrong-session transcript candidate]` |
| `--mem` last user message lacks `/work` token (self-anchor fail) | Skip `--mem`; emit `[--mem unavailable: self-anchor mismatch — likely concurrent-session JSONL]` |
| `--mem` extract truncated at 200KB cap | Prepend `[Note: transcript truncated at 200KB; oldest content may be missing]` to recovered-items section |
| `--broaden` set with >5 transcript-referenced memory files | Read first 5 by mention frequency; list remainder in broaden hint with "and N more, not loaded due to budget cap" |
| `--broaden` Read fails on a memory file (path typo, permission) | Skip that file, continue with remaining; append `[N skipped: read failure]` note to broaden hint |
| `--broaden` changelog.md Read fails (deleted, renamed, permission) | Skip changelog enrichment; proceed with memory-file reads; note `[changelog unavailable]` in output |
| `--broaden` set without `--mem` | Treat as `--mem --broaden` (don't error) |
