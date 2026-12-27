---
description: "List everything that waits on the user (BLOCKING or LATER, numbered): each decision expanded as a /brief --5 box, each action as a where / what / command / afterwards recipe, in the session's language; --list gives the bare index"
argument-hint: "[--blocking | --later] [--list]"
disable-model-invocation: true
allowed-tools: Read, Grep, Glob, TaskList, Bash(ls:*)
---
<!-- version: 0.3.0 (2026-12-26) — slimmed, same behaviour. -->

# /user-action — 用户侧待办清单

Lists **only what the user must act on**; what I can do myself belongs to `/work`. Relative paths below stand under `~/.claude/`, whatever the working directory.

- **⛔ BLOCKING**: this session, a queued task or a deliverable cannot go on until the user acts. Undecidable → ⛔. (Wider than `/checkpoint`'s `[BLOCKS]`; do not carry its tags over.)
- **🕒 LATER / DEFERRED**: the user's, but nothing waits for it now. What the user deferred stays here until something does.
- Kind: `[决策]`, a ruling only the user can make, or `[行动]`, something the user must run, fetch or handle.

## Language

This published version renders the **entire roster in the session's language**: mirror whatever language the user is working in (English session → English roster; Chinese session → Chinese roster; mixed → majority language). This covers the tier headers, the item kinds, every field label, every status and fidelity marker, the empty-result and coverage strings, the closing line and 下一步. Each Brief box follows `brief.md` § Language, which renders it in the same session language; the plain box printed when `brief.md` is unreadable (§ When something fails) renders its labels in the session language too, using the last two rows of the table below (they match `brief.md`'s own English labels), even where the box's source spec says the box is always Chinese.

