---
description: "List every pending [user action] item it can discover (BLOCKING vs LATER/DEFERRED, numbered), declaring coverage when a source could not be scanned — unless --list is given, each pending decision is expanded via /brief --5 where that command is reachable, and each action item gets a where / what / command / afterwards recipe (rendered in the session language), runnable where the source supports one and marked non-runnable where it does not (--list gives the bare index)"
argument-hint: "[--blocking | --later] [--list]"
allowed-tools: Read, Grep, Glob, TaskList, Bash(ls:*)
---
<!-- version: 0.1.2 (2026-10-12) — re-synced to brief v0.2.0: the Word Cap exemption is re-justified against brief's tag-only cap, and the 审查摘要 row notes its always-printed consistency line; per-item `/brief -N` handles use --map; Phase 1.5 runs and its ruling locator quotes the ruling. -->

# /user-action — 用户侧待办清单

## Language

This published version renders the **entire roster in the session's language**: mirror whatever language the user is working in (English session → English roster; Chinese session → Chinese roster; mixed → majority language). This covers the tier headers, the item kinds, every field label, every status and fidelity marker, the empty-result and coverage strings, the two closing lines and 下一步. Each Brief box follows `brief.md` § Language, which renders it in the same session language; the plain box printed when `brief.md` is unreadable (§ Degradation) renders its labels in the session language too, using the last two rows of the table below (they match `brief.md`'s own English labels), even where the box's source spec says the box is always Chinese.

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
| 不可用（共享锚点） / 不可用（锚点直出） | unavailable (shared anchor) / unavailable (anchor-direct) |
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
| 🔴 决策简报 (the plain box, § Degradation only) | 🔴 Decision Brief |
| 📍 背景 / 🎚️ 等级 / ⚖️ 核心权衡 / 🎯 选项 / 💡 建议 / ❓ 请决定 | 📍 Context / 🎚️ Level / ⚖️ Core trade-off / 🎯 Options / 💡 Recommendation / ❓ Decision needed |

The closing lines in § Output (the `/days` advisory in its two forms, and the source-mapping line) render the same way, for example in an English session:

- footer kept: `This roster's numbers are not /days option numbers; that Brief's own lettered options work as usual (a binary Brief has none: follow its own footer).`
- footer dropped: `/days cannot target one item in this roster (empty, a letter and a number all resolve to the last Brief, and these numbers are not option numbers). Name the item by title (an item marked unavailable (…) only by title), or reopen it first with its own /brief -<N> --map.`
- source-mapping line: `Full source mapping for any decision item that printed a -N: /brief -<N> --map, where N is that item's own decision-point number, not its number in this roster (items marked unavailable (…) have no -N and are not covered).`

Wherever this file names a `brief.md` header by its Chinese literal (`决策简报（增强版）`, `决策简报`), its session-language rendering is meant too: `brief.md`'s Stage 0 and Stage 1 accept either. The Chinese utterances quoted in § Sources row 5 (「以后再说」 and the like) are detection examples, not output: match their equivalents in whatever language the user writes.

> Note: this is an intentional difference from the author's local version, whose roster is always Chinese. It is changed here so colleagues working in English get an English roster.

## Trigger

Activate only when invoked via `/user-action`. Ignore it inside code fences or blockquotes.

Every relative path below is rooted at `~/.claude/`, never at the session's working directory — this command runs from arbitrary project directories.

## Scope

Report **only what the user must act on**. Anything I can do myself belongs to `/work`, not here. Re-triage by urgency, not by `/work`'s 🟢/🟡/🔴 tiers:

- **⛔ BLOCKING** — this session, a queued task, or a downstream deliverable cannot proceed until the user acts.
- **🕒 LATER / DEFERRED** — user-owned, but nothing is currently waiting on it.

