# Object-type lens prompts

Type-specific scan prompts for Step 2's 8-lens enumeration. Pick the table by the pinned target_kind mapping in SKILL.md (prompt targets use the config/rule/skill table; directories apply each file's own table, cross-file relations go to lens ⑥; change targets use the change/diff table alone, never per-file tables; unknown kinds use the generic fallback). The 8 lenses themselves are defined in SKILL.md — these tables only sharpen what each lens looks for in each target type. Scan every lens even when its row here feels thin; the tables are prompts, not limits.

## 1. Spec / plan

| Lens | Type-specific prompts |
|---|---|
| ① AI-autonomous decisions | Which thresholds, orderings, defaults, and scope cuts did the AI pick without the user deliberating? Which alternatives were silently discarded? |
| ② Domain concepts | Methodology terms the plan leans on (e.g. idempotency, determinism, clamping, blast radius) — does the user know what they buy? |
| ③ Key logic/data flow | The step pipeline: what feeds what? Which step consumes which earlier artifact? Where does state live between steps? |
| ④ Implicit assumptions | What must be true of the environment/tools/user behavior for the plan to work? Unstated preconditions of each step. |
| ⑤ Risks/edge cases | Degradation rows, degenerate inputs (empty, zero, oversized), interrupted runs, concurrent runs. |
| ⑥ Cross-file dependencies | Which other files/rules/tools does the plan reference, and what happens when they drift or vanish? |
| ⑦ Parameters/thresholds | Every literal number (caps, floors, defaults, window sizes): why this value? What breaks at the boundary? |
| ⑧ Other | Naming/versioning conventions, rollback provisions, acceptance criteria semantics. |

## 2. R / Python code

| Lens | Type-specific prompts |
|---|---|
| ① AI-autonomous decisions | Library/function choices, join strategies, default arguments the AI picked; vectorization vs loops; error-handling style. |
| ② Domain concepts | Statistical/algorithmic concepts the code embodies (e.g. an estimator, a correction, a data-contract assertion) — does the user know why it's there? |
| ③ Key logic/data flow | Data lineage: input → transforms → output; which variables are derived where; mutation vs copy; group/join keys. |
| ④ Implicit assumptions | Input schema/type/encoding assumptions; missing-value semantics; sort-order dependence; seed and reproducibility expectations. |
| ⑤ Risks/edge cases | Empty inputs, NA/NaN propagation, off-by-one windows, join cardinality surprises, silent recycling/broadcasting. |
| ⑥ Cross-file dependencies | Sourced scripts, config files, data paths, package versions; what the script expects other files to have done already. |
| ⑦ Parameters/thresholds | Cutoffs, tolerances, iteration caps, filter values; units; why these numbers. |
| ⑧ Other | Performance characteristics, logging/side effects, licensing of embedded snippets. |

## 3. Config / rule / skill

| Lens | Type-specific prompts |
|---|---|
| ① AI-autonomous decisions | Which keys/flags/trigger conditions did the AI set without discussion? Which precedence and default choices? |
| ② Domain concepts | The host system's semantics the artifact relies on (matcher syntax, precedence order, frontmatter fields, tool contracts). |
| ③ Key logic/data flow | Activation path: what triggers what, in what order; how state (files, counters, logs) moves through the mechanism. |
| ④ Implicit assumptions | Assumed environment (paths, tool availability, permission model); assumed user behavior; assumed stability of upstream formats. |
| ⑤ Risks/edge cases | Failure/degradation behavior; conflicting rules; repeated or concurrent invocation; partial writes. |
| ⑥ Cross-file dependencies | Companion files, registries, indexes that must stay in sync (three-check surfaces); who else reads this file. |
| ⑦ Parameters/thresholds | Caps, timeouts, retention windows, size limits; escalation levels; why these tiers. |
| ⑧ Other | Versioning/changelog discipline, rollback path, distribution boundary (what is user-local vs shareable). |

## 4. Manuscript / document

