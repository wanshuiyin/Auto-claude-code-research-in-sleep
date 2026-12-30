#!/usr/bin/env python3
"""Validate a MiniMax Code plugin package against the published submission rules.

Checks the package directory and, when a ZIP path is given, the built ZIP too.
Exit code 0 = all checks passed.
"""
from __future__ import annotations

import json
import re
import sys
import zipfile
from pathlib import Path

PKG = Path(sys.argv[1] if len(sys.argv) > 1 else "/workspace/aris-research")
ZIP = Path(sys.argv[2]) if len(sys.argv) > 2 else None

CATEGORIES = {"Office", "Studio", "Design & Sites", "Code", "Business", "Sales",
              "Productivity", "Science & Healthcare", "Education", "Other"}
NAME_RE = re.compile(r"^[a-z][a-z0-9._-]{0,79}$")
SEMVER_RE = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?$")
PATH_RE = re.compile(r"^[A-Za-z0-9._-]+(/[A-Za-z0-9._-]+)*$")
TEXT_EXT = {".md", ".py", ".json", ".sh", ".txt", ".tsv", ".yml", ".yaml", ".html",
            ".tex", ".sty", ".cls", ".bst", ".svg", ".example", ".ps1", ".gitignore",
            ".gitattributes", ""}
SECRET_PATTERNS = [
    (r"sk-[A-Za-z0-9]{16,}", "openai-style key"),
    (r"AKIA[0-9A-Z]{16}", "aws access key"),
    (r"-----BEGIN [A-Z ]*PRIVATE KEY-----", "private key"),
    (r"(?i)(api[_-]?key|secret|token|password)\s*[:=]\s*[\"'][^\"'\s][^\"']{8,}[\"']", "literal credential"),
    (r"(?i)bearer\s+[A-Za-z0-9._-]{20,}", "bearer token"),
]

errors: list[str] = []
warnings: list[str] = []


def err(msg: str) -> None:
    errors.append(msg)


def warn(msg: str) -> None:
    warnings.append(msg)


def looks_like_placeholder(value: str) -> bool:
    v = value.strip().strip("\"'").lower()
    if not v or v.startswith("$") or v.startswith("<") or v.startswith("%"):
        return True
    markers = ("your", "xxx", "example", "changeme", "placeholder", "dummy", "fake", "todo", "none", "null")
    return any(marker in v for marker in markers)


