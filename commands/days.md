---
description: Do As You Suggest — execute my last recommendation / Decision Brief option
argument-hint: "[option-letter | number | freeform caveat]"
---
<!-- version: 0.2.0 (2026-12-26) — slimmed, same behaviour -->

# /days — do as you suggested

The user affirms my last recommendation. Resolve `$ARGUMENTS`, then carry it out now:

- **Empty** → the option I recommended: the 💡 建议 of my last Decision Brief, otherwise the main suggestion of my most recent turn.
- **A letter (either case) or a number** → that option of my last Decision Brief, even if I recommended another.
- **Free text** (`but skip step 3`, `用 Sonnet 而不是 Opus`) → the recommended option with this caveat applied: a modification, not a replacement. After a letter or number (`B but skip step 3`) it is the caveat to that option.

**Ask, never guess**, when

- there is no clear recommendation: cut off by a compaction, "X or Y" without a 💡 建议, or my last turn was a question rather than a proposal;
- `$ARGUMENTS` fits no option, or can be read in more than one way (list the candidates);
- the caveat opposes the core of the recommendation: name the conflict, then ask whether they want the modified option or another one.

**The recommendation was to do nothing** (Null option, retraction, status quo) → confirm that, say briefly why, and close. Do not look for something to do.

`/days` does not bypass verification: the action gets the check of its level (`~/.claude/references/workflow-contract.md` ④) before it is called done. Only explicit words of the user skip that (`/days but skip QC`, "just do it").
