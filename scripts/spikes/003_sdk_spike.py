#!/usr/bin/env python
"""003 spike: verify the bundled Claude Code binary and ClaudeSDKClient launch."""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import platform
import subprocess
import sys
import tempfile
from pathlib import Path

import claude_agent_sdk
from claude_agent_sdk import ClaudeAgentOptions, ClaudeSDKClient


def bundled_root() -> Path:
    return Path(claude_agent_sdk.__file__).parent / "_bundled"


def clean_env(config_dir: Path) -> dict[str, str]:
    env = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith(("ANTHROPIC_", "CLAUDE_"))
    }
    env["CLAUDE_CONFIG_DIR"] = str(config_dir)
    env["ANTHROPIC_API_KEY"] = "sk-ant-003-probe"
    return env


def describe() -> dict[str, object]:
    root = bundled_root()
    exe = root / "claude.exe"
    version_file = root / "claude.version"
    info: dict[str, object] = {
        "bundled_root": str(root),
        "binary": str(exe),
        "binary_exists": exe.exists(),
        "os": platform.platform(),
        "machine": platform.machine(),
    }
    if version_file.exists():
        info["version_file"] = version_file.read_text(encoding="utf-8").strip()
    if exe.exists():
        info["binary_bytes"] = exe.stat().st_size
        result = subprocess.run(
            [str(exe), "--version"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
        )
        info["version_rc"] = result.returncode
        info["version_stdout"] = result.stdout.strip()
        info["version_stderr"] = result.stderr.strip()
    return info


async def launch() -> None:
    config_dir = Path(tempfile.mkdtemp(prefix="patchbay-003-cfg-"))
    exe = bundled_root() / "claude.exe"
    options = ClaudeAgentOptions(
        cwd=str(Path.cwd()),
        cli_path=str(exe),
        env=clean_env(config_dir),
        setting_sources=["user"],
        strict_mcp_config=True,
        permission_mode="bypassPermissions",
        max_turns=1,
        include_partial_messages=True,
    )
    client = ClaudeSDKClient(options=options)
    try:
        await asyncio.wait_for(client.connect(), timeout=30)
        print(json.dumps({"connected": True, "config_dir": str(config_dir)}, ensure_ascii=False))
    finally:
        await client.disconnect()
        print(json.dumps({"disconnected": True}, ensure_ascii=False))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["describe", "launch"], default="describe")
    args = parser.parse_args()
    print(
        json.dumps(
            {
                "python": sys.version,
                "sdk": getattr(claude_agent_sdk, "__version__", "n/a"),
                "sdk_file": claude_agent_sdk.__file__,
            },
            ensure_ascii=False,
        )
    )
    print(json.dumps(describe(), ensure_ascii=False, indent=2))
    if args.mode == "launch":
        asyncio.run(launch())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
