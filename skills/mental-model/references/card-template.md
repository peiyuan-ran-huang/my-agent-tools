# Card template

Read in full at Step 3 of SKILL.md. Every card follows this layout, in this order. Sections that have nothing to say for this object keep their heading and one line saying why ("No levers: the paper reports a single fixed analysis").

## Length budgets

Counted in lines of the card file, **excluding** Appendix A (receipts), § 11 (check log) and a refresh's Model delta section, measured with `wc -l` minus those parts:

| Tier | Budget |
|---|---|
| S | ≤ 150 lines |
| M | ≤ 300 lines |
| L hub card | ≤ 450 lines |
| Zoom card (`--focus`) | ≤ 300 lines |

Over budget → cut non-load-bearing rows first (they can become one pointer line: "Other helper functions: see `utils/`"), never `★` rows. The skeleton is ≤ 25 lines in every tier.

## Claim ids and rows

Each claim has an id unique within the card, prefixed by section: `H` how it works, `P` parts, `N` invariants and assumptions, `X` decisions, `F` failure modes, `L` levers, `O` open questions. Ids are never reused after a withdrawal (a refresh keeps old ids stable).

- **Claims are the table rows of §§ 2–7**, and only those. The ledger in § 9 counts them and nothing else. Open questions (`O`) and object-issue candidates in § 8 are not claims: they carry no status and are not counted. A load-bearing fact about the current state ("all 71 pages are still draft") is a claim: write it as an `N` row of kind `state as of <YYYY-MM-DD>`.
- **The status cell** holds exactly one of `V`, `S`, `I(<ids>)`, `R`, `C`, `D`. A `C` claim's winner goes in its receipt and in the ledger's Conflicts line, not in the cell.
- **`I(<ids>)` takes claim ids only.** A premise that is an anchor, not a claim, goes in the anchor column. A `★` claim at `I` needs every premise at `V`, or at `D` when that domain fact was tool-checked (a `ran:` anchor or a cited first-party doc) and the ledger's Domain claims line lists it under `checked:` with how.
- **One `C` row per subject**; several subjects from the same two carriers may share a row when one verdict settles them all. When the authority order does not settle the case, the row says so and names the reading applied, an open question goes to the owner, and the receipt is `C(winner: undecided)`.
- **A list that is not exhaustive says so** in the cell ("lower bound: …", "for example …"); a reader takes an unqualified list as complete.
- **A rule with an exception keeps the exception's conditions**, in the row or in a row of its own; an exception compressed to its gist ("only a sanitized list may come out") is the commonest way a card misleads.
- A `|` inside a cell is written `\|`.
- **Paper results** (estimates with their table anchors) are `H` rows in § 2, at the estimate step of the argument chain.

Anchors, most robust first:
- a section heading plus an exact searchable phrase: `ANALYSIS_PLAN.md §4.2 "at least one record in W4"`;
- `path:line` when the file is not being edited; add the phrase when it is;
- a PDF: `file.pdf p.7 "phrase"`; a table or figure: `Table 2, row "Overall"`;
- a URL: the URL plus its section heading plus a phrase;
- an inferred claim cites its premises by id: `I(H2,N1)`;
- several anchors for one claim are separated by `;`.

Paths are relative to the project root, or to the object root outside a project; the manifest uses the same base. An anchor must resolve against the **object itself**: line numbers in a working extraction (a `pdftotext` file under `C:/tmp`) are ephemeral and may only supplement a page or section plus a phrase. Abbreviated file names (`nc:236`) need a legend line directly under the banner.

## The layout

