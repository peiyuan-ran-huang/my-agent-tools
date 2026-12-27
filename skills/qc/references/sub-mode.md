# qc — Subagent Mode

Read, with `subagent-spec.md` (packets, template, verdict handling), whenever `--sub` is in force (`SKILL.md` § Load map). "C/M" = Critical or Major.

### Model Resolution

| Role | Model |
|---|---|
| **Panel**, no arm flag | one Opus arm, at L3 and L4 alike; if its dispatch fails, one DeepSeek arm replaces it (§ Degradation) |
| **Panel**, `--hybrid` | GPT arms: L3 one, L4 two |
| **Panel**, `--gpt` | as `--hybrid`, plus one |
| **Panel**, `--sonnet` / `--haiku` | that Claude model: L3 one, L4 two |
| **Panel**, `--ds` | one DeepSeek arm on top of any of these |
| **Gate role**: gate, re-lock, delta, substitute | **always Opus**, whatever the flags (`~/.claude/rules/model-effort-routing.md` §3). Rule unreadable or silent on it → still Opus, `[degraded: routing-rule unavailable]` |
| **Single dispatch** (no `--loop`) | Opus, by the same rule and tag; `--sonnet`, `--haiku` or `--gpt` if given |

- **Claude** → Agent tool, `general-purpose`, explicit `model:`; the verdict comes back in a file.
- **GPT** → Codex CLI (`gpt-procedure.md`). Never the Agent tool or the `codex:codex-rescue` agent: both run Claude.
- **DeepSeek** → `~/.claude/scripts/dsh_verify.py` only (`ds-procedure.md`).

**Attestation.** Report the model that ran, never the one requested. A carrier is *unusable* when absent, unreadable or not a model identifier.

- Claude: `verifier_model`, compared by family. Another family → `[model drift: requested X, attested Y]`, the verdict stands. `unknown`, `n/a` → `[model unconfirmed]`, the verdict stands. Absent or a copied placeholder → invalid verdict.
- GPT: three carriers and the profile check, all judged by `scripts/codex_arm.py`. One unusable or not GPT → the arm is dead.
- DeepSeek: the `DS_ATTEST` line only; its self-reports prove nothing.

### Dispatch Logic

