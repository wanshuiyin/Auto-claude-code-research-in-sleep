# ARIS for MiniMax Code（aris-research）

ARIS ⚔️🌙（Auto-Research-In-Sleep）的 MiniMax Code 插件版：找 idea、文献综述、跑实验、写论文、
rebuttal、做幻灯片，并用一个**独立的审稿模型**做多轮自动评审。

- 上游：<https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep>（MIT）
- 本包是上游的 MCode 适配分支：89 个 skill、4 个 MCP 服务、ARIS 自带的 helper 脚本。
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
