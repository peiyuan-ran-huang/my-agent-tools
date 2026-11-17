# Object profiles

Read the § for the object's type in full at Step 2 of SKILL.md. Each profile says what the card sections mean for that type, where the authority usually lies, what the worked trace follows, and which traps to hunt for. The profiles are prompts, not limits: scan every card section even when its row here is thin. A **system** uses its own § plus the § of each member type it zooms into. When the mission centres on one part of a different type (a project reviewed for one of its scripts), read that type's § too.

## Paper

| Card section | For a paper |
|---|---|
| Purpose | The question, the target quantity (for a causal paper: the estimand, ideally as target-trial elements: eligibility, strategies, assignment, time zero, follow-up, outcome, contrast), the claimed contribution |
| Boundary | Population, setting, period, data source; what the paper explicitly does not claim |
| Parts | Data, design, exposure and outcome definitions (or for a methods / AI paper: model, training data, objective, evaluation) |
| How it works | The argument chain: question → design → identifying assumptions → estimate → interpretation. For a methods paper: problem → idea → why it should work → evidence it does. The results themselves (estimates with their table anchors) are `H` rows at the estimate step |
| Invariants and assumptions | Identification assumptions (exchangeability, positivity, consistency, measurement); for ML, data and evaluation assumptions |
| Decisions | Design choices with the alternatives the authors mention and their reasons |
| Failure modes | Biases that would move the result and in which direction (confounding, selection, immortal time, misclassification, leakage); stated vs unstated limitations; conclusions that outrun the results |
| Levers | Sensitivity analyses and what changed the estimate; thresholds and definitions the result depends on |
| State | Follow-up work, corrections, how the field received it (only from sources actually read) |

