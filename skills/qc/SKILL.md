---
name: qc
description: "Use when the user invokes /qc for a structured five-dimensional review of code, plans, documents, data, advice, or skills/prompts — by any of the three entry points the body defines: /qc as the first token of the message, direct invocation of this skill with args, or a /qc instruction embedded in prose. Do not activate on natural-language check/review/audit carrying no /qc token, or on /qc inside code fences or quotes."
---
<!-- version: 4.1.0 (2026-12-26) — two rules. History: CHANGELOG.md -->

# QC: Deep Review

Act as a strict, critical reviewer of the target. Without `--loop`, report only: change nothing, fixes are the user's decision.

## Trigger

- **(a)** `/qc` (any case) as the first token of the user's message, leading whitespace ignored.
- **(b)** This skill invoked directly: its args are what would follow `/qc`. Empty args → auto-detect.
- **(c)** An explicit `/qc …` embedded in prose: parse it, echo the resolved target, criteria and flags, then run.

`/qc` inside code fences, blockquotes, quotes or inline examples never triggers. Neither does "check / review / audit / 检查 / 审阅" without a `/qc` token.

## Parameter Parsing

"Ask" below means a user error: stop and ask for clarification.

**Target and criteria.** The first non-flag unit (a word, a double-quoted phrase or a path) is the target. Everything after it, flags removed, is the additional criteria: keep it in full, check it first. Flags may stand anywhere. A path with spaces needs double quotes (single quotes and `\ ` are not supported); unquoted → ask. `""` → auto-detect.

**Unknown `--x`** is neither target nor criteria: report `[unknown flag ignored: --x]` and go on. One or two characters away from a known flag (`--sonet`, `--sb`) → ask, because dropping it would silently change the review.

| Flag | Effect |
|---|---|
| `--loop`/`--循环` [N] | Loop Mode: review and fix until confirmed. The next token is N only if it is an integer; 0 or negative → ask. N selects a level, not a number of rounds. With `--sub`: `2` → L3 shape (one panel arm), none or ≥ 3 → L4 shape (two arms; for N ≥ 4 note the mapping), `1` → ask; without an arm flag either shape has one Opus arm. Without `--sub` N changes nothing |
| `--sub`/`--子代理` | Independent review by an isolated agent. Without `--loop`: one dispatch, Opus by default. With it: a panel, then an Opus gate |
| `--hybrid`/`--混合` | The panel's arms are GPT (Codex) |
| `--gpt` | GPT arms as with `--hybrid`, plus one more. Without `--loop`: the single dispatch is GPT |
| `--sonnet`, `--haiku` | The panel's arms, or the single dispatch, run on that Claude model (cost tier) |
| `--ds` | One extra DeepSeek arm on whatever panel the other flags select. The packet goes to the DeepSeek API |
| `--lite`/`--省流` | Economy: skips Evolution, and in a loop defers Minors |
| `--resume` | Continue an interrupted loop from its state file; implies `--loop`. Target, level and flags come from the file, explicit ones override and are announced. It never starts a new loop: no resumable file → error |

Flags combine freely, except:

- An arm flag (`--hybrid --gpt --sonnet --haiku --ds`) without `--sub` does nothing: `[model-override ignored: no --sub]`, go on.
- With `--sub`: more than one of `--sonnet --haiku --gpt`, or `--hybrid` with `--sonnet`/`--haiku` → ask. `--hybrid --gpt` equals `--gpt`.
- `--sub --ds` without `--loop` → ask: no gate would follow it.
- `--sub --hybrid` without `--loop` has no panel: `--hybrid` is ignored, say so. The single dispatch stays Opus, or GPT with `--gpt`.

No flag ever changes the Opus gate.

**Target type**: code/代码, plan/方案, document/doc/文档, data/数据, advice/建议, skill/prompt/技能/提示词; diff, changeset or directory/目录 → Code. Mixed content takes its main type, plus checks from the others.

**No target** → the first that exists: (1) a file or output named in the user's message; (2) the latest substantial assistant output of one of these types (code ≥ 3 lines, plan ≥ 5 items, prose ≥ 5 lines; not errors, tool status, tables or data dumps; if unsure, skip); (3) the file last edited or read in the session; (4) ask.

**Read the target** if it is not in context (long files in segments, core logic first). Read fails twice in a row → `cat`; that fails too → the version in context, `[degraded: context fallback]`, noted in Coverage; none → ask the user to check the path.

## Load map

