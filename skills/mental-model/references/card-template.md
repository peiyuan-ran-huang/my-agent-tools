# Card template

Sections in this order, none left out; one with nothing to say keeps its heading and a line saying why.

**Budget** in lines, without Appendix A, § 11 and a Model delta: S 150, M 300, L hub 450, zoom card 300; skeleton 25 in every size. Over → cut rows without `★` first (into one pointer line), never `★` rows.

## Claims

- Claims are the table rows of §§ 2–7, and only those; the ledger counts nothing else. Ids by section: `H` how it works, `P` parts, `N` invariants, `X` decisions, `F` failure modes, `L` levers, `O` open questions; never used again after a withdrawal. Open questions and object-issue candidates (§ 8) carry no status. A load-bearing fact about the present ("all 71 pages are still draft") is an `N` row of kind `state as of <YYYY-MM-DD>`.
- **Status cell**: exactly one of `V`, `S`, `I(<claim ids>)`, `R`, `C`, `D`. A premise that is an anchor goes in the anchor column. The winner of a `C` goes in its receipt and in the Conflicts line.
- **One `C` row per subject**; subjects from the same two carriers may share one if one verdict settles all. The authority order does not settle it → the row says so and names the reading applied, an open question goes to the owner, receipt `C(winner: undecided)`.
- A list that is not complete says so ("lower bound: …", "for example …").
- **A rule with an exception keeps the exception's conditions**, there or in a row of its own: the commonest way a card misleads.
- `|` in a cell is `\|`. A paper's results are `H` rows at the estimate step.

**Anchors**, most robust first: section heading plus exact phrase (`PLAN.md §4.2 "at least one record in W4"`); `path:line`, with the phrase if the file is being edited; `file.pdf p.7 "phrase"`; `Table 2, row "Overall"`; URL plus heading plus phrase; premises `I(H2,N1)`. Several with `;`. They resolve against the **object**: line numbers of a text extraction only supplement a page and phrase. Paths relative to the root, as in the manifest. Short names (`nc:236`) need a legend line under the banner.

**Receipts**: exactly the eight forms below, one per `★` with its final outcome; the story of a correction goes in Appendix B. A withdrawn `★` keeps a `WITHDRAWN` receipt; one that only loses its `★` needs none. A `★` withheld from the verifier has two lines.

## The layout

````markdown
---
mental-model-card: 1
object: <display name>
object-type: <paper | tool | script | task | project | system>
target: <as printed by card_files.py place>
root: <folder that the manifest's paths are relative to: the project root, else the object root, for sources in several folders their nearest common parent; none for URLs only>
mission: "<what the user needs to be able to do; or general>"
focus: <"the --focus text", or none>
tier: <S | M | L>
built: <YYYY-MM-DD> (mental-model skill v<x.y.z>, run <run_id>)
refreshed: <YYYY-MM-DD (run <run_id>) or none>
fingerprint: "manifest <stem>.manifest.tsv, <n> files"
verification: "<see below>"
---

> **Reading aid, not a primary source.** Built by the mental-model skill from the read-set in § 10. Check a claim at its anchor before you rely on it in code, a manuscript or a decision.
> Status: **V** verified at anchor · **S** sourced, not re-checked · **I** inferred · **R** pending a runtime result · **C** carriers conflict · **D** outside knowledge. **★** = load-bearing for the mission.

## 0. In one breath
<At most 3 sentences: what it is, what it does, the one thing to get right.>

## 1. Skeleton
- **Purpose**: <one line>
- **Boundary**: in = <…>; out = <…>; not in scope = <explicit exclusions>
- **Parts**: <5–9 items, "name — role">
- **Main flow**: <a → b → c, or ≤ 6 numbered steps, with claim ids>
- **Must hold**: <≤ 3 invariant ids with one-line gists>
- **Top traps**: <≤ 3 failure-mode ids with one-line gists>
- **Authority order**: <carrier > carrier > …> (V if the object states it, I if proposed)

## 2. How it works
| id | ★ | step | anchor | status |
|---|---|---|---|---|

### Worked trace
<One case end to end; say whether real or illustrative.>

