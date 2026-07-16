# Question-quality calibration examples

Read once at Step 2; applied at Step 4. One good and one bad rendering of the SAME knowledge point, so the contrast isolates craft rather than content. The knowledge point: a plan pins its log-archive step to "move the buffer file into `_consolidated/` after a successful archive" (an idempotency mechanism).

(Rendering note: the **[assumption]** tag at the head of each stem below is the question's *type tag* — at runtime it travels as the AskUserQuestion *header* field, which markdown cannot render separately; a stem itself carries only the `[domain]` tag, when applicable.)

## Good question

> **[assumption]** The plan moves the log buffer into `_consolidated/` right after a successful archive (see the archive step). What is the load-bearing reason for that move?
>
> - **A. Idempotency guard** — otherwise the next run re-appends already-archived lines, corrupting the durable log.
> - **B. Saves disk space** — the buffer would otherwise grow without bound and eventually fill the temp volume.
> - **C. Access control** — the subdirectory carries stricter permissions, protecting archived lines from later edits.
> - **D. I don't know**

Internal records that make this a good question: correct = A. Distractor B's misconception rationale: "archival steps are for storage hygiene" — plausible because cleanup and space concerns often co-occur; wrong because the buffer is tiny and the plan states the invariant is about idempotency. Distractor C's rationale: "moving files into subfolders is a permissions pattern" — plausible from general computing habits; wrong because the location carries no ACL semantics here. Stem paraphrases the anchor without quoting the invariant sentence (which contains the answer). Options are parallel in length and register; the correct position was assigned by rotation, not habit.

Receipt: `RCPT q1: anchor=archive-step invariant sentence status=verified-object key=A`

## Bad question (same point, three violations annotated)

> **[assumption]** The plan says "a buffer at the top level ⟺ not yet archived; without the move every Evolution re-appends already-archived lines". Why move the buffer?
>
> - A. Because otherwise lines get re-appended *(correct — but the stem's verbatim quote already said so: the question tests reading the stem, not knowing the plan)*
> - B. Because the moon phase affects file mtimes *(absurd distractor — no plausible misconception behind it, so it eliminates itself)*
> - C. Because moving is faster than copying *(no recorded misconception rationale; also off-register: shorter and flippant compared to A)*
> - D. I don't know

Violations: (1) stem quotes the anchor text containing the answer — the spoiler trap; (2) distractor B is factually absurd rather than a plausible misconception; (3) distractor C lacks a misconception rationale and breaks option parallelism. A question like this inflates "correct" outcomes and destroys diagnostic value.