- **Authority**: main-text results and tables over the abstract and key-points box; the supplement often holds the real definitions. When abstract and table disagree, the table wins and the disagreement is a `C` claim.
- **Worked trace**: one participant (or one input) through eligibility → exposure or treatment assignment → follow-up → outcome (or through the model's forward pass and loss).
- **Traps**: a definition that exists only in the supplement; a denominator that changes between tables; "associated with" read as causal; a headline relative effect with a tiny absolute effect.

## Tool

| Card section | For a tool (a program, library, service, or a feature of one) |
|---|---|
| Purpose | The problem it solves and for whom |
| Boundary | Inputs, outputs, side effects (files written, network calls, state kept), environment requirements; what it deliberately does not do |
| Parts | Core abstractions (its nouns), operations (its verbs), configuration |
| How it works | What happens on one invocation from input to output, and what state carries over between invocations |
| Invariants | Guarantees (idempotent, atomic, ordered) and preconditions |
| Decisions | Defaults and the design philosophy behind them |
| Failure modes | Gotchas, silent failures, what its error messages actually mean, version differences |
| Levers | Flags and settings with their effects and defaults |
| State | Version, maintenance status, known open issues |

- **Authority**: source code and the tool's own docs at the installed version over blog posts; changelog for version-dependent behaviour. Docs that disagree with source are a `C` claim.
- **Worked trace**: one realistic invocation, with the actual command or call, followed through each stage.
- **Running the tool** follows SKILL.md's hard boundary: only with the user's approval and only a read-only or harmless run.
- **Traps**: a default that differs between versions or platforms; behaviour that depends on the current directory or environment; an option that is accepted but silently ignored; the tool's own statements about the tools or callers around it (which argument is required, what a caller always sends), checked against those tools' own docs (a `D` claim, tool-checked) rather than taken on trust.

## Script

| Card section | For a script (an analysis or automation script, a hook, a notebook) |
|---|---|
| Purpose | What result it produces and which spec or plan it implements |
| Boundary | Inputs (files, arguments, environment), outputs (files, printed results), side effects, and what earlier steps must already have done |
| Parts | Sections or functions and the key data objects |
| How it works | Data lineage: load → each transform → output, with what each step does to the row count or the state; the control-flow branches |
| Invariants | Assertions present (which, where) versus assumptions that nothing checks |
| Decisions | Join types, filter order, defaults, and why |
| Failure modes | Silent errors: join cardinality, missing-value propagation, off-by-one windows, sort-order dependence, recycling, encoding; which failures would stop the script and which would not |
| Levers | Parameters, thresholds, paths |
| State | Last change, which spec version it matches, tests |

- **A hook or other event-driven script** reads the rows this way: Boundary = the event and matcher that trigger it, the input it receives, and the verdict it can return; How it works = one invocation from input to verdict, per route that reaches it; Failure modes = what happens on a crash, a timeout, malformed input or a missing file, per route (fail-open or fail-closed).
- **Authority**: the approved spec states the intent; the code states the behaviour. A mismatch is a `C` claim and an object-issue candidate. The script's comments about its environment (what callers send, which fields are required) are claims to check against that environment's own docs, not authority.
- **Worked trace**: one record (one patient, one row, one event, one hook call) followed through every transform.
- **Running the script** follows SKILL.md's hard boundary: only with the user's approval and only a read-only or harmless run.
- **Runtime-pending**: real counts, real join cardinality, and anything else that needs the real data are `R` when the data are not on C:.
- **Traps**: a filter applied before a join that changes the denominator; a window boundary that is inclusive in one place and exclusive in another; an assertion that can never fail; a fault path that is safe on one route and unsafe on another.

## Task

| Card section | For a task (a piece of work to be done or in progress) |
|---|---|
| Purpose | The goal, the checkable done-criteria, who asked and why |
| Boundary | In and out of scope; constraints (time, rules, approval gates) |
| Parts | Sub-steps, deliverables, inputs needed, people involved |
| How it works | The dependency order, the critical path, the hand-offs |
| Invariants | Constraints that hold throughout (data rules, gates that never move) |
| Decisions | Made (by whom) and pending (who decides) |
| Failure modes | Risks, blockers, ways it can look done without being done |
| Levers | Scope cuts, resources, sequencing |
| State | Done, in flight, blocked; the next action |

- **Authority**: the task definition and the latest decision record over older notes and summaries.
- **Worked trace**: walk the task from start to done, through each gate.
- **Traps**: a done-criterion that a green check does not actually test; a decision recorded in two places with different wording.

## Project

| Card section | For a project (a study, a codebase, a knowledge base) |
|---|---|
| Purpose | The question or goal, the stakeholders, the success criteria |
| Boundary | What it includes and excludes, neighbouring projects, data and environment constraints |
| Parts | Components (code modules, documents, datasets, workflows) and roles |
| How it works | The main workflow end to end (for a study: source data → cohort → exposure and outcome derivation → analysis → outputs) and how work moves between people and AI, including every human-in-the-loop step |
| Invariants | Governance rules (the project's `CLAUDE.md`), data rules, conventions |
| Decisions | The decision records: settled, open and superseded, and especially the supersession chains |
| Failure modes | Known traps and recurring errors, where silent errors would arise, places where carriers drift apart |
| Levers | The design choices and parameters the results depend on |
| State | Phase, roadmap, open questions, what changed recently, and what is owed next: the next roadmap steps and the rules and conditions that apply to them |

- **Authority**: take the order from the project's own rules (for example: a designated canonical plan version > the project's `CLAUDE.md` > decision records, newest superseding > older notes > AI digests). Several versions of one document (`plan v1.3 … v1.7`, `_backup` copies) are excluded or ranked by the project's own canonical marker, never by file date alone.
- **Worked trace**: one unit of work through the pipeline (one patient through cohort construction; one change through review and merge).
- **Running anything** in the project (its checks, tests, scripts) follows SKILL.md's hard boundary: only with the user's approval and only a read-only or harmless run.
- **Traps**: a decision that was superseded but is still described as current somewhere; a backup or archive copy that looks like the live file; a rule that exists in two carriers that have drifted; an AI digest treated as a primary source.

## System

A system is a set of interacting objects (several projects, tools and workflows). Its card is a **hub card**:

| Card section | For a system |
|---|---|
| Parts | One row per member object: purpose and interface |
| How it works | Who feeds whom: the flows across member boundaries, and any feedback loops (A changes B, which changes A) |
| Invariants | Rules shared by all members and where each is enforced |
| Decisions | Cross-cutting decisions and which member owns each |
| Failure modes | Cross-member failures: drift between carriers, a rule enforced in one member and assumed in another, single points of failure |
| State | Which members are active, parked, or changing |

- **Worked trace**: one item crossing the system's internal boundaries end to end.
- **Zoom**: propose one `--focus` zoom card per member that the mission needs in depth; the hub card stays at skeleton depth for the others.