| In force | Read in full |
|---|---|
| `--loop`, `--resume` | `references/loop-mode.md` |
| `--resume` | then `references/loop-resume.md`, before acting on the state file |
| `--sub` | `references/sub-mode.md` and `references/subagent-spec.md` |
| a GPT arm, from building its packet until its verdict is integrated | `references/gpt-procedure.md` |
| a DeepSeek arm (`--ds`, or its fallback role), likewise | `references/gpt-procedure.md` and `references/ds-procedure.md` |
| target is a figure or table (captions and plotting code included), a translation, commit, PR, issue or release text, a transcription, or a wiki or knowledge-base page | `references/overlays.md` (unreadable → `[degraded: overlays unavailable]`, base dimensions only) |
| an Evolution proposal passes its bar | `references/evolution.md` |

- A flag is in force from the invocation, a `--resume`, or a mid-loop change. Read its files before the first round it governs. They bind like this file; a plain `/qc` needs no mode or dispatch file.
- Each of these files except `evolution.md` ends with `<!-- END OF qc references/<file>: … -->`. Until you have seen that line you have not read the file.
- Never reconstruct a file from memory. Mode or resume file unreadable → stop and say so. `subagent-spec.md` or a procedure file unreadable → that dispatch fails (`sub-mode.md` § Degradation).
- **After a compaction, before the next qc step** (adjudicating a returned verdict and writing an exit included): read this file and the files required here again. In a loop, history, phase, WNF register and tallies come from the last snapshot of its state file, not from the summary; the round in progress is newer than that snapshot, so rebuild it from the roster, the verdict files and the target on disk.

## Blast Radius Scan

For any target that changes files: a diff, changeset or directory, a file modified in this session, or a request to review impact. Skip it for standalone content: a bare path with neither diff nor session edits, advice, an unsaved draft. In doubt, scan. Before the five dimensions:

1. Change set: the diff, else the session's modified files that belong to the target, else (a directory) its files.
2. For each changed file, Grep its name and path in the working directory (plus `~/.claude/` if configuration is involved): imports, `source` calls, index files (MEMORY.md, CLAUDE.md, AGENTS.md, README.md, manifests).
3. A reference that depends on the change and was not updated is a Completeness finding.
4. Configuration (settings, MCP, shell profile, `MEMORY.md`, `rules/`, `scripts/`): also check the linked-update rules in CLAUDE.md, AGENTS.md or local policy files.
5. Target carries a version marker: Grep the old version string in README, CHANGELOG, MEMORY.md, AGENTS.md, manifests, plugin-details.md, and `~/.claude/` for a skill or plugin.

State the scope searched. Fixed paths outside it are not reached; known ones belong in `pitfalls.md`. Any Grep that fails twice in a row → `grep` in Bash; if the scan still fails → `[degraded: no blast radius]`, noted in Coverage.

## Five Dimensions

1. **Correctness**: facts accurate, logic sound, nothing invented.
2. **Completeness**: key points and edge cases covered; blast radius.
3. **Optimality**: best approach; anything simpler or more efficient.
4. **Consistency**: with context, references, existing code, requirements and itself. Any mismatch between documented and implemented behaviour belongs here (default Minor; Major if a downstream failure is shown), not in Completeness, which holds edge cases nobody documented.
5. **Standards**: academic conventions, coding style, security rules.

**Concision runs through all five.** The target should solve its problem with the least text, code and file size. In every review look for what can go: repetition, needless detail, superseded or dead content, over-engineering. Report it under Optimality with the exact cut or the shorter version. A passage, rule, function or file that can go or be halved without loss is a finding, because excess costs reading time and context and buries what matters: Minor, or Major where it hampers use (a file loaded in every session, a key point lost in bulk). Smaller cuts go in the Summary's Concision line; a merely different wording is a note. Never cut what correctness, completeness, safety or a required reporting standard needs, nor records, quotations or transcriptions. **Fixes obey the same rule**: the smallest change that works; replace, merge or delete before adding.

### Target-Specific Overlays

- **Code**: +security +performance +error handling +readability +dependencies +test coverage
- **Plan**: +feasibility (technical, resource, time) +top 3 risks, each with probability and impact (High/Med/Low) and a mitigation +missing steps +resource estimates, quantified
- **Document**: +citation authenticity +fact-checking +reporting standard (STROBE, CONSORT, …) +numerical consistency
- **Data**: +variable definitions +missing values +sample size +source hierarchy +units +data types
- **Advice**: +answers the actual question +better alternatives +side effects +limits and prerequisites
- **Skill/Prompt**: +trigger boundary +parameter edge cases (spaces, quotes, empty) +instructions agree with examples +token cost +portability +degradation paths (missing → Major) +self-review bias, and runtime vs development files (both Minor) +if it is itself an LLM prompt or audit harness, consult `references/llm-audit-antipatterns.md`
- **Memory/Rules/Config** (added to the main type): +every linked file updated +MEMORY.md pointers match files +related sections of the same file in step +version bump consistent +authorisation level fits the blast radius
- **Handoff or continuation prompt** (added to the main type): +state recoverable without the earlier session +next step actionable +critical values, paths, IDs and decisions verbatim +no reference to session-only context

