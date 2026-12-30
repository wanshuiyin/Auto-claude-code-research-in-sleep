#!/usr/bin/env python3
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
    sys.stdout.write(payload + b"\n")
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
