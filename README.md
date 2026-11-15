# my-agent-tools

**English** · [中文](README-zh.md)

Reusable tools (e.g., skills and commands) for AI agents (e.g., Claude Code), synced across devices.

## Structure

```
skills/
  <skill-name>/
    SKILL.md      ← skill prompt template (EN)

commands/
  work.md         ← slash command (/work)
  handoff.md      ← session handoff generator (/handoff)
  rus.md          ← lightweight self-review "r u sure?" (/rus)
  prompt.md       ← session continuation prompt (/prompt)
  pre-compact.md  ← context backup before /compact (/pre-compact)
  necess.md       ← 5-gate necessity review of Claude's own proposals (/necess)
  brief.md        ← enhanced Decision Brief generator (/brief)
  days.md         ← execute my last recommended option (/days)
  explain.md      ← plain-language translator (/explain)
  meta-think.md   ← step-back strategic meta-review (/meta-think)
  auto-run.md     ← autonomous task completion with safety bounds (/auto-run)
  checkpoint.md   ← checkpoint before a manual /compact (/checkpoint)
  user-action.md  ← list everything waiting on you (/user-action)
  update-progress.md ← refresh project snapshot files (/update-progress)

scripts/
  qc_sub_rotate.py ← qc --sub working-dir rotation (installed to ~/.claude/scripts/)
  autorun_prune.py ← /auto-run run creation, inventory and log retention (installed to ~/.claude/scripts/)
  checkpoint_notes.py ← /checkpoint overflow notes and /pre-compact backups: naming, pruning, retirement (installed to ~/.claude/scripts/)
  work_snapshot.py ← /work snapshot directory: ownership scan, snapshot path, staleness probe and retention (installed to ~/.claude/scripts/)
```

## First-time setup (new device)

```bash
git clone https://github.com/peiyuan-ran-huang/my-agent-tools.git ~/my-agent-tools
bash ~/my-agent-tools/sync.sh
```

## Update (existing device)

```bash
bash ~/my-agent-tools/sync.sh
```

## Skills

Every skill is invoked by an explicit `/name` slash command; natural-language paraphrases don't trigger them.

| Skill | Trigger | Description |
|-------|---------|-------------|
| qc | `/qc [target] [criteria] [--loop [N]] [--sub] [--lite] [--sonnet\|--haiku\|--gpt] [--hybrid] [--ds] [--resume]` | Five-dimensional QC review (correctness / completeness / optimality / consistency / standards). Supports loop mode, subagent counterfactual, lite mode, and cross-model (GPT, DeepSeek) verification. EN + ZH bilingual. |
| audit | `/audit [target] [--focus X] [--out path] [--lang zh/en] [--lite]` | Multi-round deep audit with parallel subagents across 3 phases: plan → dispatch → merge. Supports focus areas, output path, language override, and lite mode. EN + ZH bilingual. |
| sharingan | `/sharingan <source> [--target <category>] [--auto] [--dry-run] [--no-ref] [--explore] [--no-explore] [context...]` | Self-optimization via external resources. 10-phase workflow to extract insights from URLs, repos, or local files and apply them to Claude Code config. Dual EXIT POINTs, built-in QC, security preflight. EN + ZH bilingual. |
| relay | `/relay <init / status / work / done / log>` | Cross-session project state manager for multi-session academic projects. File-based state (`.relay/` directory) tracks tasks, contracts, and decisions across sessions. Supports paper / revision / analysis / proposal / code project types with config-driven domain adaptation. |
| know-unknowns | `/know-unknowns [target] [--<coverage%>] [--focus "<topic>"] [--change [<range>]] [--save] [--verify]` | Quiz-based blindspot diagnosis on a work artifact you specify — finds what you don't know you don't know, explains each gap, and flags suspicious points in the artifact as a by-product (a QC aid, not a QC replacement). Grows a user-local pitfalls calibration file via a user-approved Evolution protocol. EN core; quiz prose follows the session language. |

## Commands

Lightweight single-file tools that complement the skills above.