The template in § Output and the strings quoted elsewhere in this file are written in **Chinese** (the author's original working language). They show *layout and meaning*, not a language mandate. In an English session, render the English equivalents:

| Chinese (in this file) | English equivalent |
|---|---|
| ⛔ BLOCKING — 我在等你（N 项） | ⛔ BLOCKING — waiting on you (N items) |
| 🕒 LATER / DEFERRED — 你的，但没人在等（M 项） | 🕒 LATER / DEFERRED — yours, nothing waiting on it (M items) |
| `[决策]` / `[行动]` | `[decision]` / `[action]` |
| 来源 | Source |
| 去哪 / 做什么 / 命令 / 完成后 | Where / What / Command / Afterwards |
| 已核实 | verified |
| 已核对原文 | checked against source |
| ⚠️ 未核实 | ⚠️ unverified |
| ⛔ 不可运行：<原因> | ⛔ not runnable: <reason> |
| 命令：不适用（本项无终端步骤） | Command: n/a (no terminal step) |
| 命令：⛔ 不可运行：来源未给出可逐字引用的命令 | Command: ⛔ not runnable: the source gives no command to quote verbatim |
| ⚠️ 状态未复核 | ⚠️ state not re-checked |
| [已脱敏] | [redacted] |
| [待补值] | [value needed] |
| 原文映射 | Source mapping |
| 覆盖未确立 — <…> | coverage not established — <…> |
| （N 项，覆盖未确立） | (N items, coverage not established) |
| （已找到 0 项；总数未知，覆盖未确立） | (0 found; total unknown, coverage not established) |
| 编号为临时 | numbers are provisional |
| 当前无待办用户侧事项（0 BLOCKING / 0 DEFERRED） | Nothing is waiting on you (0 BLOCKING / 0 DEFERRED) |
| 0 BLOCKING（LATER 尚有 M 项，本次未列） | 0 BLOCKING (M LATER items exist, not listed this run) |
| 0 DEFERRED（BLOCKING 尚有 N 项，本次未列） | 0 DEFERRED (N BLOCKING items exist, not listed this run) |
| 下一步：<标题> — <…> / 无下一步 | Next step: <title> — <…> / No next step |
| `← 来源锚点：「<引用片段>」 + Phase 3 完整性审查补入（追加考量）` | `← source anchor: "<quoted fragment>" + Phase 3 completeness-review addition (added consideration)` |
| `既有裁决：<一句话>（裁决原文：「<裁决引用片段>」，<位置>）` | `Standing ruling: <one sentence> (ruling text: "<quoted fragment>", <location>)` |
| 🔴 决策简报 (the plain box, § When something fails only) | 🔴 Decision Brief |
| 📍 背景 / 🎚️ 等级 / ⚖️ 核心权衡 / 🎯 选项 / 💡 建议 / ❓ 请决定 | 📍 Context / 🎚️ Level / ⚖️ Core trade-off / 🎯 Options / 💡 Recommendation / ❓ Decision needed |

The closing line in § Output renders the same way, for example in an English session:

- full form: `This roster's numbers are not /days option numbers, and /days left empty, a letter or a number acts only on the last Brief; name the item by title. A decision item whose source is a reply of this session that holds no enhanced Brief can also be reopened with /brief "<a fragment of its source quote>"; every other item can only be named by title.`
- degraded form (§ When something fails, `brief.md` unreadable): its first sentence only, `This roster's numbers are not /days option numbers, and /days left empty, a letter or a number acts only on the last Brief; name the item by title.`

Wherever this file names a `brief.md` header by its Chinese literal (`决策简报（增强版）`, `决策简报`), its session-language rendering is meant too: `brief.md` § Detection accepts either. The Chinese utterances quoted in § Sources, point 5 (「以后再说」 and the like) are detection examples, not output: match their equivalents in whatever language the user writes.

> Note: this is an intentional difference from the author's local version, whose roster is always Chinese. It is changed here so colleagues working in English get an English roster.

## Arguments

| Input | Meaning |
|---|---|
| none | both tiers, everything expanded |
| `--blocking` or `--later` | that tier only, expanded; both together = the default, both tiers |
| `--list` | index only, one line per item: `N. [tier][kind] 标题 <标记> — 来源`; goes with a tier flag. No Briefs, no recipes, no closing line, but 下一步. Say so, and name `/user-action` as the way to get them |

Tokens are separated by whitespace outside quotes, lose a balanced pair of surrounding quotes, and must match exactly (`"--later --list"` in one pair is one token and matches nothing). Others, empty or with an unmatched quote included: print this table above the result, ignore them, use the rest (none left → the default).

## Sources: scan all five

1. **Conversation**: unanswered 决策简报 or AskUserQuestion, "please run this yourself", explicit deferrals.
2. **Consent awaited** (`references/workflow-contract.md` ③.1–6): L4 consent for each named file, outward-facing or irreversible actions, change of scope, information only the user has.
3. **Standing user-only channels**: `git push`; copying a file from another drive to C:; deny-list changes; a `/skill-vetter` CAUTION; logins via `! <cmd>`; configuration that needs a restart.
4. **Items already captured**: `[user action]` in `/work`'s list, `/checkpoint`'s user-action segment, TaskList. The `[user action]` tag makes an item the user's; `[elsewhere: TaskList]` changes nothing, and another session's `[queued elsewhere]` never removes one. Use the list in context if it is complete. Only after a compaction **and** with the complete list gone, select a snapshot by steps 1–5 of `rules/work-snapshot-activation.md`.
5. **Deferred by the user this session** (「以后再说」「下次」「先记着」) about a concrete thing. A declined offer (grill-me, roundtable, ai-trace-scrub, claudeception) is closed, not an item.

**Never invent an item.** Each has a `来源`: a short verbatim quote, one contiguous piece of a single line, no ellipsis, any credential cut out as `[已脱敏]`, and where it stands. Never a turn number.

**The latest evidence wins**: drop what is done, cancelled or superseded; merge duplicates into one item with all anchors. State cannot be checked → keep it, marked `⚠️ 状态未复核`.

## Decisions

Expand each `[决策]` (not under `--list`) by `commands/brief.md` Phases 1–4 and its § Output Template at depth `--5`. The target is the item's own anchor, never one that brief detects; its later Phases treat that anchor as the detected decision-point. brief's rules hold, except:

- Header always `决策简报（增强版）`, so that a later `/brief` skips this roster.
- `来源` replaces brief's per-field `原文映射`. What brief's Phase 3 added stays marked in the box: `← Phase 3 完整性审查补入（原文未列）` for a new field; for an augmented one `← 来源锚点：「<引用片段>」 + Phase 3 完整性审查补入（追加考量）`; and `既有裁决：<一句话>（裁决原文：「<裁决引用片段>」，<位置>）` with the quote of the ruling itself. No turn numbers.
- No `/days` footer, the binary form included: `/days` reaches only the last Brief of a turn.
- `### 自审分歧` and `### 审查摘要` stay as brief defines them, under that item's own box, never merged, shortened or moved.
- brief's word cap does not hold here, and no `[degraded: cap exceeded]` is printed.

Decisions that cannot be separated share one Brief, under the first printed of them; every member says so and points to it by title, and a decision hidden by the tier filter is named under the box. Never silently pick one or fuse them.

## Actions

Each `[行动]` gets **去哪**, **做什么**, **命令**, **完成后** (what it unblocks). Never fill a gap from memory: the user will run what stands here.

| Value | Marker |
|---|---|
| `C:` path | `✅ 已核实` after `ls` or Read just now, otherwise `⚠️ 未核实` |
| Path on another drive | never probe it; `⚠️ 未核实` |
| Command | `✅ 已核对原文` only if quoted verbatim from where it was issued (this session, or the file that defines it), otherwise `⚠️ 未核实`; never `已核实`, never rebuilt from memory |
| URL, download, anything else | `⚠️ 未核实` |
| Contains a credential | `[已脱敏]` in its place; the field gets `⛔ 不可运行：<原因>` |
| Contains an unresolved placeholder | `⛔ 不可运行：<占位符，还需要什么值>` |
| No terminal step at all | `命令：不适用（本项无终端步骤）` |
| A terminal step, but the source gives no command | `命令：⛔ 不可运行：来源未给出可逐字引用的命令` |
| 去哪 or 完成后 not in the source | the whole line `<字段>：⛔ 不可运行：<原因>` |

**Cut a credential out wherever it appears**: field, title, `来源` quote or Brief box.

**Title markers**: `⚠️ 状态未复核`; `[已脱敏]` or `[待补值]` for a credential or placeholder inside the `来源` quote, never `⛔ 不可运行` for that. An `[行动]` may, as needed, carry `⛔ 不可运行：<原因>` on its title too, so that the index shows it; a `[决策]` never does.

## Output

```
<索引：所请求范围内每项一行，--list 形态>   （--list 时只印这一段、下一步 和各项声明）

## ⛔ BLOCKING — 我在等你（N 项）

1. `[决策]` <标题> <标题级标记>
   来源：「<原文引用>」（<位置>） / `path`
   <Brief box>

2. `[行动]` <标题> <标题级标记>
   来源：<...>
   - 去哪：`<path / URL>` <标记>
   - 做什么：<...>
   - 命令：`<verbatim>` <标记>
   - 完成后：<...>

## 🕒 LATER / DEFERRED — 你的，但没人在等（M 项）

3. ...

本清单编号不是 `/days` 选项号，`/days` 的留空、字母或数字也只作用于最后一个 Brief；按标题点名。来源为本会话一条不含增强版简报的 assistant 回复的决策项，还可试 `/brief "<其来源引文中的一段>"` 重开；其余各项只能按标题点名
下一步：<本次列出的第一项的标题> — <the smallest thing to do now>
```

- **Closing line** (「本清单编号…」): once, if any Brief was printed. In a `/brief "…"` hint, take a piece inside the quote that holds no `"` and no `[已脱敏]`; a reply outside brief's scan window does not qualify.
- **Numbers** run on through both tiers, ⛔ first, and only give the reading order: they are not stored, and 「继续 N」 does not lead back here. The title names an item, also in 下一步. Under a tier filter keep the numbers of the unfiltered roster, unless coverage is not established (below): then they only give the order.
- **Titles are unique**; where two collide, add project, file or target as the source gives it, and use that title everywhere.
- **Rank within each tier**, the most urgent first. **Never cut the roster.** The index comes first, so nothing can be hidden. If the expansions do not all fit, stop at an item boundary, name the titles left, and offer to expand them by title; suggest a tier filter only if none of them is in the tier where the expansion stopped. Never shorten or silently drop one.
- **Empty** → 「当前无待办用户侧事项（0 BLOCKING / 0 DEFERRED）」; under a filter 「0 BLOCKING（LATER 尚有 M 项，本次未列）」 or 「0 DEFERRED（BLOCKING 尚有 N 项，本次未列）」; plus the sources scanned. No item printed at all → 「无下一步」.
- **A source that could not be scanned is not a zero.** Say 「覆盖未确立 — <what could not be checked>」, list what was found, print no bare count anywhere: headers read 「（N 项，覆盖未确立）」, or with nothing found 「（已找到 0 项；总数未知，覆盖未确立）」. Under `--list` this is the first line, with nothing found 「已找到 0 项；总数未知，覆盖未确立」. It overrides the empty forms. Then the numbers are provisional: say 「编号为临时」.
- **No 增强版 box printed** (`--list`, no decision, brief unreadable) → say that a later `/brief` may take a decision quoted here for one of its own.

## When something fails

- `commands/brief.md` unreadable → print the plain 决策简报 of `references/workflow-contract.md`, without the enhanced header, and say that the 5-pass review did not run. Of the closing line only the part up to the first 「按标题点名」.
- Snapshot recovery finds no match → say so and scan the other sources; coverage is not established. Never take a snapshot that the rule rejects. One accepted by topic alone (no `session-id`, or this session's id unknown) → mark the items that it alone supplies `⚠️ 状态未复核` and say that its session could not be confirmed.