def no_dup_object(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            err("duplicate JSON key " + repr(k))
        out[k] = v
    return out


def load_json(path: Path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=no_dup_object)
    except Exception as exc:
        err(str(path) + ": invalid JSON (" + str(exc) + ")")
        return None
    if not isinstance(data, dict):
        err(str(path) + ": JSON root must be an object")
    return data


def check_manifest():
    mf = PKG / ".minimax-plugin" / "plugin.json"
    if not mf.is_file():
        err("missing .minimax-plugin/plugin.json at package root")
        return None
    m = load_json(mf)
    if not m:
        return None
    if m.get("schemaVersion") != 1:
        err("schemaVersion must be 1")
    if not NAME_RE.match(str(m.get("name", ""))):
        err("invalid name: " + repr(m.get("name")))
    if not SEMVER_RE.match(str(m.get("version", ""))):
        err("invalid version: " + repr(m.get("version")))
    for field in ("displayName", "author"):
        v = m.get(field)
        if v is not None:
            if not isinstance(v, str) or not v.strip():
                err(field + " must be a non-empty string when present")
            elif len(v.encode("utf-8")) > 1024:
                err(field + " exceeds 1024 bytes")
    if not isinstance(m.get("description"), str) or not m["description"].strip():
        err("description must be non-empty")
    if m.get("category") not in CATEGORIES:
        err("category must be one of " + str(sorted(CATEGORIES)))
    eq = m.get("exampleQueries")
    if not isinstance(eq, list) or len(eq) > 3:
        err("exampleQueries must be a list of 0-3 entries")
    else:
        for q in eq:
            if not isinstance(q, str) or not q.strip() or len(q) > 4096:
                err("each exampleQuery must be a non-empty string <= 4096 chars")
    icon = m.get("icon")
    if not isinstance(icon, str) or not icon.strip():
        err("icon is required (default icon only, no darkIcon)")
    elif Path(icon).suffix not in {".png", ".jpg", ".jpeg", ".webp"}:
        err("icon extension not allowed: " + str(icon))
    if "darkIcon" in m:
        err("darkIcon is not accepted")
    if "hooks" in m:
        err("hooks field is not accepted")
    for key in ("apps", "mcpServers", "skills"):
        if not isinstance(m.get(key), list):
            err(key + " must be an array (empty array when unused)")
    refs = []
    for key in ("apps", "mcpServers", "skills"):
        for ref in m.get(key) or []:
            if not isinstance(ref, str) or not PATH_RE.match(ref):
                err(key + " entry is not a clean relative path: " + repr(ref))
            elif not (PKG / ref).is_file():
                err(key + " references a missing file: " + ref)
            else:
                refs.append(ref)
    if not refs:
        err("package must contain at least one capability")
    return m


def check_skills(manifest) -> None:
    names = set()
    for path in sorted(PKG.glob("skills/*/SKILL.md")):
        text = path.read_text(encoding="utf-8")
        if not text.startswith("---\n"):
            err(str(path) + ": missing YAML frontmatter")
            continue
        end = text.find("\n---\n", 4)
        if end == -1:
            err(str(path) + ": unterminated frontmatter")
            continue
        block = text[4:end]
        fields = {}
        key = None
        for line in block.split("\n"):
            m = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
            if m:
                key = m.group(1)
                fields[key] = m.group(2)
            elif key and line.strip():
                fields[key] += " " + line.strip()
        name = fields.get("name", "").strip().strip("'\"")
        desc = fields.get("description", "").strip().strip("'\"")
        if name != path.parent.name:
            err(str(path) + ": frontmatter name " + repr(name) + " != directory " + repr(path.parent.name))
        if not desc:
            err(str(path) + ": description is empty")
        if name in names:
            err("duplicate skill name: " + name)
        names.add(name)
        if manifest and ("skills/" + path.parent.name + "/SKILL.md") not in (manifest.get("skills") or []):
            err(str(path) + ": not referenced by manifest skills[]")
    if manifest:
        for ref in manifest.get("skills") or []:
            if ref.count("/") < 2 or not ref.endswith("/SKILL.md"):
                err("skills entry must be skills/<name>/SKILL.md: " + ref)


def check_mcp(manifest) -> None:
    for ref in (manifest or {}).get("mcpServers") or []:
        path = PKG / ref
        cfg = load_json(path)
        if not cfg:
            continue
        servers = cfg.get("mcpServers")
        if not isinstance(servers, dict) or not servers:
            err(str(path) + ": mcpServers must be a non-empty object")
            continue
        for name, spec in servers.items():
            if not NAME_RE.match(name):
                err(str(path) + ": server name " + repr(name) + " is not a clean machine name")
            t = spec.get("type")
            if t not in {"stdio", "streamable-http", "sse"}:
                err(str(path) + ":" + name + ": unsupported transport " + repr(t))
            if t == "stdio":
                cmd = spec.get("command", "")
                if not cmd or "/" in cmd or chr(92) in cmd:
                    err(str(path) + ":" + name + ": stdio.command must be a bare PATH interpreter, got " + repr(cmd))
                for arg in spec.get("args") or []:
                    if arg.startswith("/") or ".." in arg:
                        err(str(path) + ":" + name + ": arg must be a relative in-package path: " + repr(arg))
                    elif arg.startswith("./") and not (PKG / arg[2:]).is_file():
                        err(str(path) + ":" + name + ": arg points at a missing file: " + arg)
                if "headers" in spec:
                    err(str(path) + ":" + name + ": headers are not allowed in a plugin stdio server")
            if "env" in spec:
                warn(str(path) + ":" + name + ": env block present - confirm it carries no credentials")
            text = json.dumps(spec)
            for pat, label in SECRET_PATTERNS:
                if re.search(pat, text):
                    err(str(path) + ":" + name + ": possible " + label + " in MCP config")


def check_files() -> None:
    files = [p for p in PKG.rglob("*") if p.is_file()]
    total = 0
    for p in files:
        rel = p.relative_to(PKG).as_posix()
        if p.is_symlink():
            err("symlink not allowed: " + rel)
        if p.stat().st_nlink > 1:
            err("hard link not allowed: " + rel)
        if not PATH_RE.match(rel):
            err("path must be ASCII letters/digits/._- with / separators: " + rel)
        if len(rel.encode()) > 512:
            err("path longer than 512 bytes: " + rel)
        if any(len(seg.encode()) > 128 for seg in rel.split("/")):
            err("path segment longer than 128 bytes: " + rel)
        if rel.count("/") + 1 > 16:
            err("path deeper than 16 segments: " + rel)
        if p.stat().st_mode & 0o111:
            err("executable bit set: " + rel)
        size = p.stat().st_size
        total += size
        if size > 16 * 1024 * 1024:
            err("file larger than 16 MiB: " + rel)
        if rel.startswith(".git/") or "/node_modules/" in rel or rel == "package.json":
            err("disallowed path: " + rel)
        if p.suffix.lower() in TEXT_EXT:
            raw = p.read_bytes()
            if raw.startswith(b"\xef\xbb\xbf"):
                err("UTF-8 BOM not allowed: " + rel)
            try:
                raw.decode("utf-8")
            except UnicodeDecodeError:
                err("not valid UTF-8: " + rel)
            text = raw.decode("utf-8", errors="replace")
            for pat, label in SECRET_PATTERNS:
                for m in re.finditer(pat, text):
                    hit = m.group(0)
                    tail = hit.split("=", 1)[-1] if "=" in hit else hit.split(":", 1)[-1]
                    if label == "literal credential" and looks_like_placeholder(tail):
                        warn("placeholder credential in " + rel + ": " + repr(hit[:60]))
                    else:
                        err("possible " + label + " in " + rel + ": " + repr(hit[:40]))
            if rel.endswith("package.json") and re.search(r"\"(pre|post)?install\"", text):
                err("install lifecycle script in " + rel)
        if rel.endswith(".json"):
            load_json(p)
    if len(files) > 1024:
        err("too many files: " + str(len(files)) + " > 1024")
    if total > 64 * 1024 * 1024:
        err("total size " + str(total) + " > 64 MiB")
    print("files=" + str(len(files)) + " total_bytes=" + str(total))


def check_zip() -> None:
    if not ZIP or not ZIP.is_file():
        return
    with zipfile.ZipFile(ZIP) as z:
        infos = z.infolist()
        if len(infos) > 2048:
            err("zip has " + str(len(infos)) + " entries > 2048")
        if ZIP.stat().st_size > 64 * 1024 * 1024:
            err("zip larger than 64 MiB")
        names = [i.filename for i in infos]
        if ".minimax-plugin/plugin.json" not in names:
            err("zip root must directly contain .minimax-plugin/plugin.json")
        if any(n.startswith("/") or ".." in n or chr(92) in n for n in names):
            err("zip contains absolute or traversing paths")
        if any((i.external_attr >> 16) & 0o111 for i in infos if not i.is_dir()):
            err("zip contains files with the executable bit")
        print("zip_entries=" + str(len(infos)) + " zip_bytes=" + str(ZIP.stat().st_size))


def main() -> int:
    if not PKG.is_dir():
        print("package not found: " + str(PKG))
        return 2
    manifest = check_manifest()
    check_skills(manifest)
    check_mcp(manifest)
    check_files()
    check_zip()
    for w in warnings:
        print("WARN  " + w)
    for e in errors:
        print("ERROR " + e)
    print("")
    print(str(len(errors)) + " error(s), " + str(len(warnings)) + " warning(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
