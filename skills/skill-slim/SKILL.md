---
name: skill-slim
description: "Slims an installed skill or slash command: cuts what it loads per run by at least half without losing function, proves that nothing was lost, installs after consent. Use when the user says a skill or command is too heavy, too long or eats the context, or asks to slim one (skill 瘦身、给某个 skill 或命令瘦身、精简这个 skill、skill 太重、太占上下文). Not for scoring, repairing or extending a skill (skill-craft, darwin-skill), nor for CLAUDE.md, rules or memory files."
---
<!-- version: 0.3.0 (2026-12-26) -->

# Skill Slim

**Goal: the same function in the least text.** Take at least half off what a typical run loads, and go on while nothing is lost. If function sets a higher floor, stop there and say so. Aim for a `SKILL.md` below 5,000 tokens, what matters most first: after a compaction Claude Code re-attaches only that much of its start.

## The test for every passage

**What would the model that runs this skill today do without it?** The same → cut it, however sensible it reads. Most old rules corrected a weaker model; a strong one they only burden and hold back.

**Cut**
- What a strong model does unasked: good practice, obvious steps, worked examples, generic warnings.
- Crutches for older models: repetition for emphasis, personas, fixed numbers of passes, forms that nobody reads, a step list where the goal and its limits would do.
- How a fact was found, why a rule arose, version history. Git and the CHANGELOG hold them. Keep a reason only where it helps to judge a case that the rule does not name.
- What a script, hook or tool already enforces or prints.
- Branches that never happen, by the skill's log or its user.

**Keep**
- The goal, the output the user expects, their preferences and rulings.
- Facts the model cannot know, each with its scope (measured or not, on what): paths, local quirks, traps that really occurred.
- Consent, safety and privacy limits, thresholds, caps, stop conditions.
- Every string that a script, a test or another file reads.

In doubt, ask what goes wrong without the passage. If that would be costly, have a fresh subagent do a typical job with the new text and look. Never keep "to be safe", never cut unnoticed: doubtful cuts go on a list for the user. So does a statement that looks wrong or outdated; do not correct it silently.

## Four means, in this order

1. **Say it shorter.** One home per rule, a pointer elsewhere. A table for cases, a sentence for a principle.
2. **Cut**, by the test above.
3. **Run, don't read.** Code that the model would copy out of the text becomes a script that it calls. What the script prints is loaded too.
4. **Load on demand** what only a minority of runs needs; the main file says when to read it. Moving text that every run reads saves nothing.

## Steps

No skill named → ask the user to run `/skill-doctor` (cost and use of each skill) and propose the heaviest of the much used.

`S` stands for `python ~/.claude/skills/skill-slim/scripts/slim.py`, `W` for a new folder in the scratchpad.

1. **Freeze**: copy the skill folder's contents, or the command file, into `W/old` and `W/new`. Edit only `W/new`; notes and proof files stay outside it. If the skill comes from a plugin or an upstream project, first tell the user that an update can undo the cuts.
2. **Weigh**: `S measure W <mode> …` gives characters old → new, a stand-in for tokens, and the files changed. A mode is the files that one kind of run reads, `SKILL.md,references/a.md`; write `<old list>=<new list>` if the new text reads others. Start with what most runs load. The `description` is loaded in every regular session: trim it too, but keep its triggers.
3. **Find the readers**: `S consumers <skill folder or command file> [<repository> …]`, with the repositories that use the skill, lists the lines elsewhere that cite it or its files, the first 20 files that only name it, and its own scripts that read its text. These are leads: before you rename or retire a file, flag or mode, search for it yourself. Strings that are read stay, or the reader changes too, with consent for that file.
4. **Rewrite** one mode at a time, on-demand files included, or they will contradict the new text.
   - First list every rule and fact with all its qualifiers. Old text states a rule several times, each time with another "only", "unless", "first", default or exception. This is where function gets lost.
   - Write from the list. Copy templates and schemas by script, never retype them.
   - Walk every case, state and exit through the new wording: nothing dropped, and nothing claimed that the old text did not say.
   - Where the skill carries a version and date, set the new ones now, not after the install.
5. **Prove it** (next section).
6. **Ask once**, in one decision brief: size per mode old → new, every change in behaviour, the doubtful cuts, the files by name (readers and changelog entries included), and whether a run of the skill is under way in another session, which would mix old and new text.
7. **Install** exactly what was approved; if `W/new` has changed since, ask again.
   - `diff -rq -x __pycache__ <live> W/old` must print nothing. Otherwise the live copy changed since the freeze: stop.
   - Copy the live one to a new folder in `C:/tmp/_trash/`. Then copy the changed and added files in, move the retired ones out to that folder, and change the approved readers. The same `diff` against `W/new` must print nothing. Files added to a command go into `~/.claude/references/` or `~/.claude/scripts/`, never `commands/`: compare each by itself.
   - Run the live tests, commit locally if the files are tracked, and tell the user that open sessions may go on serving the old text.

## Proof

- **Rule inventory** by a fresh Opus subagent that did not write the text: it lists the rules of the old text before it sees your list of cuts, then marks each as kept, cut on purpose, or lost; and it names every claim that is only in the new text. Repair.
- **The skill's tests** in a throwaway copy, failures compared with those of the old version. In `W/new`, retire a test that only pins old wording and name it to the user; pin the strings that readers need instead. No tests → run old and new on the same typical job and one awkward case, and compare.
- For a skill with modes, states or exits, also a **blind exam**: one agent writes questions from the old text alone, mostly on edge cases; a second answers from the new text alone; a third grades.
- Last, **`/qc`** at the level that `~/.claude/references/workflow-contract.md` ④ and `rules/model-effort-routing.md` §3 set for skills, GPT arm included, on `W/new` with `W/old` beside it. Tell the reviewers what counts: a lost function, a contradiction or an unclear step; not other wording for the same behaviour.

Fixes to a compressed text breed new gaps, so the loop gets one confirmation cycle and no second without the user. After it, make only edits that leave the meaning alone, and rerun the tests. A Critical or Major still open, or a required check that could not run, goes to the user before step 6; nothing is installed meanwhile.
