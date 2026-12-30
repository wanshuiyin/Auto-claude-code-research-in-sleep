# ARIS 快速配置指南

> 从零开始，手把手完成 ARIS 的全部配置。完成后你就可以使用 ARIS 的完整研究工作流。
>
> 本指南面向 **macOS 本地 + 远程 Linux GPU 服务器** 环境，使用 **Claude Code 作为执行者、Codex MCP（GPT）作为审稿人** 的推荐配置。
>
> [English](SETUP_GUIDE.md) | 中文版

---

## 第一步：安装必要工具

### 1.1 Claude Code

Claude Code 是 Anthropic 的 CLI 工具，ARIS 的所有 skill 都在它上面运行。安装方式见 [Claude Code 官方文档](https://docs.anthropic.com/en/docs/claude-code)。

```bash
claude --version   # 验证安装
```

### 1.2 Codex CLI + MCP 注册

Codex CLI 是 OpenAI 的 CLI 工具，ARIS 通过它调用 GPT 作为跨模型审稿人。安装方式见 [Codex CLI 官方文档](https://developers.openai.com/codex)。

安装完成后，先做一次性 ChatGPT 登录（浏览器流程）：

```bash
codex --version   # 验证安装
codex login       # 一次性 ChatGPT 登录（已登录可跳过）
```

让 Claude Code 能调用 Codex 的 MCP 注册在 [Step 3.1](#31-安装-skills) 的最后一步——它需要 ARIS 的 clone，这时还没有。

> **⚠️ 重要提示**：注册或修改任何 MCP server 后，**必须重启 Claude Code** 才能生效。MCP 配置在启动时加载。如需为其他模型组合注册额外的 MCP server，请参见 [3.2 注册 MCP 服务（可选）](#32-注册-mcp-服务可选)。

### 1.3 LaTeX 环境（可选）

工作流 3（论文写作）需要 LaTeX 和 PDF 工具。在 macOS 上可用 Homebrew 安装。

```bash
# macOS
brew install --cask mactex    # 或: brew install basictex
brew install poppler          # 提供 pdfinfo 与 pdffonts

# Ubuntu/Debian
sudo apt install texlive-full latexmk poppler-utils

# 验证
latexmk --version && pdfinfo -v
```
> **Windows（PowerShell）：** 先安装 [MiKTeX Basic Installer](https://miktex.org/howto/install-miktex) 或 [Windows 版 TeX Live](https://tug.org/texlive/windows.html)，再单独安装 [Windows 版 Poppler](https://github.com/oschwartz10612/poppler-windows/releases)。将包含 `pdfinfo.exe` 的目录加入 `PATH`，重新打开 PowerShell，然后验证：
> ```powershell
> latexmk --version
> pdfinfo -v
> ```
> 如果命令找不到，请刷新 TeX 发行版的包/路径设置，并确认包含 `pdfinfo.exe` 的 Poppler 目录已加入 `PATH`。
> 如果只用工作流 1 和 2（找 idea + 自动 review），不需要安装 LaTeX 环境。

#### 在 Windows 上使用工作流 3（PowerShell）

按照 [Windows 前置条件](README_CN.md#prerequisites)安装工具，重新打开 PowerShell。在克隆的 ARIS 仓库根目录下，把 `$project` 改为已有的论文项目目录，检查工具并预览在项目内安装 `paper-writing` 及其依赖的计划。

```powershell
$project = 'C:\path\to\your-paper-project'
Get-Command pdflatex, latexmk, bibtex, pdfinfo, pdftotext, pdffonts
latexmk --version
.\tools\install_aris.ps1 -ProjectPath $project -Platform claude -Skills paper-writing -DryRun
```

`-DryRun` 只预览安装计划。确认能找到全部六个工具后，如需安装技能，去掉 `-DryRun` 再运行最后一条命令。安装器需要有权限创建 `aris-fanout-leaf.md` 符号链接。

配置好审稿人后，把研究叙事保存到项目根目录的 `NARRATIVE_REPORT.md`。依次运行 `Set-Location -LiteralPath $project` 和 `claude`，再在 **Claude Code 提示符**下输入 `/paper-writing "NARRATIVE_REPORT.md"`，开始论文写作。

编译完成后，在项目根目录用 PowerShell 检查页数、字体和第一页的文本。

```powershell
pdfinfo .\paper\main.pdf
pdffonts .\paper\main.pdf
pdftotext -f 1 -l 1 .\paper\main.pdf -
```

## 第二步：创建研究项目

```bash
mkdir ~/your-paper-project
cd ~/your-paper-project
git init
touch CLAUDE.md
```

- `git init` — 部分技能需要 git 来定位项目根目录
- `CLAUDE.md` — Claude Code 的项目配置文件，安装脚本会向其中写入 ARIS 信息

## 第三步：安装 Skills 和配置 MCP

### 3.1 安装 Skills

通过符号链接将 ARIS skill 安装到项目中（推荐的项目级安装方式）：

```bash
# 1. 克隆 ARIS 一次到稳定位置，~/aris_repo 是本地目录名，可自定义
git clone https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep.git ~/aris_repo

# 2. 在每个使用 ARIS 的项目中安装（通过符号链接）：
cd ~/your-paper-project
bash ~/aris_repo/tools/install_aris.sh

# 只装需要的 skill（选择性安装）：
bash ~/aris_repo/tools/install_aris.sh --profile core                 # 38 项核心科研技能（随时可切回 all 85 项）
bash ~/aris_repo/tools/install_aris.sh --list-groups                  # 查看 10 个功能分组
bash ~/aris_repo/tools/install_aris.sh --groups paper-core,lit-search # 按组安装
bash ~/aris_repo/tools/install_aris.sh --skills paper-writing         # 按 skill 安装（依赖自动带上）
bash ~/aris_repo/tools/install_aris.sh --exclude patent-pipeline      # 反选（记入 declined，更新时不再问）
# 全新安装时不带任何选择参数（且在终端里跑）会进入全屏勾选菜单（空格勾选，组行整组切换）

# Windows（PowerShell，无需 WSL；创建扁平 junction）：
.\tools\install_aris.ps1 C:\path\to\your-paper-project -Platform claude
.\tools\install_aris.ps1 C:\path\to\your-codex-project -Platform codex

# 其他常用：
bash ~/aris_repo/tools/install_aris.sh --dry-run        # 预览安装计划，不实际执行
bash ~/aris_repo/tools/install_aris.sh --uninstall      # 按安装清单卸载，不影响其他文件

# 3. 在 Claude Code 里注册 ARIS 的 Codex MCP server（一次，全局）：
claude mcp remove codex -s user 2>/dev/null   # 有旧的 `codex mcp-server` 注册就先删掉
claude mcp add codex -s user -- python3 "$HOME/aris_repo/mcp-servers/codex-exec/server.py"
```

- `codex`（add 后面）— 注册名称。ARIS 的 skill 硬编码了这个名字，**不要改**
- `-s user` — 全局生效，所有项目都能用
- `python3 .../mcp-servers/codex-exec/server.py` — ARIS 自带的 Codex MCP server，底下跑的是 `codex exec`，写你 clone 的绝对路径。codex-cli 0.154 删掉了内置的 `codex mcp-server`；桥接在 0.153.4 和 0.154.0 上验证过（需要 `codex exec resume`），这两个版本都直接注册它

注册后重启 Claude Code，然后验证：

```bash
claude mcp list | grep codex
# 应显示: codex: python3 .../codex-exec/server.py - ✓ Connected
```

脚本会显示安装计划并要求确认（输入 `y`），详见 [`install_aris.sh`](tools/install_aris.sh)：

```
.claude/skills/<skill>        ← 每个 skill 一个符号链接 → ~/aris_repo/skills/<skill>
.aris/installed-skills.txt    ← 安装清单（追踪 ARIS 创建的每条 skill symlink）
.aris/tools                   ← → ~/aris_repo/tools/（工具脚本）
CLAUDE.md                     ← 更新 ARIS 配置区块
```

符号链接直接引用 ARIS 仓库源文件，不复制内容。更新时分两种情况：

```bash
# 情况一：上游修改了已有技能的内容
# 符号链接自动生效，只需拉取最新代码
cd ~/aris_repo && git pull

# 情况二：上游新增或删除了技能目录
# 需要先拉取最新代码，再重新运行安装脚本
cd ~/aris_repo && git pull
cd ~/your-paper-project
bash ~/aris_repo/tools/install_aris.sh
```

### 3.2 注册 MCP 服务（可选）

根据你选择的模型组合，除了 Step 1.2 中已注册的默认 `codex` MCP 外，你可能还需要注册额外的 MCP 服务。ARIS 提供了以下 MCP 服务：

| MCP 服务 | 注册到 | 适用场景 | 注册方式 |
|---|---|---|---|
| `codex` | Claude Code | 默认配置（Claude + GPT 审稿） | `claude mcp add codex -s user -- python3 "$HOME/aris_repo/mcp-servers/codex-exec/server.py"`（Step 3.1 已完成） |
| `claude-review` | Codex CLI | 使用 Codex 作为执行者、Claude 作为审稿人 | `codex mcp add claude-review -- python3 /path/to/aris_repo/mcp-servers/claude-review/server.py`（详见 [`mcp-servers/claude-review/README.md`](mcp-servers/claude-review/README.md)） |
| `gemini-review` | Codex CLI | 使用 Codex 作为执行者、Gemini 作为审稿人（旧 `— reviewer: agy`） | `codex mcp add gemini-review --env GEMINI_REVIEW_BACKEND=api -- python3 /path/to/aris_repo/mcp-servers/gemini-review/server.py`（详见 [`mcp-servers/gemini-review/README.md`](mcp-servers/gemini-review/README.md)） |
| `antigravity-exec` | Claude Code / Codex | 可选 Antigravity CLI 审稿人（`— reviewer: antigravity`） | 详见 [`mcp-servers/antigravity-exec/README.md`](mcp-servers/antigravity-exec/README.md) 与 [`reviewer-backends.md`](skills/shared-references/reviewer-backends.md) |
| `grok-exec` | Claude Code / Codex | 可选 Grok CLI 审稿人（`— reviewer: grok`，默认 `grok-4.7` + `xhigh`） | 详见 [`mcp-servers/grok-exec/README.md`](mcp-servers/grok-exec/README.md) |
| `cursor-exec` | Claude Code / Codex | 独立 Cursor CLI 桥接（私有只读策略，非 `— reviewer:` 值） | 详见 [`mcp-servers/cursor-exec/README.md`](mcp-servers/cursor-exec/README.md) |
| `model-worker` | Codex / Claude Code | 可选文件写作作者 MCP（`worker` / `worker_reply`） | 详见 [`mcp-servers/model-worker/README.md`](mcp-servers/model-worker/README.md) |
| `llm-chat` | Claude Code | 任意 OpenAI 兼容 API（含经 `auto-review-loop-llm` 的 MiniMax） | `claude mcp add llm-chat -s user -- python3 /path/to/aris_repo/mcp-servers/llm-chat/server.py`（详见 [`docs/LLM_API_MIX_MATCH_GUIDE.md`](docs/LLM_API_MIX_MATCH_GUIDE.md)） |
| `minimax-chat` | Claude Code | MiniMax 审稿人（旧独立 MCP；`auto-review-loop-minimax` 已并入 `auto-review-loop-llm`） | 详见 [`docs/MINIMAX_MCP_GUIDE.md`](docs/MINIMAX_MCP_GUIDE.md) |
| `manual-review` | Claude Code | 人工手动审稿 | `claude mcp add manual-review -s user -- python3 /path/to/aris_repo/mcp-servers/manual-review/server.py` |
| `feishu-bridge` | —（独立 HTTP 服务） | 飞书通知集成 | 详见 [`mcp-servers/feishu-bridge/`](mcp-servers/feishu-bridge/) |
| `codex-image2` | Claude Code | 增强的图片生成桥接 | 详见 [`mcp-servers/codex-image2/`](mcp-servers/codex-image2/) |

> **⚠️ 重要提示**：注册或修改任何 MCP 服务后，**必须重启 Claude Code** 才能生效。MCP 配置在启动时加载。正确顺序：注册所需 MCP 服务 → 重启 Claude Code → 开始使用 ARIS 工作流。

## 第四步：配置 GPU 服务器

如果你的实验需要跑在远程 GPU 服务器上，需要两步：SSH 免密登录 + 写入服务器信息。

### 4.1 配置 SSH 免密登录

确保本地有 SSH 密钥，没有的话先生成：

```bash
ls ~/.ssh/id_*.pub
# 有输出 → 已有密钥，跳过下一条命令
# No such file → 执行：

ssh-keygen -t ed25519   # 一路回车即可
```

将公钥复制到服务器：

```bash
# 需要输入一次服务器密码
ssh-copy-id username@your-server-ip
```

验证免密登录（不应再要求输入密码）：

```bash
ssh username@your-server-ip "echo ok"
```

### 4.2 写入服务器信息

在项目的 `CLAUDE.md` 末尾添加以下内容，根据你的实际情况替换：

```markdown
## Remote Server

- gpu: remote
- SSH: `ssh username@your-server-ip` (key-based auth, no password)
- GPU: 8x RTX 4090 (24GB)
- Conda env: `YOUR_ENV` (Python 3.x + PyTorch x.x.x)
- Activate: `eval "$(/path/to/miniconda3/bin/conda shell.bash hook)" && conda activate YOUR_ENV`
- Code directory: `/home/user/experiments/`
- Use `tmux` for background jobs: `tmux new -d -s exp0 'bash -c "..."'`
```

也可以使用 `screen`：`screen -dmS exp0 bash -c '...'`（ARIS README 默认使用 `screen`）。

验证远程环境（在本地 Mac 上运行，替换为你的实际值）：

```bash
ssh username@your-server-ip 'eval "$(/path/to/miniconda3/bin/conda shell.bash hook)" && conda activate YOUR_ENV && python --version && python -c "import torch; print(torch.__version__, torch.cuda.device_count())"'
```

应输出 Python 版本、PyTorch 版本和 GPU 数量。

## 第五步：初始化 Research Wiki

Research Wiki 是 ARIS 的核心知识库，自动积累你整个研究过程中读过的论文、产生的想法、跑过的实验。其他 skill 会自动往里写入内容，你不需要手动维护。

> **⚠️ 如果你在 3.2 注册 MCP 后还没有重启 Claude Code，请现在重启**——MCP 服务在启动时加载，不重启将无法使用。

在研究项目目录下打开 Claude Code，输入：

```
/research-wiki init
```

它会创建 `research-wiki/` 目录，详见 [`research_wiki.py`](tools/research_wiki.py)：

```
research-wiki/
  index.md               ← 分类索引（自动生成）
  log.md                 ← 时间线日志
  gap_map.md             ← 领域空白地图
  query_pack.md          ← 压缩摘要（供 /idea-creator 使用）
  papers/                ← /alphaxiv、/arxiv 等自动写入
  ideas/                 ← /idea-creator 自动写入
  experiments/           ← /result-to-claim 自动写入
  claims/                ← 科学声明
  graph/                 ← 关系图谱（edges.jsonl）
```

## 第六步：验证

重启 Claude Code，在研究项目目录下测试。

**在终端中验证 MCP 服务是否已连接：**

```bash
claude mcp list          # 所有 Claude Code MCP 服务应显示 ✓ Connected
codex mcp list           # Codex CLI MCP 服务（如适用）
```

**在 Claude Code 中：**

**1. 测试 MCP 连通性** — 在 Claude Code 中输入：

```
用 codex MCP 问一下 GPT：1+1 等于几
```

收到 GPT 的回答说明跨模型通信正常。

**2. 测试技能识别** — 在 Claude Code 中输入：

```
/alphaxiv https://arxiv.org/abs/1706.03762
```

正常调用说明技能安装成功。该技能还会自动将论文写入 Research Wiki，你可以在 `research-wiki/papers/` 下查看。

---

全部完成后，你的研究项目结构如下：

```
~/your-paper-project/
  CLAUDE.md               ← ARIS 配置 + GPU 服务器信息
  .claude/skills/          ← 技能符号链接
  .aris/
    installed-skills.txt   ← 安装清单
    tools/                 ← → ARIS 仓库 tools/
  research-wiki/           ← 知识库（自动积累）
  .git/                    ← git 仓库
```

接下来就可以开始使用 ARIS 的研究工作流了：

```
claude
> /idea-discovery "你的研究方向"              # 工作流 1 — 方向要具体！不要 "NLP"，要 "离散扩散语言模型的 factorized gap"
> /experiment-bridge                         # 工作流 1.5 — 有计划了？实现 + 部署 + 收结果
> /auto-review-loop "你的论文主题或范围"         # 工作流 2：审稿 → 修复 → 再审，一夜完成
> /paper-writing "NARRATIVE_REPORT.md"       # 工作流 3：研究叙事 → 精修 PDF
> /rebuttal "paper/ + reviews" — venue: ICML  # 工作流 4：解析 review → 起草 rebuttal → follow-up
> /resubmit-pipeline "paper/" — venue: NeurIPS  # 工作流 5：移植到新 venue（纯文本，不跑新实验）
> /paper-talk "paper/" — venue: ICLR            # 工作流 6：论文 → Beamer + PPTX + 讲稿 + 评审审计
> /research-pipeline "你的研究方向"            # 全流程：W1 → 1.5 → 2 → handoff；默认到 NARRATIVE_REPORT.md 停。加 `— auto_write: true, venue: ICLR` 才连 W3 写论文
```

---

<a id="advanced-install"></a>

## 进阶安装、更新与排障

### 插件安装（Claude Code 与 Codex CLI）

- **Claude Code 插件：** `claude plugin marketplace add wanshuiyin/Auto-claude-code-research-in-sleep` → `claude plugin install aris@aris` → 跑一次 **`/aris:setup`**（注册插件自带的 Codex 审稿桥接并指向 helper 目录）→ 重启 Claude Code。输入时带前缀（`/aris:idea-discovery`、`/aris:paper-writing`）；更新：`claude plugin update aris@aris`。
- **Codex CLI 插件：** `codex plugin marketplace add wanshuiyin/Auto-claude-code-research-in-sleep` → `codex plugin add aris@aris` → 一次性写入 helper 指针：`mkdir -p ~/.aris && printf '%s\n' ~/.codex/plugins/cache/aris/aris/local > ~/.aris/repo`（以 `codex plugin list` 显示路径为准）。
- **Codex 插件装好却找不到技能？** 运行 `codex plugin list` 检查 `.codex-plugin/plugin.json` 是否包含 `"skills": "./skills/skills-codex/"`，并用 `codex debug prompt-input | grep -o 'aris:research-review'` 验证可见性。如无输出，先改用 `install_aris_codex.sh` 并在 [#523](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep/issues/523) 补充系统、CLI 版本、marketplace 来源与 `skills` 字段。

### 项目级复制安装、全局安装与卸载

```bash
# 项目级 copy（不用 symlink，适合为单项目定制 skill）：
mkdir -p ~/your-project/.claude/skills
bash ~/aris_repo/tools/smart_update.sh --project ~/your-project --apply

# 全局 copy（注意避免与其他全局 skill 包重名冲突）：
mkdir -p ~/.claude/skills
bash ~/aris_repo/tools/smart_update.sh                   # 先 dry-run 预览，并备份自行编辑过的 SKILL.md
bash ~/aris_repo/tools/smart_update.sh --apply --add-new   # 保留定制子文件/软链接及命中个人模式的 SKILL.md；未命中的纯文本修改可能被覆盖
# 更新时上游新增 skill 会在 TTY 逐项确认；非交互可传 --add-new 或 --skip-new。

# Codex 全局 copy 更新（不要用于 install_aris_codex.sh 管理的 symlink 项目）：
mkdir -p ~/.codex/skills
bash ~/aris_repo/tools/smart_update_codex.sh --local ~/.codex/skills
bash ~/aris_repo/tools/smart_update_codex.sh --local ~/.codex/skills --apply   # 可按需加 --add-new / --skip-new

# 卸载：
# - symlink 受管项目：bash ~/aris_repo/tools/install_aris.sh ~/your-project --uninstall
# - copy 安装：先备份你改过的同名 skill，再仅删除确认要移除的 ARIS skill 目录（勿对混有个人定制的全局目录盲目 `rm -rf`）。
```

### 历史版本迁移

- **codex-cli 0.154+（2026-09-11 之前安装）：** `codex-cli 0.154` 删掉了 `codex mcp-server`。先在 ARIS 仓库 `git pull`，再执行 `claude mcp remove codex -s user && claude mcp add codex -s user -- python3 "$HOME/aris_repo/mcp-servers/codex-exec/server.py"` 并重启 Claude Code。
- **旧嵌套目录布局（2026-04-20 之前安装）：** 将 `.claude/skills/aris/` 迁移到 Claude Code 可自动发现的扁平布局：
  ```bash
  bash ~/aris_repo/tools/install_aris.sh ~/your-project --from-old
  # Copy 旧安装请显式选择策略：
  bash ~/aris_repo/tools/install_aris.sh ~/your-project --from-old --migrate-copy keep-user
  bash ~/aris_repo/tools/install_aris.sh ~/your-project --from-old --migrate-copy prefer-upstream
  ```
- **已冻结的 Codex partial overlays：** 旧 Claude/Gemini partial overlays 已冻结，请按[安全迁移说明](skills/skills-codex/README_CN.md#迁移已冻结的-partial-overlay)切换至完整 `skills/skills-codex/` 包。历史指南：[Claude](docs/CODEX_CLAUDE_REVIEW_GUIDE_CN.md)、[Gemini](docs/CODEX_GEMINI_REVIEW_GUIDE_CN.md)。

<a id="codex-and-sandbox"></a>

### Codex 配置、可选代码审查插件与 Sandbox `strictMode`

- **在 `~/.codex/config.toml` 钉住模型：** ARIS skill 在每次 fresh call 中显式钉住 `model: gpt-6-astra` 与分档 effort；仍建议在 `~/.codex/config.toml` 写 `model = "gpt-6-astra"` 覆盖未钉住的调用（`ultra`/`max` 需 codex-cli ≥ 0.144.1 并重启）。同家族审阅仍为 `provisional`，其他路由须核对实际模型身份并完成指定范围审阅。
- **可选 `codex-plugin-cc`（代码审查与自动调试救援）：**
  ```bash
  /plugin marketplace add openai/codex-plugin-cc
  /plugin install codex@openai-codex
  /reload-plugins
  /codex:setup
  ```
  提供 `/codex:review`（W1.5 代码审查）、`/codex:adversarial-review`（边界测试）和 `/codex:rescue`（连续失败 2 次后独立诊断根因）。核心跨模型审稿仍使用 Codex MCP。
- **Sandbox `strictMode`：** 控制 tool call 传入的 override 是否能弱化配置中的 sandbox 策略：
  ```json
  {
    "sandbox": {
      "enabled": true,
      "strictMode": true
    }
  }
  ```
  开启后忽略 `dangerouslyDisableSandbox`、`namespaceRestrictions`、`isolateNetwork`、`filesystemMode` 和 `allowedMounts` override（默认关闭以保持兼容）。可运行 `aris doctor` 查看当前状态，不替代宿主机权限与网络策略。

<a id="optional-search-sources"></a>

### 可选文献与网页搜索源

- **DeepXiv**（渐进式论文检索）：`pip install deepxiv-sdk`，使用 [`/deepxiv`](skills/deepxiv/SKILL.md) 或 `/research-lit "方向" — sources: all, deepxiv`。
- **Exa**（AI 智能网页搜索）：`pip install exa-py && export EXA_API_KEY=...`，使用 [`/exa-search`](skills/exa-search/SKILL.md) 或 `— sources: all, exa`。
- **Keenable**（免 key 网页搜索 / URL 转 Markdown）：可选 `export KEENABLE_API_KEY=...` 提升限额，使用 [`/keenable-search`](skills/keenable-search/SKILL.md)。
- **WebRouter**（免 key 回退搜索与 PDF 转 Markdown）：见 [`/webrouter-search`](skills/webrouter-search/SKILL.md) 配置独立 Python 3.11+ 环境。
- **Firecrawl**（整页 Markdown 搜索与抓取）：`export FIRECRAWL_API_KEY=...`，使用 [`/firecrawl-search`](skills/firecrawl-search/SKILL.md)。

**现成输入模板：** [`templates/`](templates/) — [研究简报](templates/RESEARCH_BRIEF_TEMPLATE.md)（W1）、[实验计划](templates/EXPERIMENT_PLAN_TEMPLATE.md)（W1.5）、[研究叙事](templates/NARRATIVE_REPORT_TEMPLATE.md)（W3）、[论文大纲](templates/PAPER_PLAN_TEMPLATE.md)（W3）。
