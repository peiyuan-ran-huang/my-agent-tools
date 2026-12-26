# Brief template

One brief per dispatch, `RUN/briefs/wN-b<k>.md`, in the project's language, `<k>` counting this worker's briefs. A brief holds only what is particular to the unit: the user's request, the approval, the project's rules and red lines stand in `RUN/common.md`, the way of working in the worker contract. Say what is wanted and where the limits are, not how a capable colleague would do it. Leave out a section that has nothing to say, but never `Write scope` or `Done when`.

```markdown
# Brief: <the unit in a few words>

- Brief id: <worker name>-b<k>
- Run folder: <RUN> (read its `common.md` first, also if you know it: it may have changed)
- Plan row: <copied from the ledger>

## Goal

<one or two sentences>

## Inputs

<exact paths, URLs or quoted text; never a summary in place of the source>

## Write scope

<exact paths or globs; shared files you may edit under the project's protocol>

## Not yours

<neighbouring units, tempting extra work>

## Done when

<commands or checks with the expected result; the orchestrator runs them again>

## Milestones and messages

<`ORCH note` when: <milestone>; <milestone>. A `progress` message only where the orchestrator has to act before you go on>
```

Before you send it: no path of the scope belongs to another active worker or was already changed at the baseline, unless the user has given that change to this unit; you can run every done check without writing in the project tree, and a check that writes is a step for the worker; a rework brief gives each finding with its evidence; a replacement's brief adds: `A previous worker may have done part of this. Look at the folder, the git history and any remote state before you repeat an action.`