| Tool | Trigger | Description |
|------|---------|-------------|
| work | `/work [--mem] [directive]` | Session summary (completed, pending, remaining items, numbered) plus a snapshot of that list to disk for post-compact recovery; a free-text argument runs as a directive afterwards, and `--mem` adds deep recovery (v2.4.1) |
| handoff | `/handoff [path]` | 4-phase session handoff document generator with QC review |
| rus | `/rus [--N]` | Critical self-review ("r u sure?") of last response — angle rotation (four lenses, including a check against rulings and standing rules) + 3-dim check + optional N-pass counterfactual aggregation (v1.5.0) |
| prompt | `/prompt [desc] [--file [path]]` | Session continuation prompt generator (v0.3.8) |
| necess | `/necess [--N]` | 5-gate necessity review of Claude's own proposals — guards against action bias and drilldown trap; KEEP / REFINE / RETRACT per proposal, 5 independent passes by default (set via `--N`), rulings you already gave are out of scope (v1.2.1) |
| pre-compact | `/pre-compact [topic hint]` | Pre-compaction context backup — extracts critical context-only content before `/compact` to prevent loss (v0.3.0) |
| brief | `/brief ["hint"] [-N] [--N] [--map] [--batch]` | Enhanced Decision Brief generator — detects explicit/implicit decision points, checks rulings you already gave, self-reviews with `/rus`-style multi-pass (default 5, set via `--N`), and translates to plain language; outputs a Brief you can act on without reading the full analysis. `--batch` emits AskUserQuestion fields instead of boxes; `--map` restores verbatim source quotes (v0.2.1) |
| days | `/days ["" \| A \| 1 \| caveat]` | "Do-as-you-suggest" shortcut — affirms and executes the recommended option from the last Decision Brief (empty arg), a specified option (letter/number), or the recommendation with an inline caveat (freeform text). Not a QC-depth bypass (v0.1.0) |
| explain | `/explain [target]` | Plain-language re-explanation of technical output — preserves every number/path/term, swaps jargon for analogies; does not add claims, shift stance, or translate between languages (v1.0.1) |
| meta-think | `/meta-think [hint] [--deep] [--multi]` | Step back from in-flight tunnel-vision — a senior-reviewer persona runs a first-principles meta-review of project/goal/plan/execution and outputs ROI-ranked recommendations. `--deep` = multi-turn Q&A; `--multi` = 3-perspective synthesis (v0.3.5) |
| auto-run | `/auto-run [--notify] [--lite] [scope]` | Autonomous task completion — runs the current in-session task to the end with safety-bounded decision autonomy: deep self-review at routine forks, pause with an enhanced Decision Brief at major forks; full audit trail. `--notify` pings on every pause and on completion; `--lite` routes the completion judge to a lighter model. Needs `scripts/autorun_prune.py` (v2.1.1) |
| checkpoint | `/checkpoint [focus note]` | Checkpoint before a manual `/compact` — captures session state into a resume-ready CHECKPOINT block and drafts a focused `/compact` command so work continues cleanly after compaction. Writes at most two bounded files (an overflow note in a scratch directory; a tentative-knowledge observation — see below) and prunes its own older notes in that scratch directory; hands the manual `/compact` + continue steps back to you (v1.6.1) |
| user-action | `/user-action [--blocking \| --later] [--list]` | Lists every pending item only you can act on — decisions to make and things to run, fetch or approve — split into ⛔ BLOCKING (something is waiting on you) and 🕒 LATER / DEFERRED, numbered, each with a verbatim quote of where it came from. Decisions are expanded as `/brief --5` boxes, actions as a where / what / command / afterwards recipe whose command is quoted verbatim or marked not runnable; a source it could not scan is declared rather than read as zero. `--list` gives the bare index. Read-only: writes no file (v0.2.0) |
| update-progress | `/update-progress [--dry-run] [what changed]` | Refreshes a project's snapshot-type guidance files (CLAUDE.md / AGENTS.md / a status doc) so they state where the work stands now: it replaces, never appends. Bare = changes since the last run (from git, or file times outside git); free text = only the changes you describe, each checked against disk or git first. Edits the matching sections in place (or one generated block when no section fits), fixes stale mentions of renamed or deleted paths, and keeps a one-line marker recording the baseline; `--dry-run` prints the plan and writes nothing (v0.1.5) |

## Assumptions & known characteristics

All of these tools were developed and are used on my own device's harness. They are meant to be self-contained, but in very few cases a tool may reference a supporting file I overlooked when publishing. If you come across one, please open a PR or contact me directly and I'll add it.

These tools were authored for a bilingual (English/Chinese) Claude Code power user. They work out of the box, but a few features assume personal-config conventions and degrade gracefully without them:

