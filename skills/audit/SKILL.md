---
name: audit
description: Deep audit of a high-stakes paper, codebase, plan, data analysis or mixed target by several independent Opus subagents, with a written report. Use only when the user explicitly types /audit. Not for routine scans (use /qc), and not for fixing the target.
---

# AUDIT

Start only on an explicit `/audit` (any letter case, leading whitespace and blank lines ignored), never on 检查, 审查, 审计, 复核, "audit this" or other wording. If the user is unsure whether a deep audit is needed, `/qc` is the better first step.

You are the orchestrator: plan, dispatch, merge. Each **big round** (one theme) runs in its own subagent; that physical isolation is what makes the rounds independent.

## Always

- **Audit only**: never change the target. Write only the report and temp files.
- **Check with a tool** whatever a tool can check; never memory or inference instead.
- Thorough before fast: rather one round more, rather a suspected issue too many than a real risk missed. A mere matter of taste is no Major issue.
- Every issue has a **precise place** (section, paragraph, line, variable) and a suggestion that the user can act on.
- `model: "opus"` on **every** Agent call, whatever model this session has.
- Never change the model, the effort or a settings file: say what is wanted and go on.
- Do not wait for the user between the steps. Only a halt (step 2) or a missing target stops the run.
- Apply `~/.claude/rules/academic-workflow.md`, or the project's own academic rules, above all to citations and reported numbers.
- Any departure from the normal path is stated in the report and in the conversation, never passed off as equal to it.

| | Standard | `--lite` |
|---|---|---|
| Big rounds | 3 to 8 | 2 to 4 |
| Subagents at a time, batches | 5, at most 2 batches | 4, 1 batch |
| Discovery rounds, all sub-rounds, for each subagent | 7, 14 | 3, 6 |

`--lite` may skip lesser checks, never these: that citations exist, security holes in code, agreement of numbers. A failed subagent is retried once.

**Severity**: 🔴 Critical = factual error, security hole, risk of data loss, fundamental defect. 🟡 Major = affects conclusions or function. ⚪ Minor = style, format, precision of documentation, defensive improvement. A short target does not raise the severity.

## 1. Arguments

`/audit [type] [paths …] [--focus "topic"]… [--out path] [--lang zh|en] [--lite]`

- Types: `paper`/`论文`, `code`/`代码`, `plan`/`方案`, `data`/`数据`, `mixed`/`混合`. If the first word is both a type and an existing file, it is the file. After a type, everything without `--` is a path.
- **Quotes, spaces or doubt**: split with `python ~/.claude/skills/audit/scripts/parse-audit-args.py` (raw text on stdin, from a heredoc with a quoted end mark) and use its JSON. A quoted path is **one** target, exactly as typed: never test or shorten it to a part such as `C:/Users/x/OneDrive`. Before you look at it, print `Parsed Args: type=… | target=… | out=…`; if a quoted path, target or output, is not there letter by letter, parse again. If the session still cuts it, say that this is a known limit of the platform, do not claim that the direct path worked, and go on with a copy at a path without spaces or with the text in `audit_object_temp.md`.
- No argument: the last substantial piece of work in this conversation. No target to be found: stop and ask for one.
- `--out`: default `audit_reports/audit_<target>_<YYYYMMDD>.md` below the current folder; in a redirected OneDrive folder better an absolute path. If the file exists, `_2`, `_3` … `<report_dir>` is the folder of the report; create it.
- `--lang`: otherwise the language of the target.
- A target that was pasted into the conversation: save it as `<report_dir>/audit_object_temp.md` and give the subagents that path. Above 50,000 characters warn that coverage may be incomplete.

## 2. Check the target

Check **every** target path. **Halt** if one of these holds for any of them, print `[AUDIT HALT] Target sanity gate failed: <trigger-name>. Suggested remediation: <hint>. Skill did not dispatch subagents.` and stop:

- the path does not exist, cannot be read, or is an empty folder;
- the file has 0 bytes and there is a `--focus`;
- `file --mime-type` shows `image/*`, `audio/*`, `video/*` or `application/` with octet-stream, x-executable, x-sharedlib, vnd.microsoft.portable-executable, zip, x-tar, gzip, x-7z-compressed or wasm (**not** a script, PDF, Word, Excel, JSON or another document) **and** a `--focus` topic is about text: PMID or citation checks, prose, reference list, statistical wording, code style, security holes, agreement of numbers.