Drain never dispatches. Panel, gate, re-lock, delta and a single `--sub` always do: about to write an inline counterfactual there, stop and dispatch. For every dispatch (a panel's arms share one pass through these steps): rotate `QC_SUB_DIR`, build the packet, freeze the roster (loops only), send, attest, validate, integrate (`subagent-spec.md`), rotate again.

### Confirmation Layer

Runs once per confirmation cycle, after drain.

**Panel (one round, whatever the number of arms).** All arms get the same packet, each with its own lens block, in parallel.

1. **Aggregate**: the union of all arms' `new_findings`, `severity_adjustments` and `wnf_reidentified`, each with its arm; same site and same claim → one finding, at the higher severity, with every arm's evidence. An arm's silence never outweighs another arm's finding.
2. **Adjudicate** each, after step 2 of § Post-Dispatch Logic, against the severity definitions. Adopted → fix all in this round (under `--lite`, C/M only). Declined → into the WNF register as `Path: n/a` with the reason, never dropped.

**Opus gate (one round).** A full packet built from the fixed target on disk, with the whole WNF register and all open lowered findings. The gate may overrule a `Path: n/a` decline with independent evidence, never a user-consented WNF.

| Gate finds | Do | Then |
|---|---|---|
| nothing | exit `npass` | |
| C/M, a severity raised to it included | fix all → **one re-lock** (full packet) | clean → exit; C/M → `paused` (`relock-erupted`); only Minors → next row |
| only Minors | fix → **one delta** (small packet); under `--lite` defer them and exit | clean → exit; C/M → `paused` (`delta-erupted`); Minor → WNF path 4, exit stands |

Declining a Minor of a `reopened` gate is WNF path 3: ask and wait (one that came with `confirmed`: `subagent-spec.md` § Post-Dispatch Logic, step 5). Never `npass` without a valid gate verdict.

**Roster freeze: written at dispatch, never reconstructed.** Before the first arm goes out, append the **dispatch record** to `/c/tmp/qc-round-log/panel-rosters.jsonl` through the gate below; `loop_id` is the state file's `<session-id>_<target-hash>`. All roles, gate included:

- at dispatch: `{"kind":"panel-dispatch","date":"<YYYY-MM-DD>","loop_id":"<…>","phase":"<panel|gate|relock|delta>","arms":[{"arm_id":"<unique in this loop>","family":"<claude|gpt|deepseek>","model":"<alias>","lens":"<id>"}]}`
- as each arm returns, before aggregation: `{"kind":"arm-return","loop_id":"<…>","arm_id":"<…>","findings":[{"site":"<path and line, or section>","severity":"<Critical|Major|Minor>","claim":"<one line>"}]}` (`[]` if none)
- after adjudication, one line per **aggregated** finding: `{"kind":"disposal","loop_id":"<…>","site":"<copied verbatim>","claim":"<one line>","outcome":"<adopted-fixed|adopted-deferred|declined>","reason":"<why declined, or the lowered mark>","from_arms":["<…>"]}`

A DeepSeek fallback arm gets its own dispatch record before it goes out: phase `panel`, that one arm, a new `arm_id`, plus `"fallback_for":"<arm_id of the failed arm>"`. A new confirmation cycle writes new records with new arm ids; a retry in the same round keeps its record and arm id. The Opus substitute gets its own `panel` record; the `dispatch-count` line it draws is expected.

Write each record as one line in its own file, `/c/tmp/qc-round-log-rows/roster/<loop_id>-<kind>-<phase, arm_id or number>-<date +%Y%m%d-%H%M%S>.json`, then `python ~/.claude/scripts/qc_roster_append.py <file> --append`. No other route. The roster is append-only.

- **0**: appended. A `CONDUCT` or `EARLIER RECORD` line means this record, or one on file, departs from the specification: find out which and tell the user. After a `…-surplus` line use only new arm ids.
- **1**: a slip, nothing written; fix and resubmit. If the record is right, an earlier one is malformed: append a corrected `arm-return` (same arm) or `panel-dispatch` (same phase, all arms), resubmit, and tell the user.
- **2**: nothing written; fix the cause and resubmit. After `APPEND UNVERIFIED` first look at the file from the offset given. "No roster path known" → add the path as last argument.
- **3**: appended unchecked: say so in Coverage, `roster-unchecked: <n>` in the row's `note`; if `judge` raised, tell the user.

### Degradation

"Dead" = the dispatch failed, the attestation rules the arm out (above), or the verdict is invalid. A dead panel arm is never retried.

| Dead | Do |
|---|---|
| any panel arm, another one usable | go on with the rest; **Coverage: Partial**, with the dead arm's cause |
| all GPT arms, and no DeepSeek arm usable | **one Opus substitute** in the panel's place, `[degraded: gpt check failed → opus]`; then the gate. It is a second Opus opinion, not a cross-model check |
| the lone Opus arm of a bare `--sub` panel: *dispatch* failed (tool error, timeout, quota, model unavailable) | **DeepSeek fallback**: one arm with Lens A, `[degraded: opus arm failed → ds]`, event `ds-fallback`, and the notice below. Not after an invalid verdict, not if `--ds` already has an arm, not if the egress gate forbids it (`ds-procedure.md`) |
| all Claude arms otherwise, or a single Claude dispatch | inline counterfactual: `[degraded: inline fallback]`, or `[degraded: subagent JSON invalid]` with a one-line excerpt. In a loop the gate still runs |
| **gate role** | retry **once** in the same round; again → `paused`, `gate-undispatchable`. Never inline, never DeepSeek |
| a single `--sub --gpt` | the substitute's verdict is the result; if its retry fails too, report the failure and end. Never inline |
| `subagent-spec.md` unreadable | panel or single Claude dispatch: inline, `[degraded: subagent-spec unavailable]`, no substitute. Gate role: read once more, then `paused`. Single `--gpt`: report and end |

- **Notice**, in prose before the findings and again in the Summary, whenever the fallback fires: `⚠️ Opus 面板臂调用失败（<reason>），已改用 DeepSeek 臂顶替（deepseek-flash/max；评审包已发送至 DeepSeek API）`, in an English session `⚠️ The Opus panel arm failed (<reason>); a DeepSeek arm (deepseek-flash/max) replaced it, and the review packet was sent to the DeepSeek API.` Blocked by the egress gate → say that and name the path. Fallback arm dead → add its tag and go inline, `[degraded: inline fallback]`; dead before sending (`preflight`) → the notice says that nothing was sent.
- **GPT causes**, all that apply, in this order: `[model unconfirmed]` → `[model drift: gpt requested, attested <X>]` (X = the offending carrier and its value) → `[degraded: subagent JSON invalid]` → `[degraded: gpt check failed → opus]`, the last only if the substitute steps in. No `[gpt:…]` tag for a dead arm. Say whether Codex ran: with a readable `model:` banner it did and may have cost something, without one it did not.
- **Circuit breaker**: three GPT arm failures in a row within a run, in dispatch order across panels and cycles (an integrated verdict resets) → skip Codex for the rest of the run (its arms count as dead) and record `gpt-circuit-break`.

### Output Format Change

The `**Counterfactual**:` line opens with what produced it, then `Confirmed — …` or `Reopened — …`:

- `[subagent:<exact verifier_model>]`, `[gpt:<banner model>]`, `[ds:<model>/<effort>]` (from `DS_ATTEST`); no tag = inline by design.
- `[ds dead: <reason>]`, `[model drift: …]`, `[model unconfirmed]` and the `[degraded: …]` tags above. The set of `[degraded: …]` tags is closed (`tests/validate_fixtures.py`): never invent one, put details in prose. `[degraded: gpt unavailable → inline]` is historical.

### DeepSeek Cross-Model Dispatch

→ `ds-procedure.md`, egress gate included.

<!-- END OF qc references/sub-mode.md: a reader that has not seen this line has not read the whole file -->
