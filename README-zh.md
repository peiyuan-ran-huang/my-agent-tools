# my-agent-tools

[English](README.md) · **中文**

供 AI agent（如 Claude Code）复用的工具集（skill 与 command），在多台设备间同步。

## 目录结构

```
skills/
  <skill-name>/
    SKILL.md      ← skill 提示词模板（英文）
  qc/             ← 对代码、计划、文档、数据、建议或 skill 做五维审查（/qc）
  audit/          ← 对高风险的论文、代码库、计划或数据分析做多轮深度审计（/audit）
  sharingan/      ← 借外部资源优化 Claude Code 配置（/sharingan）
  relay/          ← 多会话学术项目的跨会话状态管理（/relay）
  know-unknowns/  ← 针对工作产物的测验式盲点诊断（/know-unknowns）
  orchestrate/    ← 规划者兼调度者，调度 herdr 窗格里的 1–3 个 worker 会话（/orchestrate）
  mental-model/   ← 为一个工作对象建立经核实的分层心智模型，并在引导式会话里传给你（/mental-model）
  skill-slim/     ← 给过重的 skill 或斜杠命令瘦身而不丢功能（/skill-slim）

commands/         ← 斜杠命令
  work.md         ← 会话工作小结（/work）
  handoff.md      ← 会话交接文档生成器（/handoff）
  rus.md          ← 轻量自审 "r u sure?"（/rus）
  prompt.md       ← 会话续接提示词（/prompt）
  pre-compact.md  ← /compact 前的上下文备份（/pre-compact）
  necess.md       ← 对 Claude 自身提案的 5 关必要性审查（/necess）
  brief.md        ← 增强版决策简报生成器（/brief）
  days.md         ← 执行我上一条推荐选项 "do as you suggested"（/days）
  explain.md      ← 大白话转译器（/explain）
  meta-think.md   ← 抽身式战略元审查（/meta-think）
  auto-run.md     ← 带安全边界的自主任务执行（/auto-run）
  checkpoint.md   ← 手动 /compact 前的检查点（/checkpoint）
  user-action.md  ← 列出所有在等你的事（/user-action）
  update-progress.md ← 刷新项目快照文件（/update-progress）

references/
  auto-run-detail.md ← /auto-run 少见情形的处理，只在遇到时读取（装到 ~/.claude/references/）

scripts/
  qc_sub_rotate.py ← qc --sub 工作目录轮转（安装到 ~/.claude/scripts/）
  autorun_prune.py ← /auto-run 的运行目录创建、清单与日志留存（安装到 ~/.claude/scripts/）
  checkpoint_notes.py ← /checkpoint 溢出笔记与 /pre-compact 备份的命名、清理与退役（安装到 ~/.claude/scripts/）
  work_snapshot.py ← /work 快照目录：归属扫描、快照路径、陈旧探测与留存（安装到 ~/.claude/scripts/）
  work_mem.py ← /work --mem：把一个会话的真实对话从会话记录写成文本文件（安装到 ~/.claude/scripts/）
```

## 首次安装（新设备）

```bash
git clone https://github.com/peiyuan-ran-huang/my-agent-tools.git ~/my-agent-tools
bash ~/my-agent-tools/sync.sh
```

## 更新（已有设备）

```bash
bash ~/my-agent-tools/sync.sh
```

## Skills

多数 skill 只用显式的 `/name` 斜杠命令触发，自然语言的近义说法不会触发它们；例外会在各自那一行里说明。

