#!/usr/bin/env python3
"""Build the `aris-research` MiniMax plugin package from a local ARIS clone.

Deterministic and re-runnable: every run rebuilds /workspace/aris-research from
/workspace/tmp-aris. All adaptation rules are listed explicitly below so the
diff against upstream stays auditable.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import yaml
from PIL import Image

SRC = Path("/workspace/tmp-aris")
OUT = Path("/workspace/aris-research")

PLUGIN_NAME = "aris-research"
PLUGIN_VERSION = "1.0.0"
AUTHOR = "JordanAshley-Wang (fork of wanshuiyin/ARIS, MIT)"

EXCLUDE_SKILL_DIRS = {"skills-codex", "skills-codex-claude-review", "skills-codex-gemini-review"}
EXCLUDE_TOOLS = {
    "install_aris.sh", "install_aris.ps1", "install_aris_codex.sh", "install_aris_copilot.sh",
    "smart_update.sh", "smart_update.ps1", "smart_update_codex.sh", "smart_update_copilot.sh",
    "skill_picker.py",
}
MCP_DIRS = ["codex-exec", "minimax-chat", "manual-review"]

HOST_NOTE = """> **MCode 适配版（aris-research）** — 本 skill 源自 ARIS（MIT），已适配 MiniMax Code。
> 宿主映射：`/<skill>` → 用 skill 工具按插件全名调用（以 skill 列表显示为准，通常为 `aris-research:<skill>`）；
> `CLAUDE.md` → `AGENTS.md`；`mcp__codex__*` / `mcp__minimax-chat__*` / `mcp__manual_review__*` 由本插件自带 MCP 提供；
> `Task` / subagent → MCode 子 Agent；`WebSearch` / `WebFetch` → 内置 web_search / web_fetch；
> 调用 `reviewer_route.py` 时 `--host` 传 `claude-code`（走 Codex MCP 传输）。完整说明见 `../shared-references/mcode-host.md`。
> 首次使用请先运行 `aris-setup`。
"""

# (regex, replacement) — applied in order to SKILL.md bodies and shared-references/*.md.
RULES: list[tuple[str, str]] = [
    # project context file: MCode reads AGENTS.md
    (r"CLAUDE\.md", "AGENTS.md"),
    # optional Feishu notification config lives under ~/.aris in this port
    (r"~/\.claude/feishu\.json", "~/.aris/feishu.json"),
    # installer hints: this port ships no installer; aris-setup does the wiring
    (r"'bash tools/install_aris\.sh' or 'smart_update\.sh'", "aris-setup"),
    (r"bash tools/install_aris\.sh or smart_update\.sh", "aris-setup"),
    (r"'?bash tools/(?:install_aris|smart_update)\.sh'?", "aris-setup"),
    (r"install_aris\.sh or smart_update\.sh", "aris-setup"),
    (r"install_aris\.sh", "aris-setup"),
    (r"smart_update\.sh", "aris-setup"),
    # MCP registration lines inside ```bash blocks -> shell comments
    (r"claude mcp add codex -s user -- python3 \"\$HOME/aris_repo/mcp-servers/codex-exec/server\.py\".*",
     "# 本插件已内置 codex MCP（aris.mcp.json），无需手动注册；若工具未出现，运行 aris-setup 排查。"),
    (r"claude mcp add qzcli -- qzcli-mcp",
     "# MiniMax Code：在 ~/.minimax/mcp.json 的 mcpServers 中添加 qzcli（type stdio, command qzcli-mcp, enabled true）"),
]

# File-scoped rewrites: (relative skill path, regex, replacement)
SCOPED_RULES: list[tuple[str, str, str]] = [
    ("auto-review-loop-llm", r"Add to `~/.claude/settings\.json`:",
     "Add to `~/.minimax/mcp.json`（MCode 本地 MCP 配置）。`llm-chat` server 未随本插件分发，"
     "请从上游仓库获取后指向本地路径；密钥不要写进配置文件，在启动 MCode 前 export "
     "`LLM_API_KEY` / `LLM_BASE_URL` / `LLM_MODEL`："),
    ("auto-review-loop-minimax",
     r"\*\*API Key\*\*: Read from `~/.claude/settings\.json` under `env\.MINIMAX_API_KEY`, or from environment variable\.",
     "**API Key**: 从环境变量 `MINIMAX_API_KEY` 读取（本插件不携带密钥，请在启动 MCode 前 export）。"),
    ("paper-writing", r"in `~/.claude/settings\.json`:",
     "in `~/.claude/settings.json`（仅 Claude Code；MCode 第三方插件暂不支持随包分发 Hook，此段在 MCode 上不适用，请使用 Phase 6.0 的 verifier-as-truth 默认流程）："),
]

# The llm-chat example block carries a literal key field; rewrite it to a key-free MCode shape.
LLM_CHAT_BLOCK = re.compile(r"```json\n\{\n  \"mcpServers\": \{\n    \"llm-chat\": \{.*?\n  \}\n\}\n```", re.S)
LLM_CHAT_NEW = """```json
{
  "mcpServers": {
    "llm-chat": {
      "type": "stdio",
      "command": "python3",
      "args": ["<你的路径>/mcp-servers/llm-chat/server.py"],
      "enabled": true,
      "description": "OpenAI-compatible reviewer (not bundled with this plugin)"
    }
  }
}
```"""


def apply_rules(text: str, rel: str) -> str:
    for pattern, repl in RULES:
        text = re.sub(pattern, repl, text)
    for skill, pattern, repl in SCOPED_RULES:
        if rel.startswith(skill + "/"):
            text = re.sub(pattern, repl, text)
    if rel.startswith("auto-review-loop-llm/"):
        text = LLM_CHAT_BLOCK.sub(LLM_CHAT_NEW, text)
    return text


def transform_skill(path: Path, name: str) -> None:
    text = path.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        raise SystemExit(f"no frontmatter: {path}")
    fm = yaml.safe_load(m.group(1))
    if fm.get("name") != name:
        raise SystemExit(f"frontmatter name mismatch in {path}: {fm.get('name')!r} != {name!r}")
    desc = fm.get("description")
    if not isinstance(desc, str) or not desc.strip():
        raise SystemExit(f"empty description: {path}")
    body = apply_rules(text[m.end():], f"{name}/SKILL.md")
    header = yaml.safe_dump({"name": name, "description": desc}, allow_unicode=True,
                            sort_keys=False, width=10 ** 6, default_flow_style=False)
    path.write_text(f"---\n{header}---\n\n{HOST_NOTE}\n{body.lstrip(chr(10))}", encoding="utf-8")


def build_icon() -> None:
    """Square icon: the pixel-art character from the upstream logo, cropped and upscaled."""
    png = OUT / "icon.png"
    tmp = Path("/tmp/aris_logo.png")
    subprocess.run(["rsvg-convert", "-w", "1920", str(SRC / "docs/aris_logo.svg"), "-o", str(tmp)], check=True)
    img = Image.open(tmp).convert("RGB")
    scale = img.width / 480.0  # SVG viewBox is 480x100
    left, top, size = 10 * scale, 32 * scale, 62 * scale  # square window around the left character
    box = (round(left), round(top), round(left + size), round(top + size))
    icon = img.crop(box).resize((512, 512), Image.NEAREST)
    icon.save(png, format="PNG", optimize=True)
    tmp.unlink(missing_ok=True)


def write_aris_env_server() -> None:
    code = '''#!/usr/bin/env python3
"""aris-env — tiny stdio MCP server that tells ARIS skills where this plugin lives.