These two tiers are **this command's own, and they deliberately do NOT reuse `/checkpoint`'s `[BLOCKS]` / `[LATER]` token strings.** That namespace belongs to `commands/checkpoint.md` § Phase 1 → the **User action required** bullet, which binds it to a narrower predicate. That bullet states the predicate; this file does not reproduce it, so checkpoint's wording can move without dragging this file with it. The tiers here are deliberately wider — a queued task or a downstream deliverable counts too — and borrowing the strings for a wider boundary would leave one identifier carrying two independently falsifiable meanings, so a reader comparing the two commands' output could not tell which predicate produced a given tag. The contrast is kept and the name is not: the same item can sit under ⛔ here and still be `[LATER]` under `/checkpoint`. That is the wider scope working, not drift, and it now shows in the output instead of being a claim about it. What survives of checkpoint's predicate is a **pointer**, not a restatement. Urgency genuinely undecidable → tag it `⛔`. That last rule is **this file's own, stated here rather than pointed at**, because this command's own output depends on it and a pointer cannot be executed; it happens to run the same direction as checkpoint's fail-safe, and if that one ever reverses this one does not follow automatically. The wider boundary changes what counts as blocking, never which way an unclear case falls.

The two overlap on a deferred item that some future deliverable needs: an explicit user deferral stays 🕒 until something is actually waiting on it.

Each item is additionally `[决策]` (a ruling only the user can make) or `[行动]` (something the user must run, fetch, or handle).

## Sources — scan all five; every item names its own

| # | Source | Typical items |
|---|---|---|
| 1 | Conversation | unanswered 决策简报 / `AskUserQuestion`; "please run this yourself" handoffs; explicit deferrals |
| 2 | Pause-list hits awaiting consent (`CLAUDE.md` § Workflow ③.1–6) | L4 named consent — only where ③.1's standing authorization does not already cover the edit; the security-framework subset always does need it. Outward-facing or irreversible actions; scope change; information only the user has |
| 3 | Standing user-only channels | `git push` (AI never runs it); `mirror in/pick/out` (`rules/research-data-policy.md` §4.2/§6); deny-list negotiation (`rules/security.md`); `/skill-vetter` CAUTION awaiting approval; interactive logins via `! <cmd>`; `[restart]`-dependent config changes |
| 4 | Items `/work`, `/checkpoint` or the task list already captured | `/work`'s `[user action]` tag; `/checkpoint`'s User-action segment; the session task list via `TaskList` — the `[user action]` tag is what makes an item the user's; an `[elsewhere: TaskList]` marker neither confers that nor removes it. Use the in-context list whenever it is complete. `rules/work-snapshot-activation.md` activates only when the **user** references numbered work items, which invoking this command is not, so `/user-action` does not inherit that trigger — it reuses the rule's steps 1–5 as its snapshot-**selection** algorithm under its own condition: post-compact signals **and** the complete list absent from context |
| 5 | Commitments the user **deferred** this session | 「以后再说」/「下次」/「先记着」 on a concrete thing. **A declined offer is not an item** — a grill-me / roundtable / ai-trace-scrub / claudeception 跳过 is a closed decision, not a to-do |

**Never invent an item.** Each needs an in-context or on-disk anchor, printed as its `来源` field: a short **verbatim quote** of the anchoring text plus its location (逐字 except a credential redaction, per Fidelity below), never a turn number (no stable numbering exists to cite).

**Reconcile before listing — latest evidence wins.** A snapshot is a past reading, not current truth (`verify-inherited-state-before-acting`): drop anything since done, cancelled or superseded, and merge one item found in several sources into one entry carrying every anchor. Where the current state cannot be checked, keep the item and mark it `⚠️ 状态未复核`. A foreign session's `[queued elsewhere]` claim never removes a user-owned item — its owner is the user, not any session (`commands/work.md` § Remaining Items Triage → the **`[user action]` exception** rule).

## Decisions → `/brief --5`

Except under `--list`, which declares the omission, each `[决策]` is expanded by applying `~/.claude/commands/brief.md` Phases 1–4 **and its § Output Template** at depth `--5`, printing the resulting Brief box under the item — a tier filter narrows *which* items are printed, never how they are printed. Print it under brief's **`决策简报（增强版）`** header, never the plain one: brief's Stage 0 skips that header so an enhanced Brief consumes no `-N` index slot, whereas a plain-headered Brief would make this command's own output shift every `-N` it just handed the user.

