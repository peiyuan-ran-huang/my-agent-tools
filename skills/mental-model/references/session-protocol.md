# Session protocol

Read in full at Step 7 of SKILL.md. It covers Steps 7–9: calibrate, transfer, check. The principles behind it: asking before telling, making the user produce the answer rather than recognise it, giving feedback against evidence, and spending time only where the user's model is wrong or missing.

## Before the first question

- The card is already on disk (Step 6). Have its `★` list, with each item's status and anchor, in front of you.
- **Never summarise the object first.** If the user asks "just explain it to me", say in one line that a 2-minute probe first makes the session much shorter and the result more reliable, and offer to skip it. If they still want the explanation, give the skeleton, continue from Step 8, and write `probe skipped at user request` in the check-log notes.
- If the user is the object's author or owner, expect them to know what they decided themselves and not to know what an AI decided on their behalf. Put AI-made decisions (from the decision records, a changelog, or the object's own provenance notes) first in the probe.

## Step 7 — Calibrate

1. **Self-rating**, asked exactly: "From 1 to 7, how well could you explain how <object> works, step by step? (1 = not at all, 7 = I could teach it)". Record the number.
2. **Free sketch**: invite 3–5 lines; accept "skip". Read it for misconceptions. A wrong statement in the sketch about a `★` claim counts as a misconception for that claim without asking.
3. **Probe questions**, 4–8 in total, on the highest-ranked `★` claims not already settled by the sketch:
   - **Shape**: a prediction, not a definition. "When X happens, what does the object do?", "Which of these is excluded, and why?", "If you changed Y, which output moves?"
   - **Options**: 3 content options (1 correct + 2 plausible misconceptions) plus a fixed `I don't know` option. Record the misconception each wrong option represents before asking. The wrong options match the correct one in length, specificity and hedging (a correct option that is the only carefully qualified one can be picked by elimination); rotate the correct position; no option gives away another question's answer within the batch or in a later batch.
   - **Guesses**: after each batch, ask in one line "Which of these were guesses?" (accept "none").
   - **Administration**: AskUserQuestion, at most 4 questions per call. If it is unavailable, ask as numbered text with the reply format `1A 2C 3?`.
   - **Before each question**, re-read its anchor. A question whose key you cannot re-derive from the anchor is dropped and the claim goes back to Step 5a.
4. **Classify** each probed `★`: correct and not a guess → **known**; correct but a guess → **shaky**; wrong option → **misconception** (note which one); `I don't know` → **gap**. A free-text answer is judged on its meaning. Unprobed `★` are **untested**.
5. Tell the user the result in one line ("3 known, 1 shaky, 2 misconceptions, 2 gaps; the session will spend its time on those 5 plus the 3 untested") — counts only, no answers yet.

## Step 8 — Transfer

**Order**: misconceptions, then gaps, then shaky, then untested, each in `★` rank order. A shaky item gets a short version of the loop below (predict, then a 2–3 sentence reveal). Known items get one line of confirmation, or nothing.

**The skeleton** shown at the start of Step 8 is the frame: the Main flow line with step names and ids, and every other skeleton entry that states the content of a `★` item not yet taught (Must hold and Top traps always; Parts, Boundary or Authority order when they do) by id and name only; its gist comes with its own item.

**Per item, one turn each** (the feedback on one item and the predict question of the next may share a turn):
1. **Predict**: one open question answered in a line. For a misconception, ask it from a new angle, not by repeating the probe.
2. **Reveal**, in at most about 180 words:
   - the claim, stated plainly;
   - the mechanism: *why* it must be so, from the object's own logic;
   - the evidence: the anchor and at most 3 quoted lines;
   - its place: which skeleton line it belongs to.
   - For a misconception, first say in one sentence why the belief is reasonable and where it breaks.
3. **Causal prompt**: one of "what breaks if this were removed or changed?", "why must this step come after that one?", "what would you see if this went wrong?". The user answers; you give feedback against the card in 1–3 sentences.

**Adapting:**
- **New object** (most `★` were gaps): open with the worked trace, one step per turn, asking the user to predict each next step. Then the abstract items.
- **Expert** (most `★` known): skip the trace; go straight to the misconceptions and the AI-made decisions.
- **Analogy**: when the user's own field has a structurally similar case, ask "what does this remind you of?" first, then name the analogue and, explicitly, where it breaks.
- **Load**: one item per turn, at most a few new terms per turn, each glossed on first use. No walls of text, no recap of earlier items unless the user asks.
- **Budget**: `--time` minutes ≈ that many divided by 3.5 delta items, rounded, at least 3. When it runs out, stop, say how many items remain, and offer to continue now or in a `check` session later.
- **The user asks to go deeper** on an item: answer from the card and the object; if the answer needs parts outside the read-set, say so and offer a `--focus` zoom card instead of answering from memory.

## Step 9 — Check

Prepare the teach-back rubric and the transfer keys **before** asking, from the card only.

1. **Teach-back**, asked exactly: "Explain <object> to a new colleague in at most 8 lines: the main flow, and what can go wrong."
   Grade every `★` claim against what was said:
   - ✅ stated correctly (the wording may differ; the meaning must match);
   - ❌ stated wrongly: quote their phrase and the card's claim with its anchor;
   - ⬜ not mentioned (only `★` claims count as missing).
   Show the graded list, ❌ first.
2. **Transfer questions**, 2–3:
   - **Near transfer**: a new input or case for the same mechanism ("a record with two qualifying events — what happens?").
   - **Far transfer**: a change or a design decision ("you need Y; which part do you change, and what else moves?").
   - Neither may be answerable by quoting one card sentence; both must be answerable from the model. Keys written beforehand, with the claim ids they rest on.
   - Grade each: correct / partly correct (say what is missing) / wrong / don't know. Explain the wrong ones from the key.
3. **Self-rating again**, same wording. Show both numbers. If the second is lower, say that this is normal and useful: explaining exposes what reading hides.

## Disagreements

When the user disputes a key, a grading, or a claim, re-open the anchor and read it aloud (quote it). Then:
- **the user is wrong** → explain with the quote;
- **the card is wrong** → fix the card now (with a `_versions` copy first when the card existed before this run, SKILL.md Step 6), replace the claim's receipt line with one for its corrected state (the old outcome goes in Appendix B), re-run the linter, note the correction in the check log, and thank the user;
- **the object is inconsistent** → add an object-issue candidate to § 8; the item is unscored.

Evidence decides. Never defend a claim because you made it.

## Check-log row

One row per session, appended to § 11 of the card:

`| <YYYY-MM-DD> | build/check/refresh | <before> → <after> | <k>/<m>/<g> | <✅>/<❌>/<⬜> | <x>/<n> | <claim ids> | <claim ids> | <claim ids> | <notes: shaky ids, probe spoiled, stopped early, corrections made> |`

Shaky items count under known (`k`) in the probe column and are listed by id in the notes. A column whose step this run did not administer (check and refresh run no self-rating, probe or teach-back) holds `-`; never a value from an earlier row.

Then give the user the close-out from SKILL.md Step 10.
