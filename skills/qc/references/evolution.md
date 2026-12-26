# qc — Evolution proposal

Read only when a pattern has passed the bar in `SKILL.md` § Evolution Protocol.

**Necessity gate, once.** Apply `/necess --5` to the draft:

| Verdict | Do |
|---|---|
| KEEP, REFINE | present it (revised), tagged `necess --5: KEEP` or `necess --5: REFINE` |
| REFINE — defer until <trigger> | do not act; show it with its trigger, the user decides |
| RETRACT | suppress it: `Evolution check: proposal retracted by /necess --5` |
| mixed, or REFINE versions that differ | show the divergence or the versions side by side, the user decides |

**Format**, after the report:

```
### Evolution Proposal

> 🔄 **Proposed Evolution** (necess --5: KEEP | REFINE)
> **Type**: pitfall | example | overlay-gap
> **Draft entry**: `- **Title** [tag1/tag2]: One-line description`
> **Rationale**: why existing rules do not cover this
> **Action**: "Add to pitfalls.md" / "Add to examples.md" / "Flag for SKILL.md review"
>
> *Approve / modify / reject?*
```

**On approval**

- First look for an entry that overlaps; if there is one, suggest merging.
- **pitfall** → after the last entry under `## Entries` in `pitfalls.md`. Take the next ID from `pitfalls-id-map.md` § 分配登记 and register it there. End the entry with `<!-- via: evolution-proposal, YYYY-MM-DD; id: #N -->`. Cite other entries by title, never by a bare `#N`. Titles never change: a rename needs a same-day sweep of every citing place.
- **example** → after the last example in `examples.md`, in its format (bilingual title, context, fenced report), ending with `<!-- via: evolution-proposal, YYYY-MM-DD -->`.
- **overlay-gap**, or another change to `SKILL.md` → flag for a separate session, write nothing. Never propose changing the five dimensions or the severity definitions.
- The write fails → print the finished entry in a code block and report the failure.