**brief's § Output Template carries four post-box elements, and all four are disposed of here — each on its own condition.** Do not restate brief.md's rules here; it owns its own contract.

| brief post-box element | disposition here | condition |
|---|---|---|
| per-field `原文映射` | substituted by the uniform `来源` field; print each item's own `-N` beside its Brief, and say once at the end that `/brief -N --map` reopens **any item that printed one** — never "any of them", which promises a route the `不可用（…）` items do not have — and **never a hint**, which the next paragraph explains cannot isolate one decision in a shared turn | printed whenever any Brief is, except in the four cases the mode table below states |
| trailing `/days` footer | dropped, the closing advisory line standing in its place | more than one Brief is printed, **or** any one Brief covers more than one decision |
| `### 自审分歧` | **kept exactly as brief.md defines it**, printed under that item's own Brief box on brief's own emit conditions; never merged across items, abridged, or moved to the end of the roster (since brief v0.1.12 its closing line and full-divergence warning already print the count actually run, 5, and its closing line calls the passes 同上下文) | brief's own |
| `### 审查摘要` | same（brief v0.2.0 起恒印一致性首行） | same |

`--5`, which is brief's default since v0.2.0, gives the last two the most per-pass disagreement to disclose, which is what the depth was chosen for; a multi-decision roster is correspondingly long and that length is accepted — a dropped disagreement is the same class of loss as a dropped item. So `brief.md` § Word Cap does not bind a Brief inside this roster, and no `[degraded: cap exceeded]` tag is printed. Since brief v0.2.0 that cap trims nothing and only tags a box over its length, so the exemption removes only the tag, which here would mark the length this roster accepts as a defect.

**One mechanism drives every footer rule above, and it is stated once here.** `commands/days.md` resolves **every** input form — empty, a bare letter, or a bare number — against the **last** Decision Brief in the turn, however many the turn holds. So N footers would all point at the last box and a user answering item 1 would execute item 3's option; and a numbered roster plus one addressable Brief is already the whole hazard.

**The advisory line is keyed on its own condition and not on the drop**: print it whenever any Brief is printed at all, including a single Brief covering a single decision — so where the footer is KEPT the two co-print, the footer addressing that Brief's own options and the advisory ruling out this roster's item numbers, which are a different thing entirely. **It has two forms, because the hazard is not the same in both branches**, and printing the dropped-footer wording under a kept footer would tell the user on one line that `/days B` works and on the next that it does not.

| branch | what `/days` can still do | what the advisory rules out |
|---|---|---|
| footer KEPT — exactly one Brief, covering exactly one decision | that Brief *is* the last Brief, so empty-or-letter resolves to it correctly. Its lettered options stay runnable **unless it is a binary Brief**, which has none — `brief.md` § Binary decision footer replaces the whole `/days` line with 「决定后告知决定结果即可（无字母选项可传给 /days）」, and a single Brief covering a single decision is exactly where a binary one lands, so this branch must never assert letters unconditionally | **only** this roster's item numbers, which are not `/days` option numbers |
| footer DROPPED | nothing item-specific, in any of its forms | name the item's title instead, or re-open it with its own `/brief -N --map` first |

Either way an item printing `不可用（…）` has no `-N` of its own, so for those the title is the only handle. The two closing lines are then overridden by mode:

| mode | the `原文映射` line | the `/days` advisory line |
|---|---|---|
| `--list` | not printed — no expansion at all | not printed |
| `brief.md` unreadable (degradation below) | not printed — indices still exist, but the degraded boxes shift them, so no item-specific `-N` is safe to print | **printed, reduced to its first clause** (按标题点名), on its own any-Brief condition: that mode still prints lettered option boxes, so the hazard is undiminished and only the `-N` half of the remedy is unavailable |
| no `[决策]` item listed, or **no listed one printed a resolvable `-N`** — every one anchor-direct, or all of them inside one shared-anchor group, or any mix of the two | not printed — nothing to map | printed as usual |

