# What each lens looks for, by type of target

Prompts, not limits: pass every lens even if its cell looks thin. One table per target, never several on top of each other:

spec or plan → 1 · code → 2 · config, rule, skill, **prompt** → 3 · manuscript or document → 4 · wiki page → 5 · data output → 6 · directory → each file by its own type, relations between files under ⑥ · `--change` → 7 alone · anything else → the lenses as they are

## 1. Spec or plan

① thresholds, order, defaults, cuts in scope picked without the user; alternatives dropped in silence ② terms of method the plan leans on (idempotency, clamping, blast radius): does the user know what they buy? ③ what feeds what; where state lives between steps ④ what must be true of environment, tools and user behaviour ⑤ empty, zero, oversized input; interrupted and concurrent runs; fallback rules ⑥ files, rules and tools it relies on, and what if they drift ⑦ every literal number: why this one, what breaks at the boundary ⑧ naming, versions, rollback, meaning of the acceptance criteria

## 2. R or Python code

① choice of library and function, join strategy, default arguments, error handling ② the statistics or algorithm it embodies (estimator, correction, data contract): why is it there? ③ lineage from input to output; what is derived where; mutation or copy; keys of groups and joins ④ schema, types, encoding, meaning of missing values, dependence on sort order, seeds ⑤ empty input, spread of NA, windows off by one, join cardinality, silent recycling ⑥ sourced scripts, configs, data paths, package versions, work other files must have done before ⑦ cut-offs, tolerances, iteration caps, filters, units ⑧ performance, logging and side effects, licences of copied snippets

## 3. Config, rule, skill or prompt

① keys, flags, triggers, precedence and defaults set without discussion ② semantics of the host it relies on (matcher syntax, precedence, frontmatter, tool contracts) ③ what triggers what in which order; how files, counters and logs carry state ④ assumed paths, tools, permissions, user behaviour, stable upstream formats ⑤ failure and fallback, rules in conflict, repeated or concurrent calls, partial writes ⑥ companion files, registries and indexes to keep in step; who else reads this ⑦ caps, time-outs, retention, size limits, escalation levels ⑧ versioning, rollback, what is local and what can be shared

## 4. Manuscript or document

① framing, emphasis, structure, wording; what was left out ② methods and terms (estimators, guidelines, statistical language): could the user defend each to a reviewer? ③ claim → evidence → interpretation; origin of the numbers ④ assumptions on audience and journal; causal or generalising ones hidden in the phrasing ⑤ overclaiming, hedging, limitations, points of attack for reviewers ⑥ tables, figures, supplements; citation against claim; numbers that must match the outputs ⑦ estimates, CIs, cut-offs, sample sizes: source and meaning ⑧ reporting guidelines, journal rules, authorship

## 5. Wiki page

① categories, links, synthesis, verification labels ② concepts it defines, and their border with neighbouring pages ③ how the claims chain; which section rests on which source ④ assumed reader, stable sources, scope ⑤ claims at the edge of the evidence; content that ages unseen ⑥ links in and out, glossaries, index pages ⑦ numbers, dates, versions and their sources ⑧ how the wiki marks this page's level of trust

## 6. Data output

① level of aggregation, rounding, exclusions, labels ② what each statistic measures; the estimand behind each column ③ the pipeline behind each cell; denominators; order of filters ④ population, window and units; missing data upstream ⑤ small cells, suppression, boundary categories, double counting ⑥ which script and version made it, which report uses it ⑦ every cut-off, band edge and rounding rule ⑧ limits on disclosure and release, naming and versions

## 7. Change

① why this change and in this way; alternatives dropped; what was left alone on purpose ② concepts newly introduced or relied on ③ behaviour before → after for a given input; rewired data flow or call order ④ what it assumes of the parts it did **not** touch ⑤ what existing behaviour it could break; boundary cases it creates or moves ⑥ unchanged consumers of the changed pieces, unchanged paths it still rides on ⑦ each changed literal, old → new: why the new one, what the old one did (a natural distractor) ⑧ does the stated intent match the change; debris, unintended hunks
