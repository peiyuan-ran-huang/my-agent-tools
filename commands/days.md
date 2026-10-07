---
description: Do As You Suggest — execute my last recommendation / Decision Brief option
argument-hint: "[option-letter | number | freeform caveat]"
---
<!-- version: 0.1.0 (2026-05-07) — initial release; do-as-you-suggest shortcut for last 💡 建议 / Decision Brief option; not a QC bypass -->
<!-- allowed-tools intentionally omitted: /days is a dispatcher — resolved action may require any tool. Sibling commands using `allowed-tools: ""` (rus/necess/explain) declare zero-tool review-only commands; that pattern does not apply here. -->

The user affirms my previous recommendation and wants me to execute it now.

## Resolution rules for "$ARGUMENTS"

1. **Empty** → execute the option I recommended (the 💡 建议 in my last Decision Brief; otherwise my main / strongest suggestion in the most recent assistant turn).
2. **Single letter `A`/`B`/`C`/… (case-insensitive) or number `1`/`2`/`3`/…** → execute that specific option from my last Decision Brief, even if it differs from my own recommendation. Honor the user's selection over my preference.
3. **Freeform text** (e.g., `but skip the QC step`, `with PMID verification only`, `except item 3`, `用 Sonnet 而不是 Opus`) → execute the recommended option **with this caveat applied**. Treat the text as an inline modification of the recommended action, not a wholesale replacement.

Mixed forms (e.g., `B but skip step 3`) → resolve as rule 2 (pick option B) plus rule 3 (apply caveat).

## Safety fallbacks (do NOT silently guess)

- **No clear preceding recommendation** (post-`/compact` truncation, ambiguous "you could do X or Y" with no 💡 建议, or my last turn was a question rather than a proposal) → stop and ask the user what they want done. Never fabricate intent.
- **Ambiguous "$ARGUMENTS"** (e.g., letter `A` but my last response had no labeled options; number `2` but only one option was offered) → ask which interpretation they meant, list the candidates, then proceed.
- **Caveat conflicts with the recommendation's core**（caveat 实质上反对了建议本身，而非修饰它）→ surface the conflict and ask whether they want option A-modified or a different option entirely.
- **Recommendation was inaction / Null option** (my suggestion was to not proceed, maintain status quo, retract a prior plan, or the explicit Null option per `/necess`) → "execute" means **confirm the decision to do nothing**, briefly restate why, and close. Do NOT search for an action to take. Null is a first-class option, not a fallback.

## QC discipline (not a bypass)

- `/days` is a UX shortcut for affirmation, **not** a verification-ladder bypass. The resolved action still runs at its proper L0–L4 depth per `ref_verification_depth_ladder.md` (or the compact tier definitions in `~/.claude/CLAUDE.md` § Workflow if the ref file is unavailable).
- If the resolved action is L3/L4, run the ladder's current action for that level before declaring done (`CLAUDE.md` § Workflow). The former "announce the chosen level" obligation was retired 2026-08-05.
- If the user genuinely wants to skip QC, they will say so explicitly (e.g., `/days but skip QC`, "just do it"); do not infer skip from `/days` alone.

## Begin

Identify my last recommendation, apply the resolution rule above, then execute.
