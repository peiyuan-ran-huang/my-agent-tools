# Object profiles

What each section of the card means for a type. Prompts, not limits: look at every section. A **system** uses its own § and that of each member it zooms into; if the mission centres on one part of another type (a project reviewed for one script), read that type's § too.

## Paper

- **Purpose**: question; target quantity (causal paper: the estimand, ideally as target-trial elements: eligibility, strategies, assignment, time zero, follow-up, outcome, contrast); claimed contribution
- **Boundary**: population, setting, period, data source; what it explicitly does not claim
- **Parts**: data, design, exposure and outcome definitions; methods or AI paper: model, training data, objective, evaluation
- **How it works**: question → design → identifying assumptions → estimate → interpretation; methods paper: problem → idea → why it should work → evidence. Results, with their table anchors, at the estimate step
- **Invariants**: identification assumptions (exchangeability, positivity, consistency, measurement); for ML those on data and evaluation
- **Decisions**: design choices, the alternatives the authors mention, their reasons
- **Failure modes**: biases that would move the result, and in which direction (confounding, selection, immortal time, misclassification, leakage); stated and unstated limitations; conclusions beyond the results
- **Levers**: sensitivity analyses and what moved the estimate; thresholds and definitions it depends on
- **State**: follow-up work, corrections, reception, only from sources actually read
- **Authority**: main-text results and tables > abstract and key points (they disagree → the table wins, `C` claim); the supplement often holds the real definitions
- **Trace**: one participant through eligibility → assignment → follow-up → outcome, or one input through the model and loss
- **Traps**: a definition only in the supplement; a denominator that changes between tables; "associated with" read as causal; a large relative and a tiny absolute effect

## Tool

A program, library, service, or a feature of one.

- **Purpose**: which problem, for whom
- **Boundary**: inputs, outputs, side effects (files, network, state), environment; what it deliberately does not do
- **Parts**: its nouns (abstractions), its verbs (operations), configuration
- **How it works**: one invocation from input to output; what carries over to the next
- **Invariants**: guarantees (idempotent, atomic, ordered), preconditions
- **Decisions**: defaults and the thinking behind them
- **Failure modes**: gotchas, silent failures, what its errors really mean, version differences
- **Levers**: flags and settings, effects, defaults
- **State**: version, maintenance, known open issues
- **Authority**: source and own docs at the installed version > blog posts; changelog for what depends on the version; docs against source → `C`
- **Trace**: one realistic call, the actual command, through each stage
- **Traps**: defaults that differ by version or platform; dependence on the current folder or environment; an option accepted but ignored; its own statements about the tools around it (check them in those tools' docs, `D`)

## Script

An analysis or automation script, a hook, a notebook.

- **Purpose**: the result, and the spec or plan it implements
- **Boundary**: inputs (files, arguments, environment), outputs, side effects, what earlier steps must have done
- **Parts**: sections or functions, key data objects
- **How it works**: load → each transform → output, with the effect on row count or state; branches
- **Invariants**: assertions present (which, where) against assumptions nothing checks
- **Decisions**: join types, filter order, defaults, why
- **Failure modes**: silent errors: join cardinality, missing values, off-by-one windows, sort order, recycling, encoding; which would stop the script and which not
- **Levers**: parameters, thresholds, paths
- **State**: last change, spec version it matches, tests
- **A hook or other event-driven script**: boundary = event and matcher, input received, verdict it can return; how it works = one invocation from input to verdict, per route; failure modes = crash, timeout, malformed input, missing file, per route (fail-open or fail-closed)
- **Authority**: the approved spec states the intent, the code the behaviour; mismatch → `C` and object-issue candidate. Comments about the environment are claims to check in that environment's docs
- **Trace**: one record, event or call through every transform
- **`R`**: real counts, real join cardinality, all that needs real data not on C:
- **Traps**: a filter before a join that changes the denominator; a window bound inclusive here and exclusive there; an assertion that can never fail; a fault path safe on one route only

## Task

- **Purpose**: goal, checkable done-criteria, who asked and why
- **Boundary**: scope, constraints (time, rules, approval gates)
- **Parts**: sub-steps, deliverables, inputs, people
- **How it works**: dependency order, critical path, hand-offs
- **Invariants**: constraints that hold throughout (data rules, gates)
- **Decisions**: made (by whom), pending (who decides)
- **Failure modes**: risks, blockers, ways to look done without being done
- **Levers**: scope cuts, resources, sequence
- **State**: done, in flight, blocked; next action
- **Authority**: task definition and latest decision record > older notes
- **Trace**: from start to done, through each gate
- **Traps**: a done-criterion that a green check does not test; a decision recorded twice in different words

## Project

A study, a codebase, a knowledge base.

- **Purpose**: question or goal, stakeholders, success criteria
- **Boundary**: what it includes and excludes, neighbours, data and environment constraints
- **Parts**: components (modules, documents, datasets, workflows) and roles
- **How it works**: the main workflow end to end (study: source data → cohort → exposure and outcome → analysis → outputs); how work moves between people and AI, every step with a human in it
- **Invariants**: governance (its `CLAUDE.md`), data rules, conventions
- **Decisions**: settled, open, superseded, above all the chains of supersession
- **Failure modes**: known traps, recurring errors, where silent errors arise, where carriers drift apart
- **Levers**: design choices and parameters the results depend on
- **State**: phase, roadmap, open questions, recent changes, what is owed next and the rules that apply to it
- **Authority**: the project's own rules (e.g. canonical plan version > `CLAUDE.md` > decision records, newest superseding > older notes > AI digests). Versions and `_backup` copies are ranked by its canonical marker, never by file date alone
- **Trace**: one patient through cohort construction; one change through review and merge
- **Traps**: a superseded decision still described as current; a backup that looks live; a rule in two carriers that drifted; an AI digest taken for a primary source

## System

Several projects, tools and workflows that interact; its card is a **hub card**.

- **Parts**: a row per member: purpose and interface
- **How it works**: who feeds whom across members; feedback loops
- **Invariants**: shared rules, and where each is enforced
- **Decisions**: cross-cutting ones, and which member owns each
- **Failure modes**: drift between carriers; a rule enforced in one member and assumed in another; single points of failure
- **State**: members active, parked, changing
- **Trace**: one item across the internal boundaries
- **Zoom**: propose a `--focus` card per member the mission needs in depth; the rest at skeleton depth
