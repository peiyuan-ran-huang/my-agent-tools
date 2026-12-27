# Reference Value Assessment

Is the source worth keeping as a reference although it changes nothing? Keep it light: arguing at length that something is "worth saving" is action bias. If a gate fails, print "No reference value identified." and stop.

1. **Essence**: the single most valuable transferable insight, in one sentence.
2. **Use**: the file, mechanism, workflow or coming decision where it would matter most, by name.
3. **Conflict and overlap**: contradicts a rule in `~/.claude/rules/` → reject, with the reason. An existing `ref_*.md` covers it → merge into that, or reject ("Already captured by ref_X.md"). In tension with a skill's design → tell the user, who judges.
4. **Draft**, at most 50 lines with frontmatter (good ones average 35):

```
‹frontmatter: name, description, type: reference›

## [Title]

**Core insight**: [1-2 sentences]

**Key patterns**:
- [pattern] — *ecosystem: [what it maps to here, what gap it fills]*          (2-5, one line each)

**When to reference**:
- [a concrete scenario: "When building an EHR cohort extraction pipeline", not "data analysis"]   (2-4)

**Why no changes**: [1-2 sentences]

**Source**: [URL or citation]
**Related LE proposal**: [Title] (ai-dev-idea-todo.md)          (added after Leverage Exploration, else omitted)
```

5. **Before you show it**: does its "When to reference" cover a scenario that no pointer to a `ref_*.md` in MEMORY.md covers yet? Is every line needed (else trim)? Is it worth a line in an index limited to 150? No to the first or third → reject.

Then ask `Save as reference memory? (Y / N / custom title)`. A file of that name exists → ask: overwrite, rename or skip. With `--dry-run` show it only: `[DRY RUN] ref_*.md creation skipped`.

On Y or a title: create `ref_<name>.md` in `~/.claude/projects/<YOUR_CLAUDE_PROJECT_SLUG>/memory/` (configuration, harness, tools, general method) or `~/.claude/projects/C--w-<repository>/memory/` (one repository), whatever folder the session runs in; add the pointer to the MEMORY.md beside it, in its References section if it has one; log to `changelog.md`. One per invocation.

No terms of Leverage Exploration in the file (feasibility, Build Now); the two are linked only by the last field.
