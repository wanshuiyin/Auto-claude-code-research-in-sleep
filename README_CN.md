# Auto-claude-code-research-in-sleep (ARIS ⚔️🌙)

<p align="center">
  <a href="https://huggingface.co/papers/2605.03042">
    <img src="docs/hf_daily_paper_1.svg" alt="Hugging Face Daily Paper · #1 Paper of the Day" width="360">
  </a>
</p>

[![快速开始](https://img.shields.io/badge/🚀_快速开始-3_条命令-2E7D32?style=flat)](#quick-start) · [![三种用法](https://img.shields.io/badge/🎯_三种用法-方向_·_论文+代码_·_实现功能-orange?style=flat)](#how-to-run) · [![技术报告](https://img.shields.io/badge/技术报告-arXiv%3A2605.03042-b31b1b?style=flat&logo=arxiv)](https://huggingface.co/papers/2605.03042) · [![ARIS 介绍 (HTML)](https://img.shields.io/badge/ARIS%20介绍-HTML%20%C2%B7%20由%20%2Frender--html%20生成-1a4a8c?style=flat&logo=html5&logoColor=white)](https://wanshuiyin.github.io/Auto-claude-code-research-in-sleep/ARIS_INTRO.html) · [![ARIS 介绍幻灯 — VALSE 2026](https://img.shields.io/badge/VALSE%202026%20幻灯-PDF%20%C2%B7%20由%20%2Fpaper--talk%20生成-EC1C24?style=flat&logo=adobeacrobatreader&logoColor=white)](docs/aris_intro_slides.pdf) · [![AI Agents 指南](https://img.shields.io/badge/AI%20Agents-AGENT__GUIDE.md-4B2E83?style=flat&logo=readthedocs&logoColor=white)](AGENT_GUIDE.md) · [![PaperWeekly 收录](https://img.shields.io/badge/PaperWeekly-收录-red?style=flat)](https://mp.weixin.qq.com/s/tDniVryVGjDkkkWl-5sTkQ) · [![GitHub 星标](https://img.shields.io/github/stars/wanshuiyin/Auto-claude-code-research-in-sleep?style=flat&logo=github&logoColor=white&color=gold&label=Stars)](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep/stargazers) · [💬 加入交流群](#community) · [![引用](https://img.shields.io/badge/📖_引用-BibTeX-green?style=flat)](#citation)

> 🎆 **Happy 2027!** 年终大更新：越来越厚重的 Harness 是个 Bitter Lesson——给脚手架做减法，给科研品味做加法 · **[看看我们观察到了什么、改了哪五件事 →](#whats-new)**

🌱 *ARIS 是方法论，不是平台。重要的是科研工作流——带着它去任何地方。*

💡 *在 [Claude Code](https://docs.anthropic.com/en/docs/claude-code) / [Codex CLI](skills/skills-codex/) / [Cursor](docs/CURSOR_ADAPTATION.md) / [Trae](docs/TRAE_ARIS_RUNBOOK_CN.md) / [Antigravity](docs/ANTIGRAVITY_ADAPTATION_CN.md) / [GitHub Copilot CLI](docs/COPILOT_CLI_ADAPTATION.md) / [Pi](docs/PI_ADAPTATION.md) / [OpenClaw](docs/OPENCLAW_ADAPTATION.md) / [DeepSeek Harness](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep/blob/dsh-aris/README_CN.md) 里以 skill-based workflow 用 ARIS——任你选！*<br>*执行者干活，另一个独立模型（默认 Codex MCP）审稿。[替代模型组合](#alternative-model-combinations)（包括 [ModelScope](docs/MODELSCOPE_GUIDE.md) 上托管的模型）不需要 Claude 或 OpenAI API。*

📦 *上面是直接安装 skills 的用法。想一条命令装好?ARIS 也提供独立 CLI 和插件:* [![ARIS-Code CLI 下载量](https://img.shields.io/github/downloads/wanshuiyin/Auto-claude-code-research-in-sleep/total?style=flat&logo=rust&logoColor=white&label=ARIS-Code%20%E7%8B%AC%E7%AB%8B%20CLI&color=2E7D32)](docs/ARIS-Code-README_CN.md) · [![Claude Code plugin](https://img.shields.io/badge/Claude_Code-plugin-D97757?style=flat&logo=anthropic&logoColor=white)](#plugins) · [![Codex CLI plugin](https://img.shields.io/badge/Codex_CLI-plugin-000000?style=flat&logo=openai&logoColor=white)](#plugins) · [![DeepSeek Harness plugin](https://img.shields.io/badge/DeepSeek_Harness-dsh--aris-4D6BFE?style=flat)](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep/blob/dsh-aris/README_CN.md) · [![Pi 技能包](https://img.shields.io/badge/Pi-skills-6D4AFF?style=flat)](docs/PI_ADAPTATION.md)

**🧩 ARIS 家族**

[![EasyARIS · @Ferry1231 开发的单技能科研工作流，支持 Claude Code 和 Codex](https://img.shields.io/badge/EasyARIS-single_skill-2E7D32?style=flat)](https://github.com/Ferry1231/EasyARIS "EasyARIS · @Ferry1231 开发的单技能科研工作流，支持 Claude Code 和 Codex") [![SuperARIS · 你的个人科研 Agent 与常驻协作团队](https://img.shields.io/badge/SuperARIS-agent_team-2563EB?style=flat)](https://github.com/wanshuiyin/SuperARIS "SuperARIS · 你的个人科研 Agent 与常驻协作团队") [![ARIS-in-AI-Offer](https://img.shields.io/github/stars/wanshuiyin/ARIS-in-AI-Offer?style=flat&logo=github&logoColor=white&label=ARIS-in-AI-Offer&color=1E88E5)](https://github.com/wanshuiyin/ARIS-in-AI-Offer "中英双语机器学习与大模型面试指南") [![EasyAIOffer](https://img.shields.io/badge/EasyAIOffer-one_page-1373BC?style=flat)](https://wanshuiyin.github.io/ARIS-in-AI-Offer/ "一页浏览全部面试速查表") [![ARIS-Movie-Director](https://img.shields.io/github/stars/wanshuiyin/ARIS-Movie-Director?style=flat&logo=github&logoColor=white&label=ARIS-Movie-Director&color=6A1B9A)](https://github.com/wanshuiyin/ARIS-Movie-Director "制作定格电影，绘制论文方法图")<br>[![HERO](https://img.shields.io/github/stars/wanshuiyin/HERO-Anti-OverDefense?style=flat&logo=github&logoColor=white&label=HERO&color=2E7D32)](https://github.com/wanshuiyin/HERO-Anti-OverDefense "减少 Agent 过度防御和过度设计") [![Anti-Autoresearch](https://img.shields.io/github/stars/wanshuiyin/Anti-Autoresearch?style=flat&logo=github&logoColor=white&label=Anti-Autoresearch&color=B71C1C)](https://github.com/wanshuiyin/Anti-Autoresearch "核查论文中的科研诚信问题") [![ARIS-Monitor](https://img.shields.io/badge/ARIS--Monitor-built--in-455A64?style=flat&logo=apple&logoColor=white)](aris-monitor/ "在 macOS 上查看等待批准的会话") [![Claude Fleet](https://img.shields.io/badge/Claude_Fleet-%40tianyilt-555B8C?style=flat)](https://github.com/tianyilt/claude-fleet "@tianyilt 开发的多会话看板")

[![AutoResearch-Arena](https://img.shields.io/github/stars/agentos-openlab/autoresearch-arena?style=flat&logo=github&logoColor=white&label=AutoResearch-Arena&color=E53935)](https://github.com/agentos-openlab/autoresearch-arena) [![🏆 Leaderboard](https://img.shields.io/badge/🏆_Leaderboard-8_frameworks_×_5_tasks-FFB300?style=flat)](https://agentos-openlab.github.io/autoresearch-arena/leaderboard/) — AutoResearch Arena 在 5 项科研任务上对比 8 个框架。排行榜既评最终成果，也依据原始记录对研究过程的 6 个维度打分，包括计划质量、执行稳健性、证据能否支撑结论等。写一个适配器就能接入自己的框架。[论文](https://arxiv.org/abs/2612.10395)

> 💭 **为什么不用单模型自我博弈？** 用 Claude Code 的 subagent 或 agent team 同时做执行和审稿在技术上可行，但容易陷入**局部最优**——同一个模型审自己的输出会产生盲区。
>
> *类比 bandit 问题：单模型自审是 stochastic bandit（噪声可预测），跨模型审稿则是 adversarial bandit（审稿者会主动探测执行者未预料的弱点）——而 adversarial bandit 天然更难被 game。*
>
> 💭 **为什么是两个模型而不是更多？** 两个是打破自我博弈盲区的最小配置，且双人博弈收敛到 Nash 均衡的效率远高于多人博弈。增加更多审稿者只会增加 API 开销和协调成本，边际收益递减——最大的提升来自 1→2，而非 2→4。
>
> Claude Code 的优势是快速丝滑的执行，Codex（GPT-6-Astra xhigh）虽然慢但审稿更严谨深入。两者**速度 × 严谨**的互补特性，比单模型自我对话效果更好。

<a id="contents"></a>

## 目录

1. [不止一句 Prompt](#more-than-just-a-prompt)
2. [更新日志](CHANGELOG_CN.md)
3. [快速开始](#quick-start) · 安装 + 第一次跑
4. [功能亮点](#features)
5. [真实运行效果](#score-progression)
6. [社区实操 — 用 ARIS 完成的论文](#community-showcase)
7. [Awesome 社区 Skills & 扩展](#awesome-community-skills)
8. [工作流](#workflows) · 13 个命名 pipeline（W1 / W1.5 / W2 / W3 / W4 / W5 / W6 / Wiki / WM + Effort / Assurance / Oracle）
9. [安装](#setup) · prerequisites / install / update / usage / [GPU 服务器配置](#gpu-server-setup)
10. [自定义](#customization) · 每个 skill 的配置开关
11. [替代模型组合](#alternative-model-combinations) · GLM / MiniMax / Kimi / 等
12. [交流群](#community)
13. [引用](#citation)
14. [Star History](#star-history)
15. [致谢](#acknowledgements)
16. [License](#license)

---

<a id="more-than-just-a-prompt"></a>

## 1. 🎯 不止一句 Prompt

<a id="how-to-run"></a>

**基础模式** — 给 ARIS 一个研究方向，全自动：

```
/research-pipeline "离散扩散语言模型的 factorized gap"
```

**🔥 精准模式** — 有篇论文想改进？把论文 + 代码给 ARIS：

```
/research-pipeline "改进方法 X" — ref paper: https://arxiv.org/abs/2406.04329, base repo: https://github.com/org/project
```

ARIS 读论文 → 找弱点 → 克隆代码 → 针对*那些*弱点用*那套*代码生成改进方案 → 跑实验 → 写论文。就像跟研究助手说：*"读这篇论文，用这个 repo，找出哪里不行，然后修好它。"*

> 自由组合：`ref paper` 单独 = "这篇论文哪里能改进？"，`base repo` 单独 = "这个代码能做什么？"，两个都给 = "用*这个*代码改进*这篇*论文。"

**🛠️ 直接实现一个功能** —— 已经知道要做什么？

```
/research-implement-feature "给 decoder 加 KV-cache 复用" — base repo: https://github.com/org/project
```

先跑通脊柱，再一次加一个功能，每个带一条可执行检查。需求没说清的决定先写进假设台账再写代码，最后换一个模型家族读原始 diff，专找没申报的假设。它只说"检查过了"，不说"方法有效"。由 [@heroarmor](https://github.com/heroarmor) 贡献。

**🔥 Rebuttal 模式** — 审稿意见来了？别慌。ARIS 读每条意见、制定策略、起草安全的 rebuttal：

```
/rebuttal "paper/ + reviews" — venue: ICML, character limit: 5000
```

三道安全门：
- 🔒 **不编造** — 每句话有出处
- 🔒 **不过度承诺** — 没批准的不承诺
- 🔒 **全覆盖** — 每个审稿意见都追踪

两版输出：`PASTE_READY.txt`（精确字数，直接粘贴）+ `REBUTTAL_DRAFT_rich.md`（详细版，自己改）

<details>
<summary><b>展开 rebuttal 参数</b> —— venue、character limit（必填）、quick mode、auto experiment、压测轮数、follow-up 上限</summary>

| 参数 | 默认值 | 作用 |
|------|--------|------|
| `venue` | `ICML` | 目标会议 |
| `character limit` | — | **必填。** 字符限制 |
| `quick mode` | `false` | 仅解析 + 策略（Phase 0-3），先看审稿人要什么 |
| `auto experiment` | `false` | 自动跑补充实验（`/experiment-bridge`） |
| `max stress test rounds` | `1` | GPT-6-Astra 压力测试轮数 |
| `max followup rounds` | `3` | 每个 reviewer follow-up 上限 |

</details>

**中稿之后** — 论文录了，准备展示：

```
/paper-slides "paper/"     # → Beamer PDF + PPTX + 演讲稿 + Q&A 预案
/paper-poster-html "paper/" # → 测量门控 HTML/CSS 海报 → 可印刷 PDF
```

> *💡 从 idea 到论文到讲台到 rebuttal——一条工具链。🌱*
> 以上是全流程——你也可以单独用任何一个工作流。已有 idea？直接进工作流 1.5。有结果了？跳到工作流 3。见[快速开始](#quick-start)查看所有命令，[工作流](#workflows)了解完整流程。

<a id="whats-new"></a>

## 2. 📢 [更新日志 →](CHANGELOG_CN.md)

> 🎆 **Happy 2027! ARIS 年终更新（2026-12-30）** —— 跑了一年自动科研，我们最大的体会是：**越来越厚重的 Harness 正是 Agent 时代的 Bitter Lesson**。这次更新 **0 新增顶层工作流、0 新增常驻 Agent、0 新增独立脚本**，反而把技能精简到 **85** 项（支持 `--profile core` 只装 **38** 项核心科研技能）：针对自动科研最常见的五种通病（抱死第一个想法、靠堆模块刷点、顺着审稿人无限加实验、排列组合式伪创新、把反常发现当失败滑过去）做了系统改进，让 ARIS 能慢慢记住**你自己的科研品味**，并升级了**发布会式论文叙事**与**离线 HTML/CSS+SVG → 矢量 PDF 科研画图**。[查看完整年终总结 →](CHANGELOG_CN.md#2026-12) ✨

更新复制安装的技能 · Claude Code `bash tools/smart_update.sh --apply` · Codex `bash tools/smart_update_codex.sh --apply`

<a id="quick-start"></a>
<a id="-quick-start"></a>

## 3. 🚀 快速开始

```bash
# 1. 安装 skills —— 项目级 symlink（--profile core = 38 项核心技能；免 clone 插件安装见 §9.2）
git clone https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep.git
bash Auto-claude-code-research-in-sleep/tools/install_aris.sh ~/your-project
# Codex mirror 项目级受管安装：bash Auto-claude-code-research-in-sleep/tools/install_aris_codex.sh ~/your-codex-project

# 2. 注册 Codex 审稿人 MCP（一次性）—— 完成后重启 Claude Code
npm install -g @openai/codex && codex login
claude mcp add codex -s user -- python3 "$(pwd)/Auto-claude-code-research-in-sleep/mcp-servers/codex-exec/server.py"
# 验证：`claude mcp list` 需显示  codex: python3 …/codex-exec/server.py - ✔ Connected

# 3. 在 Claude Code 中运行（在你的项目目录内启动；追加 `— key: value` 即可覆盖默认值）
cd ~/your-project && claude
> /research-wiki init                                   # 一次性：开启条件记忆与个人科研品味（Research Taste）
> /idea-discovery "离散扩散语言模型的 factorized gap"    # W1：调研 → 选题 → pilot → 计划
> /experiment-bridge                                    # W1.5：实现 → 审查 → 冒烟 → 部署
> /auto-review-loop "你的论文主题"                       # W2：审稿 → 修复 → 再审，过夜完成
> /paper-writing "NARRATIVE_REPORT.md" — illustration: html  # W3：发布会叙事 PDF + 离线 HTML/SVG 矢量图
> /rebuttal "paper/ + reviews" — venue: ICML            # W4：安全有据的 rebuttal
> /research-pipeline "你的研究方向" — base repo: https://github.com/org/project  # 基于已有代码库跑全流程
```

- **内联参数覆盖（`— key: value`，`AUTO_PROCEED` 默认在同一轮继续）：** [16 个参数与示例 →](docs/CUSTOMIZATION_CN.md#inline-overrides)
- **更多工作流与输入模板：** [W5 重投 / W6 演讲 / W7 证明 / 元优化 →](#workflows) · [`templates/`](templates/)
- **可选 CLI reviewer 与写作桥接：** `antigravity`、`grok`、`claude-code`（[backend 契约](skills/shared-references/reviewer-backends.md)）· 独立 [`cursor-exec`](mcp-servers/cursor-exec/README.md) · 完整 MCP 表 → [SETUP_GUIDE_CN.md](SETUP_GUIDE_CN.md#32-注册-mcp-服务可选)
- **可选搜索源与进阶配置：** DeepXiv / Exa / Keenable / WebRouter / Firecrawl · 插件 · 历史迁移 · `strictMode` → [SETUP_GUIDE_CN.md](SETUP_GUIDE_CN.md#advanced-install) · [安装概览](#setup) · [无 Claude/OpenAI API？](#alternative-model-combinations)

<a id="features"></a>

## 4. ✨ 功能亮点

ARIS 用 **85 个可组合 skill** 覆盖科研全生命周期——文献查新 → idea 发现 → GPU 实验 → 自动 review 循环 → 论文写作 → peer review——配合**跨模型对抗审**（Claude 执行 · GPT-6-Astra xhigh 审 · 可选 **GPT-5.5 Pro** via Oracle）、DBLP/CrossRef 反幻觉引用、持久化 **Research Wiki**、灵活模型后端、human-in-the-loop 检查点，以及可选的飞书 / Zotero / Obsidian / GPU 集成。

🔥 *而且这套"广度 / 审 / 记忆"三角能适配任何 agent 的 **ultracode 式深度模式**：广度 pass 适配运行时暴露的能力（Claude Code 原生 ultracode / workflows + Opus 4.8、Codex `spawn_agent`，或纯顺序执行），并按层级干净降级（fan-out → agent spawn → 顺序）。三件事分得很清楚：**广度 · 跨模型对抗审 → 准确性 · research wiki → 记忆性**。无论循环由谁推进，最后都回到同一套跨模型对抗审 + research wiki：**能推进，不能定案**。*

<details>
<summary><b>完整功能清单</b></summary>

- 📊 **85 个可组合 skill** — 自由混搭，或串联为完整流水线（`/idea-discovery`、`/auto-review-loop`、`/paper-writing`、`/research-pipeline`）。[完整目录 →](docs/SKILLS_CATALOG.md)
- 🔍 **文献 & 查新** — 多源论文搜索（**[Zotero](docs/integrations/ZOTERO_CN.md)** + **[Obsidian](docs/integrations/OBSIDIAN_CN.md)** + **本地 PDF** + arXiv/Scholar）+ 跨模型查新验证
- 💡 **Idea 发现** — 文献调研 → 头脑风暴 8-12 个 idea → 查新 → GPU pilot 实验 → 排名报告
- 🔄 **自动 review 循环** — 4 轮自主审稿，一夜从 5/10 提升到 7.5/10，自动跑 20+ 组 GPU 实验
- 📝 **论文写作** — 研究叙事 → 大纲 → 图表 → LaTeX → PDF → 自动审稿（4/10 → 8.5/10），一条命令。通过 [DBLP](https://dblp.org)/[CrossRef](https://www.crossref.org) 反幻觉引用
- 🤖 **跨模型协作** — Claude Code 执行，GPT-6-Astra xhigh 审稿。对抗式而非自我博弈。可选：`— reviewer: oracle-pro` → **GPT-5.5 Pro** via [Oracle](https://github.com/steipete/oracle)
- 📝 **Peer Review** — 以审稿人视角审阅他人论文，结构化打分 + meta-review
- 🖥️ **审稿驱动实验** — GPT-6-Astra 说"跑个消融"，Claude 自动写脚本、rsync 到 GPU、`screen` 启动、收结果、写回论文。`CLAUDE.md` 里配服务器（[配置](#gpu-server-setup)），或用 `gpu: vast` 从 [Vast.ai](https://vast.ai) 按需租
- 🔀 **灵活模型** — 默认 Claude × GPT-6-Astra，也支持 [GLM、MiniMax、Kimi、LongCat、DeepSeek 等](#alternative-model-combinations)——无需 Claude 或 OpenAI API
- 🛑 **Human-in-the-loop** — 关键决策点可配置检查点。`AUTO_PROCEED=true` 全自动，`false` 逐步审批
- 📱 **[飞书通知](docs/integrations/FEISHU_CN.md)** — 三种模式：**关闭（默认，推荐）**、仅推送（webhook → 手机）、双向交互（飞书里审批/回复）。未配置时零影响

  <details>
  <summary>预览：推送卡片（群聊）&amp; 交互对话（私聊）</summary>

  **仅推送** — 群聊彩色卡片（实验完成、checkpoint、报错、流水线结束）：

  <img src="assets/feishu_push.png" width="700" />

  **双向交互** — 与 Claude Code 私聊（审批/拒绝、自定义指令）：

  <img src="assets/feishu_interactive.jpg" width="700" />

  </details>

- 📚 **[Research Wiki](#-research-wiki--persistent-research-memory)** — 持久化知识库，跨论文/idea/实验/claim 累积记忆。失败的 idea 成为防重复记忆——ARIS 每跑一次都更聪明。灵感来自 [Karpathy 的 LLM Wiki](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f)
- 🧩 **可扩展** — 欢迎贡献领域专用 skill！添加一个 `SKILL.md` 即可提 PR。参见[社区 skills](#awesome-community-skills)，如 [`dse-loop`](skills/dse-loop/SKILL.md)（体系结构/EDA）

</details>

<a id="skills-catalog"></a>
<a id="-skills-catalog"></a>

ARIS 现有 **85+ 个 skill**，覆盖文献调研、idea 生成、实验、审计、论文写作、演讲、专利、meta 工具等——完整目录（每个 skill 含 role / category / 依赖）在 **[`docs/SKILLS_CATALOG.md`](docs/SKILLS_CATALOG.md)**，独立成文以保持 README 可扫读。

<details>
<summary><b>常用入口</b> —— 场景 → 入口 skill</summary>

| 场景 | 入口 skill |
|---|---|
| 端到端研究（idea → paper） | [`/research-pipeline`](skills/research-pipeline/SKILL.md) |
| Idea 发现 + 方案精炼 | [`/idea-discovery`](skills/idea-discovery/SKILL.md) |
| 按计划跑实验 | [`/experiment-bridge`](skills/experiment-bridge/SKILL.md) |
| 自动 review → 修 → 再 review | [`/auto-review-loop`](skills/auto-review-loop/SKILL.md) |
| 报告 → 打磨 PDF | [`/paper-writing`](skills/paper-writing/SKILL.md) |
| 回应审稿意见 | [`/rebuttal`](skills/rebuttal/SKILL.md) |
| 跨 venue 移植论文 | [`/resubmit-pipeline`](skills/resubmit-pipeline/SKILL.md) |
| 论文 → 会议演讲 | [`/paper-talk`](skills/paper-talk/SKILL.md) |
| 持久化研究记忆 | [`/research-wiki`](skills/research-wiki/SKILL.md) |
| 专利撰写（CN / US / EP） | [`/patent-pipeline`](skills/patent-pipeline/SKILL.md) |
| ARIS 自我优化 | [`/meta-optimize`](skills/meta-optimize/SKILL.md) |

</details>

→ **[按 category 浏览全部 85 个 skill →](docs/SKILLS_CATALOG.md)**

---

<a id="score-progression"></a>

## 5. 📈 真实运行效果

某 ML 研究项目上的 4 轮通宵自动循环 —— AI 审稿评分从 **5.0/10（borderline reject）爬到 7.5/10（审稿就绪）**，期间自主跑了 **20+ 个 GPU 实验**、重写叙事框架、杀掉经不住检验的声明，全程无人干预。

<details>
<summary>逐轮明细</summary>

| 轮次 | 分数 | 发生了什么 |
|------|------|-----------|
| 初始 | 5.0/10 | Borderline reject |
| 第 1 轮 | 6.5/10 | 补了标准指标，发现指标脱钩 |
| 第 2 轮 | 6.8/10 | 核心声明不可复现，转换叙事 |
| 第 3 轮 | 7.0/10 | 大规模 seed 研究推翻了主要改善声明 |
| 第 4 轮 | **7.5/10** ✅ | 诊断证据确立，**可以投稿** |

</details>

<a id="community-showcase"></a>

## 6. 🏆 社区实操 — 用 ARIS 完成的论文

ARIS 全流程完成并进入投稿/审稿阶段的真实项目。**所列分数是 AI 审稿信号（[CSPaper](https://cspaper.org/) / [Stanford Agentic Reviewer](https://paperreview.ai/)），不等于正式录用** —— 而且 ARIS 本就靠 AI-review 循环迭代，AI 分偏高是正常副产物、不是录用证据（真实人类审稿仍会带来 AI 没建模到的文献 / venue / 社区判断）。**你也用 ARIS 完成了论文？提 Issue / PR 来上榜！**

<details>
<summary>论文 + AI 审稿信号（3 篇）</summary>

| 论文 | AI 审稿信号 | 投稿状态 | 作者 | 备注 |
|------|:------------:|----------|------|------|
| **CS 论文投稿** | [CSPaper](https://cspaper.org/) **8/10** — AI 审稿建议："Top 50% of accepted papers, clear accept" | 已投 CS 会议，等待正式审稿反馈 | [@DefanXue](https://github.com/DefanXue) & [@Monglitay](https://github.com/Monglitay) | ARIS 全流程：idea → 实验 → auto-review → 论文写作。该评价来自 CSPaper 模拟审稿，不是会议官方审稿意见。 |
| **AAAI 2026 论文投稿** | [Stanford Agentic Reviewer](https://paperreview.ai/) **7/10** — AI 审稿建议："Good paper, accept" | 已投 AAAI 2026 Main Technical，等待官方结果 | [@xinbo820-web](https://github.com/xinbo820-web) | 纯 **Codex CLI**（ARIS-Codex skills）。7/10 来自 Stanford Agentic Reviewer 的 AAAI-style 模拟审稿，不代表 AAAI 官方审稿/录用结果。 |
| [UAV-CC](community_papers/UAV-CC.pdf) | 审稿中 | 已投 IEEE TGRS | [@wxx827](https://github.com/wxx827) | 无人机变化描述基准。Claude Opus 4.6（执行）+ Codex GPT-5.5 xhigh（审阅）+ Cursor Opus 4.6（辅助）。[PDF →](community_papers/UAV-CC.pdf) |

</details>

<details><summary>审稿截图</summary>
<br>
<img src="assets/community_showcase_8_10.png" width="700" alt="8/10 — CS 论文" />
<img src="assets/community_showcase_7_10_codex.png" width="700" alt="7/10 — AAAI 2026，Codex CLI" />
</details>

<a id="awesome-community-skills"></a>

## 7. 🧩 Awesome 社区 Skills & 扩展

社区贡献的领域专用 skills 和外部项目。欢迎 PR——添加 `skills/your-skill/SKILL.md` 即可！

> 💡 **使用方法：** 社区 skill 不会自动接入核心工作流。使用时，让你的执行者（Claude Code / OpenClaw 等）先读一遍该 skill 的 `SKILL.md`，再根据下方描述接入对应的工作流阶段。

🎉 **社区 Skills（12 个）：** [research-refine](skills/research-refine/SKILL.md) · [experiment-plan](skills/experiment-plan/SKILL.md) · [research-refine-pipeline](skills/research-refine-pipeline/SKILL.md) · [grant-proposal](skills/grant-proposal/SKILL.md) · [paper-slides](skills/paper-slides/SKILL.md) · [mermaid-diagram](skills/mermaid-diagram/SKILL.md) · [proof-writer](skills/proof-writer/SKILL.md) · [comm-lit-review](skills/comm-lit-review/SKILL.md) · [dse-loop](skills/dse-loop/SKILL.md) · [idea-discovery-robot](skills/idea-discovery-robot/SKILL.md) · [paper-illustration](skills/paper-illustration/SKILL.md) · [skills-codex](skills/skills-codex/)

🌐 **外部项目 & 文档（16 个）：** [Absent Author](#absent-author) · [rosetta](https://github.com/SyntaxSmith/rosetta) · [open-source-hardening-skills](https://github.com/zeyuzhangzyz/open-source-hardening-skills) · [CitationClaw](https://github.com/VisionXLab/CitationClaw) · [auto-hparam-tuning](https://github.com/zxh0916/auto-hparam-tuning) · [paper-to-course](https://github.com/KaguraTart/paper-to-course) · [deep-research-skills](https://github.com/Weizhena/deep-research-skills) · [paper-snowball-no-s2](https://github.com/yangchenghan2515/paper-snowball-no-s2) · [Antigravity 适配指南](docs/ANTIGRAVITY_ADAPTATION_CN.md) · [OpenClaw 适配指南](docs/OPENCLAW_ADAPTATION.md) · [Cursor 适配指南](docs/CURSOR_ADAPTATION.md) · [Trae 适配指南](docs/TRAE_ARIS_RUNBOOK_CN.md) · [posterly](https://github.com/Chenruishuo/posterly) · [Claude Fleet](https://github.com/tianyilt/claude-fleet) · [anti-defensive-writing-Skill](https://github.com/Adkid-Zephyr/anti-defensive-writing-Skill) · [OrcaReplay](https://github.com/Continuum-AI-Corp/OrcaReplay)

> 🙌 感谢每一位贡献者！为了 README 的可读性，下方表格折叠展示——但每个 skill 和项目都同样珍贵。欢迎 PR！

<details>
<summary><b>🎉 社区 Skills（12 个）</b> — 点击展开</summary>

| 名称 | 领域 | 描述 | Codex MCP？ |
|------|------|------|-----------|
| 🔬 [`research-refine`](skills/research-refine/SKILL.md) | 通用 | 把模糊 idea 精炼成问题锚点明确、可实现的方法方案 | 是 |
| 🧪 [`experiment-plan`](skills/experiment-plan/SKILL.md) | 通用 | claim-driven 实验路线图，含 ablation、预算和执行顺序 | 否 |
| 🧭 [`research-refine-pipeline`](skills/research-refine-pipeline/SKILL.md) | 通用 | 一条龙：`/research-refine` → `/experiment-plan` | 是 |
| 📝 [`grant-proposal`](skills/grant-proposal/SKILL.md) | 通用 | 基金申请书（科研費/NSF/国自然/ERC/DFG/SNSF/ARC/NWO） | 是 |
| 🎤 [`paper-slides`](skills/paper-slides/SKILL.md) | 通用 | 会议演讲幻灯片（beamer → PDF + PPTX），含完整演讲稿、speaker notes、Q&A 预案 | 是 |
| 📐 [`proof-writer`](skills/proof-writer/SKILL.md) | ML 理论 | 严格定理/引理证明撰写——可行性分类、依赖图谱 | 否 |
| 📡 [`comm-lit-review`](skills/comm-lit-review/SKILL.md) | 通信 / 无线 | 通信领域文献检索——IEEE/ACM 优先、venue 分层、PHY/MAC/NTN 分类 | 否 |
| 🏗️ [`dse-loop`](skills/dse-loop/SKILL.md) | 体系结构 / EDA | 自动设计空间探索——迭代调参（gem5、Yosys 等） | 否 |
| 🤖 [`idea-discovery-robot`](skills/idea-discovery-robot/SKILL.md) | 机器人 / 具身智能 | 工作流 1 适配版——按 embodiment、sim2real、安全约束筛选 idea | 是 |
| 📐 [`mermaid-diagram`](skills/mermaid-diagram/SKILL.md) | 通用 | Mermaid 图表（20+ 种类型）——`paper-illustration` 的免费替代，无需 API key | 否 |
| 🎨 [`paper-illustration`](skills/paper-illustration/SKILL.md) | 通用 | AI 生成架构图（Gemini），基于 [PaperBanana](https://github.com/dwzhu-pku/PaperBanana)，集成到工作流 3 | 否 |
| 🤖 [`skills-codex`](skills/skills-codex/) | 通用 | 主线科研技能的 Codex CLI 同步包（含 `result-to-claim`、`rebuttal`、`ablation-planner`）+ `shared-references/` 支持目录 | — |

</details>

<details>
<summary><b>🌐 外部项目 & 文档（16 个）</b> — 点击展开</summary>

| 名称 | 领域 | 描述 |
|------|------|------|
| 🔎 [Absent Author](https://github.com/THUROI0787/absent-author) | 论文审读 / 作者责任 | 带来源的证据目录与作者自查、审稿检查技能，关注研究把关、结果核验与写作质量。[两项技能 →](#absent-author) |
| 🪨 [rosetta](https://github.com/SyntaxSmith/rosetta) | Pro 级 ChatGPT MCP | Node 程序化访问 **ChatGPT Pro / `gpt-5.5-pro` / DeepResearch**——通过 Chrome CDP Fetch 拦截 + WebSocket second-leg streaming 实现。自带 MCP server（Claude Code / Codex / Cline），是 Oracle MCP 在 `— reviewer: oracle-pro` 高 tier review 上的另一种实现路径。支持多轮对话、并发、live token deltas、15 分钟 idle-timeout watchdog（长 Pro thinking 不会被误杀）。MIT，by [@SyntaxSmith](https://github.com/SyntaxSmith) |
| 📣 [anti-defensive-writing-Skill](https://github.com/Adkid-Zephyr/anti-defensive-writing-Skill) | 发布会写作原则 | 「论文是发布会,不是工作汇报」:十二条反防御性写作规则——围绕最强优势组织、只打赢得了的比赛、每个实验都有论证职责、禁用自我削弱表达。Skill(中/英)+ 复制即用提示词。其中四条已并入 ARIS 写作契约。MIT,by [@Adkid-Zephyr](https://github.com/Adkid-Zephyr) |
| 🔁 [OrcaReplay](https://github.com/Continuum-AI-Corp/OrcaReplay) | 可复现 | 录下一次 agent 运行（Claude Code、Codex、OpenClaw、goose），离线原样回放，或从任意一步换个模型分叉——过夜跑坏了不用再跑一夜去查。注意：录像里是完整的请求/响应字节，prompt 和 key 都在，未发表的东西放哪儿自己掂量。Apache-2.0。 |
| 🛡️ [open-source-hardening-skills](https://github.com/zeyuzhangzyz/open-source-hardening-skills) | DevOps / 开源 | 10 个 skill 流水线，将研究代码加固为生产级开源项目 |
| 📊 [CitationClaw](https://github.com/VisionXLab/CitationClaw) | 通用 | 引用影响力分析——论文标题 → 引用爬取、学者识别、HTML 报告 |
| 🚀 [Antigravity 适配指南](docs/ANTIGRAVITY_ADAPTATION_CN.md) | 通用 | 在 [Google Antigravity](https://antigravity.google/) 中使用 ARIS skills——原生 SKILL.md 支持，双模型（Claude Opus 4.6 / Gemini 3.1 Pro），MCP 配置，中[英](docs/ANTIGRAVITY_ADAPTATION.md)文指南 |
| 🐾 [OpenClaw 适配指南](docs/OPENCLAW_ADAPTATION.md) | 通用 | 在 [OpenClaw](https://github.com/All-Hands-AI/OpenHands) 中使用 ARIS 工作流 |
| 🖱️ [Cursor 适配指南](docs/CURSOR_ADAPTATION.md) | 通用 | 在 [Cursor](https://www.cursor.com/) 中使用 ARIS skills |
| 🖥️ [Trae 适配指南](docs/TRAE_ARIS_RUNBOOK_CN.md) | 通用 | 在 [Trae](https://www.trae.ai/)（字节跳动 AI IDE）中使用 ARIS skills |
| 🎛️ [auto-hparam-tuning](https://github.com/zxh0916/auto-hparam-tuning) | 通用 | 自动超参调优——AI agent 读项目、规划策略、跑实验、分析 TensorBoard、从结果中学习。基于 Hydra |
| 📚 [paper-to-course](https://github.com/KaguraTart/paper-to-course) | 教育 | 论文转交互式课程——PDF/LaTeX 论文自动转为六模块 HTML 课程，含公式拆解、文献时间线、测验、术语提示。单文件打包，无需服务器 |
| 🔎 [deep-research-skills](https://github.com/Weizhena/deep-research-skills) | 通用 / Web 搜索 | 模块化 web 搜索策略包——按源拆分独立模块：Stack Overflow / GitHub Issues 错误串调试 / 中文技术社区（CSDN / 掘金 / 知乎 / V2EX / 腾讯阿里云社区）/ 通用 Web（Reddit / HN / Dev.to / Medium）。补 ARIS [`/research-lit`](skills/research-lit/SKILL.md) 以学术源为主的栈，给**非学术**场景（调试、版本兼容追踪、中文技术检索）提供查询策略。by [@Weizhena](https://github.com/Weizhena) |
| ❄️ [paper-snowball-no-s2](https://github.com/yangchenghan2515/paper-snowball-no-s2) | 文献 / 引文滚雪球 | 给几篇种子论文或一个研究问题，帮你找出相关论文并排好优先级，不依赖 Semantic Scholar API：用 OpenAlex 沿引文扩一层，本地 SPECTER2 排序，再由 Claude 读摘要打分。目前只支持 macOS，需要免费的 OpenAlex key。Apache-2.0，by [@yangchenghan2515](https://github.com/yangchenghan2515) |
| 🖼️ [posterly](https://github.com/Chenruishuo/posterly) | 通用 / 海报 | 把学术会议海报做成**单个 HTML/CSS 文件 → 可印刷 PDF**（headless Chromium，无需 LaTeX）。一个 Claude Code skill——其门控机制现已成为 ARIS 默认 `/paper-poster-html` 的核心。by [@Chenruishuo](https://github.com/Chenruishuo) |
| 🛰️ [Claude Fleet](https://github.com/tianyilt/claude-fleet) | 看板 / DevEx | 本地**只读**看板，同时盯住一堆并行的 Claude Code / Codex 窗口——triage（干活 / 等你 / 跑完）、一键 Focus、~50ms 全文搜 transcript、skill/memory 用量分析。by [@tianyilt](https://github.com/tianyilt) |

</details>

<a id="absent-author"></a>

🔎 **[Absent Author](https://github.com/THUROI0787/absent-author)** 由香港城市大学 Ruoyu Zhao 等人开发，面向 AI 辅助论文提供两项技能。[`paper-author-pass`](https://github.com/THUROI0787/absent-author/tree/main/skills/paper-author-pass) 帮助作者在投稿前核对主张和引用，[`paper-slop-screen`](https://github.com/THUROI0787/absent-author/tree/main/skills/paper-slop-screen) 帮助审稿人定位需要追问的段落。

<a id="workflows"></a>
<a id="-workflows"></a>

## 8. 🔄 工作流

所有技能均可单独使用，也可通过 `/research-pipeline` 串联（默认 **`AUTO_WRITE=false`**，交付 `NARRATIVE_REPORT.md` 后停止；追加 `— auto_write: true, venue: <VENUE>` 才会续写进入 W3）。

> ⚠️ **重要提醒：** ARIS 加速科研，但不替代你的判断。生成的 idea、假设和实验结论请务必用你的领域知识把关。

### 完整流程 🚀

```text
                     /research-pipeline
                            |
                    W1   Idea 发现与精炼
                            v
                    W1.5 实验桥接
                         M0 -> M1 -> M2
                            |
                     /result-to-claim
             +--------------+--------------+
           Pivot         Continue       Supplement
         退回 W1            |             退回 W1.5
          或停止             v
                    W2   自动审阅与修复
                            |
                    NARRATIVE_REPORT.md
                            | 可选（auto_write: true, venue: ...）
                    W3   论文写作流水线
                            | 投稿并收到外审意见
                    W4   Rebuttal

  换会重投 -> W5 Resubmit      论文录用 -> W6 Talk / Poster

  ==============================================================
  Research Wiki | Conditional Evidence | Personal Research Taste
  ==============================================================

  W7 Proof     /proof-orchestrator -> 可选 /lean-formalize
  WM Meta      /meta-optimize -> 人工确认 -> /meta-apply
```

### 工作流全景导航

| 阶段 / 场景 | 入口命令 | 核心机制 & 关键产物 | 深度指南 |
|---|---|---|---|
| **全流程** | `/research-pipeline "topic"` | W1 → W1.5 → Direction Check → W2（默认停在 `NARRATIVE_REPORT.md`；Base Repo 优先） | [全流程](docs/WORKFLOWS_CN.md#full-pipeline) |
| **W1 Idea 发现与精炼** | `/idea-discovery "topic"` | 调研 → Novelty/Necessity/Insight 三问 → 并行 Pilot（诊断性记录负结果）→ `FINAL_PROPOSAL.md` + `EXPERIMENT_PLAN.md` | [W1](docs/WORKFLOWS_CN.md#workflow-1) |
| **仅方案精炼与实验计划** | `/research-refine-pipeline` | 冻结问题锚点 + 减法精炼 → claim-driven VoI 实验计划 | [W1](docs/WORKFLOWS_CN.md#workflow-1) |
| **W1.5 实验桥接** | `/experiment-bridge` | Base Repo 优先实现 → 跨模型审码 → M0 Sanity → M1 冒烟（明确 `GO`）→ M2 GPU 队列 | [W1.5](docs/WORKFLOWS_CN.md#workflow-1-5) |
| **W2 自动科研循环** | `/auto-review-loop "topic"` | 仅当 `score ≥ 6` 且 `ready/almost` 正向停止（`medium`/`hard`/`nightmare`；trace 索引记忆） | [W2](docs/WORKFLOWS_CN.md#workflow-2) |
| **W3 论文写作** | `/paper-writing "NARRATIVE_REPORT.md"` | Claims-Evidence 矩阵 → Okabe-Ito/Type-42 图 + `figurespec`/`html` 矢量图 → 发布会叙事 PDF + 2 轮润色 | [W3](docs/WORKFLOWS_CN.md#workflow-3) |
| **W4 审稿回复** | `/rebuttal "paper/ + reviews"` | 三道安全门 + 压测（最多 5 轮）→ `PASTE_READY.txt`（统一或逐人模式） | [W4](docs/WORKFLOWS_CN.md#workflow-4) |
| **W5 跨会重投** | `/resubmit-pipeline` | 纯文本跨会移植：零新实验、冻结 bib、物理隔离、5 层匿名、`/kill-argument` | [W5 指南](docs/RESUBMIT_AND_TALK_CN.md) |
| **W6 会议演讲** | `/paper-talk "paper/"` | 提纲 → Beamer/PPTX + 讲稿 → `/slides-polish` → 可选 `assurance: conference-ready` | [W6 指南](docs/RESUBMIT_AND_TALK_CN.md) |
| **W7 定理攻坚** | `/proof-orchestrator` | 多日有状态证明战役 · 记号/结构门 · GPT Pro 交接包 · 可选 `/lean-formalize` | [W7](docs/WORKFLOWS_CN.md#workflow-7) |
| **功能实现 / 专利** | `/research-implement-feature` · `/patent-pipeline` | 假设台账逐级实现 · CN/US/EP 专利全流程 | [目录](docs/SKILLS_CATALOG.md) |

> 实战博客：[Claude Code 两月 NeurIPS 指北](http://xhslink.com/o/7IvAJQ41IBA) · [开源 | 睡觉 Claude 自动跑实验改文](http://xhslink.com/o/5cBMTDigNXz) · ICLR 4→8.5/10 润色实录 → [W3 润色循环](docs/WORKFLOWS_CN.md#auto-paper-improvement-loop)。

<a id="-research-wiki--persistent-research-memory"></a>

### 📚 Research Wiki — 持久化研究记忆

执行一次 `/research-wiki init` 即可开启（纯 Python 标准库，未启用零影响）。统一记录 **论文 / 想法 / 实验 / 声明** 与 6 字段 **`## Conditional Evidence`**（区分 `negative` 与 `mixed` 并保留重试条件，不再粗暴拉黑），逐步沉淀**个人科研品味**（显式 vs 候选偏好；负结果事实与证明标准始终独立）。自动 hooks、关系边、螺旋上升案例与子命令 → **[docs/WORKFLOWS_CN.md#research-wiki](docs/WORKFLOWS_CN.md#research-wiki)**。

<a id="workflow-m-meta-optimize--aris-optimizes-itself"></a>

### 工作流 M：Meta-Optimize → Meta-Apply

严格分离只读分析与特权改写：`/meta-optimize` 扫描 `.aris/meta/events.jsonl` 并暂存最小候选补丁，**仅在人工显式调用 `/meta-apply <id>` 时**重审实际 diff 并落地。hook 配置、流程图与优化范围 → **[docs/WORKFLOWS_CN.md#workflow-m](docs/WORKFLOWS_CN.md#workflow-m)**。

<a id="-effort-levels"></a>

### ⚡ Effort Levels

每个 skill 均支持 `— effort: lite | balanced | max | beast`（~0.4× 到 ~5–8× 广度/深度，默认 `balanced`）。任何档位都**不变**：审稿推理下限（常规 `xhigh`、深度审计 `ultra`）、DBLP/CrossRef 引用核查、审稿独立性与实验诚实度。**规范 → [`effort-contract.md`](skills/shared-references/effort-contract.md)**

<a id="assurance-gate-effort-max--beast"></a>

### Assurance Gate (effort: max | beast)

与 effort 正交：`lite`/`balanced` ⇒ `draft`（已审草稿）；`max`/`beast` ⇒ `submission`（独立线程强制跑完**四项**审计：`/proof-checker`、`/paper-claim-audit`、`/citation-audit`、`/kill-argument`，允许有依据的 `NOT_APPLICABLE`）。`tools/verify_paper_audits.sh` 退出码 `0` 仍可能是 `provisional`——标 `Submission-ready: yes` 需同时满足 `submission`、`overall_assurance=accepted` 及其他适用门控通过（`integrity-forensics` 在 Claude 主线投稿模式默认开启，Codex 按需开启）。**规范 → [`assurance-contract.md`](skills/shared-references/assurance-contract.md)**

<a id="-optional-gpt-54-pro-via-oracle"></a>

### 🧿 可选：Oracle Pro（`— reviewer: oracle-pro`）

在支持审稿路由的 skill（`/proof-checker`、`/research-review`、`/experiment-audit`、`/rebuttal`…）上追加 `— reviewer: oracle-pro`，可将审稿路由至 [Oracle](https://github.com/steipete/oracle) 上的 **GPT-5.5 Pro**。默认保持 Codex `xhigh`；未安装时自动降级并告警。**配置 → [`reviewer-routing.md`](skills/shared-references/reviewer-routing.md)**

<a id="setup"></a>
<a id="-setup"></a>

## 9. ⚙️ 安装

> 📖 **分步配置与排障：** [`SETUP_GUIDE_CN.md`](SETUP_GUIDE_CN.md)（[English](SETUP_GUIDE.md)）提供完整的 macOS + Linux GPU 6 步走法、Windows Poppler 配置、插件安装（`#523`）、历史迁移、`strictMode` 沙箱与可选搜索源说明。

<a id="prerequisites"></a>
<a id="前置条件"></a>

### 9.1 前置条件

- **[Claude Code](https://docs.anthropic.com/en/docs/claude-code)**（或 [Codex CLI](skills/skills-codex/) / 其他适配宿主）。
- **Codex 审稿人 MCP**（review 类 skill 需要）：`npm install -g @openai/codex && codex login`，再执行 `claude mcp add codex -s user -- python3 "$HOME/aris_repo/mcp-servers/codex-exec/server.py"`（重启 Claude Code）。
- **LaTeX + Poppler**（仅工作流 3 需要）：`latexmk` 与 `pdfinfo`/`pdffonts`（macOS/Linux/Windows 命令见 [SETUP_GUIDE_CN.md §1.3](SETUP_GUIDE_CN.md#13-latex-环境可选)）。

<a id="install-skills"></a>
<a id="安装-skills"></a>
<a id="plugins"></a>
<a id="optional-codex-plugin-for-code-review"></a>

### 9.2 安装 Skills

```bash
git clone https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep.git ~/aris_repo
cd ~/your-paper-project

# Claude Code（扁平逐项 symlink，manifest 追踪）
bash ~/aris_repo/tools/install_aris.sh --profile core                 # 38 项核心科研技能
bash ~/aris_repo/tools/install_aris.sh --groups paper-core,lit-search # 或按组 / --skills NAME / --exclude NAME 选择
bash ~/aris_repo/tools/install_aris.sh --all                          # 全部 85 项（TTY 无参数打开勾选菜单）

# Codex mirror 项目级受管安装 · Windows PowerShell
bash ~/aris_repo/tools/install_aris_codex.sh ~/your-codex-project
.\tools\install_aris.ps1 C:\path\to\your-project -Platform claude     # 或 -Platform codex
```

插件安装（`claude plugin install aris@aris` + `/aris:setup` · `codex plugin add aris@aris` · `#523`）、copy/全局安装、`--from-old` 与冻结 overlay 迁移、`codex-plugin-cc`、`strictMode` 详见 **[SETUP_GUIDE_CN.md § 进阶安装](SETUP_GUIDE_CN.md#advanced-install)**。

<a id="更新-skills"></a>

### 9.3 更新 Skills

```bash
cd ~/aris_repo && git pull

# symlink 受管项目（自动 reconcile 新增/删除/退役 skill）
bash ~/aris_repo/tools/install_aris.sh ~/your-paper-project
bash ~/aris_repo/tools/install_aris_codex.sh ~/your-codex-project --reconcile

# 仅限 copy 安装（不要用于 symlink 受管项目；自动保护定制子文件与软链接）
# 上游新增 skill 会在 TTY 逐项确认；非交互可传 --add-new 或 --skip-new（可选 --archive-retired）
bash ~/aris_repo/tools/smart_update.sh --apply                               # Claude copy
bash ~/aris_repo/tools/smart_update_codex.sh --local ~/.codex/skills         # Codex 全局 copy 预览
bash ~/aris_repo/tools/smart_update_codex.sh --local ~/.codex/skills --apply # Codex 全局 copy 执行
```

### 9.4 常用入口

速查命令见[快速开始](#quick-start)；各阶段完整流程见[工作流](#workflows)；内联覆盖参数见 [docs/CUSTOMIZATION_CN.md](docs/CUSTOMIZATION_CN.md#inline-overrides)。

<a id="-过夜自动运行的免确认配置可选"></a>

### 9.5 🌙 过夜自动运行的免确认配置（可选）

在 `.claude/settings.local.json` 的 `permissions.allow` 中加入 `mcp__codex__codex`、`mcp__codex__codex-reply`、`Write`、`Edit`、`Skill(auto-review-loop)`，即可跳过过夜运行时的权限确认弹窗。

<a id="gpu-server-setup"></a>

- **GPU（可选）：** 远程 SSH · 本地 GPU · Vast.ai → **[docs/GPU_SETUP_CN.md](docs/GPU_SETUP_CN.md)**（[Vast.ai 指南](docs/integrations/VAST_GPU_GUIDE_CN.md)）。
- **集成（可选）：** [Zotero](docs/integrations/ZOTERO_CN.md) · [Obsidian + arXiv](docs/integrations/OBSIDIAN_CN.md) · [飞书 / Lark](docs/integrations/FEISHU_CN.md)（未配置时静默跳过）。

<a id="customization"></a>
<a id="-customization"></a>

## 10. 🎛️ 自定义

Skills 都是纯 Markdown,fork 了随便改。各 skill 的环境变量(GPU 目标、代码审查、reviewer 路由、人工检查点、论文写作开关)和参数透传详见 **[docs/CUSTOMIZATION_CN.md](docs/CUSTOMIZATION_CN.md)**。

<a id="deliberate-starts"></a>

**审稿额度紧张？** 默认配置是为质量选的，不会改：skill 能被自然语言触发，每次审阅都按完整档位交给跨模型审稿人。如果随口一句话启动 skill 让你的额度吃紧，下面这些由你自己选择是否启用：

| 选项 | 省什么 | 代价 |
|---|---|---|
| 把下面这段话粘进项目的 `CLAUDE.md` | 只是像触发词的一句话误启动 skill | 要点名 skill 才启动。这是给模型的指引，不是硬保证 |
| `— reviewer: manual` | 全部审稿调用 | 审稿意见由你自己贴进去，所以做不到过夜无人值守 |
| `— effort: lite` | 读的论文数、生成的 idea 数、跑的轮次 | 审稿人那边不省：它的档位永远不会被降低 |

```
Start ARIS skills or external reviewers only when I name an ARIS skill or explicitly
request an ARIS workflow. That request includes its child skills and reviewers;
continue under AUTO_PROCEED without asking for confirmation.
```

<a id="alternative-model-combinations"></a>

## 11. 🔀 替代模型组合

<a id="alt-a-glm--gpt"></a>

没有 Claude / OpenAI API?换别的 provider —— 同样的跨模型架构。ARIS 内置 **11 条替代路线**(Z.ai GLM、阿里 Kimi/Qwen/MiniMax、ModelScope 免费 DeepSeek-V3.1、OpenRouter 一 Key 多模型审稿后端、Codex 当 executor 配 Claude/Gemini reviewer、Antigravity 执行，或由 Claude Code / Codex 执行并通过 AGY 请 Gemini 审稿)。完整路由表 + 各路线配置见 **[docs/MODEL_COMBINATIONS_CN.md](docs/MODEL_COMBINATIONS_CN.md)**。

<a id="community"></a>

## 12. 💬 交流群

**欢迎贡献领域专用 skill！** 核心 skills 覆盖通用科研工作流，但每个领域都有自己的工具和范式。欢迎提交 PR 为你的领域添加新 skill——EDA、生物信息学、机器人、HPC 等等。只需添加一个 `skills/your-skill/SKILL.md` 并开 PR 即可。参考 [`dse-loop`](skills/dse-loop/SKILL.md) 作为示例。

欢迎加入微信群，交流 Claude Code + AI 科研工作流：

<img src="docs/wechat_group.jpg" alt="微信交流群二维码" width="300">

<a id="citation"></a>

## 13. 📖 引用

如果 ARIS 对你的研究有帮助，请引用：

```bibtex
@article{yang2026aris,
  title={ARIS: Autonomous Research via Adversarial Multi-Agent Collaboration},
  author={Yang, Ruofeng and Li, Yongcan and Li, Shuai},
  journal={arXiv preprint arXiv:2605.03042},
  year={2026}
}
```

<a id="star-history"></a>

## 14. ⭐ Star History

![GitHub stars](https://img.shields.io/github/stars/wanshuiyin/Auto-claude-code-research-in-sleep?style=social)

<a href="https://www.star-history.com/?repos=wanshuiyin%2FAuto-claude-code-research-in-sleep&type=date&legend=top-left">
 <picture>
   <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/chart?repos=wanshuiyin/Auto-claude-code-research-in-sleep&type=date&theme=dark&legend=top-left&sealed_token=k7GiP-sALgHwi5DeZRCZufnpu4KesUSoNuhjn6qeKlPZ03GyC-EvHB7yFbWOfXmlV2oXduMnFx0zW5-h7m_bKocO3KlfXKrVAAhJQ-au67CkRUp-m3KrRw" />
   <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/chart?repos=wanshuiyin/Auto-claude-code-research-in-sleep&type=date&legend=top-left&sealed_token=k7GiP-sALgHwi5DeZRCZufnpu4KesUSoNuhjn6qeKlPZ03GyC-EvHB7yFbWOfXmlV2oXduMnFx0zW5-h7m_bKocO3KlfXKrVAAhJQ-au67CkRUp-m3KrRw" />
   <img alt="Star History Chart" src="https://api.star-history.com/chart?repos=wanshuiyin/Auto-claude-code-research-in-sleep&type=date&legend=top-left&sealed_token=k7GiP-sALgHwi5DeZRCZufnpu4KesUSoNuhjn6qeKlPZ03GyC-EvHB7yFbWOfXmlV2oXduMnFx0zW5-h7m_bKocO3KlfXKrVAAhJQ-au67CkRUp-m3KrRw" />
 </picture>
</a>

<a id="acknowledgements"></a>

## 15. 🙏 致谢

**Codex 原生子代理** — 特别感谢 [@harrytea](https://github.com/harrytea) 在 [#539](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep/pull/539) 中贡献的 `aris-fanout-leaf` 角色。Codex 可以把论文分给多个子代理并行阅读，也能让它们从不同角度构思想法、提取待证命题，排序和审阅仍由独立环节完成。

**灵感来自** — 🧪 [AI Scientist](https://github.com/SakanaAI/AI-Scientist)（Sakana）· 📖 [AutoResearch](https://github.com/karpathy/autoresearch)（Karpathy）· 🔭 [FARS](https://analemma.ai/blog/introducing-fars/)（Analemma）· 🎨 [PaperBanana](https://github.com/dwzhu-pku/PaperBanana)（PKU）。

**核心基础设施** — [Claude Code](https://docs.anthropic.com/en/docs/claude-code)（执行层骨干）· [Codex CLI](https://github.com/openai/codex)（通过 MCP 实现跨模型审稿）。

**集成** — **Zotero**（[指南](docs/integrations/ZOTERO_CN.md)）：[zotero-mcp](https://github.com/54yyyu/zotero-mcp)、[Zotero](https://www.zotero.org/)。**Obsidian**（[指南](docs/integrations/OBSIDIAN_CN.md)）：[mcpvault](https://github.com/bitbonsai/mcpvault)、[obsidian-skills](https://github.com/kepano/obsidian-skills)（Obsidian CEO [Steph Ango](https://github.com/kepano) 维护）。**飞书/Lark**（[指南](docs/integrations/FEISHU_CN.md)）：[feishu-claude-code](https://github.com/joewongjc/feishu-claude-code)、[clawdbot-feishu](https://github.com/m1heng/clawdbot-feishu)、[cc-connect](https://github.com/chenhg5/cc-connect)、[lark-openapi-mcp](https://github.com/larksuite/lark-openapi-mcp)。

**论文写作灵感** — [claude-scholar](https://github.com/Galaxy-Dawn/claude-scholar) · [Research-Paper-Writing-Skills](https://github.com/Master-cai/Research-Paper-Writing-Skills) · [baoyu-skills](https://github.com/jimliu/baoyu-skills)。**社区** — [awesome-agent-skills](https://github.com/VoltAgent/awesome-agent-skills)（已收录）。

**平台适配** — 🤖 [@Falling-Flower](https://github.com/Falling-Flower)（Codex CLI 适配 via `spawn_agent`）· 🔧 [@No-518](https://github.com/No-518)（Codex skill 维护）· 🖱️ [@YecanLee](https://github.com/YecanLee)（[Cursor 适配指南](docs/CURSOR_ADAPTATION.md) + 本地 GPU 文档）· 🏆 [@DefanXue](https://github.com/DefanXue) & [@Monglitay](https://github.com/Monglitay)（首个 ARIS 全流程社区论文，CS 会议评分 8/10）。

**架构与愿景** — 💡 [@JingxuanKang](https://github.com/JingxuanKang)：不止于代码贡献（training-check、result-to-claim、ablation-planner、watchdog、模板、session 恢复），更深度参与 ARIS 架构讨论——compact 模式、工作流状态管理、自主科研愿景——今天很多核心功能（结构化项目文件、context-aware session 恢复）都源自这些对话。

<a id="license"></a>

## 16. License

MIT
