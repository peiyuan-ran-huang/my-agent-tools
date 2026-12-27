# Session protocol (Steps 7–9)

Ask before you tell; let the user produce the answer, not recognise it; spend time only where their model is wrong or missing. Have the `★` list with status and anchor at hand.

**Never summarise the object first.** "Just explain it" → one line: a 2-minute probe makes the session shorter and the result more reliable; offer to skip it. Still wanted → show the skeleton, go on from Step 8, note `probe skipped at user request` (or that the probe was spoiled).

An author or owner knows what they decided, not what an AI decided for them: put AI-made decisions (decision records, changelog, provenance notes) first in the probe.

## Step 7: Calibrate

1. **Self-rating**, exactly: "From 1 to 7, how well could you explain how <object> works, step by step? (1 = not at all, 7 = I could teach it)".
2. **Free sketch**, 3–5 lines (what is it, what does it do, how), "skip" accepted. A wrong statement about a `★` settles that claim as a misconception.
3. **Probe**: 4–8 questions on the highest `★` not settled yet.
   - Predictions, not definitions: "When X happens, what does it do?", "If you changed Y, which output moves?"
   - 3 content options (1 correct, 2 plausible misconceptions; note beforehand which each stands for) plus `I don't know`. All alike in length, precision and hedging; the correct position rotates; no option gives away another question.
   - Read the anchor again before each question. Key not derivable from it → drop the question, claim back to Step 5a.
   - AskUserQuestion, at most 4 a call; not available → numbered text, reply `1A 2C 3?`. After each batch: "Which of these were guesses?"
4. Each probed `★`: right → **known**; right but a guess → **shaky**; wrong → **misconception** (note which); `I don't know` → **gap**. Free text by its meaning. The rest are **untested**.
5. Tell the result in one line, counts only, no answers.

## Step 8: Transfer

**Frame**: show the skeleton: the main flow with step names and ids; every other entry that states the content of a `★` not yet taught (Must hold and Top traps always; Parts, Boundary, Authority order where they do) by id and name only, since its gist would answer a question still to come. Ask for one line: what surprised you, or does not match your sketch?

**Order**: misconception → gap → shaky → untested, each by rank; `--time` ÷ 3.5 items, rounded, at least 3. Known → one line at most. One item per turn (feedback on one and the next question may share it), at most about 180 words of yours:

1. **Predict**: one open question, a line, "pass" allowed. Never reveal before asking. For a misconception from a new angle.
2. **Reveal**: the claim; the mechanism, why it must be so; the anchor with at most 3 quoted lines; its line in the skeleton. A misconception first gets a sentence on why it is reasonable and where it breaks. Shaky → 2–3 sentences, without step 3.
3. **One causal prompt**: "what breaks if …?", "why must this come after that?", "what would you see if this went wrong?" The user answers; feedback from the card in 1–3 sentences.

- **New object** (most `★` were gaps): first the worked trace, a step per turn, the user predicting the next. **Expert** (most known): no trace; misconceptions and AI-made decisions.
- The user's own field has a similar structure → ask "what does this remind you of?" first, then name the analogue and where it breaks.
- Few new terms per turn, each explained; no walls of text, no recap unasked.
- They want to go deeper: from the card and the object; outside the read-set → say so and offer a `--focus` card, never from memory.
- Time up → say how many items remain; now, or later in a `check`. They go into the log as not covered.

## Step 9: Check

Write rubric and transfer keys, with claim ids and anchors, **before** asking, from the card only.

1. **Teach-back**, exactly: "Explain <object> to a new colleague in at most 8 lines: the main flow, and what can go wrong." Grade every `★`: ✅ right in meaning; ❌ wrong, with their words and the card's claim and anchor; ⬜ not mentioned. Show the list, ❌ first.
2. **2–3 transfer questions**: a new case for the same mechanism, and a change or design decision ("you need Y; what do you change, what else moves?"). Not answerable by quoting one sentence of the card, but from the model. Grade: correct / partly (what is missing) / wrong / don't know; explain from the key.
3. **Self-rating again**, both numbers shown. Lower is normal and useful: explaining exposes what reading hides.

## Disagreements

Open the anchor again and quote it. Never defend a claim because you made it.
- **User wrong** → explain with the quote.
- **Card wrong** → fix it now (copy first if the card is older than this run), replace its receipt, old outcome to Appendix B, lint again, note it in the log, thank the user.
- **Object inconsistent** → object-issue candidate in § 8; the item is not scored.

## Check-log row

`| <YYYY-MM-DD> | build/check/refresh | <before> → <after> | <k>/<m>/<g> | <✅>/<❌>/<⬜> | <x>/<n> | <claim ids> | <claim ids> | <claim ids> | <notes: shaky ids, probe spoiled, stopped early, corrections made> |`

Shaky counts under known, listed by id in the notes. A step not run in this session (check and refresh run no self-rating, probe or teach-back) → `-`, never an earlier value. Then SKILL.md Step 10.