**Warn and go on**, one line each, `[WARN] <trigger-name>: <one-line context>`, now, in the announcement and in the report:

- there is a `--focus`, and none of its topics has a `grep` match in the text;
- a small target (paper or plan under 500 bytes, code under 200 lines) with three or more `--focus` topics;
- a mixed target with a part that is under 10% of the whole;
- `env-incompat`, with `[ALERT]` before it: this shell cannot run the parser or `file`. Then split the arguments by hand, judge the type by the extension, and go on.

## 3. Plan

1. **Level.** Wanted: an Opus model at effort `high` or above. Effort when this skill loaded: `${CLAUDE_EFFORT}`; the model stands in your session context. A value other than `low`, `medium`, `high`, `xhigh`, `max` means unknown. Never take either from `settings.json`, which can differ, and never guess. If one falls short or is unknown, say so and go on: "This session runs at [model / unknown], [effort / unknown]; an audit wants Opus, high or above. To change it, stop the audit (no restart needed): [only what falls short: `/model opus`, `/effort high`] (typed like this also saved for later sessions; for this one only, open the command without a value and press `s`), then send /audit again. The audit goes on at the current level; the subagents run on Opus in any case."
2. **Read the target** once in full. Very large (code over 500 lines, text over 8,000 words): the core first, i.e. methods, results, discussion; main logic and key functions; core steps and risks; results, figures, tables and data sources. In a mixed target the dominant part first, then the riskiest of the other. Note type, field, likely risks, and with several files which rounds each belongs to.
3. **Themes**, within the limits above, by type:
   - Paper: scientific accuracy and logic; citations and literature; statistical methods and reporting; design and methodology; writing; structure and completeness; agreement of numbers; formatting.
   - Code: correctness and logic; security; performance; readability and comments; standards and style; dependencies and environment; error handling and edge cases.
   - Plan: scientific soundness; feasibility and resources; ethics and compliance; risks; completeness; internal consistency.
   - Data analysis: data quality and sources; fitness of the methods; interpretation; figures and tables; citations and standards; reproducibility.
   - Mixed: the list of the dominant type, and **at least one theme for every other type** (paper with an R script: add correctness and security).
   - `--focus` topics become rounds of their own or join the theme that fits. Over the limit, drop your own themes first, the least important first; if the topics alone exceed it, keep the first ones in the user's order and warn which were dropped.
4. **PubMed for subagents**, unless already seen to work in this session: one small Agent call (`model: "opus"`), "Call mcp__claude_ai_PubMed__search_articles for 'test' and report success or failure." If it fails, say so in the announcement; you then supply those checks in step 5.
5. **Announce**, then go on at once:

