# 🎛️ 自定义

> [← 返回 README](../README_CN.md#customization) · ARIS 各 skill 的可调参数(环境变量)与行内覆盖。

Skills 就是普通的 Markdown 文件，fork 后随意改：

> 💡 **参数自动透传**：参数沿调用链自动向下传递。例如 `/research-pipeline "方向" — sources: zotero, arxiv download: true` 会将 `sources` 和 `arxiv download` 经 `idea-discovery` 一路传到 `research-lit`。这同样适用于 `deepxiv` 和 `exa` 这类可选源：`/research-pipeline "方向" — sources: all, deepxiv, exa`。你可以在任何层级设置下游参数——只需加 `— key: value`。
>
> ```
> research-pipeline  ──→  idea-discovery      ──→  research-lit
>                    ──→  experiment-bridge    ──→  run-experiment
>                    ──→  auto-review-loop
>                                             ──→  idea-creator
>                                             ──→  novelty-check
>                                             ──→  research-review
> ```

<a id="inline-overrides"></a>

## 内联参数速查表

所有流水线行为均可通过内联参数配置——在命令后追加 `— key: value`：

| 参数 | 默认 | 说明 |
|------|------|------|
| `AUTO_PROCEED` | `true` | 在 idea 选择关卡报告最优方案并在同一轮继续。设为 `false` 可在花 GPU 前手动挑选 idea |
| `human checkpoint` | `false` | 每轮 review 后暂停，让你查看分数、给出修改意见、跳过特定修复或提前终止 |
| `sources` | `all` | 搜索哪些文献源：`zotero`、`obsidian`、`local`、`web`、`semantic-scholar`、`deepxiv`、`exa`、`gemini`、`openalex`、`all`。`semantic-scholar`、`deepxiv`、`exa`、`gemini` 和 `openalex` 都需显式指定（独立 `gemini-search` skill 已退役，但 `/research-lit` 仍支持 `gemini` 源） |
| `arxiv download` | `false` | 文献调研时下载最相关的 arXiv PDF。为 `false` 时仅获取元数据（标题、摘要、作者） |
| `DBLP_BIBTEX` | `true` | 从 [DBLP](https://dblp.org)/[CrossRef](https://www.crossref.org) 获取真实 BibTeX，替代 LLM 生成。杜绝幻觉引用。零安装 |
| `code review` | `true` | GPT-6-Astra xhigh 部署前审查实验代码。设 `false` 跳过 |
| `wandb` | `false` | 自动给实验脚本加 W&B 日志。设 `true` + 在 CLAUDE.md 配 `wandb_project`。`/monitor-experiment` 从 W&B 拉训练曲线 |
| `illustration` | `gemini` | 工作流 3 插图模式：`gemini`（默认，需 `GEMINI_API_KEY`，[获取](https://aistudio.google.com/apikey)）、`html`（离线 HTML/CSS+SVG → 矢量 PDF，经 `figure-spec`）、`codex-image2`、`mermaid`（免费）、`false`（跳过） |
| `venue` | `ICLR` | 目标会议：`ICLR`、`NeurIPS`、`ICML`、`CVPR`、`ACL`、`AAAI`、`ACM`、`IEEE_JOURNAL`、`IEEE_CONF`。决定 LaTeX 样式和页数限制 |
| `base repo` | `false` | GitHub 仓库 URL，克隆作为实验基础代码（如 `— base repo: https://github.com/org/project`）。没有代码？基于开源项目开发 |
| `gpu` | `local` | GPU 目标：`local`（默认）、`remote`（SSH 服务器）或 `vast`（从 [Vast.ai](https://vast.ai) 按需租用） |
| `compact` | `false` | 生成精简摘要文件（`IDEA_CANDIDATES.md`、`findings.md`、`EXPERIMENT_LOG.md`），适合短 context 模型和 session 恢复 |
| `ref paper` | `false` | 参考论文（PDF 路径或 arXiv URL）。先总结论文，再基于它找 idea。配合 `base repo` 实现"论文+代码"工作流 |
| `effort` | `balanced` | 工作强度：`lite`(0.4x)、`balanced`(默认)、`max`(2.5x)、`beast`(5-8x)。Codex reasoning 永远不低于档位下限（常规 `xhigh` / 深审 `ultra`） |
| `reviewer` | auto | 审稿后端：Copilot CLI 下 `/auto-review-loop` 自动绑定原生 `rubber-duck`；其他宿主默认 `codex`（GPT-6-Astra，分档 `xhigh`/`ultra`）。也可显式指定 `codex`、`claude-code`、`antigravity`、`grok`、`manual` 或 `oracle-pro` |
| `difficulty` | `medium` | 审稿对抗强度：`medium`（默认）、`hard`（+ memory + 辩论）、`nightmare`（+ GPT 通过 `codex exec` 直读仓库） |

```
/research-pipeline "你的课题" — AUTO_PROCEED: false                          # 在 idea 选择关卡暂停
/research-pipeline "你的课题" — human checkpoint: true                       # 每轮 review 后暂停，可给修改意见
/research-pipeline "你的课题" — sources: zotero, web                         # 只搜 Zotero + 网络（跳过本地 PDF）
/research-pipeline "你的课题" — sources: all, deepxiv                        # 默认源 + DeepXiv 渐进式检索
/research-pipeline "你的课题" — sources: all, exa                            # 默认源 + Exa AI 智能网页搜索
/research-pipeline "你的课题" — sources: all, gemini                         # 默认源 + Gemini 智能发现
/research-pipeline "你的课题" — sources: all, openalex                       # 默认源 + OpenAlex 引用图
/research-pipeline "你的课题" — arxiv download: true                         # 文献调研时下载最相关的 arXiv PDF
/research-pipeline "你的课题" — difficulty: nightmare                        # 投顶会前极限压测
/research-pipeline "你的课题" — effort: beast                               # 全档拉满冲顶会
/research-pipeline "你的课题" — effort: beast, reviewer: oracle-pro         # beast + GPT-5.5 Pro 审稿
/research-pipeline "你的课题" — effort: lite                                # 快速探索省 token
/research-pipeline "你的课题" — effort: max, review_rounds: 3               # max 强度但最多审 3 轮
/research-pipeline "你的课题" — AUTO_PROCEED: false, human checkpoint: true  # 组合使用
/proof-checker "paper/" — reviewer: oracle-pro                                # Pro 级证明核验
```

---

## 各 Skill 默认值与透传

### 全流程（`research-pipeline`）

调端到端行为：GPU 目标、arXiv 下载、代码审查、人工 checkpoint、base repo、W&B 日志、精简摘要、参考论文、作图后端，以及自动继续。

行内覆盖：`/research-pipeline "方向" — auto proceed: false, wandb: true, illustration: true`

<details>
<summary><b>展开 <code>/research-pipeline</code> 的常量、默认值与透传</b></summary>

| 常量 | 默认值 | 说明 | 透传 |
|------|--------|------|:---:|
| `AUTO_PROCEED` | true | 每个选择检查点报告最优方案并在同一轮继续；设为 `false` 时请求明确确认 | → `idea-discovery` → `AUTO_WRITE=true` 时的 `paper-writing` |
| `ARXIV_DOWNLOAD` | false | 搜索后自动下载最相关的 arXiv PDF | → `idea-discovery` → `research-lit` |
| `HUMAN_CHECKPOINT` | false | 设为 `true` 时每轮 review 后暂停等待确认 | → `auto-review-loop` |
| `WANDB` | false | 自动给实验脚本加 W&B 日志 | → `experiment-bridge` → `run-experiment` |
| `CODE_REVIEW` | true | GPT-6-Astra 部署前审查实验代码 | → `experiment-bridge` |
| `BASE_REPO` | false | GitHub 仓库 URL，克隆作为实验基础代码 | → `experiment-bridge` |
| `GPU` | `local` | GPU 目标：`local`、`remote`（SSH）、或 `vast`（[Vast.ai](https://vast.ai) 按需租用） | → `experiment-bridge` → `run-experiment` |
| `COMPACT` | false | 生成精简摘要文件，适合短 context 模型和 session 恢复 | → 所有工作流 |
| `REF_PAPER` | false | 参考论文（PDF 或 URL），先总结再基于它找 idea | → `idea-discovery` |
| `ILLUSTRATION` | `gemini` | 插图模式：`gemini`（默认，需 API key）、`html`（离线 HTML/CSS+SVG → 矢量 PDF）、`codex-image2`、`mermaid`（免费）、`false`（跳过） | → `paper-writing` |

</details>

### 自动 Review 循环（`auto-review-loop`）

调停止条件：review→修复 轮数上限、判定"可投稿"的分数阈值、超过哪个 GPU-小时预算的实验自动标记为需人工跟进。

<details>
<summary><b>展开 <code>/auto-review-loop</code> 的停止条件</b></summary>

| 常量 | 默认值 | 说明 |
|------|--------|------|
| `MAX_ROUNDS` | 4 | 最多 review→修复→再 review 轮数 |
| `POSITIVE_THRESHOLD` | 6/10 | 达到此分数自动停止（可投稿） |
| `> 4 GPU-hour 跳过` | 4h | 超过此时长的实验标记为"需人工跟进" |

</details>

### 找 Idea（`idea-discovery` / `idea-creator`）

调 pilot 阶段：单 pilot 最大耗时、硬超时、并行 pilot 数、总 GPU 预算，外加自动继续和 arXiv 下载开关。

行内覆盖：`/idea-discovery "方向" — pilot budget: 4h per idea, sources: zotero, arxiv download: true`

<details>
<summary><b>展开 <code>/idea-discovery</code> 与 <code>/idea-creator</code> 的 pilot 预算常量</b></summary>

| 常量 | 默认值 | 说明 | 透传 |
|------|--------|------|:---:|
| `PILOT_MAX_HOURS` | 2h | 单个 pilot 预估超时则跳过 | — |
| `PILOT_TIMEOUT_HOURS` | 3h | 硬超时——强制终止，收集部分结果 | — |
| `MAX_PILOT_IDEAS` | 3 | 最多并行 pilot 几个 idea | — |
| `MAX_TOTAL_GPU_HOURS` | 8h | 所有 pilot 的总 GPU 预算 | — |
| `AUTO_PROCEED` | true | 报告最优方案并在同一轮继续；设为 `false` 时请求明确确认 | — |
| `ARXIV_DOWNLOAD` | false | 搜索后自动下载最相关的 arXiv PDF | → `research-lit` |

</details>

`AUTO_PROCEED=true` 只作用于它控制的选择检查点。显式的用户门禁（例如
飞书 interactive 审批、缺少 venue、或必须由用户补充的手动画图）仍会阻塞等待。
流程不会依赖“静默超时”来在一轮结束后恢复。

### 实验桥接（`experiment-bridge`）

调部署安全：GPT-6-Astra 代码审查、审查后自动部署、最小实验先跑、并行上限、W&B 日志、base repo URL。

行内覆盖：`/experiment-bridge — code review: false, wandb: true`

<details>
<summary><b>展开 <code>/experiment-bridge</code> 的部署与安全常量</b></summary>

| 常量 | 默认值 | 说明 |
|------|--------|------|
| `CODE_REVIEW` | true | GPT-6-Astra xhigh 部署前审查代码。在浪费 GPU 前抓逻辑 bug |
| `AUTO_DEPLOY` | true | 实现 + 审查后自动部署。设 `false` 可手动检查 |
| `BASE_REPO` | false | GitHub 仓库 URL，克隆作为实验基础代码 |
| `SANITY_FIRST` | true | 先跑最小实验，提前发现 bug |
| `MAX_PARALLEL_RUNS` | 4 | 最多并行部署几个实验（受可用 GPU 限制） |
| `WANDB` | false | 自动加 W&B 日志。需在 CLAUDE.md 配 `wandb_project` |

</details>

### 文献搜索（`research-lit`）

调来源：本地 PDF 目录、本地扫描上限、搜索哪些源（Zotero / Obsidian / 网络 / Semantic Scholar / DeepXiv / Exa），以及 arXiv PDF 自动下载设置。

行内覆盖：`/research-lit "方向" — sources: zotero, web`、`/research-lit "方向" — sources: all, deepxiv`、`/research-lit "方向" — sources: all, exa`、`/research-lit "方向" — arxiv download: true, max download: 10`

<details>
<summary><b>展开 <code>/research-lit</code> 的源选择和 arXiv 下载常量</b></summary>

| 常量 | 默认值 | 说明 |
|------|--------|------|
| `PAPER_LIBRARY` | `papers/`, `literature/` | 本地论文目录，搜外部之前先扫这里的 PDF |
| `MAX_LOCAL_PAPERS` | 20 | 最多扫描多少本地 PDF（每篇读前 3 页） |
| `SOURCES` | `all` | 搜索哪些源：`zotero`、`obsidian`、`local`、`web`、`semantic-scholar`、`deepxiv`、`exa`、`gemini`、`openalex`、`all`（逗号分隔）。`semantic-scholar`、`deepxiv`、`exa`、`gemini` 和 `openalex` 需显式指定 |
| `ARXIV_DOWNLOAD` | false | 设为 `true` 时，搜索后自动下载最相关的 arXiv PDF 到 PAPER_LIBRARY |
| `ARXIV_MAX_DOWNLOAD` | 5 | `ARXIV_DOWNLOAD = true` 时最多下载的 PDF 数量 |

</details>

### 论文写作（`paper-write`）

调论文格式：DBLP 真实 BibTeX、目标会议（ICLR/NeurIPS/ICML/CVPR/ACL/AAAI/IEEE…）、匿名作者块、页数上限、作图后端。

行内覆盖：`/paper-write — target venue: NeurIPS, illustration: true`

<details>
<summary><b>展开 <code>/paper-write</code> 的论文格式与作图常量</b></summary>

| 常量 | 默认值 | 说明 |
|------|--------|------|
| `DBLP_BIBTEX` | true | 从 DBLP/CrossRef 拉取真实 BibTeX，替代 LLM 生成的条目 |
| `TARGET_VENUE` | `ICLR` | 目标会议/期刊格式：`ICLR`、`NeurIPS`、`ICML`、`CVPR`、`ACL`、`AAAI`、`ACM`、`IEEE_JOURNAL`、`IEEE_CONF` |
| `ANONYMOUS` | true | 匿名审稿模式。注意：大多数 IEEE 期刊/会议不匿名，IEEE 时设为 `false` |
| `MAX_PAGES` | 9 | 页数上限。ML 会议：正文不含参考文献。IEEE：总页数含参考文献 |
| `ILLUSTRATION` | `gemini` | 插图模式：`gemini`（默认，需 API key）、`html`（离线 HTML/CSS+SVG → 矢量 PDF）、`codex-image2`、`mermaid`（免费）、`false`（跳过） |

</details>

### 通用（所有使用 Codex MCP 的 skill）

调所有 Codex MCP 调用使用的 reviewer 模型（默认 `gpt-6-astra`），或者 fork SKILL.md 定制 prompt 模板与每个 skill 的工具白名单。

- **Prompt 模板** — 定制评审人格和评估标准
- **`allowed-tools`** — 限制或扩展每个 skill 可用的工具

<details>
<summary><b>展开 Codex MCP reviewer 模型选项</b></summary>

| 常量 | 默认值 | 说明 |
|------|--------|------|
| `REVIEWER_MODEL` | `gpt-6-astra` | Codex MCP 调用的 OpenAI 模型。其他可选：`gpt-5.3-codex`、`gpt-5.2-codex`、`o3`。完整列表见 [supported models](https://developers.openai.com/codex/models/) |

</details>