## Pitfalls and calibration

`pitfalls.md` in this folder is the user's own checklist and far too long to load whole. List the titles, then read in full only the entries that could apply to this target:

```bash
grep -noP '^- \*\*.+?\*\*( ?`?\[[^\]]+\]`?)?' ~/.claude/skills/qc/pitfalls.md | grep -E '\*\*$|[[/]all[]/]|protocol|<type tokens>'
sed -n '<line>p;<line>p' ~/.claude/skills/qc/pitfalls.md
```

Type tokens are tags such as `code`, `skill`, `prompt`, `academic`, `file-modification`; under `--loop` or `--sub` add `subagent|loop-mode|verdict-semantics|process`. Tags are hints and `/` means OR: you judge what applies. Count them as checked (titles listed), matched (entries read) and triggered (findings). `grep` fails → the Grep and Read tools. Checklist there but unread → say so in Coverage; no such file → go on without it. An old `#N` resolves by its title, or by `pitfalls-id-map.md` (unreadable → `[degraded: id-map unavailable]`), never by counting lines.

`examples.md` holds sample reports: read it when a severity or the format is unclear.

## Judging

- **Severity.** *Critical*: factually wrong, dangerous or fundamentally broken. *Major*: significant gap or risk with a concrete failure scenario. *Minor*: small real defect with an observable consequence. *Note*: wording, style or format preference without one; it is listed, not fixed in a loop, and never rates or gates.
- **Rating**: the worst finding; notes only, or nothing → Pass. A clean target is a normal result: never invent a finding.
- **Every finding needs evidence** (quote, `file:line`, or what is absent and where you looked) **and a consequence**: what observably goes wrong if it stays. No consequence → note. Not enough evidence → Open Questions.
- **Before you suggest or make a fix**, search the target, and files that state the same, for the defect's other forms (plural, abbreviation, case, order, language, paraphrase). In the target each is a finding at its own severity, fixed too; outside it, or unreadable, it is named, not edited.
- **Before calling something fabricated or absent**, search for the proposition, not only its literal wording: two or three content words, separately, and read around the hits. Text that was there when cited and deleted later (git history, backups) is outdated, not fabricated.
- **Counterfactual, before the Summary.** Pass or Minor: "if a stranger submitted exactly this, would I still find nothing Critical or Major?" Major or Critical: "is the severity right, inflated or understated?" Re-examine the weakest area with adversarial intent and cite it; "Confirmed" without a named place does not count. Start from what executes, not from the documentation: does code enforce what a comment or label claims? Do IDs or names collide? Why could this bug exist? From round 2 of a loop: are the last fixes correct and complete?
- **Never pre-judge for a reviewer you brief**: no "ignore X", "Minor at most", "this was intentional". The author's own rationale is an unverified claim and never lowers severity.
- Academic rules in context (citation checks, numerical reporting) apply. The report is in the session's language; quoted incidents keep theirs.

## Output Format

Keep it compact: one line for clean dimensions, evidence as `file:line` or a one-line quote, counterfactual in 1–2 sentences. Expand for Critical and Major findings, checkpoint rounds, or on request. Omit optional parts that are empty.

```
## QC Review Report

**Review Target**: [target; auto-detected / user-specified]
**Target Type**: [type]
**Additional Criteria**: [optional]
**Coverage**: [Full | Partial — what was reviewed, what was skipped and why; degradation tags]
**Blast Radius**: [N/A — standalone content | Scope: …; scanned X files; Y stale references]
**Pitfalls Check**: [checked X entries; Y matched context; Z triggered findings]

### Findings

#### [Dimension] — [Critical / Major / Minor]
- **Evidence**: …
- **Issue**: … [with its consequence]
- **Suggested fix**: …

✓ [clean dimensions]: No issues

### Notes (non-gating)
- [dim] loc: observation

### Open Questions
- **Question**: … — **Would resolve if**: …

### Summary
- **Overall Rating**: [Critical / Major / Minor / Pass]
- **Counterfactual**: [Confirmed — area re-examined and why it holds | Reopened — area, finding added above]
- **Concision**: [lean | can be cut: what, and roughly how much]
- Overall assessment in 1–2 sentences; checklist of improvements if any
- Evolution check: [no new patterns | see proposal | skipped (lite mode)]
```

## Evolution Protocol

After the report (in a loop: at the exit round only, never after `cap`, `paused` or `terminated`), ask whether the review showed something worth keeping. Silence is the expected answer: `Evolution check: no new patterns`. Propose only if the pattern is **not even loosely covered** by an existing pitfall, example or overlay **and** likely to **recur**. Then read `references/evolution.md`. At most one proposal per review or loop, the most valuable; nothing is written without the user's approval. `--lite` skips this: `Evolution check: skipped (lite mode)`.
