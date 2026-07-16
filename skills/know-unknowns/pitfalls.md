# know-unknowns pitfalls

User-local calibration file, read once at Step 2 of every run. Two dimensions: **question-writing traps** (constrain Step 4) and **user blindspot patterns** (feed the Step 2 unknown-likelihood heuristics). Grows only via the Evolution protocol (Step 10: double gate + necessity self-review + user approval; each addition carries a `via` comment). Entries keep their original language. Never bulk-rewrite this file; append only.

## Question-writing traps

- **Asymmetric option depth**: the correct option is visibly longer or more specific than the distractors, so the user pattern-matches on detail instead of recalling the content. Keep the three content options parallel in length, register, and specificity. <!-- via: starter, v1.0.0 -->

- **Stem quotes the answer's source**: pasting the anchor text into the stem lets the user read the answer off the quote. Paraphrase the orienting context; show source text only at explanation time (part ③), except the ≤3-line allowance for code-behavior questions. <!-- via: starter, v1.0.0 -->

## User blindspot patterns

- **Approved-but-not-chosen parameters**: users reliably overestimate their familiarity with literal values they approved but did not themselves pick (why this default, why this cap, what breaks at the boundary). Parameter-rationale points (lens ⑦) deserve an unknown-likelihood look even when the user reviewed the artifact. <!-- via: starter, v1.0.0 -->
