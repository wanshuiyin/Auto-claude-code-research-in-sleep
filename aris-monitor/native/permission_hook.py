"""Register a local, background-only Codex notification. Never edits trust or approval policy."""

import argparse
import json
import os
import shlex
import stat
import subprocess
import tempfile
from datetime import datetime
from pathlib import Path

import tomllib

BEGIN = "# BEGIN ARIS MONITOR PERMISSION NOTICES"
END = "# END ARIS MONITOR PERMISSION NOTICES"


def definition(helper):
    return f"""
{BEGIN}
[[hooks.PermissionRequest]]
[[hooks.PermissionRequest.hooks]]
type = "command"
command = {json.dumps(shlex.quote(str(helper)), ensure_ascii=False)}
async = true
timeout = 3
statusMessage = "ARIS Monitor"
{END}
"""


def change(original, helper, remove=False):
    before = tomllib.loads(original)
    block = definition(helper)
    if remove:
        if BEGIN not in original and END not in original:
            return original
        if original.count(block) != 1:
            raise SystemExit("The ARIS block has changed. Review it in Codex settings.")
        result = original.replace(block, "", 1)
    else:
        if original.count(block) == 1:
            return original
        if BEGIN in original or END in original or "ARISPermission" in original:
            raise SystemExit("An ARIS hook already exists. Check the installed path.")
        result = original + block
    after = tomllib.loads(result)
    # A change must be exactly one appended matcher. All other fields, including
    # previous handler positions and every trust entry, must remain unchanged.
    old, new = (after, before) if remove else (before, after)
    hooks = old.setdefault("hooks", {}).setdefault("PermissionRequest", [])
    hooks.extend(tomllib.loads(block)["hooks"]["PermissionRequest"])
    if old != new:
        raise SystemExit("Unexpected settings change, nothing saved.")
    return result


def install(config, helper, remove=False):
    if config.is_symlink() or not config.is_file():
        raise SystemExit("Expected a regular Codex config.toml file.")
    meta = config.stat()
    if meta.st_uid != os.getuid() or meta.st_nlink != 1:
        raise SystemExit("Expected your own unlinked configuration file.")
    if not remove:
        if not os.access(helper, os.X_OK):
            raise SystemExit("Install the ARIS Monitor app first.")
        subprocess.run(
            ["/usr/bin/codesign", "--verify", "--strict", helper], check=True
        )
    data = config.read_bytes()
    updated = change(data.decode(), helper, remove).encode()
    if data == updated:
        print("No change.")
        return
    backup = config.parent / "aris-monitor-backups"
    backup.mkdir(mode=0o700, exist_ok=True)
    if (
        backup.is_symlink()
        or backup.stat().st_uid != os.getuid()
        or backup.stat().st_mode & 0o077
    ):
        raise SystemExit("Expected a private backup directory.")
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    snapshot = backup / f"config-{stamp}.toml"
    with snapshot.open("xb") as saved:
        os.fchmod(saved.fileno(), 0o600)
        saved.write(data)
    with tempfile.NamedTemporaryFile(dir=config.parent, delete=False) as out:
        tmp = Path(out.name)
        try:
            os.fchmod(out.fileno(), stat.S_IMODE(meta.st_mode) & 0o600)
            out.write(updated)
            out.flush()
            os.fsync(out.fileno())
            if (
                config.is_symlink()
                or config.stat().st_ino != meta.st_ino
                or config.read_bytes() != data
            ):
                raise SystemExit(
                    "Codex settings changed concurrently, nothing replaced."
                )
            os.replace(tmp, config)
        finally:
            tmp.unlink(missing_ok=True)
    print("Backup", snapshot)
    print(
        "Removed ARIS notification."
        if remove
        else "Review ARISPermission under Settings > Hooks or /hooks. Trust was not changed."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--remove", action="store_true")
    parser.add_argument(
        "--app", type=Path, default=Path.home() / "Applications/ARIS Monitor.app"
    )
    args = parser.parse_args()
    home = Path(os.getenv("CODEX_HOME") or Path.home() / ".codex").expanduser()
    install(
        home / "config.toml",
        args.app.expanduser().resolve() / "Contents/Helpers/ARISPermission",
        args.remove,
    )
