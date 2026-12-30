# ARIS 工作流深度指南

> 完整步骤、流程图、参数表、实战案例与安全门禁——从首页 [README_CN.md](../README_CN.md) 独立出来，方便按需查阅并保持首页清爽。
>
> [English](WORKFLOWS.md) | 中文版

## 目录

- [全流程总图](#full-pipeline)
- [工作流 1：Idea 发现与方案精炼](#workflow-1)
- [工作流 1.5：实验桥接](#workflow-1-5)
- [工作流 2：自动科研循环](#workflow-2)
- [工作流 3：论文写作流水线](#workflow-3) · [论文自动润色循环](#auto-paper-improvement-loop)
- [工作流 4：Rebuttal](#workflow-4)
- [工作流 5：跨会重投](#workflow-5) · [工作流 6：会议演讲](#workflow-6)
- [工作流 7：证明编排器](#workflow-7)
- [Research Wiki — 持久化研究记忆](#research-wiki)
- [工作流 M：元优化与显式落地](#workflow-m)
- [Effort 档位、Assurance 门禁与 Oracle Pro](#effort-and-assurance)

> **重要提醒：** 这些工具加速科研，但不能替代你自己的批判性思考。生成的 idea 请结合领域知识审视、质疑假设，最终决策权始终在你手上。

---

<a id="full-pipeline"></a>

## 全流程总图

`/research-pipeline` 串联 W1 → W1.5 → 方向判断（Direction Check）→ W2，**默认 `AUTO_WRITE=false`（交付 `NARRATIVE_REPORT.md` 后停止）**；加上 `— auto_write: true, venue: <VENUE>` 才会自动续写进入工作流 3。W4（`/rebuttal`）需等实际外审意见返回后单独启动；W5（`/resubmit-pipeline`）和 W6（`/paper-talk`）均为独立可选后续入口。

```text
/research-pipeline  |  研究主线，第 1-4 阶段
|
+-- W1    选题与精炼  /idea-discovery
|         文献调研 -> 构思与预实验 -> 查新与评审 -> 精炼方案、制定实验计划
v
+-- W1.5  实验桥接  /experiment-bridge
|         实现与审码 -> M0 基础检查 -> M1 公平对照
|         只有 M0 通过且 M1 明确给出 GO，才自动扩大到 M2 主实验
v
+-- 方向判断  /result-to-claim（阶段检查）
|   +-- 补证 -> 回 W1.5 做关键对照，每个想法最多一次，再判断
|   +-- 换向 -> 公平对照否定原预测后，回 W1 重选或停止
|   `-- 停止 -> 说明阻碍或证据缺口
v   继续的前提是证据支持原研究目标
+-- W2    自动评审循环  /auto-review-loop
|         评审 -> 修正 -> 复审（默认最多 4 轮）
v   只有评分 >= 6/10 且结论为 ready 或 almost 才进入下一步
`-- 写作交接  /result-to-claim（完整复核主要主张）
    证据充分 -> NARRATIVE_REPORT.md  [默认到此停止，AUTO_WRITE=false]

W3  论文写作  /paper-writing
    可手动启动，或设置 auto_write: true 并指定 venue 启用第 5 阶段
    大纲 -> 制图 -> 撰写 -> 编译 -> 评审与润色（默认两轮）
    默认映射   lite/balanced -> draft     max/beast -> submission
    显式 assurance 优先。仅 submission 要求四项审计均给出结论

独立工作流
    W4  投稿后收到外审意见 -> /rebuttal
    W5  原稿 + 原审稿意见 + 目标会议 -> /resubmit-pipeline（仅改文本）
    W6  会议报告 -> /paper-talk  |  海报 -> /paper-poster-html
    W7  数学证明 -> /proof-orchestrator -> 按需 /lean-formalize
    WM  /meta-optimize -> 人工调用 /meta-apply <id> -> 重新审查补丁

跨阶段上下文（可选）
    研究 Wiki   条件证据区分 negative 与 mixed，记录何时可重试
    研究简报    个人科研偏好指导选题，结论由证据决定
```

- **默认流水线设置：** `AUTO_WRITE=false`（停在研究报告）、`MAX_PIVOTS=1`（允许最多一次自动方向转向）、`RESUMABLE=true`（`.aris/runs/<run_id>.json`）、`RENDER_HTML=true`（非阻塞生成 `NARRATIVE_REPORT.md` HTML 预览）。
- **已有代码库优先：** 传入 `base repo:` 时，会先读取实际执行路径，优先复用现有模块、修正配置、做最小增量修改，再考虑新实现。

---

<a id="workflow-1"></a>

## 工作流 1：Idea 发现与方案精炼

> **"领域前沿在哪？缺口在哪？怎么用最干净的方案解决？"**

1. **调研**全景（近期论文、开放问题、反复出现的局限）
2. **头脑风暴** 8–12 个具体 idea（默认由独立模型 GPT-6-Astra `xhigh` 评审）
3. **初筛**可行性、算力成本、代码库契合度与快速查新
4. **深度验证**：把查新拆成 **Novelty（没人做过）/ Necessity（为什么非做不可）/ Insight（做完能多懂什么）** 三问 + 魔鬼代言人审阅
5. **并行 Pilot 实验**（30 分钟 – 2 小时）。负向 Pilot **不再一棍子打死**，而是明确区分 *假设被证伪*、*有信息量的负结果* 与 *证据不足（改条件可重试）*，把诊断信息写回 Wiki
6. **按信号排序**——优先鼓励 `Baseline + X` 单组件归因与减法创新，而非堆模块
7. **精炼方案**：冻结问题锚点，经多轮跨模型审阅打磨（`/research-refine`）
8. **规划实验**：按信息价值（VoI）规划 claim-driven 消融、预算与顺序（`/experiment-plan`）

输出：`IDEA_REPORT.md`、`refine-logs/FINAL_PROPOSAL.md` 与 `refine-logs/EXPERIMENT_PLAN.md`。

```text
1. /research-lit "discrete diffusion models"     ← Zotero→Obsidian→本地→网络，整理全景
   /research-lit "topic" — sources: zotero, web  ← 或指定只搜部分源
   /research-lit "topic" — arxiv download: true  ← 同时下载最相关的 arXiv PDF
2. /idea-creator "DLLMs post training"           ← 生成 8–12 个 idea 并筛选排序
3. 选出 top 2–3 个 idea 做并行 pilot
4. /novelty-check "top idea"                     ← Novelty / Necessity / Insight 三问
5. /research-review "top idea"                   ← 外部模型批判审阅
6. /research-refine "top idea"                   ← 问题锚点 + 减法精炼
7. /experiment-plan                              ← claim-driven VoI 实验路线图
8. /experiment-bridge → /auto-review-loop        ← 闭环推进
```

- **涉及 Skills：** `research-lit` + `idea-creator` + `novelty-check` + `research-review` + `research-refine-pipeline`
- **一键调用：** `/idea-discovery "你的研究方向"`
- **人在回路：** `AUTO_PROCEED=true` 时汇报结果并在同一轮继续；`false` 时停下等你确认。飞书等显式交互门禁始终由你拍板。
- **配置：** Pilot 预算（时长、超时、GPU 上限）见 [CUSTOMIZATION_CN.md](CUSTOMIZATION_CN.md)。
- **实战博客：** [Claude Code 两月 NeurIPS 指北](http://xhslink.com/o/7IvAJQ41IBA)

---

<a id="workflow-1-5"></a>

## 工作流 1.5：实验桥接

> **"我有计划了，帮我按漏斗稳步实现、验证、部署并拿到结果。"**

1. **解析** `refine-logs/EXPERIMENT_PLAN.md`
2. **实现**实验脚本（Base Repo 优先；复用现有代码，补齐 argparse/logging/seed）
3. **跨模型审码** — 烧卡前先抓逻辑 bug（默认 `CODE_REVIEW=true`）
4. **M0 — Sanity Check** — 语法/dry-run 及最小可运行检查（确认形状与指标计算正常）
5. **M1 — Directional Smoke** — 公平基线对照（或复用可比 Pilot）；高方差单种子下降记为 `UNCERTAIN`；必须给出明确 **`GO`** 才会自主扩到 M2
6. **M2 — 主实验部署与收集** — 经 `/run-experiment` 部署（大批次/依赖任务使用 `/experiment-queue`，上游卡死自动将下游标 `blocked` 避免偷跑烧卡），监控并汇入 `/result-to-claim`

```text
┌─────────────────────────────────────────────────────────────────┐
│                工作流 1.5：实验桥接                                │
│                                                                  │
│   EXPERIMENT_PLAN.md                                             │
│         │                                                        │
│         ▼                                                        │
│   ┌──────────┐     ┌──────────┐     ┌────────────────────────┐  │
│   │ 执行者    │────▶│ 跨模型    │────▶│ M0 Sanity Check        │  │
│   │ 写代码    │     │ 审代码    │     │（实际运行 + 指标核查）   │  │
│   └──────────┘     └──────────┘     └───────────┬────────────┘  │
│                                     AUTO_DEPLOY=false 在首次     │
│                                     远程实验前暂停确认            │
│                                                 ▼               │
│                                     ┌────────────────────────┐  │
│                                     │ M1 Directional Smoke   │  │
│                                     │（公平对照/复用 Pilot；   │  │
│                                     │  明确 GO 才扩 M2）      │  │
│                                     └───────────┬────────────┘  │
│                                                 ▼               │
│   ┌──────────┐     ┌──────────┐     ┌────────────────────────┐  │
│   │ 收集结果  │◀────│ 监控进度  │◀────│ M2 主实验部署           │  │
│   │          │     │（+ W&B） │     │（GPU 队列）             │  │
│   └──────────┘     └──────────┘     └────────────────────────┘  │
│         │                                                        │
│         ▼                                                        │
│   /result-to-claim → Direction Check（Pivot / Continue / Supp.） │
└─────────────────────────────────────────────────────────────────┘
```

- **涉及 Skills：** `experiment-bridge` + `run-experiment` + `monitor-experiment`
- **一键调用：** `/experiment-bridge`（或 `/experiment-bridge "my_plan.md"`）
- **配置：** `CODE_REVIEW`、`AUTO_DEPLOY`（设为 `false` 时在首次远程实验前暂停）、`SANITY_FIRST`、`MAX_PARALLEL_RUNS` → [CUSTOMIZATION_CN.md](CUSTOMIZATION_CN.md)。

---

<a id="workflow-2"></a>

## 工作流 2：自动科研循环

> **"审阅论文、修复问题、按证据循环到真正达标。"**

1. **深度评审** — GPT-6-Astra `xhigh` 审读当前草稿/声明/实验，定位弱点
2. **修复** — 改写章节、补 baseline，或通过 `/run-experiment` 跑实验；算力成本过高的修复跳过并标记需人工跟进（无硬编码小时阈值）
3. **再评估** — `/monitor-experiment` 收结果、改稿并再次喂回 reviewer
4. **循环与停止条件** — 仅当 **`score ≥ 6 AND verdict ∈ {ready, almost}`** 时判定正向通过；默认 `MAX_ROUNDS = 4` 是安全上限（撞到上限**不代表通过**）。中途上下文压缩后可从 `REVIEW_STATE.json` 自动恢复

```text
外部 LLM 评审 → 执行者修复 / 跑实验 → 收集结果 → 再评审 → 循环（直至 score ≥ 6 且 ready/almost）
                ↑ 需要新方向时调用 /novelty-check（Novelty / Necessity / Insight）
```

**传参示例：**
- `/auto-review-loop "离散扩散语言模型的 factorized gap"` — 宽泛主题，自动汇集项目文件
- `/auto-review-loop "重点看第 3–5 节，CRF 结果偏弱"` — 指定范围与重点
- `/auto-review-loop` — 自动推断主题

**审稿难度档位：**

| 难度 | 变化 | 适用场景 |
|------|------|---------|
| `medium`（默认） | 标准跨模型审阅 | 日常迭代 |
| `hard` | + 辩论协议；精简 `review-stage/REVIEWER_MEMORY.md` 在所有难度档位均默认启用 | 需要更严反馈 |
| `nightmare` | + 审稿人经 `codex exec` 直接读仓库 + 对抗性核验 | 投顶会前极限压测 |

```bash
/auto-review-loop "topic" — difficulty: nightmare
```

**记忆与 trace 规则：**
- 默认 `trace: full` 时，原始长评归档至 `.aris/traces/`，`review-stage/REVIEWER_MEMORY.md` 仅保存精简未决问题索引与指针；
- 设 `trace: meta` 或 `trace: off` 时，完整反馈仍内联保留在 `REVIEWER_MEMORY.md` 中，不丢信息。

**关键安全机制：**
- **MAX_ROUNDS = 4** — 防止无限循环（达上限 ≠ 通过）
- **算力成本过高的实验跳过** — 标记需人工跟进
- **优先改叙事而非盲目加实验** — 同等效力走更省成本路径
- **不隐藏弱点** — 严禁为了刷分掩盖缺陷
- **先修后审** — 实际落地修复后再送下一轮
- **压缩断点恢复** — 每轮写入 `REVIEW_STATE.json`

- **涉及 Skills：** `auto-review-loop` + `research-review` + `novelty-check` + `run-experiment` + `analyze-results` + `monitor-experiment`
- **实战博客：** [开源 | 睡觉 Claude 自动跑实验改文](http://xhslink.com/o/5cBMTDigNXz)

---

<a id="workflow-3"></a>

## 工作流 3：论文写作流水线

> **"把研究报告变成编译干净、经过审计的 LaTeX PDF。"** 需要本地 LaTeX + Poppler —— 见 [SETUP_GUIDE_CN.md §1.3](../SETUP_GUIDE_CN.md#13-latex-环境可选)。

1. **叙事** — 按 [`templates/NARRATIVE_REPORT_TEMPLATE.md`](../templates/NARRATIVE_REPORT_TEMPLATE.md) 写 `NARRATIVE_REPORT.md`
2. **规划** — `/paper-plan` 生成 claims-evidence 矩阵与分节计划（发布会式叙事，摘要默认约 120–180 词，服从会议限制）
3. **数据图** — `/paper-figure` 用 Okabe-Ito / NPG 配色与 TrueType `pdf.fonttype=42` 出图，并用 `pdffonts` 拦截 Type 3 字体
4. **架构插图** — 经 `— illustration: <mode>` 选择（默认 **`figurespec`**；另支持 `html` 离线 HTML/CSS+SVG → 矢量 PDF、`codex-image2`、`gemini`、`mermaid`、`false`）
5. **写作** — `/paper-write` 逐节生成 LaTeX，使用 DBLP/CrossRef 真实引用并去 AI 味
6. **编译** — `/paper-compile` 编译 PDF、修错、验证页数与字体嵌入
7. **润色** — `/auto-paper-improvement-loop` 跑 2 轮内容审稿 + 终局格式合规检查

如需对照本地源文件审计引用，可运行 [`/citation-audit --local-sources <manifest.json>`](../skills/citation-audit/SKILL.md#step-25-build-local-citation-evidence-packets-opt-in)。

```text
NARRATIVE_REPORT.md ──► /paper-plan ──► /paper-figure ──► /paper-write ──► /paper-compile ──► 润色循环
    (研究叙事)          (矩阵+大纲)     (数据图+矢量图)    (逐节LaTeX)      (PDF+字体检查)    (×2 内容+格式)
```

**插图模式：**
- **`illustration: figurespec`（默认）：** 确定性 FigureSpec JSON → 可编辑矢量 SVG（`/figure-spec`）。
- **`illustration: html`：** 离线 HTML/CSS + SVG → 矢量 PDF（+ PNG 预览），在禁用联网/ServiceWorker/WebSocket 的沙箱 Chromium 中渲染；缺浏览器时保留 HTML 源文件并明确标记 PDF 未验证。
- **`illustration: codex-image2`：** 使用 ChatGPT Plus/Pro 额度的 Codex 原生生图桥接（无需 Gemini Key）。
- **`illustration: gemini`：** 使用 `GEMINI_API_KEY`（Google AI Studio）生成架构图。
- **`illustration: mermaid`：** 免费文本转图 SVG（`/mermaid-diagram`）。
- **`illustration: false`：** 跳过架构图生成。

**其他核心特性：**
- **Claims-Evidence 矩阵** — 每个声明对应证据，每个实验承担明确论证职责
- **Bib 自动清理** — 过滤未引用条目（实测 948 → 215 行），通过 [DBLP](https://dblp.org) / [CrossRef](https://www.crossref.org) 拉取真实 BibTeX
- **发布会式写作** — 围绕核心矛盾、反直觉抓手与硬数字组织叙事，去 AI 模板词（delve / pivotal / landscape…）
- **字体与页数核查** — `pdffonts` 核查字体嵌入与零 Type 3，`pdftotext` 核查正文页数限制

**输出与 `submission-ready` 诚信口径：**
- 在默认 `effort: balanced`（`assurance: draft`）下，`/paper-writing` 产出的是 **`paper/` 中的已审草稿**（LaTeX 源码、干净 `.bib`、编译 PDF）。
- 仅当运行在 `effort: max | beast`（或显式 `assurance: submission`），且 `tools/verify_paper_audits.sh` 校验通过**四项**强制审计（`proof-checker`、`paper-claim-audit`、`citation-audit`、`kill-argument`）、`overall_assurance=accepted` 且其他适用门控全部通过时，才可标为 `Submission-ready: yes`。详见 [Effort 与 Assurance 门禁](#effort-and-assurance)。

**端到端实测：** 从一份 `NARRATIVE_REPORT.md` 生成 9 页 ICLR 2026 理论论文（7 节、29 条引用、4 张图、2 个对比表），零编译错误、零 undefined reference。

<a id="auto-paper-improvement-loop"></a>

### 论文自动润色循环

工作流 3 生成初稿后，`/auto-paper-improvement-loop` 自动跑 2 轮 GPT-6-Astra `xhigh` 内容审稿 → 修复 → 重编译，加一轮终局格式合规检查。

**分数变化（实测 — ICLR 2026 理论论文）：**

| 轮次 | 分数 | 关键改动 |
|------|------|---------|
| Round 0 | 4/10（内容） | 基线生成论文 |
| Round 1 | 6/10（内容） | 修复假设、软化声明、重命名符号 |
| Round 2 | 7/10（内容） | 添加合成验证、强化局限性 |
| Round 3 | 5 → 8.5/10（格式） | 移除多余图、拆附录、压缩结论、修 overfull hbox |

最终：正文 8 页（ICLR 限 9 页），0 个 overfull hbox，格式合规（内容 4 → 7/10；格式 5 → 8.5/10）。

<details>
<summary>Round 1 修复细节（6 项）</summary>

1. **CRITICAL — 假设与模型矛盾**：替换为与尾部兼容的假设，并补齐正式截断桥接。
2. **CRITICAL — 理论-实验 gap**：软化 "validate" → "demonstrate practical relevance"，显式声明理想化编码器与学习编码器的差异。
3. **MAJOR — 缺定量指标**：添加参数量对比表（latent vs total），诚实计入总开销。
4. **MAJOR — 定理不自包含**：添加 "Interpretation" 段，显式列出全部依赖。
5. **MAJOR — 新颖性声明过宽**：将 "首个收敛保证" 精确限定到具体成立条件。
6. **MAJOR — 符号冲突**：重命名冲突符号并新增 Notation 段。

</details>

<details>
<summary>Round 2 修复细节（4 项）</summary>

1. **MAJOR — 缺理论验证实验**：新增合成验证子节，受控检验两个核心理论预测。
2. **MAJOR — 声明过强**：统一把强等价声明改为适度 hedge 语言。
3. **MAJOR — 非正式理论论证**：正式化为命题并给出显式误差界。
4. **MINOR — 局限性不足**：扩展列出所有假设并承认缺少标准评估指标。

</details>

<details>
<summary>Round 3 格式修复（8 项）</summary>

1. 移除多余的 hero figure（省 ~0.7 页）
2. 压缩结论 15 → 9 行
3. 合成验证移至附录 A
4. 对比表格移至附录 B
5. 使用 `\resizebox` 修复 85pt overfull hbox
6. 添加紧凑 float spacing（`\captionsetup`、`\textfloatsep`）
7. Introduction 中行内化居中问题块
8. 收紧 `itemize` 环境间距

</details>

---

<a id="workflow-4"></a>

## 工作流 4：Rebuttal

> **"审稿意见来了，在会议规则内起草有据、安全、不夸大的回复。"**

1. **解析** — 规范化 review 文本并校验 venue 规则（字数上限、纯文本限制等）
2. **原子化** — 把每条意见拆成 issue 卡片（类型、严重度、审稿人立场）
3. **策略制定** — 全局主题、逐审稿人优先级、字符预算、禁用声明
4. **证据补跑**（可选）— `auto experiment: true` 时经 `/experiment-bridge` 补跑实验
5. **起草** — 全局开场 + 逐审稿人编号回复 + meta-reviewer 收尾
6. **安全检查** — 6 道 lint（覆盖率、出处、承诺、语气、一致性、字符限制）
7. **压力测试** — 跨模型怀疑式终审（Claude 主线：基础 1 轮，关键审稿人可追加，总计最多 5 轮；Codex 镜像：1 轮）
8. **定稿** — 由 `VENUE_MODE` 控制：`single_document` 输出 `PASTE_READY.txt` + `REBUTTAL_DRAFT_rich.md`；`per_reviewer_thread` 输出独立 `Reviewer_<ID>_response.md`（跳过 `PASTE_READY.txt`）
9. **Follow-up 回合** — 追问阶段的 delta 回复

```text
┌─────────────────────────────────────────────────────────────────┐
│                   工作流 4：Rebuttal                              │
│                                                                  │
│   审稿意见到达                                                    │
│         │                                                        │
│         ▼                                                        │
│   ┌──────────┐     ┌──────────┐     ┌──────────┐               │
│   │ 解析 +    │────▶│ 策略     │────▶│ 证据     │               │
│   │ 原子化    │     │ 规划     │     │ 补跑     │               │
│   │ 审稿意见  │     │          │     │（可选）  │               │
│   └──────────┘     └──────────┘     └──────────┘               │
│                                          │                       │
│                                          ▼                       │
│   ┌──────────┐     ┌──────────┐     ┌──────────┐               │
│   │ 定稿     │◀────│ 跨模型    │◀────│ 起草     │               │
│   │ PASTE +  │     │ 压力测试 │     │ rebuttal │               │
│   │ RICH     │     │          │     │          │               │
│   └──────────┘     └──────────┘     └──────────┘               │
│         │                                                        │
│         ▼                                                        │
│   Follow-up 回合（delta 回复，per-reviewer threads）            │
└─────────────────────────────────────────────────────────────────┘
```

**参数说明：**

| 参数 | 默认值 | 作用 |
|------|--------|------|
| `venue` | `ICML` | 目标会议（ICML/NeurIPS/ICLR/CVPR/ACL/AAAI/ACM） |
| `character limit` | — | **必填。** 字符上限 |
| `quick mode` | `false` | 仅跑解析 + 策略（Phase 0–3），先看审稿人关切再决定是否起草 |
| `auto experiment` | `false` | 经 `/experiment-bridge` 自动补跑补充实验 |
| `stress test rounds` | `1`（基础） | Claude 主线可对关键审稿人追加至最多 5 轮；Codex 镜像为 1 轮 |
| `VENUE_MODE` | `single_document` | `single_document` 输出 `PASTE_READY.txt` + `REBUTTAL_DRAFT_rich.md`；`per_reviewer_thread` 输出 `Reviewer_<ID>_response.md` |
| `max followup rounds` | `3` | 每个 reviewer 的 follow-up 回合上限 |

**三道安全门（任一失败则不定稿）：**
- **出处可追** — 每条声明追溯到论文 / 审稿意见 / 用户确认结果，禁止编造；
- **承诺受控** — 每个承诺必须经用户批准，禁止虚诺；
- **完整覆盖** — 每条审稿关切均入账追踪，禁止漏答。

---

<a id="workflow-5"></a>

## 工作流 5：跨会重投（Resubmit Pipeline）

将打磨好的论文从会议 A 移植到 B，带**不可覆盖的硬约束**（不加新实验 · 不改 bib · 不改框架 · 永不覆盖旧投稿）——物理隔离 + 5 层匿名检查 + `--soft-only` 审计 + 白名单微编辑 + `/kill-argument` 对抗门。

→ **完整流程与约束：** [docs/RESUBMIT_AND_TALK_CN.md](RESUBMIT_AND_TALK_CN.md)

<a id="workflow-6"></a>

## 工作流 6：会议演讲（Conference Talk Pipeline）

`/paper-talk` 将录用论文转化为报告：提纲 → `/paper-slides`（Beamer PDF + 可编辑 PPTX + 讲稿 + Q&A）→ `/slides-polish`（逐页 Codex 视觉审）→ 可选 `assurance: conference-ready` 审计门。

→ **完整流程：** [docs/RESUBMIT_AND_TALK_CN.md](RESUBMIT_AND_TALK_CN.md)

---

<a id="workflow-7"></a>

## 工作流 7：证明编排器（Proof Orchestrator）

> **"这个证明要花一周、用三个工具。让每次尝试、每次审计、每次升级都留在案卷上。"**

面向多天定理攻坚的独立理论轨道（`/proof-orchestrator`，区别于单步写证明的 `/proof-writer`，需要形式化验证时可选配合 `/lean-formalize`）：

1. **冻结目标** — 精确的定理、假设、量词与允许引用的来源；新开或接续旧 run
2. **维护本地证据** — `task.md` / `materials.md` / 稳定来源快照
3. **本地攻坚** — 完整证明、反证、反例或诊断；卡住时隔离最小硬 obligation
4. **正确性审计** — 标注 已证 / 引用 / 猜想 / 修补 / 无支撑
5. **表达润色** — 七行记号记分卡 + 自顶向下无环推导结构门
6. **GPT Pro 交接包** — `browser-prompt.md`、`source-manifest.md`、`handoff.md`
7. **回贴复审** — 只做格式修复，再走完整正确性审计与两道表达门 → `final.md`

```text
┌─────────────────────────────────────────────────────────────────┐
│              Workflow 7: Proof Orchestrator                     │
│                                                                 │
│   定理到达（新开 run，或接续旧 run）                              │
│         │                                                       │
│         ▼                                                       │
│   ┌──────────┐     ┌──────────┐     ┌──────────┐               │
│   │ 冻结目标 │────▶│ 本地证明 │────▶│ 正确性   │               │
│   │ + 本地   │     │ 攻坚     │     │ 审计     │               │
│   │ 证据     │     │          │     │          │               │
│   └──────────┘     └──────────┘     └──────────┘               │
│                         │                │                      │
│                  LOCAL_BLOCKED     ┌──────────┐                │
│                         │          │ 记号门 + │                │
│                         │          │ 结构门   │──▶ final.md    │
│                         │          └──────────┘                │
│                         ▼                                       │
│   ┌───────────────────────────────────────────┐                │
│   │ GPT Pro 交接包                            │                │
│   │ browser-prompt.md · source-manifest.md ·  │                │
│   │ handoff.md —— 浏览器由你来开              │                │
│   └───────────────────────────────────────────┘                │
│                         │                                       │
│                         ▼                                       │
│   gpt-pro-output.md → 格式修复 → 复审 → 两道门 → final.md      │
│                                                                 │
│   可选：DeepSeek 对抗审 via llm-chat MCP → run 内 provisional   │
│   可选：/lean-formalize 形式化 Lean obligation                  │
│                                                                 │
│   状态：prompts/<run-id>/ —— 已完成 run 只增不改；               │
│   新 run 仅复用审计通过的 claim                                  │
└─────────────────────────────────────────────────────────────────┘
```

- **设计独立：** W1–W6 均不会自动调用 `/proof-orchestrator`；W3 的投稿证明门禁仍由 `/proof-checker` 负责。
- **跨 run 接续：** 指向旧 run 的 `next.md` / `redo.md`，只复用经审计通过的 claim 并开启新目录。

---

<a id="research-wiki"></a>

## Research Wiki — 持久化研究记忆

> **"不要每次重新推导，让知识复合增长。"** —— 灵感来自 [Karpathy 的 LLM Wiki](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f)

执行一次 `/research-wiki init` 即可在项目中创建 `research-wiki/`（纯 Python 标准库、零依赖；所有 hook 均有 `if research-wiki/ 存在` 守卫，未启用零影响）。

**自动触发 hooks：**

| 时机 | 发生了什么 | Wiki 操作 |
|------|-----------|-----------|
| `/research-lit` 找到论文 | 自动入库 | 创建 `papers/<slug>.md`、加关系边、重建 `query_pack.md` |
| `/idea-creator` 运行 | 先读 Wiki | 调出失败/混合尝试的**条件与重试规则**、gap 种子及用户品味 |
| `/idea-creator` 完成 | 全部写回 | 推荐 / mixed / negative 想法均写入 `ideas/<id>.md` |
| `/result-to-claim`（独立调用） | 实验挂边 | 创建实验页并添加 `supports`/`invalidates` 边（claim 证明状态仍由 `/proof-checker` 管理）；在 `/research-pipeline` 内部，Direction Check 跳过 Wiki 写入，转向时由父流程写回 `## Conditional Evidence` |
| 3+ idea 失败 | 提示重思 | 建议带条件教训重新运行 `/idea-creator` |

**四种实体与有向边（`graph/edges.jsonl`）：** 📄 论文（`paper:`）、💡 想法（`idea:`，状态含 `proposed` / `mixed` / `negative` / `positive`）、🧪 实验（`exp:`）、📋 声明（`claim:`）。

**Conditional Evidence 与个人科研品味（Research Taste）：**
- **`## Conditional Evidence`（6 字段）：** *预测 · 条件 · 观察 · 解释 · 重试条件 · 证据*。有正有负的尝试不再被粗暴塞进黑名单。
- **个人科研品味：** 区分*显式表达的偏好*（直接记录）与*推断出的候选偏好*（待你确认）。品味只影响选题排序、简洁度与探索风险——**负结果事实与证明标准始终独立**。
- **`query_pack.md` 预算保护：** 为 `negative` 想法与未解 Gap 预留专属字符预算，避免长背景截断失败教训（个人科研品味保存在 research brief 中）。

**螺旋上升示例：**
```text
第 1 轮：读 15 篇论文 → idea A → 实验 negative → 记住“batch>32 OOM，仅开梯度检查点后可重试”
第 2 轮：读 Wiki → idea D 避开陷阱 → mixed → 记住“小模型有效，大模型退化”
第 3 轮：结合 D 的生效条件 + 更简方案 → idea F → supported
```

**常用子命令：**
```text
/research-wiki init                                # 初始化
/research-wiki ingest "论文标题" — arxiv: xxx       # 手动入库
/research-wiki query "主题"                        # 重建 query_pack.md
/research-wiki update idea:001 — outcome: mixed    # 原地更新（保留手工笔记）
/research-wiki lint                                # 健康检查
/research-wiki stats                               # 统计概览
```

---

<a id="workflow-m"></a>

## 工作流 M：元优化与显式落地（Meta-Optimize → Meta-Apply）

> **"分析我的使用模式，暂存候选改进，只在我显式批准后落地。"**

灵感来自 [Meta-Harness](https://arxiv.org/abs/2603.28052)（Lee et al., 2026）。严格分离只读提案者（`/meta-optimize`）与特权落地门禁（`/meta-apply`，仅显式点名调用）。

**一次性设置（普通终端）：**
```bash
mkdir -p .claude .aris/meta tools/meta_opt
# 仅在不存在时复制 settings.json；已有配置请手动合并 `hooks` 字段，避免覆盖
[ -e .claude/settings.json ] || cp Auto-claude-code-research-in-sleep/templates/claude-hooks/meta_logging.json .claude/settings.json
cp -n Auto-claude-code-research-in-sleep/tools/meta_opt/*.sh tools/meta_opt/ || true
chmod +x tools/meta_opt/*.sh
claude   # hooks 立即生效
```

**使用（累积 5 次以上运行后）：**
```text
> /meta-optimize                        # 分析当前项目，生成并暂存候选补丁
> /meta-optimize "auto-review-loop"     # 聚焦单个技能
> /meta-optimize --global               # 分析跨项目趋势
> /meta-apply 1                         # 人工显式调用：重新审查实际 diff 后应用 #1
```

```text
┌─────────────────────────────────────────────────────────────────┐
│             工作流 M：Meta-Optimize → Meta-Apply                 │
│                                                                  │
│   正常 ARIS 使用（W1–W4）                                        │
│         │ （hooks 被动记录事件）                                   │
│         ▼                                                        │
│   .aris/meta/events.jsonl （同步写入 ~/.aris/meta/events.jsonl） │
│         │                                                        │
│         ▼                                                        │
│   /meta-optimize（只读提案）                                      │
│   ┌──────────┐     ┌──────────┐     ┌──────────┐               │
│   │ 分析模式  │────▶│ 暂存最小  │────▶│ 独立审阅  │               │
│   │          │     │ 补丁      │     │ 评估风险  │               │
│   └──────────┘     └──────────┘     └──────────┘               │
│                                          │                       │
│                                          ▼                       │
│                                    人工显式调用：                 │
│                                    /meta-apply <id>              │
│                                    （重审实际 diff 后落地）        │
└─────────────────────────────────────────────────────────────────┘
```

**优化对象：** 技能 prompt、默认参数（`difficulty`、`MAX_ROUNDS`、`threshold`）、收敛规则与错误处理恢复模式；不触碰论文、代码、实验等研究产物。

---

<a id="effort-and-assurance"></a>

## Effort 档位、Assurance 门禁与 Oracle Pro

### Effort Levels

每个 skill 均支持 `— effort: lite | balanced | max | beast`，按 ~0.4× 到 ~5–8× 调节广度与深度（默认 `balanced`）。任何档位都**不变**：审稿推理档位下限（常规 `xhigh`、深度审计 `ultra`）、DBLP/CrossRef 引用核查、审稿独立性与实验诚实度。完整规范 → [`effort-contract.md`](../skills/shared-references/effort-contract.md)。

### Assurance Gate

与 effort 正交（显式 `— assurance:` 始终优先）：
- `lite` / `balanced` ⇒ `draft`（审计非阻塞，产出已审草稿）。
- `max` / `beast` ⇒ `submission`（Phase 6 汇总校验**四项**强制独立线程审计：`/proof-checker`、`/paper-claim-audit`、`/citation-audit` 及 Phase 5.6 产出的 `/kill-argument`，允许有依据的 `NOT_APPLICABLE`）。
- **重要（`tools/verify_paper_audits.sh`）：** 校验器退出码 `0` 仍可能是 `provisional`（如同家族审阅或旧格式产物）；标 `Submission-ready: yes` 必须同时满足 `assurance: submission`、校验通过、**`overall_assurance=accepted`** 且其余适用门控通过。投稿前 `integrity-forensics` 在 Claude 主线投稿模式默认开启，在 Codex 原生版按需开启。
- 逃生口：`— effort: beast, assurance: draft`。完整规范 → [`assurance-contract.md`](../skills/shared-references/assurance-contract.md)。

<a id="oracle-pro"></a>

### 可选：Oracle Pro（`— reviewer: oracle-pro`）

给任意支持审稿路由的 skill（`/proof-checker`、`/research-review`、`/experiment-audit`、`/rebuttal`…）追加 `— reviewer: oracle-pro`，可将审稿路由至 [Oracle](https://github.com/steipete/oracle) 上的 **GPT-5.5 Pro**。默认保持 Codex `xhigh`；未安装 Oracle 时自动降级并告警。配置与示例 → [`reviewer-routing.md`](../skills/shared-references/reviewer-routing.md)。