````markdown
---
mental-model-card: 1
object: <display name>
object-type: <paper | tool | script | task | project | system>
target: <path(s) or URL(s), normalized: a path absolute, forward slashes, upper-case drive letter (a Git Bash `/c/…` path written `C:/…`), no trailing separator (a final `/`, `\`, `/.` or `\.` stripped repeatedly, as SKILL.md § Hard boundaries says, a drive root keeping its own, so `C:/.` becomes `C:/`), and compared to another path ignoring letter case (Windows paths are case-insensitive); a URL exactly as given and compared exactly (a trailing slash can name a different resource); several sources each normalized, sorted ignoring letter case, joined by " | ">
root: <the directory the § Fingerprint block changes into, normalized as a path above; none for a URL-only target>
mission: "<what the user needs to be able to do; or general>"
focus: <"the --focus text", or none>   # a refresh of a zoom card reads its scope from here
tier: <S | M | L>
built: <YYYY-MM-DD> (mental-model skill v<x.y.z>, run <run_id>)
refreshed: <YYYY-MM-DD (run <run_id>) or none>
fingerprint: "manifest <stem>.manifest.tsv, <n> files"
verification: "inline: <k>/<k> ★ re-verified; isolated: recall <a>/<b>, precision <c>/<d> (before fixes)"   # k = the ★ count at Step 5a, before the isolated merge; add "; <n> ★ withheld (<ids>)" when a forwarding limit kept claims out; or "isolated: not run (--no-verify)" / "isolated: unavailable (<reason>)"; after a refresh: "inline: <a>/<a> affected ★ re-verified, <u> unaffected ★ carried over (refresh <date>); isolated: <this refresh's isolated part with --verify, else: not run in refresh; at build: the build's isolated part>", where a = the ★ claims this refresh verified at their anchors (steps 2 to 4, and the Step 5b merge with `--verify`; step 4: a claim that gained ★) and u = the other ★ claims
---

> **Reading aid, not a primary source.** Built by the mental-model skill from the read-set in § 10. Check a claim at its anchor before you rely on it in code, a manuscript or a decision.
> Status: **V** verified at anchor · **S** sourced, not re-checked · **I** inferred · **R** pending a runtime result · **C** carriers conflict · **D** outside knowledge. **★** = load-bearing for the mission.

## 0. In one breath
<At most 3 sentences: what it is, what it does, the single most important thing to get right.>

## 1. Skeleton
- **Purpose**: <one line>
- **Boundary**: in = <inputs/scope>; out = <outputs>; not in scope = <explicit exclusions>
- **Parts**: <5–9 short items, each "name — role">
- **Main flow**: <one chain, a → b → c, or ≤ 6 numbered steps, with claim ids>
- **Must hold**: <≤ 3 invariant ids with one-line gists>
- **Top traps**: <≤ 3 failure-mode ids with one-line gists>
- **Authority order**: <carrier > carrier > …> (status V if the object states it, I if proposed)

## 2. How it works
<Numbered causal / data / argument chain; every step carries its claim id, a ★ where load-bearing, the anchor and status.>

| id | ★ | step | anchor | status |
|---|---|---|---|---|

### Worked trace
<One concrete case followed end to end. Say whether it is real (taken from the object) or illustrative (constructed). Each row names the rule it passes through.>

| step | what happens to this case | rule (claim id) | anchor |
|---|---|---|---|

## 3. Parts and vocabulary
<If the project has a glossary (e.g. CONTEXT.md), link its entries instead of redefining; define here only terms it lacks.>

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
- **Open questions**: <numbered, as questions, with id O1…>
- **Object-issue candidates** (report only, nothing was edited): <numbered; anchor + what looks inconsistent>

## 9. Evidence ledger
- All claims: V <n> · S <n> · I <n> · R <n> · C <n> · D <n>
- ★ claims: V <n> · I <n> · R <n> · C <n>   (S and D must be 0: a checked D fact may only be a premise of an I claim)
- **Conflicts**: <one line per C claim: anchor A says …; anchor B says …; winner under the authority order and why> — or "none found in the read-set"
- **Runtime-pending**: <one line per R claim: what result would settle it, and who can observe it>
- **Domain claims**: checked: <id> (<how it was checked>), …; hedged: <id> (<the hedge>), … — every D claim in one of the two parts, or "none" (card_lint.py accepts a D premise of a ★ claim only when its id is in the `checked:` part)

## 10. Coverage
- Enumeration: `<the exact command or method>` run <YYYY-MM-DD>; <N> items in scope.
- Read in full: <n> · read partially: <n> (<which parts>) · excluded: <n> (<class>: <count>; …) · not read: <n> (<why>)
- **Not covered by this card**: <explicit list of topics or parts the card does not model, including topics in files that were read but not modelled (a roadmap step, an evaluation procedure)>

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
RCPT N8 withheld: <the forwarding limit that kept it from the isolated verifier>

## Appendix B. Change history
- <YYYY-MM-DD> build (run <run_id>), tier <S/M/L>, <n> claims, <k> ★
- <YYYY-MM-DD> isolated-verify merge: <claims corrected after REFUTED, ★ added or removed, and why>
````

**Receipts have exactly these eight forms** (the linter enforces them). One receipt per `★` claim, showing its final outcome; a claim refuted and then corrected gets the receipt of its corrected state, and the story goes in Appendix B. A `★` claim that is withdrawn keeps a `WITHDRAWN` receipt; a claim that only loses its `★` needs none. Record both in Appendix B. A `★` claim withheld from the isolated verifier has two lines: its outcome receipt from Step 5a and the `withheld` line.

## Fingerprint

Two sidecars live next to the card, named by its stem (the card file name without `.md`, SKILL.md Step 6): `<stem>.manifest.tsv` and `<stem>.enumeration.txt`. Build the manifest from the read-set list written in Step 3 (`C:/tmp/mental-model/<run_id>/readset.txt`, one path per line, relative to the project root or, outside a project, the object root, which for sources in several directories is their nearest common parent directory; files read only partially are included), in Git Bash. That directory is the card's **root**, recorded as `root:` in the frontmatter; refresh and check change into the recorded root, never a recomputed one. A URL-only target has `root: none`, and the block changes into the current run folder `C:/tmp/mental-model/<run_id>/` (its URL rows need no file). The same commands with another output path on the `m=` line make `manifest.read.tsv` (Step 3), `manifest.read-<n>.tsv` (files added to a build's read-set later, below) and refresh's `manifest.now.tsv` and `manifest.new.tsv`; `manifest.read-<n>.tsv` and `manifest.new.tsv` also set the `r=` line, to the list of the added paths (refresh-and-check § refresh, step 3). Nothing else in the block changes.

```bash
m='<card-dir>/<stem>.manifest.tsv'
r='C:/tmp/mental-model/<run_id>/readset.txt'
case "$m" in C:/*|/c/*) ;; *) echo "m= is not an absolute C: path"; exit 1 ;; esac
mkdir -p "$(dirname "$m")"
printf '# path\tbytes\tmtime\tsha256_16\n' > "$m"
(
  cd '<project root or object root>' || exit 1
  while IFS= read -r f || [ -n "$f" ]; do
    case "$f" in
      http://*|https://*) printf '%s\t-\t%s\t-\n' "$f" "$(date +%Y-%m-%d)" ;;
      *) printf '%s\t%s\t%s\t%s\n' "$f" "$(stat -c %s -- "$f")" "$(date -r "$f" +%Y-%m-%dT%H:%M:%S)" "$(sha256sum -- "$f" | cut -c1-16)" ;;
    esac
  done < "$r" >> "$m"
)
awk -F'\t' '!/^#/ && $2 != "-" && (NF != 4 || $2 == "" || $3 == "" || length($4) != 16)' "$m"
echo "rows $(grep -vc '^#' "$m"), read-set $(grep -c . "$r")"
```

No git command is run (SKILL.md § Hard boundaries). The `cd` runs in a subshell, so the session's working directory does not move. These commands hold no drive token (in `%H:%M:%S` each letter follows a `%`), so they run as written; only the placeholders you fill in need the Step 6 care. Fill each one inside its single quotes, with a `'` in the path written `'\''`, and as an absolute `C:/` path: never `~`, which single quotes leave unexpanded (`cygpath -m ~` prints the home directory; the `case` line stops the block on an `m=` that is not absolute). Single quotes keep `$`, backticks and `\` literal, where double quotes would run a `$(…)` in a file name. The loop's `--` keeps a path that starts with `-` from being read as an option. **Check the result**: the `awk` command must print nothing (a row it prints is a path that did not resolve or could not be read: the loop still writes a row for it, with empty fields), and the last line must show two equal numbers, the manifest's rows and the read-set's paths (`grep -c .` also counts a last line with no line break; `wc -l` does not). A missing number, or two different ones, means a step failed. Fix either before the card is written; a path that cannot be read comes out of the read-set and is listed under coverage "not read". A printed path that the enumeration does not hold (two names run together) is a broken line of the list, not an unreadable file: repair the list and run the block again. For URL sources the loop writes the row `url<TAB>-<TAB><fetch date><TAB>-`: there is no content hash, so refresh and check treat URL sources as unverifiable, never as unchanged. The enumeration sidecar is the in-scope listing from the Step 6 re-enumeration (after a refresh, from its step 6 re-enumeration), one path per line, excluded classes, credential files and links the Links rule leaves out (SKILL.md § Hard boundaries) left out. A path that could not be read stays in it, followed by a tab and `unread`: refresh tries it again, check does not count it as new, and the card is not reported current while any path carries the mark. The read-set list is a working file and may be left where it is.

**Adding paths to a list** (`readset.txt`, refresh's `new.txt`, a build's `added-<n>.txt`) never uses a bare `>>`: a list the Write tool wrote may lack its last line break, and the new path would join the last one. Run, for each path:

```bash
r='C:/tmp/mental-model/<run_id>/readset.txt'
[ -n "$(tail -c1 -- "$r" 2>/dev/null)" ] && printf '\n' >> "$r"
printf '%s\n' '<path>' >> "$r"
```

**Removing a path from a list** matches the whole line, never a substring or pattern (a pattern for `analysis.R` also removes `analysis.Rmd`):

```bash
r='C:/tmp/mental-model/<run_id>/readset.txt'
grep -vxF -- '<path>' "$r" > "$r.tmp"; mv -- "$r.tmp" "$r"
```

A file added to a build's read-set after Step 3 is added this way to `readset.txt` and to `C:/tmp/mental-model/<run_id>/added-<n>.txt` (n = 2, 3, … for each batch of additions), and fingerprinted before it is read, `m=` set to `C:/tmp/mental-model/<run_id>/manifest.read-<n>.tsv` and `r=` to that list. A file re-read because its hash changed during the build (SKILL.md Degradation) is fingerprinted again before the re-read, as a batch of its own (`added-<n>.txt` and `manifest.read-<n>.tsv`; it is not added to `readset.txt` a second time). Step 6 compares each path with its row in the newest of `manifest.read.tsv` and the `manifest.read-<n>.tsv` files that holds it.