**Isolate one decision per item.** brief's hint is a substring match over a whole assistant turn, so a turn carrying more than one decision resolves them all to the same target. Select with `-N` (Nth-most-recent **decision-point**, which brief counts per decision, not per turn), adding a hint only to narrow further. An item's `-N` slot therefore has exactly three states:

| state | when | what goes in the `-N` slot | what else that item does |
|---|---|---|---|
| resolvable | the decision has its own reachable decision-point | that number | nothing further |
| shared anchor | several decisions still cannot be separated | `不可用（共享锚点）`, written by **every member of the group, the one carrying the box included** | say so on each; print the one shared Brief under the **first printed** member (a tier filter may hide the group's first), the rest pointing at it by title; where the box covers a decision the filter hid, say so under it; for the whole group the title is the only handle |
| anchor-direct | **no decision-point is reachable** at all | `不可用（锚点直出）` | see the two paragraphs below |

The shared box's `-N` covers several decisions and would reopen all of them, so it is not an item-specific handle for the item printing it either; leaving it there hands the user a `/brief -N --map` that silently widens the very scope it promises to narrow. Never silently pick one or merge them as if they were one decision.

**Anchor-direct is defined by its test, not by a list of causes** — `-N` resolves to nothing — and the causes below are the common ones, never a closed set: an item can reach this command from sources 2–4 with **no conversation decision-point at any point in its history**, which is anchor-direct without matching any entry here. Recovered from a snapshot or the task list; older than brief's ~10-to-20-turn scan window — judged as of the turn **after** this response, which is itself one more assistant turn in that window, so a decision-point that this response would push out of it is anchor-direct now; or — the common case, since `/brief --5` is this harness's default rendering of a pending decision — **already presented as a `决策简报（增强版）`, which brief's Stage 0 rejects so it consumes no index slot at all**. Then `-N` resolves to nothing, so say so — never point `-N` at an unrelated live turn. Only Phase 1's *input* changed: Phases 1.5–4 still run at `--5`, so that box keeps the enhanced header, and not optionally here either.

**The uniform `来源` field replaces brief's per-field `原文映射` on every item, so nothing else in the roster says which printed field came from where — and `来源` can speak for the anchor alone.** Phases 2–4 add options, risks, levels and recommendations the anchor never contained, so on **every** printed Brief — resolvable, shared-anchor and anchor-direct alike; a `-N` reopens the decision for a fresh review and is no record of what this box added — every field brief's Phase 3 created or augmented carries brief.md's own `← Phase 3 完整性审查补入` annotation inline in the box (`brief.md` § Phase 2 owns both forms). The **Entirely new** form transfers unchanged; the **Augmented** form does not, its upstream half being `← 第 K 条回复` — this file's `来源` rule bans citing a turn number, and an anchor-direct item has no scanned turn to number anyway. Its upstream source is the anchor, so put that there and keep brief's augmentation half verbatim: `← 来源锚点：「<引用片段>」 + Phase 3 完整性审查补入（追加考量）`. Phase 1.5's `既有裁决：<一句话>（第 K 条）` drops the turn number too, but its source is the turn holding the user's ruling, not the item's anchor, so it quotes that ruling in the `来源` form (a short verbatim quote plus its location): `既有裁决：<一句话>（裁决原文：「<裁决引用片段>」，<位置>）`. Both substitutions are this file's own; `brief.md` is unchanged by them. Without the annotation the user reads generated content as something the cited anchor said, which is the one failure this command's **Never invent an item** rule exists to prevent.

## Actions → runnable recipe

Each `[行动]` gets 2–4 lines answering only what moves the user: **去哪** (folder / file / URL) · **做什么** · **命令** · **完成后** (what it unblocks). An action with no terminal step — visit a page, grant an approval, fetch a document — writes `命令：不适用（本项无终端步骤）`; never invent one to fill the field. **An action that HAS a terminal step whose command the source never gave** (「请你跑一下部署」 and nothing more) is a third case and takes neither of the first two: `不适用` is false, it has a terminal step, and 逐字 quotation is impossible with nothing to quote — so it writes `命令：⛔ 不可运行：来源未给出可逐字引用的命令`. The same applies field by field to 去哪 and 完成后 when the source supports neither: name the missing field, never reconstruct it.

**Fidelity (hard rule) — each kind of value is checked differently.** A **`C:` path** is `已核实` when `ls`/Read confirms it immediately before printing; a **non-C path is never probed** (`rules/research-data-policy.md` is absolute) and stays `⚠️ 未核实`. A **command** is marked `已核对原文`, never `已核实`, and only when quoted **逐字** from where it was issued — this session, or the file/rule that defines it; 逐字 fidelity establishes what was *issued*, never that it still runs, so `ls` never upgrades a command. A **URL or named download** has no read available here, so it is always `⚠️ 未核实`. Anything else carries `⚠️ 未核实` too and is never reconstructed from memory: a wrong command here is one the user then runs.

**Two states are worse than unverified and take their own marker, `⛔ 不可运行：<原因>`** — a reader who sees only `⚠️ 未核实` will try the thing anyway. (a) A **credential**: redact it wherever it appears, including inside a `来源` quote, which is then no longer 逐字 and carries `[已脱敏]` at the cut. (b) An **unresolved placeholder**: name it and the value still needed. The marker goes in the slot of the field it applies to; `来源` has no slot, so a redaction there is marked on the **title** with `[已脱敏]` — never with `⛔ 不可运行`, which asserts the item cannot be acted on and is false of a `[决策]` — beside where `⚠️ 状态未复核` goes; an unresolved placeholder inside a `来源` quote takes that same title treatment and that same prohibition, but wears `[待补值]` there rather than `[已脱敏]` — nothing was redacted, and a marker saying otherwise would be false.

## Output

```
<索引：请求范围内每项一行，--list 形态>   ← 非 --list 时先印（Output § Index first）

## ⛔ BLOCKING — 我在等你（N 项）   ← 计数形态见 Output § 末条

1. `[决策]` <一句话标题>   ← 条目级标记，按需附于标题后：⚠️ 状态未复核 · [已脱敏]（来源引文删了凭据）· [待补值]（来源引文有未解析占位符）；⛔ 不可运行 不适用于 `[决策]`（见 Fidelity §）
   来源：「<verbatim quote；凭据处写 [已脱敏]>」（<where it appeared>） / `path`
   <Brief box — `决策简报（增强版）` 表头；/days 页脚按 Decisions § 的条件去掉>
   原文映射：`/brief -<N> --map`   ← 该项自己的决策点序号；解析不到写 不可用（锚点直出），多决策共用一个 Brief 时该组 **全员**（含持框那项）写 不可用（共享锚点）（Decisions § 定义）

2. `[行动]` <一句话标题>   ← 四个条目级标记对 `[行动]` 全适用：⚠️ 状态未复核 · ⛔ 不可运行：<原因> · [已脱敏] · [待补值]
   来源：<...>
   - 去哪：`<path / URL>` `<已核实 | ⚠️ 未核实 | ⛔ 不可运行：<原因>>`   ← 来源根本没给出位置时整行写 去哪：⛔ 不可运行：<原因>，与 完成后 同形（标记槽预设有值可印，无值时无处安放）
   - 做什么：<...>
   - 命令：`<verbatim>` `<已核对原文 | ⚠️ 未核实 | ⛔ 不可运行：<原因>>`   ← 无终端步骤时整行写 命令：不适用（本项无终端步骤），不带标记；有终端步骤但来源未给出可引用命令时整行写 命令：⛔ 不可运行：来源未给出可逐字引用的命令
   - 完成后：<what it unblocks>   ← 来源不支持该字段时同样整行写 完成后：⛔ 不可运行：<原因>

## 🕒 LATER / DEFERRED — 你的，但没人在等（M 项）   ← 同上

3. ...

（页脚保留时）本清单编号不是 `/days` 的选项号；该 Brief 自己的字母选项照常可用（binary Brief 没有字母选项，以它自己的页脚为准）。／（页脚去掉时）本清单不能用 `/days` 针对单项（留空／字母／数字都解析到最后一个 Brief；编号也不是选项号）— 按标题点名（标 不可用（…） 者只能按标题），或先用该项自己印出的 `/brief -<N> --map` 重开   ← 只要印了任一 Brief 就印，与去页脚是两个条件（Decisions § 定义）；两种措辞按页脚是否保留二选一；降级形态下同条件印，但只印「按标题点名」半句
任一**印出了 `-N` 的**决策项，其完整原文映射：`/brief -<N> --map` — N 取该项自己印出的决策点序号，不是本清单的编号（标 不可用（…） 的项没有 `-N`，本行不覆盖它们）   ← 印否见 Decisions §
下一步：<本次列出的第一项的标题> — <the single smallest thing to do now>
```

- Numbering runs continuously, BLOCKING first, and is **local to this command**: `/user-action` writes no snapshot, so these numbers are **not durable**: once the roster leaves context, `rules/work-snapshot-activation.md` routes a bare 「继续 N」 to `/work`'s snapshot or to nothing, never back to this list. Numbers are for reading order; the closing 下一步 line and any follow-up name the item by **title**. Under `--blocking` / `--later`, keep the numbers each item would carry in the **unfiltered** roster (so `--later` may start at 4). **That is a guarantee only against the filter, and only while the roster itself is unchanged** — it must not be written as a promise across reruns, which nothing here can keep: no snapshot is written, so no durable identity survives, and one item completing or re-ranking shifts every ordinal after it. **Under 「覆盖未确立」 it does not hold even within one run** — an unscanned source may hold BLOCKING items that would sort ahead, so the unfiltered ordinal is not computable and `--later` cannot know whether to start at 1 or 4. Print the numbers as reading order and say 「编号为临时」 in that branch; the title is the durable handle in every branch.
- **Never truncate the roster** — an omitted item is hidden user-owned work, and an omitted ⛔ item is a hidden blocker. Rank within a tier; never cap it. **Index first**: except under `--list`, open the output with every item in the requested scope (a tier filter's hidden tier stays out) in `--list`'s one-line form, then the expansions, so an expansion cut short by response length can hide no item. If the remaining expansions will not fit, stop expanding at an item boundary and name the titles left unexpanded, each with its own `/brief -N --map` where it has a resolvable `-N` (never in the `brief.md`-unreadable mode, where items are named by title only, § Degradation); say that the rest are expanded on request by title, and suggest a tier-filtered rerun only when every unexpanded item sits in a tier other than the one cut short, since a rerun of the same tier stops at the same boundary. Never drop an expansion silently, and never abridge one to make room.
- **Titles are unique within one roster.** Where two collide, add a source-supported qualifier (project, file, target) and use the qualified title everywhere the item is named — shared-Brief pointers, the advisory, 下一步 — since the title is the only handle some items have.
- Empty result → say so for the **scope actually requested**: 「当前无待办用户侧事项（0 BLOCKING / 0 DEFERRED）」 unfiltered, or 「0 BLOCKING（LATER 尚有 M 项，本次未列）」 under `--blocking`, and its mirror 「0 DEFERRED（BLOCKING 尚有 N 项，本次未列）」 under `--later` — a filtered zero must never read as an unfiltered one. Plus the sources scanned. Never silently return nothing. **When no item was printed at all** — **both** tiers empty in an unfiltered run, the **requested** tier empty in a filtered one, or an empty `--list` — the closing 下一步 line names a first item that does not exist, so it is replaced by 「无下一步」 and never improvised into an action. One tier empty while the other holds items is **not** this case: an item was printed, so 下一步 names it.
- A source that could not be scanned is **not** a zero (the 0-vs-unknown distinction is `/checkpoint`'s): name it as 「覆盖未确立 — <what could not be checked>」, and since the roster is then a floor rather than a total, each printed tier header reads 「（N 项，覆盖未确立）」 and no bare count is printed anywhere. `--list` prints no tier headers, so it carries the same disclosure as its own first line, above the index. **This overrides the empty-result forms above** — an unscanned source means the tier reads as a floor, never as `0`. Every item actually found is still listed. **Zero found under an unestablished coverage has its own header, because the override would otherwise leave that case with no legal rendering at all**: the tier reads 「（已找到 0 项；总数未知，覆盖未确立）」. That is not the `0` the override bans — the banned form asserts a total, this one reports an observation and says the total is unknown — and the 下一步 line still becomes 「无下一步」, no item having been printed. `--list` prints no tier header, so under an empty `--list` that same observation joins its own first line beside the coverage disclosure — otherwise the banned `0` form is out, the header form is unreachable, and the observation has nowhere to go at all.

## Arguments

Parse `$ARGUMENTS` as whitespace-separated tokens, each with any balanced surrounding quotes removed (so `"--later"` is `--later`, and `"--later --list"` is one token that matches nothing); a token is a flag only on an exact match, and an empty or unmatched-quote token is unrecognized. Unrecognized input → print this table above the result, discard only the unrecognized tokens, and run whatever recognized flags remain (none left → the default).

| Input | Meaning |
|---|---|
| `/user-action` | Default — both tiers, briefs and recipes expanded |
| `--blocking` / `--later` | That tier only, keeping unfiltered-roster numbers where computable (see Output); briefs and recipes still expanded |
| `--list` | Index mode: one line per item (`N. [tier][kind] 标题 <条目级标记> — 来源`). Deliberately skips the Brief expansion, the per-item `原文映射`, the recipe, and both closing lines — the `/days` advisory and the 原文映射 line, per Decisions § — though not 下一步 — say so in the output, and name `/user-action` (no flag) as the way to get them; its first line also carries the coverage disclosure (Output § 末条) |

A tier flag composes with `--list` (`--blocking --list` = that tier, index form); `--blocking --later` is just the default. Two tier flags or two modes never conflict, so nothing here is an error.

**A roster turn that prints no `决策简报（增强版）` box is not skipped by brief's Stage 0** — every `--list` run, and an expanded run with no `[决策]` expanded — so its `来源` quotes can meet brief's Stage 2 signals and count as a new decision-point. Such a run says so in its output: an earlier `/brief -N` handle may now be shifted, so re-resolve it rather than reuse it.

## Degradation

- `brief.md` unreadable → print the plain 6-field 决策简报 defined in `CLAUDE.md` § Other standing discipline and state that the 5-pass self-review did not run. The enhanced header stays off here — it would attest a review that did not happen — so these boxes **do** consume `-N` slots: drop every per-item `原文映射` line and the closing `/brief -N --map` line in this mode and name items by title only, rather than printing indices this command's own output has just shifted — and say in the output that those boxes shift **every** `-N` in the session, so an index the user was handed earlier is now stale. **Do not report the number of boxes as the shift amount.** brief counts index slots per **decision-point**, not per box, and a single plain box may cover several decisions where they could not be separated, so "the number of boxes printed" undercounts exactly there. Where the decision-points behind the printed boxes can be counted, that count is the shift; where they cannot, say only that every earlier `-N` has been invalidated — a wrong number is worse here than no number, being the one thing the user would act on. **The plain template carries no `/days` footer at all**, so Decisions §'s drop condition — keyed on roster shape — has nothing to act on in this mode: the advisory always takes the footer-**dropped** wording here, reduced to its 按标题点名 half, whatever the roster's shape. The footer-kept wording is never printed in this mode, so its 「以它自己的页脚为准」 never points at a footer that does not exist. Never downgrade silently.
- Post-compact **with the complete numbered list absent from context** and no matching snapshot → skip snapshot recovery, keep scanning every other source that is still reachable, and say the snapshot scan found nothing (`rules/work-snapshot-activation.md` step 5). That lost source makes the roster a floor, so the coverage-unknown rendering applies. **Both halves of that condition are load-bearing** — Sources #4 selects a snapshot only when the complete list is *also* absent, so a post-compact run whose list survived in context lost no source at all, and declaring coverage unestablished there would report a gap that does not exist. Never adopt a snapshot the rule rejects. One it accepts on the topic check alone (no `session-id` on the candidate, or the current session's UUID undeterminable) is not proven to be this session's: mark every item that snapshot alone supplies `⚠️ 状态未复核`, and say in the output that its session could not be confirmed.
