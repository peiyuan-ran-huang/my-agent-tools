# When an audit does not run as planned

| What happened | Do |
|---|---|
| Subagent crashed or timed out, or its temp file is missing | Once more, a new subagent with the same prompt; if it could not read the template, with the template's text in it. Fails again: `⚠️ R[k] incomplete due to subagent error` in the report |
| Temp file incomplete | Keep what is there, `⚠️ R[k] may be incomplete` |
| Half or more of the **first** batch failed, or there is no Agent tool | § Sequential |
| A **later** batch failed altogether | Its rounds are incomplete: partial report from the other batches, `Batch [b] incomplete` |
| Your context runs out in the merge | Write the partial report at once, leave the remaining merging and numbering out, `⚠️ Merge interrupted due to context limits; see temp files for unprocessed rounds: [paths]`, delete no temp file |

A round that is incomplete rules out the short form of the report, even if no issue is known. In Summary Statistics the round keeps its row: `R3` alone in the first cell, `(⚠️ incomplete)` after the theme, 0 or the known numbers in the rest.

## Sequential

Limits of `--lite`, at most 4 big rounds in all. Keep the results of the subagents that succeeded and run the missing themes yourself, one after another: `--focus` topics first, then in the order of the theme list. Follow `templates/subagent-template.md` with its rounds, form and tools, one temp file for each round. Begin each with

`=== New sequential big round: [theme] — prior findings cleared ===`

and look only at the target, not at temp files of other rounds. In the header of the report and in the summary: `Degraded to sequential mode. ⚠️ Big round independence downgraded to protocol-level (not architecture-guaranteed); audit result reliability may be reduced`. Suggest a new full audit when subagents work again.

## Partial report

Not the normal report, and nothing in it that sounds complete: no claim of full merging or numbering, and none of the headings `## Issue List`, `### Number Mapping Table`, `### Cross-Round Independent Discoveries`, `## Summary Statistics`, `## Recommended Next Steps`, `## Appendix`.

```markdown
# AUDIT Partial Report

**Audit Target**: [name/path]
**Target Type**: [as in the normal report]
**Completion Status**: Partial report due to degradation
**Completed Big Rounds**: [list]
**Incomplete Big Rounds**: [list]
**Retained Temp Files**: [paths / None]
**Interruption Note**: [the note from the table above]

[the issues that were completed or merged, as they are]
```

In the conversation, instead of `AUDIT Complete`:

```text
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
AUDIT Partial Report
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Completed Big Rounds: [list]
Incomplete Big Rounds: [list]
Partial Report Path: [path]
Retained Temp Files: [paths / None]
Next Action: Manual follow-up required before trusting audit completeness
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

## Read-back failed

The report was written but cannot be read, or is empty: keep the temp files, no `AUDIT Complete`, but

```text
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
AUDIT Output Verification Warning
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Report Path: [path] (+ appendix: [path])
Retained Temp Files: [paths]
Manual Check: Readback failed; verify written outputs manually before trusting completion
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```