| Skill | 触发方式 | 说明 |
|-------|---------|------|
| qc | `/qc [target] [criteria] [--loop [N]] [--sub] [--lite] [--sonnet\|--haiku\|--gpt] [--hybrid] [--ds] [--resume]` | 五维 QC 审查（正确性／完整性／最优性／一致性／规范性）。支持循环模式、子 agent 反事实检查、精简模式，以及跨模型（GPT、DeepSeek）验证。除了输入 `/qc`，直接带参数调用这个 skill 也会启动它。中英双语。 |
| audit | `/audit [target] [--focus X] [--out path] [--lang zh/en] [--lite]` | 多轮深度审计，由并行子 agent 分三个阶段完成：规划 → 派发 → 汇总。支持指定关注领域、输出路径、语言覆盖和精简模式。中英双语。 |
| sharingan | `/sharingan <source> [--target <category>] [--auto] [--dry-run] [--no-ref] [--explore] [--no-explore] [context...]` | 借外部资源做自我优化。10 阶段流程，从 URL、代码仓库或本地文件里提炼洞见，再落到 Claude Code 配置上。双 EXIT POINT、内建 QC、安全预检。中英双语。 |
| relay | `/relay <init / status / work / done / log / note / backlog / amend / reopen>` | 面向多会话学术项目的跨会话状态管理器。以文件形式（`.relay/` 目录）记录任务、约定和决策，跨会话延续；状态文件由 `scripts/relay.py`（Python）维护。支持论文／返修／分析／申请书／代码五类项目，按配置做领域适配。 |
| know-unknowns | `/know-unknowns [target] [--<coverage%>] [--focus "<topic>"] [--change [<range>]] [--save] [--verify]` | 针对你指定的工作产物做测验式盲点诊断，找出你不知道自己不知道的部分，逐条讲清楚，顺带标出产物里可疑的地方（它是 QC 的辅助，不能替代 QC）。通过用户确认的 Evolution 协议，逐步养出一份本地的易错点校准文件。除了 `/know-unknowns`，你点名这个 skill 时它也会启动。核心为英文，测验正文跟随会话语言。 |
| orchestrate | `/orchestrate <task \| status \| resume [run-id] \| stop>` | 把当前会话变成规划者兼调度者，用相邻 herdr 窗格里的 1–3 个 worker Claude Code 会话（不是子 agent）推进一个多步骤的大任务：先做适配性检查（单会话更合适时会直说），只设一道计划审批关，用 `SendMessage` 下发自包含的任务简报，每项工作只交一份简短汇报，问题逐字转达，验收先跑确定性检查，并维护一份经得起上下文压缩的运行台账。固定步骤由脚本完成：启动并看护 worker、给上下文过大的 worker 输入 `/compact`、管理提交锁。需要 herdr（`HERDR_ENV=1`）和 Python 3.12 或更高版本；见下方前提说明。英文。 |
| mental-model | `/mental-model [build\|refresh\|check] <target> [--mission "..."] [--focus "..."] [--time <min>] [--card-only] [--verify\|--no-verify]` | 为一个工作对象（论文、工具、脚本、任务、项目或多项目体系）建立经核实的分层心智模型，并传到你的脑子里：先在磁盘上写一张有证据锚点的模型卡，再走一段简短的引导式会话（诊断你已经知道什么、在关键点上先预测再揭晓、复述讲解、迁移提问）。三种模式：build（默认）、refresh（对象变了之后重新核实受影响的论断，报告模型的变化）、check（对照已有模型卡做间隔复测）。除 `/mental-model` 外，你明确要求为某个具体对象建立、刷新或检查心智模型时它也会启动。不用于一次性的解释、产物审查（`/qc`、`/audit`）或只做测验的盲点诊断（`/know-unknowns`）。文件为英文，会话正文跟随会话语言。 |
| skill-slim | `/skill-slim [skill 或命令]` | 把已安装的 skill 或斜杠命令每次运行加载的内容至少减半，而不丢功能：先冻结副本，按模式测量，再改写（说得更短、删减、把照抄的代码变成脚本、少用的部分按需加载），然后证明没有丢失（独立规则清点、测试、盲考、`/qc`），经一次同意后安装。除了 `/skill-slim`，说某个 skill 太重或要求精简时也会启动。不用于评分、修复或扩展 skill。英文，带中文触发词。 |

## Commands

更轻的单文件工具，和上面的 skill 互补。

