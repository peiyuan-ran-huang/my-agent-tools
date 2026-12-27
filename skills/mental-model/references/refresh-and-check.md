# Modes refresh and check

SKILL.md's boundaries, statuses, scripts and failure table hold here too.

## Start, both modes, in this order

1. `card_files.py start`, then `links` on the argument. `LEAVE OUT` → stop.
2. A `.md` file with `mental-model-card:` in its frontmatter is the card itself; anything else, other Markdown included, is the target: `links --inside` it, then `place` finds its card (focus `none`; a zoom card is given by its path). Read the project's rules now: they restrict where AI may write, or no card there → `place` again with `--dir '<home>/mental-models'`, and that answer holds. A copy inside `_versions/` → refuse, offer the live card. No card, or a file this skill did not make → say so, offer `build`.
3. Read the card, then `links --inside` its `target:`, `links` on its `root:` (unless `none`) and both sidecars, then read those. No manifest → no delta is possible: offer a rebuild.

## Compare, both modes

1. Write the paths of the card's manifest to `<run>/readset.txt`; `print` them with the card's **recorded** `root:` (never a recomputed one; for `none` the run folder) to `<run>/manifest.now.tsv`; `compare` with the card's manifest, which stays untouched.
2. Run the enumeration of the card's § 10 again, without excluded classes, credentials and links left out, and `lists` it against `<stem>.enumeration.txt`. **New** = not in the old one. Listed there but never read is not new; it stays "not read". Marked `unread` and gone from disk → **removed**. (No such sidecar → compare with the manifest, and say that files listed but never read may show as new.)
3. Report in one block, counts and names: unchanged / changed / removed / unreadable / new / unverifiable / still unread. All unchanged and none of the others → the card is **current**. With URL sources, unreadable paths or `unread` marks never "current": say what could not be compared.

Files that were excluded or never read are not fingerprinted, so a change in them goes unseen; say so where it matters to the mission.

## refresh

1. Current → "refresh: no change", card not edited, stop. An **unreadable** path → name it, ask for access or offer a rebuild, stop, card not edited. Only `unread` marks in the way → step 3; none of them readable → "refresh: no change; <n> paths still unreadable (<names>)", card not edited, stop.
2. **Changed and removed files, and every URL** (fetch it again, treat it as changed). Read each changed file in full: the card keeps no old text, so a change that no claim anchors is found only this way. Verify by Step 5a every claim anchored there, and every claim or line about that file elsewhere (§ 0, skeleton, § 8, worked trace): supported → keep; changed → rewrite, same id; no longer supported → withdraw. Derive inferred claims with changed premises again. Take up claims the file now makes, as in step 3. Then `remove` the removed paths that stand in `readset.txt` from it.
3. **New files, and every `unread` path that can now be read** (still unreadable → keeps its mark). Of the new ones all for S and M; for L or a card with a focus those that mission and focus make relevant, the rest are not read. `add` them to `readset.txt` and `<run>/new.txt`, `print` that to `<run>/manifest.new.tsv`, then read in full, extract claims, and check each against every existing claim on its subject, wherever anchored, for supersession and conflict.
4. Rank `★` again. One that gains it is verified by Step 5a and counts as re-checked.
5. Step 5b only with `--verify`, on the amended `readset.txt`. Without it the report says that rewritten `★` claims were checked inline only.
6. Copy the card **and both sidecars** to `_versions/`, as `<stem>.<run_id>.md`, `.manifest.tsv`, `.enumeration.txt`. Then Step 6 of the build, comparing with `manifest.now.tsv`, `manifest.new.tsv` if step 3 made one, and later ones, and with the listing made above. Directly under the banner:

   ```markdown
   ## Model delta (<YYYY-MM-DD>)
   | id | ★ | before | now | why (anchor) |
   |---|---|---|---|---|
   ```

   Only claims whose meaning changed, that gained or lost `★`, were added or withdrawn (would a reader acting on the old row now act differently?). ★ cell: `★`, `★ gained`, `★ lost` or empty. An older delta moves to Appendix B, one line each. Update fingerprint, coverage (an unchanged file keeps its status, say carried over), ledger, `refreshed:` and `verification:`.
7. Offer a **mini-session** in one line: the Step 8 loop of the session protocol on the delta only, predicting first, then 1–2 transfer questions; log it with mode `refresh`.

## check

1. Compare. Anything changed, removed or new → say what, and recommend a refresh first: a stale card trains the wrong model. Only unverifiable, unreadable or `unread` → say so, offer a refresh that tries them again (access must be restored first). Declined → go on, note `checked against stale card`.
2. **Items**: `--time` (default 10) ÷ 2. First the last check's misconceptions, then gaps, then `★` not tested in the last two checks, then other `★`. No session yet → from the `★`.
3. **Fresh questions**, a new scenario for each logged claim; the user produces the answer ("explain why", "predict what happens if", "which part would you change to"). Multiple choice only to tell two confusable answers apart.
4. Grade as in the session protocol, which you read first; a wrong answer gets mechanism and anchor in at most about 120 words.
5. Append a row, mode `check`.
6. **Next date**: all correct → about double the last gap, 3 to 60 days; anything wrong → 2–3 days. Say it; schedule nothing.
7. The same claim wrong in two checks running → suggest `/mental-model build <target> --focus "<part>"`, or `/know-unknowns` for a wider sweep.
