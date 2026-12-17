---
name: aris-setup
description: 一次性配置 ARIS（MCode 版）：定位插件目录、写入 ~/.aris/repo 指针、校验 helper 脚本与审稿人 MCP，并把 GPU/远程服务器信息写入项目 AGENTS.md。任何 ARIS skill 报「helper not found」「reviewer unavailable」或首次在项目中使用 ARIS 时运行。
---

# aris-setup

把 aris-research 插件接到当前项目。只做下面这些事，逐项报告结果，不要额外改动项目文件。

## 1. 定位插件目录

调用 `aris-env` MCP 的 `aris_plugin_root` 工具，拿到插件根目录（含 `tools/`、`skills/`、`mcp-servers/`）。
如果该工具不可用，停止并告诉用户：`aris-env` MCP 未连接，请在插件管理里确认 aris-research 的 MCP 服务已启用。

## 2. 写入 helper 指针

```bash
mkdir -p ~/.aris
CURRENT=$(cat ~/.aris/repo 2>/dev/null || true)
if [ -n "$CURRENT" ] && [ -d "$CURRENT" ] && [ "$CURRENT" != "<PLUGIN_ROOT>" ]; then
  echo "EXISTING_POINTER=$CURRENT"
else
  printf '%s' "<PLUGIN_ROOT>" > ~/.aris/repo
  echo "POINTER_WRITTEN=<PLUGIN_ROOT>"
fi
```

把 `<PLUGIN_ROOT>` 换成第 1 步的路径。已有指针指向一个仍然存在的**其他** ARIS 目录时，不要覆盖，报告出来让用户决定。

## 3. 校验 helper 与路由

```bash
ROOT=$(cat ~/.aris/repo)
python3 "$ROOT/tools/reviewer_route.py" --project "$PWD" --host claude-code --tier regular
test -f "$ROOT/tools/research_wiki.py" && echo "wiki helper ok"
test -d "$ROOT/skills/figure-spec/scripts" && echo "skill scripts ok"
python3 --version
```

`reviewer_route.py` 必须打印一段 JSON（含 `"transport": "codex-mcp"`）。没有输出就报告具体报错。

## 4. 检查审稿人 MCP

确认当前会话里实际可用的审稿工具，并如实报告：

- `mcp__codex__codex` 缺失 → 需要本机安装 codex CLI 并 `codex login`（`npm install -g @openai/codex`）。
- `mcp__minimax-chat__minimax_chat` 缺失 → 需要 `pip3 install httpx`，并在启动 MiniMax Code 前 `export MINIMAX_API_KEY=...`。
- `mcp__manual_review__review` → 零依赖，人工审稿，始终可用。

不要在这里索取或打印任何密钥。不要因为某个后端缺失就自动改用另一个后端——把可用性告诉用户，由用户或 workflow 显式选择。

## 5. 项目上下文（可选，需用户确认）

如果项目根目录有 `AGENTS.md` 且其中没有 `## Remote Server` 区块，询问用户是否要追加远程 GPU 信息模板；用户同意才写：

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

## 6. 报告

输出一张短表：指针状态、helper 校验、python3 版本、三个审稿后端各自可用性、AGENTS.md 是否已更新、还需要用户做什么。然后建议下一步（例如 `idea-discovery` 或 `research-lit`）。