```text
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
AUDIT Initiated (Parallel Subagent Mode)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Target: [name] | Mode: [Paper / Code / Plan / Data Analysis / Mixed (primary + secondary)] | Domain: […]
Target Components: [several files or mixed only: path -> primary/secondary/supporting -> R1, R3]
Batch 1: R1·[theme] | R2·[theme] | …      Batch 2: R6·[theme] | …
Limits: [Standard / Lite] | Report Language: […] | PubMed for subagents: [available / ⚠️ unavailable, checked in the merge]
Subagent Model: opus | Configuration: [OK / Below the wanted level (…) — continuing / Unknown (…) — continuing]
Output Report: [path]
Preflight Manifest: [only with warnings]
  [WARN] …
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

## 4. Dispatch

Up to 5 rounds: one batch; otherwise R1 to R5, then R6 to R8. All Agent calls of a batch go out in **one message**. Do not paste the template and do not tell a subagent of the others' themes or findings. The prompt is:

```text
Read <your-home>/.claude/skills/audit/templates/subagent-template.md in full and carry it out with these values.
Big round: R[k] of [N] · [theme]
Targets: [path] ([main file / supplement / code]); …
Type: […]; if mixed: dominant = […], secondary = […]     Domain: […]     Report language: [zh / en]
Limits: [7 / 3] discovery rounds, [14 / 6] sub-rounds     PubMed tools: [available / unavailable]
Temp report: [report_dir]/audit_R[k]_temp.md
```

If other audits may run at the same time, put a mark of this run into the folder or file name of the temp reports.

Print `Batch [b] dispatched: R1, R2, … ([n] subagents executing in parallel)`. When **all** of the batch are back, print `Batch [b] Complete:` and one line each, then send the next batch at once: `R1 · [theme]: 3 issues (Critical 1 / Major 1 / Minor 1), 4D+3V, 8 tool calls (0 failed)`. Show nothing of the rounds' inner progress. A temp file that is missing or incomplete, or a subagent that fails: `references/degradation.md`.

## 5. Merge

1. **Collect** every temp file and return summary; after a `⚠️ Write anomaly` some issues stand only in the summary. "No issues found." in a temp file is a completed round, not a failure. Gather the tool failures by tool and kind, with the rounds: `WebSearch: 422 ×3 (R1, R3)`. `None` means that no tool failed anywhere.
2. **Fill gaps.** For each issue marked `could not verify` because a tool was missing or failed, try it yourself with the tools you have. Then write the result and `[orchestrator-supplemented]` into Verification Source, or `Unverified (MCP unavailable, orchestrator supplement inconclusive)` (name the tool if it was another one). Never drop an issue only because it could not be verified. An issue whose "verification" only repeats the discovery (the same text read again) counts as not verified.
3. **Duplicates across rounds**: the same place **and** the same kind of issue **and** one fix for both. The same place alone is not enough. Keep the fuller description and the higher severity, add to Verification Source `R[m]-[i] and R[n]-[j] independently discovered across big rounds (confidence: very high)`, and mark it ⭐. Duplicates within one round get no ⭐. Print one line for each merge, with the kept and the dropped description; mark it if the two differ by more than wording.
4. **Number** R1 to RN as `P-1`, `P-2` …; turn every `R[k]-x` under Related Issues into its `P-x`. Numbers of an earlier audit of the same target get a mark first (`v1 P-24`), or they collide with yours.
5. **Write** the report as `templates/report-template.md` says, each file in a single Write. If it is too long for one, `<name>.md` and `<name>_appendix.md`. All rounds complete and no issue at all: the short form there, and skip steps 3, 4 and the check of the content.
6. **Read back**, now and again after the last Edit: every file exists and is not empty; if not, `references/degradation.md` § Read-back failed. A partial report ends here. Otherwise

   ```bash
   python ~/.claude/skills/audit/scripts/check_report.py "<report>" ["<appendix>"]
   ```

   It checks references, ⭐ marks, fields, counts and sums, and lists the related pairs: look yourself whether each relation describes the issue that it names, and whether the assessment and next steps give each issue its true severity (the script sees only forms such as `P-2 (Major)`). Judge each finding first. Mend single lines with Edit, not by writing the file anew, and run it again, at most 3 times. Errors left after that, or more than 5 mended: say in the summary that the quality of the merge may have suffered. Exit 2 on a normal report means that a file cannot be read or a heading is missing or translated: mend it and run again. Only if the script itself breaks off, or Read or Edit fails: keep the report, go on, and name it under Tool Degradation.
7. **Clean up**: delete this run's `audit_R[k]_temp.md` and `audit_object_temp.md`. Not after a failed read-back or with a partial report: then the temp files stay.
8. **Report**:

```text
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
AUDIT Complete
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Big Rounds Executed: R1–R[N] ([B] batches, [N] subagents)
Total Issues: [n] (Critical [a] / Major [b] / Minor [c])
Cross-Round Independent Discoveries: [n] (⭐ high confidence)
Cross-Round Dedup Merges: [n] entries
Tool Degradation: None | [tool: error ×count (rounds)]
Report Path: [path] (+ appendix: [path])
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

If your context runs short in the merge (six or more rounds, or a large target), work round by round from the temp files; if it will not suffice, `references/degradation.md` § Partial report.

After changing the report template or a script, in `~/.claude/skills/audit`: `bash scripts/test-golden.sh`, `bash scripts/execution-test.sh` and `python scripts/check_report.py --selftest`.