It exposes two read-only tools and has no side effects: no file is written, no
network is used, stdlib only. ARIS skills resolve their helper scripts through
`.aris/tools/` -> `tools/` -> `$ARIS_REPO/tools/` -> `~/.aris/repo`; on MiniMax
Code the plugin directory is not exposed to the agent's shell, so `aris-setup`
uses `aris_plugin_root` to write the `~/.aris/repo` pointer once.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, Optional

SERVER_NAME = "aris-env"
SERVER_VERSION = "1.0.0"
PLUGIN_ROOT = Path(__file__).resolve().parent.parent.parent

TOOLS = [
    {
        "name": "aris_plugin_root",
        "description": "Absolute path of the installed aris-research plugin directory (contains tools/, skills/, mcp-servers/).",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "aris_skill_dir",
        "description": "Absolute path of one bundled ARIS skill directory (contains SKILL.md and optional scripts/).",
        "inputSchema": {
            "type": "object",
            "properties": {"name": {"type": "string", "description": "Skill directory name, e.g. figure-spec"}},
            "required": ["name"],
            "additionalProperties": False,
        },
    },
]


def send(message: Dict[str, Any]) -> None:
    payload = json.dumps(message, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    sys.stdout.write(payload + b"\\n")
    sys.stdout.flush()


def read() -> Optional[Dict[str, Any]]:
    line = sys.stdin.readline()
    if not line:
        return None
    try:
        return json.loads(line)
    except json.JSONDecodeError:
        return {}


def result(request_id: Any, payload: Dict[str, Any]) -> Dict[str, Any]:
    return {"jsonrpc": "2.0", "id": request_id, "result": payload}


def text_result(request_id: Any, text: str, is_error: bool = False) -> Dict[str, Any]:
    return result(request_id, {"content": [{"type": "text", "text": text}], "isError": is_error})


def call_tool(request_id: Any, params: Dict[str, Any]) -> Dict[str, Any]:
    name = params.get("name")
    args = params.get("arguments") or {}
    if name == "aris_plugin_root":
        return text_result(request_id, str(PLUGIN_ROOT))
    if name == "aris_skill_dir":
        skill = str(args.get("name", "")).strip()
        target = (PLUGIN_ROOT / "skills" / skill).resolve()
        if not skill or PLUGIN_ROOT not in target.parents or not (target / "SKILL.md").is_file():
            return text_result(request_id, f"unknown skill: {skill!r}", is_error=True)
        return text_result(request_id, str(target))
    return text_result(request_id, f"unknown tool: {name!r}", is_error=True)


def main() -> int:
    sys.stdout = os.fdopen(sys.stdout.fileno(), "wb", buffering=0)
    sys.stdin = os.fdopen(sys.stdin.fileno(), "rb", buffering=0)
    while True:
        msg = read()
        if msg is None:
            return 0
        if not msg or "method" not in msg:
            continue
        method = msg["method"]
        request_id = msg.get("id")
        if method == "initialize":
            send(result(request_id, {
                "protocolVersion": msg.get("params", {}).get("protocolVersion", "2024-11-05"),
                "capabilities": {"tools": {}},
                "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
            }))
        elif method == "tools/list":
            send(result(request_id, {"tools": TOOLS}))
        elif method == "tools/call":
            send(call_tool(request_id, msg.get("params", {})))
        elif method == "ping":
            send(result(request_id, {}))
        elif request_id is not None:
            send({"jsonrpc": "2.0", "id": request_id,
                  "error": {"code": -32601, "message": f"method not found: {method}"}})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''
    target = OUT / "mcp-servers" / "aris-env"
    target.mkdir(parents=True, exist_ok=True)
    (target / "server.py").write_text(code, encoding="utf-8")


SHARED_REF_NOTES = {
    "integration-contract.md": """

## MCode 适配（aris-research）

本插件不随包分发 `install_aris*.{sh,ps1}` 与 `smart_update*.{sh,ps1}`，也没有项目级 `.aris/tools`
符号链接与安装清单。上游描述的这些解析层在本插件中不存在；helper 脚本通过 `aris-setup`
写入的 `~/.aris/repo` 指针解析（即 `$ARIS_REPO/tools/`）。
""",
    "wiki-helper-resolution.md": """

## MCode 适配（aris-research）

上文提到的全局 copy-install 层（`~/.claude/skills/research-wiki`）与安装/更新脚本不适用于本插件。
`research_wiki.py` 通过 `~/.aris/repo` 指针解析，运行 `aris-setup` 即可。
""",
}


def write_mcode_host_doc() -> None:
    doc = """# MCode host notes (aris-research)

This plugin is a MiniMax Code port of ARIS. The upstream skills were written for
Claude Code and Codex CLI; this file records exactly how host-specific wording
maps onto MiniMax Code, so the rest of each SKILL.md can stay close to upstream.

## Invocation

- Skills are invoked with the skill tool, not by typing a slash command. Use the
  full plugin-qualified name shown in the skill list (typically
  `aris-research:<skill>`). Upstream wording such as "Invoke /research-lit"
  means "call the research-lit skill".
- Sibling skills live in the same plugin, so a parent workflow can call them
  directly.

## Project context

- Upstream `CLAUDE.md` references are rewritten to `AGENTS.md`, which is the
  project instruction file MiniMax Code reads.
- The GPU / remote-server block that upstream asks you to put in `CLAUDE.md`
  belongs in the project's `AGENTS.md`; `aris-setup` offers to append it.

## Reviewer backends

- `reviewer_route.py --host` only accepts `codex`, `claude-code` or `copilot`.
  On MiniMax Code pass `--host claude-code`: with the default `codex` backend
  this resolves to transport `codex-mcp` with tools `mcp__codex__codex` and
  `mcp__codex__codex-reply`, which is what this plugin ships.
- This plugin bundles three reviewer MCP servers in `aris.mcp.json`:
  `codex` (needs the `codex` CLI on PATH plus a ChatGPT login),
  `minimax-chat` (needs `pip install httpx` and `MINIMAX_API_KEY` exported
  before MiniMax Code starts), and `manual_review` (no dependency, human in the
  loop).
- The tool names above follow the upstream contract. Confirm the names actually
  exposed by the host before the first review call; if the host normalizes them
  differently, use the exposed name and keep the thread id returned by the
  first call for `codex-reply` continuations.
- `auto-review-loop-llm` needs the `llm-chat` server, which is **not** bundled.
  Take it from the upstream repository and register it in `~/.minimax/mcp.json`.

## Tool-name mapping

| Upstream wording | MiniMax Code |
| --- | --- |
| `Task` tool / subagent / leaf agent | a sub-agent spawned by the host |
| `WebSearch` / `WebFetch` | built-in web search / fetch |
| `Skill(...)` | the skill tool with the plugin-qualified name |
| `$CLAUDE_SKILL_DIR` | not set; helpers resolve through `~/.aris/repo` (set by `aris-setup`) |
| `claude mcp add ...` | already wired by `aris.mcp.json`; local MCP config is `~/.minimax/mcp.json` |
| `/loop`, `/schedule`, `CronCreate` | MiniMax Code scheduled tasks — upstream tells you **not** to wrap review loops in an external timer, and that still holds |

## Helper scripts

- Skills resolve helper scripts through `.aris/tools/` -> `tools/` ->
  `$ARIS_REPO/tools/` -> `~/.aris/repo`. `aris-setup` writes `~/.aris/repo`
  using the `aris_plugin_root` tool of the bundled `aris-env` MCP server.
- The five skills that ship their own `scripts/` directory
  (`citation-crosscheck`, `experiment-queue`, `figure-spec`,
  `paper-illustration-image2`, `render-html`) resolve them through
  `$ARIS_REPO/skills/<name>/scripts/`, so they work once `~/.aris/repo` points
  at the plugin root.
- Scripts in this package carry no executable bit; call them as
  `python3 <script>` or `bash <script>`.

## Known gaps

- The Claude Code plugin command `/aris:setup` does not exist here; run the
  `aris-setup` skill instead.
- Upstream leaf-agent profiles (`agents/aris-fanout-leaf.md`,
  `.github/agents/*.agent.md`) are not bundled; fan-out steps use the host's
  own sub-agent mechanism.
- `meta-optimize` / `meta-apply` assume a hook-based usage log
  (`CLAUDE_PROJECT_DIR`); without that hook they fall back to the current
  working directory and the logging is partial.
"""
    (OUT / "skills" / "shared-references" / "mcode-host.md").write_text(doc, encoding="utf-8")


def write_setup_skill() -> None:
    skill = """---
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
"""
    d = OUT / "skills" / "aris-setup"
    d.mkdir(parents=True, exist_ok=True)
    (d / "SKILL.md").write_text(skill, encoding="utf-8")


def write_manifest(skill_paths: list[str]) -> None:
    manifest = {
        "schemaVersion": 1,
        "name": PLUGIN_NAME,
        "displayName": "ARIS 科研自动化",
        "version": PLUGIN_VERSION,
        "description": "把 ARIS 的科研工作流带进 MiniMax Code：从研究方向到 idea、文献综述、实验执行、论文写作、rebuttal 与幻灯片，并由独立模型审稿人做多轮自动评审。",
        "author": AUTHOR,
        "icon": "icon.png",
        "category": "Science & Healthcare",
        "exampleQueries": [
            "我想从零开始找研究方向：先做文献综述，再生成并排序几个可做的 idea",
            "对当前研究方案跑自动 review 循环，直到审稿模型给出正面评价",
            "把实验结果整理成投稿级论文 PDF，并做引用与数字审计",
        ],
        "apps": [],
        "mcpServers": ["aris.mcp.json"],
        "skills": skill_paths,
    }
    d = OUT / ".minimax-plugin"
    d.mkdir(parents=True, exist_ok=True)
    (d / "plugin.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_mcp_config() -> None:
    config = {
        "mcpServers": {
            "codex": {
                "type": "stdio",
                "command": "python3",
                "args": ["./mcp-servers/codex-exec/server.py"],
                "timeout": 600000,
                "description": "ARIS 审稿人：经 codex exec 调用 GPT 审稿（需本机 codex CLI 并登录）",
            },
            "minimax-chat": {
                "type": "stdio",
                "command": "python3",
                "args": ["./mcp-servers/minimax-chat/server.py"],
                "timeout": 600000,
                "description": "ARIS 审稿人：MiniMax Chat Completions（需 pip install httpx 与环境变量 MINIMAX_API_KEY）",
            },
            "manual_review": {
                "type": "stdio",
                "command": "python3",
                "args": ["./mcp-servers/manual-review/server.py"],
                "timeout": 600000,
                "description": "ARIS 审稿人：人工审稿，零依赖",
            },
            "aris-env": {
                "type": "stdio",
                "command": "python3",
                "args": ["./mcp-servers/aris-env/server.py"],
                "description": "返回本插件安装路径与 skill 目录，供 aris-setup 定位 helper 脚本",
            },
        },
    }
    (OUT / "aris.mcp.json").write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_docs() -> None:
    readme = f"""# ARIS for MiniMax Code（aris-research）

ARIS ⚔️🌙（Auto-Research-In-Sleep）的 MiniMax Code 插件版：找 idea、文献综述、跑实验、写论文、
rebuttal、做幻灯片，并用一个**独立的审稿模型**做多轮自动评审。

- 上游：<https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep>（MIT）
- 本包是上游的 MCode 适配分支：{len(list((OUT / 'skills').glob('*/SKILL.md')))} 个 skill、4 个 MCP 服务、ARIS 自带的 helper 脚本。
- 改动范围见 `NOTICE.md`；宿主映射见 `skills/shared-references/mcode-host.md`。

## 安装后第一步

运行 `aris-setup` skill。它会定位插件目录、写入 `~/.aris/repo`、校验 helper 脚本和审稿人后端，
并可选地把远程 GPU 信息写进项目的 `AGENTS.md`。

## 审稿人后端（三选一，或按 workflow 指定）

| 后端 | 依赖 |
| --- | --- |
| `codex`（默认） | 本机 `codex` CLI + `codex login` |
| `minimax-chat` | `pip3 install httpx`，启动前 `export MINIMAX_API_KEY=...` |
| `manual_review` | 无（人工把 prompt 贴给另一个模型） |

本插件不携带任何密钥；MCP 配置里也没有 env/headers 凭据。

## 其他前置

- `python3` 3.9+（helper 脚本与 MCP 服务均只用标准库，`minimax-chat` 另需 `httpx`）
- 写论文需要 LaTeX（`latexmk`、`pdfinfo`）；跑实验需要远程 GPU（SSH 免密 + `tmux`）
- 可选检索源各自需要自己的依赖或 key（arXiv / OpenAlex / Semantic Scholar 免 key）

## 常用入口

`idea-discovery`（找 idea 全流程）· `research-lit`（文献综述）· `experiment-bridge`（实验落地）·
`auto-review-loop` / `auto-review-loop-minimax`（自动评审）· `paper-writing`（论文全流程）·
`rebuttal`（返修）· `paper-talk`（演讲稿与幻灯）· `research-pipeline`（端到端总编排）

## 许可

MIT，与上游一致。原始版权声明见 `LICENSE`。
"""
    (OUT / "README.md").write_text(readme, encoding="utf-8")

    notice = f"""# NOTICE

This package is a MiniMax Code port of ARIS (Auto-Research-In-Sleep).

- Upstream: https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep
- Upstream license: MIT (see LICENSE, copyright notice retained)
- Port: {PLUGIN_NAME} {PLUGIN_VERSION}, packaged for the MiniMax Code plugin format

## What changed relative to upstream

1. Plugin manifest added (`.minimax-plugin/plugin.json`) and reviewer MCP servers
   bundled (`aris.mcp.json`): `codex`, `minimax-chat`, `manual_review`, plus a new
   read-only `aris-env` server that reports the plugin path.
2. `aris-setup` skill added; the upstream Claude Code plugin command
   `/aris:setup` and the `tools/install_aris*.sh` / `smart_update*` installers are
   not shipped (this port is wired by the plugin, not by an installer).
3. Every SKILL.md frontmatter is reduced to `name` + `description`. The upstream
   Claude-specific keys `argument-hint`, `allowed-tools` and
   `disable-model-invocation` are dropped.
4. Body text rewrites, applied mechanically:
   `CLAUDE.md` → `AGENTS.md`; `~/.claude/feishu.json` → `~/.aris/feishu.json`;
   installer hints (`install_aris.sh` / `smart_update.sh`) → `aris-setup`;
   `claude mcp add ...` lines → comments stating the plugin already bundles them;
   the `llm-chat` example config is key-free and points at `~/.minimax/mcp.json`.
5. A short MCode host note is inserted at the top of every skill, and
   `skills/shared-references/mcode-host.md` documents the full mapping.
6. Executable bits removed (call scripts through `python3` / `bash`); the
   Codex-specific skill mirrors (`skills/skills-codex*`) are not shipped.

Everything else — skill bodies, helper scripts, reviewer servers — is upstream
content, unmodified except for the rewrites listed above.
"""
    (OUT / "NOTICE.md").write_text(notice, encoding="utf-8")
    shutil.copyfile(SRC / "LICENSE", OUT / "LICENSE")


def main() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)

    # skills (88 upstream + shared-references), without the Codex mirrors
    for d in sorted((SRC / "skills").iterdir()):
        if not d.is_dir() or d.name in EXCLUDE_SKILL_DIRS:
            continue
        if not (d / "SKILL.md").exists() and d.name != "shared-references":
            continue
        shutil.copytree(d, OUT / "skills" / d.name)

    # tools, minus installers
    for src in sorted((SRC / "tools").rglob("*")):
        rel = src.relative_to(SRC / "tools")
        if src.is_dir():
            (OUT / "tools" / rel).mkdir(parents=True, exist_ok=True)
            continue
        if src.name in EXCLUDE_TOOLS:
            continue
        dst = OUT / "tools" / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)

    # reviewer MCP servers
    for name in MCP_DIRS:
        shutil.copytree(SRC / "mcp-servers" / name, OUT / "mcp-servers" / name)
    write_aris_env_server()

    # text adaptation
    for path in sorted(OUT.glob("skills/*/SKILL.md")):
        transform_skill(path, path.parent.name)
    for path in sorted((OUT / "skills" / "shared-references").glob("*.md")):
        if path.name == "mcode-host.md":
            continue
        text = apply_rules(path.read_text(encoding="utf-8"), "shared-references/")
        note = SHARED_REF_NOTES.get(path.name)
        path.write_text(text.rstrip("\n") + "\n" + note if note else text, encoding="utf-8")

    write_mcode_host_doc()
    write_setup_skill()
    build_icon()

    skill_paths = sorted(f"skills/{p.parent.name}/SKILL.md" for p in OUT.glob("skills/*/SKILL.md"))
    write_manifest(skill_paths)
    write_mcp_config()
    write_docs()

    # plugin packages carry no executable bits and no symlinks
    for p in OUT.rglob("*"):
        if p.is_symlink():
            raise SystemExit(f"symlink in package: {p}")
        p.chmod(0o755 if p.is_dir() else 0o644)

    files = [p for p in OUT.rglob("*") if p.is_file()]
    print(json.dumps({
        "skills": len(skill_paths),
        "files": len(files),
        "bytes": sum(p.stat().st_size for p in files),
        "out": str(OUT),
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