- **Verification-depth ladder** — `/brief`'s escalation pointer (the ladder's L4 `--sub` form) references the author's personal `~/.claude/CLAUDE.md` workflow ladder (loaded at session start, so nothing is read from disk), while `/meta-think`'s per-recommendation L-level mappings additionally reference a `ref_verification_depth_ladder.md` memory file. Without those, these features simply don't fire. The `<YOUR_CLAUDE_PROJECT_SLUG>` path in `/meta-think` output is a placeholder for your own memory directory, so use your own judgment on verification depth.
- **Extraction self-check at hand-off** — `/work` (in its session review) and `/checkpoint` (in its final phase) run the same check; the details below are `/checkpoint`'s. `/checkpoint`'s final phase runs a Tier-1 "did this task produce something reusable?" check whose definition lives in the author's personal `rules/claudeception-activation.md`, and a positive result records one observation under your own `~/.claude/skills/claudeception/memory/tentative/` (part of the `claudeception` skill, which is not published here). That write lands inside `~/.claude/`, so it surfaces a permission prompt, as the note prune does. Without the rule file the check has no definition and does not run. With the rule file, the write may still be refused or fail, and the command then takes its own stated fallback: the observation is condensed into the drafted `/compact` argument, to be recorded after you resume. **In both of those cases the command re-emits the CHECKPOINT block and the drafted `/compact` one more time**, marking the earlier pair superseded, so that the fallback text actually reaches the post-compaction session — copy the **last** pair, not the first. What is unaffected either way is the capture itself, the overflow note and its retention pruning.
- **Helper scripts behind `/qc`** — since qc v3.7.0, every `--sub` round prepares its working directory with `python ~/.claude/scripts/qc_sub_rotate.py <id>`, which moves the old directory into a 7-day holding area instead of deleting it. That script **is published** here (`scripts/`), and `sync.sh` installs it to `~/.claude/scripts/`. An existing copy that differs is left alone, so to take a newer version of the script, delete your installed copy and re-run `sync.sh`. Without the script no `--sub` dispatch gets its working directory: a panel arm or a non-loop `/qc --sub` falls back (a bare-`--sub` Opus panel arm first tries a DeepSeek arm, which needs the same directory) to an inline counterfactual (`[degraded: inline fallback]`) and loses its context isolation, but the Opus gate of a `--loop --sub` run never falls back to inline, so that loop pauses (`gate-undispatchable`). Like the rest of qc's `--sub` paths (`/c/tmp/...`), it assumes Windows with Git Bash. Other helpers qc names are **not published**. `qc_roster_append.py` runs before each `--loop --sub` panel or gate dispatch to freeze the panel roster; qc's spec allows no other way to write that record, so without the script (or your own replacement) a `--loop --sub` run has no lawful route past that step. `qc_round_log_append.py` and `qc_round_log_archive.py` run at loop exit to write and mirror the author's loop-effectiveness logs; when they are missing that step is skipped without blocking (`[degraded: round-log skipped]`). `dsh_verify.py` (run under Python 3.14+) plus the DeepSeek Harness CLI (`dsh`) are needed for the `--ds` DeepSeek arm, and the Codex CLI with a `verify` profile for `--gpt` / `--hybrid`; when those are missing, the cross-model arms take qc's own degradation paths. Since v2.0.0, `/auto-run` creates each run and prunes old audit logs with `python ~/.claude/scripts/autorun_prune.py`, also published here and installed by `sync.sh` the same way; without it `/auto-run` cannot create its run directory and pauses at pre-flight. Its retention moves stale runs into a `_trash/` holding area under `C:/tmp/auto-run-logs/` and deletes them only after a 7-day window, and `python ~/.claude/scripts/autorun_prune.py --selftest` checks that behaviour in scratch directories. `/qc` and `/auto-run` also name some of the author's maintenance scripts and personal `rules/` files (for example `rules/model-effort-routing.md`, `rules/security.md`); read those as pointers to your own equivalents.
- **Decision-Brief box language** — `/brief` and `/meta-think` render the Decision-Brief *box* in your **session language** (English session → English box; Chinese session → Chinese box), so it matches the surrounding analysis. The author's own local copies keep the box always-Chinese as a personal convention; these published versions follow the session language so they read naturally for colleagues working in English. `/auto-run` has not been adapted: the Decision Brief it emits when it pauses is still in Chinese.
- **Session-language messages** — where a tool carries a Language rule (`/brief`, `/explain`, `/meta-think`, `/user-action`), edge-case degradation and fallback messages follow your session language, so an English session gets English. `/handoff` and `/prompt` close their review with an evidence line that likewise follows the session language. Tools without one leave their prescribed strings as written: `/checkpoint`, for instance, fixes the CHECKPOINT block's `USER ACTION` wording (`none — nothing is blocked on you`, `unknown — …`) in English by design, because the command matches those strings literally to tell an answered row from an unanswered one.
- **`/user-action` leans on the other commands and on the author's rules** — it expands decisions by applying `commands/brief.md` (so `/brief` must be installed; without it the command falls back to a plain Decision Brief and says the self-review did not run), reads `/work`'s `[user action]` tag and `/checkpoint`'s user-action segment, and points users at `/days`. Its sources also name the author's personal `CLAUDE.md` pause list (§ Workflow ③), `rules/work-snapshot-activation.md` (its snapshot-selection steps, used after a `/compact`), `rules/research-data-policy.md` (the user-only `mirror` commands, and never probing a non-C path), `rules/security.md` (deny-list negotiation), `/skill-vetter`, and a `verify-inherited-state-before-acting` principle; none of these is published here, so read them as pointers to your own equivalents. A source the command cannot read is reported as "coverage not established" rather than as an empty result. Its whole roster (tier headers, field labels, status markers) follows your session language; the author's local copy is always Chinese.