| step | what happens to this case | rule (claim id) | anchor |
|---|---|---|---|

## 3. Parts and vocabulary
<Link the entries of a project glossary; define only what it lacks.>

| id | ★ | part / term | role, one line | anchor | status |
|---|---|---|---|---|---|

## 4. Invariants and assumptions
| id | ★ | statement | kind: enforced (where) / assumed (by whom) / state as of <date> | anchor | status |
|---|---|---|---|---|---|

## 5. Decisions and rationale
| id | ★ | decision | alternatives rejected | why | state: settled / open / superseded by <id or anchor> | anchor | status |
|---|---|---|---|---|---|---|---|

## 6. Failure modes and traps
| id | ★ | what goes wrong | how it would show (or "silent") | guard, if any | anchor | status |
|---|---|---|---|---|---|---|

## 7. Levers and parameters
| id | ★ | lever / parameter | current value | effect of changing it | anchor | status |
|---|---|---|---|---|---|---|

## 8. State and open questions
- **Current state**: <phase, version, what is in flight>
- **Open questions**: <O1 …, as questions>
- **Object-issue candidates** (report only, nothing was edited): <anchor + what looks inconsistent>

## 9. Evidence ledger
- All claims: V <n> · S <n> · I <n> · R <n> · C <n> · D <n>
- ★ claims: V <n> · I <n> · R <n> · C <n>
- **Conflicts**: <per C claim: anchor A says …; anchor B says …; winner and why> — or "none found in the read-set"
- **Runtime-pending**: <per R claim: what result settles it, who can observe it>
- **Domain claims**: checked: <id> (<how>), …; hedged: <id> (<the hedge>), … — every D claim in one of the two, or "none"

## 10. Coverage
- Enumeration: `<the exact command or method>` run <YYYY-MM-DD>; <N> items in scope.
- Read in full: <n> · read partially: <n> (<which parts>) · excluded: <n> (<class>: <count>; …) · not read: <n> (<why>)
- **Not covered by this card**: <topics or parts not modelled, also in files that were read>

## 11. Check log
| date | mode | self-rating before → after | probe (known / misc / gap) | teach-back (✅ / ❌ / ⬜) | transfer | misconceptions | gaps | not covered | notes |
|---|---|---|---|---|---|---|---|---|---|

## Appendix A. Verification receipts
RCPT H1: <anchor> → V
RCPT N2: <anchor>; <anchor> → I(H1,P3)
RCPT H5: <anchor> → R
RCPT X3: <anchor> → C(winner: <anchor>)
RCPT F4: <anchor> → WITHDRAWN
RCPT blind-4: not added — <reason>
RCPT contra-2: not added — <reason>
RCPT N8 withheld: <the forwarding limit>

## Appendix B. Change history
- <YYYY-MM-DD> build (run <run_id>), tier <S/M/L>, <n> claims, <k> ★
- <YYYY-MM-DD> isolated-verify merge: <claims corrected, ★ added or removed, and why>
````

**`verification:`** — `inline: <k>/<k> ★ re-verified; isolated: recall <a>/<b>, precision <c>/<d> (before fixes)`, `<k>` counted at Step 5a; plus `; <n> ★ withheld (<ids>)`; or `isolated: not run (--no-verify)` / `isolated: unavailable (<reason>)`. After a refresh: `inline: <a>/<a> affected ★ re-verified, <u> unaffected ★ carried over (refresh <date>); isolated: <this refresh's, with --verify; else: not run in refresh; at build: the build's>`, `<a>` = every `★` that the refresh verified at its anchor, those that gained `★` or came from 5b included.

## Sidecars, beside the card

- `<stem>.manifest.tsv`, from `card_files.py print`: path, bytes, mtime, 16 characters of the sha256. Every path of the read-set, partly read ones too. A URL has no hash: it is **unverifiable**, never unchanged. A path printed as `BAD` that the enumeration does not hold is a broken line of the list (two names run together): repair the list, not the coverage.
- `<stem>.enumeration.txt`: the listing in scope of the last enumeration, one path per line, without excluded classes, credentials and links left out. A path that could not be read stays, followed by a tab and `unread`: refresh tries it again, and the card is not called current while one stands there.