| Lens | Type-specific prompts |
|---|---|
| ① AI-autonomous decisions | Framing, emphasis, structure, and wording choices the AI made; what was left out of scope. |
| ② Domain concepts | Field-specific methods/terms cited (estimators, guidelines, statistical language) — can the user defend each one to a reviewer? |
| ③ Key logic/data flow | The argument chain: claim → evidence → interpretation; which section supports which conclusion; number provenance. |
| ④ Implicit assumptions | Audience/journal assumptions, causal or generalizability assumptions embedded in phrasing. |
| ⑤ Risks/edge cases | Overclaims, hedge calibration, limitation coverage, reviewer attack surfaces. |
| ⑥ Cross-file dependencies | Tables/figures/supplements the text references; citation ↔ claim alignment; numbers that must match analysis outputs. |
| ⑦ Parameters/thresholds | Reported estimates, CIs, cutoffs, sample sizes: where each number comes from and what it means. |
| ⑧ Other | Style/format constraints (reporting guidelines, journal rules), authorship/attribution statements. |

## 5. Wiki page

| Lens | Type-specific prompts |
|---|---|
| ① AI-autonomous decisions | Categorization, cross-linking, and synthesis choices made when the page was written; verification status labels. |
| ② Domain concepts | The concepts the page defines or leans on; boundary with neighboring pages' concepts. |
| ③ Key logic/data flow | How the page's claims chain together; which sections derive from which sources. |
| ④ Implicit assumptions | Assumed reader background; assumed stability of the sources; assumed page scope. |
| ⑤ Risks/edge cases | Claims near the edge of the cited evidence; content that could silently go stale. |
| ⑥ Cross-file dependencies | Links in/out, shared glossaries, index pages that reference this page. |
| ⑦ Parameters/thresholds | Any concrete numbers/dates/versions asserted, and their sources. |
| ⑧ Other | Provenance/verification conventions of the wiki itself (how this page's trust level is marked). |

## 6. Data output

| Lens | Type-specific prompts |
|---|---|
| ① AI-autonomous decisions | Aggregation levels, rounding, exclusion rules, and labeling the AI chose when producing the output. |
| ② Domain concepts | What each statistic actually measures; the estimand behind each column. |
| ③ Key logic/data flow | The pipeline that produced each figure/table cell; denominator definitions; filter order. |
| ④ Implicit assumptions | Population/window/units assumptions baked into the numbers; missing-data handling upstream. |
| ⑤ Risks/edge cases | Small cells, suppression rules, boundary categories, double counting. |
| ⑥ Cross-file dependencies | Which script/version produced this; which report consumes it; sync between output and its description. |
| ⑦ Parameters/thresholds | Every cutoff, band edge, and rounding rule visible in the output. |
| ⑧ Other | Disclosure/egress constraints, naming/versioning of output files. |

## 7. Generic fallback

| Lens | Type-specific prompts |
|---|---|
| ① AI-autonomous decisions | Any choice visible in the artifact the user did not explicitly make. |
| ② Domain concepts | Terms of art the artifact uses without defining. |
| ③ Key logic/data flow | The artifact's internal structure: what depends on what. |
| ④ Implicit assumptions | What must hold for the artifact to make sense or work. |
| ⑤ Risks/edge cases | Where it breaks: extremes, absences, interruptions, repetitions. |
| ⑥ Cross-file dependencies | Anything outside the artifact it references or requires. |
| ⑦ Parameters/thresholds | Any literal values and their rationale. |
| ⑧ Other | Anything testable that fits none of the above — state why in one sentence. |

## 8. Change / diff

| Lens | Type-specific prompts |
|---|---|
| ① AI-autonomous decisions | Why this change, this way — the motivation, the alternatives silently dropped, and what was deliberately left unchanged. |
| ② Domain concepts | Concepts the change newly introduces or newly depends on — does the user know what they buy? |
| ③ Key logic/data flow | The behavioral delta, before → after: what a given input produced then vs produces now; where the change rewires data flow or call order. |
| ④ Implicit assumptions | What the change assumes about the code/text it did NOT touch — preconditions expected to keep holding around the hunks. |
| ⑤ Risks/edge cases | The regression surface: which existing behaviors could this change break; boundary cases the delta creates or moves. |
| ⑥ Cross-file dependencies | Interactions between changed and unchanged parts — much of the behavior still rides on existing code paths; which unchanged consumers read the changed pieces. |
| ⑦ Parameters/thresholds | Every changed literal, old value → new value: why the new value, and what the old one did (the old value is a natural distractor). |
| ⑧ Other | Commit-narrative consistency (does the stated intent match what actually changed), leftover debris, unintended hunks — still state in one sentence why it fits none of the first 7. |