| 工具 | 触发方式 | 说明 |
|------|---------|------|
| work | `/work [--mem] [directive]` | 会话小结（已完成、待处理、剩余事项，带编号），并把这份列表快照到磁盘，供压缩之后恢复；带自由文本参数时，小结之后按该指令执行，`--mem` 从会话记录中找回压缩丢掉的内容（`--broaden` 再加记忆笔记；v3.0.0） |
| handoff | `/handoff [path]` | 四阶段会话交接文档生成器，带 QC 审查 |
| rus | `/rus [--N]` | 对上一条回复做批判性自审（“r u sure?”）——换角度（四个视角，其中一个对照你已给出的裁定和常设规则做检查）+ 三维检查 + 可选的 N 轮反事实汇总（v1.5.1） |
| prompt | `/prompt [desc] [--file [path]]` | 会话续接提示词生成器（v0.4.4） |
| necess | `/necess [--N]` | 对 Claude 自身提案的 5 关必要性审查——防的是行动偏误和钻牛角尖；对每条提案给出 KEEP / REFINE / RETRACT，默认跑 5 轮（可用 `--N` 指定），你已给出的裁定不在审查范围内（v1.3.0） |
| pre-compact | `/pre-compact [topic hint]` | 压缩前的上下文备份——在 `/compact` 之前把只存在于上下文里的关键内容提取出来，免得丢掉（v0.4.1） |
| brief | `/brief ["hint"] [-N] [--N] [--map] [--batch]` | 增强版决策简报生成器——识别显性和隐性的决策点，核对你已给出的裁定，用 `/rus` 式多轮自审（默认 5 轮，可用 `--N` 指定），再转成大白话；输出一份不必读完整分析也能据以行动的简报。`--batch` 输出 AskUserQuestion 字段而不是简报框，`--map` 恢复逐字的来源引文（v0.3.3） |
| days | `/days ["" \| A \| 1 \| caveat]` | “照你说的做”快捷方式——确认并执行上一份决策简报里的推荐选项（不带参数）、指定的选项（字母或数字），或带一句附加说明的推荐选项（自由文本）。它不是绕过 QC 深度的后门（v0.2.0） |
| explain | `/explain [target]` | 把技术性输出重讲一遍——数字、路径、术语一个不改，只把行话换成类比；不新增论断，不改变立场，也不做语言翻译（v1.0.1） |
| meta-think | `/meta-think [hint] [--deep] [--multi]` | 从当前任务的隧道视野里抽身——由资深评审人格从第一性原理出发，对项目／目标／计划／执行做元审查，输出按 ROI 排序的建议。`--deep` 为多轮问答，`--multi` 为三视角综合（v0.4.1） |
| auto-run | `/auto-run [--notify] [--lite] [scope]` | 自主完成任务——在安全边界内把当前会话的任务跑到底：常规岔路做深度自审，重大岔路停下来给出增强版决策简报；全程留审计轨迹。`--notify` 在每次暂停和完成时提醒，`--lite` 把完成判定交给更轻的模型。需要 `scripts/autorun_prune.py`（v2.3.0） |
| checkpoint | `/checkpoint [focus note]` | 手动 `/compact` 前的检查点——把会话状态收进一个可直接续接的 CHECKPOINT 块，并起草一条聚焦的 `/compact` 命令，让压缩之后工作能接得上。最多写两个有界的文件（scratch 目录里的一份溢出笔记；一条待定知识观察——见下），并会清理它自己在那个 scratch 目录里的旧笔记，手动 `/compact` 和后续续接交回给你（v1.7.0） |
| user-action | `/user-action [--blocking \| --later] [--list]` | 列出所有只能由你来处理的待办——要你拍板的决策、要你运行／获取／批准的事——分成 ⛔ BLOCKING（有东西在等你）和 🕒 LATER / DEFERRED 两档，连续编号，每项逐字引用它的出处。决策展开成 `/brief --5` 的简报框，行动给出「去哪／做什么／命令／完成后」配方，命令逐字引用、引不到就标为不可运行；扫不到的来源会明说，不当作零。`--list` 只给索引。只读：不写任何文件（v0.3.0） |
| update-progress | `/update-progress [--dry-run] [what changed]` | 刷新项目里快照型的指引文件（CLAUDE.md / AGENTS.md / 状态文档），让它们写的是工作现在的状态：替换，从不追加。裸调用 = 上次运行以来的变化（取自 git，非 git 项目取文件时间）；带自由文本 = 只处理你描述的变化，每条先对照磁盘或 git 核实。就地改对应的章节（找不到合适章节时写进一个生成块），修正已改名或删除路径的过时提及，并保留一行记录基线的标记；`--dry-run` 只打印计划、不写任何文件（v0.2.0） |

## 前提与已知特性

这些工具都是在我自己设备的 harness 上开发的，平时也在这套环境里用。写的时候是按自包含来做的，但极少数情况下，某个工具可能引用了我发布时漏掉的配套文件。你要是碰上了，欢迎提 PR 或直接联系我，我补上。

它们是为一位中英双语的 Claude Code 重度用户写的。开箱即用，但有几个功能依赖作者个人的配置约定；没有这些约定时，它们会优雅降级：

- **验证深度阶梯** — `/brief` 的升级提示（阶梯的 L4 `--sub` 形式）引用的是作者个人 `~/.claude/references/workflow-contract.md` 里的阶梯，`/auto-run` 的审查级别和 `/meta-think` 里逐条建议的 L 等级映射也引用它，后者还提到一个 `ref_verification_depth_ladder.md` 记忆文件。前一个文件里还有普通决策简报的格式和需要征得同意的操作清单，`/brief`、`/meta-think`、`/auto-run`、`/user-action` 都指向它。两个文件都没有在本仓库发布，请当作指向你自己对应文件的指针。`/meta-think` 输出里的 `<YOUR_CLAUDE_PROJECT_SLUG>` 是你自己记忆目录的占位符，验证深度请自行判断。
- **交接时的经验抽取自检** — `/work`（会话回顾时）和 `/checkpoint`（最后一个阶段）跑的是同一个自检，下面以 `/checkpoint` 为例说明。`/checkpoint` 的最后一个阶段会跑一次 Tier-1 自检（「这次任务有没有产出可复用的东西？」），其定义在作者个人的 `rules/claudeception-activation.md` 里；自检为正时，会在你自己的 `~/.claude/skills/claudeception/memory/tentative/` 下记一条观察（属于 `claudeception` skill，本仓库未发布）。这次写入落在 `~/.claude/` 里，所以会弹一次权限确认，和清理旧笔记那步一样。没有那个 rule 文件，自检就没有定义，不会跑。有 rule 文件时，写入仍可能被拒绝或失败，命令会走它自己写明的兜底：把这条观察压缩进起草好的 `/compact` 参数里，等你续接后再记录。两种情况下确实不受影响的，是状态捕获本身、溢出笔记及其保留期清理。
- **`/qc` 背后的辅助脚本** — 自 qc v3.7.0 起，每一轮 `--sub` 都用 `python ~/.claude/scripts/qc_sub_rotate.py <id>` 准备工作目录：旧目录不删除，而是移进一个保留 7 天的暂存区。这个脚本**已在本仓库发布**（`scripts/`），`sync.sh` 会把它装到 `~/.claude/scripts/`。已有副本且内容不同时不覆盖，所以要换用新版脚本，请先删掉已安装的副本再重跑 `sync.sh`。缺了它，任何 `--sub` 派发都拿不到工作目录：panel 臂或不带 `--gpt` 的非 loop `/qc --sub` 会回落为 inline 反事实（`[degraded: inline fallback]`，裸 `--sub` 的 Opus panel 臂会先尝试 DeepSeek 臂，而它同样需要这个目录），失去上下文隔离；但 `--loop --sub` 的 Opus 终门永不回落 inline，这类循环会暂停（`gate-undispatchable`），而非 loop 的 `/qc --sub --gpt` 会报告失败并结束，不给出评审。和 qc 其余 `--sub` 路径（`/c/tmp/...`）一样，它默认运行在 Windows + Git Bash 上。qc 提到的其他辅助脚本**未发布**。`qc_roster_append.py` 在每次 `--loop --sub` 的 panel 或终门派发前冻结 panel 名单；qc 规范不允许用其他方式写这条记录，所以缺了它（又没有你自己的替代版）时，`--loop --sub` 在这一步没有合规的路可走。`qc_round_log_append.py` 和 `qc_round_log_archive.py` 在循环结束时写入并镜像作者的循环有效性日志；缺失时这一步跳过、不阻塞（`[degraded: round-log skipped]`）。`--ds` DeepSeek 臂需要 `dsh_verify.py`（用 Python 3.14+ 运行）和 DeepSeek Harness CLI（`dsh`），`--gpt` / `--hybrid` 需要配好 `verify` profile 的 Codex CLI；缺失时，跨模型臂走 qc 自带的降级路径。`codex_arm.py` 同样未发布，GPT 臂也离不开它：qc 的 GPT 流程在每个臂的构造检查、轮询、模型核验和确认时运行它，所以缺了它，没有一个 GPT 臂能通过构造检查，`--gpt` / `--hybrid` 因此给不出 GPT 结论；若有存活的 `--ds` 臂，qc 继续用它，否则改派一次 Opus 替补评审顶替 panel（`[degraded: gpt check failed → opus]`）。自 v2.0.0 起，`/auto-run` 用 `python ~/.claude/scripts/autorun_prune.py` 创建每次运行并清理旧的审计日志，该脚本同样在本仓库发布、由 `sync.sh` 以相同方式安装；缺了它，`/auto-run` 建不了运行目录，会在 pre-flight 暂停。它的留存规则把过期的运行移进 `C:/tmp/auto-run-logs/` 下的 `_trash/` 暂存区，满 7 天窗口后才删除；`python ~/.claude/scripts/autorun_prune.py --selftest` 在临时目录里检验这一行为。`/qc` 和 `/auto-run` 还提到了作者的一些维护脚本和个人 `rules/` 文件（如 `rules/model-effort-routing.md`、`rules/security.md`），请把它们理解为指向你自己对应配置的引用。
- **决策简报框的语言** — `/brief` 和 `/meta-think` 会按你的**会话语言**渲染决策简报*框*（英文会话出英文框，中文会话出中文框），和周围的分析保持一致。作者本地的版本保留了“框永远用中文”的个人习惯，这两份公开版则跟随会话语言，好让用英文工作的同事读起来自然。`/auto-run` 尚未做此适配：它暂停时输出的决策简报仍是中文。
- **降级与兜底消息的语言** — 工具自带 Language 规则的（`/brief`、`/explain`、`/meta-think`、`/user-action`），边缘情况下的降级提示和兜底消息跟随会话语言，英文会话就出英文。`/handoff` 和 `/prompt` 审查结束时给出的证据行同样跟随会话语言。没有 Language 规则的工具，则按写定的字面串输出：例如 `/checkpoint` 有意把 CHECKPOINT 块里 `USER ACTION` 行的措辞（`none — nothing is blocked on you`、`unknown — …`）固定为英文，因为命令要靠字面匹配这些串来判断该行是已确认还是未确认。
- **`/user-action` 依赖其他命令和作者的规则** — 它按 `commands/brief.md` 展开决策（所以要装 `/brief`；缺了它就退回普通决策简报，并说明自审没有跑），读取 `/work` 的 `[user action]` 标记和 `/checkpoint` 的用户待办段。它的来源清单还引用了作者个人的同意清单（`references/workflow-contract.md` ③）、`rules/work-snapshot-activation.md`（`/compact` 之后选快照的步骤）和 `/skill-vetter`；这些都没有在本仓库发布，请当作指向你自己对应文件的指针。读不到的来源会报为「覆盖未确立」，而不是空结果。它的整份清单（两档标题、字段标签、状态标记）都跟随会话语言；作者本地的版本则固定为中文。
- **`/orchestrate` 需要 herdr，并默认运行在 Windows + Git Bash 上** — 它的 worker 是在 herdr 窗格里启动的独立 Claude Code 会话（`HERDR_ENV=1`），通过 Claude Code 的跨会话 `ListAgents` / `SendMessage` 联络；缺了这些，skill 会停下并建议改用普通的单会话。它的运行目录放在 `C:/tmp/orch-runs/` 下，固定步骤由 `scripts/orch.py` 执行（Python 3.12 或更高版本，只用标准库；herdr 把 worker 的参数拼成一个字符串传递，所以安装后的 skill 目录路径含空格时它会停下），检查模型和 effort 时读的是 `claude-hud` 状态栏。worker 的上下文达到 20 万 token 后，脚本会在它等待时自动输入 `/compact`；不想要的话，告诉调度者即可。`references/worker-contract.md` 会追加到每个 Claude worker 的系统提示词里，其中带着作者自己的红线（只用 C 盘、不 `git push`、不碰凭据），`SKILL.md` 的硬规则 2 又为调度者重述了这几条：使用前请把两处都改成你自己的。某个单元也可以改由 Codex CLI worker 来做，但只在你给调度者的提示里点名要 Codex 时才会这样：这需要 Codex CLI，会把该单元的工作发给 OpenAI，它的契约 `references/worker-contract-codex.md` 里也带着这些红线，也请一并改掉。skill 里还提到了作者个人的全局暂停清单和 L0–L4 验证阶梯，请把它们当作指向你自己对应配置的指针。
- **`/mental-model` 默认运行在 Windows + Git Bash 上，并指向作者 harness 的规则** — 它的本地目标只能在 `C:` 盘上（也可以用公开 URL；运行目录放在 `C:/tmp/mental-model/` 下），可能派出 `sonnet` 阅读子 agent，`build` 模式默认还会派一个 `opus` 核验子 agent，并用 Python 运行 `scripts/card_files.py` 和 `scripts/card_lint.py`（缺 `card_files.py` 或没有 Python 时它会停下）。它的正文还指向用户的 harness：harness 安全规则里不许读取的文件，以及 harness 指定的验证等级；请把它们当作指向你自己对应配置的指针。它在“不适用”清单里提到的 `/teach` 没有在本仓库发布。
- **`/skill-slim` 指向作者的 harness** — 它在 Windows + Git Bash 上运行过，把被替换的旧版放进 `C:/tmp/_trash/`，审查级别取自作者个人的 `references/workflow-contract.md` 和 `rules/model-effort-routing.md`；这两份没有在此发布，请当作指向你自己对应规则的提示。
