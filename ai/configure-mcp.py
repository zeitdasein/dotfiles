#!/usr/bin/env python3
"""Register native MCP fragments through each agent's CLI; keep existing entries."""

import argparse
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tomllib


ROOT = Path(__file__).resolve().parent


def read_config(path, toml=False):
    if not path.exists():
        return {}
    with path.open("rb") as stream:
        return tomllib.load(stream) if toml else json.load(stream)


def configure(agent, dry_run=False):
    if agent == "claude":
        desired = read_config(ROOT / "claude/mcp.json")["mcpServers"]
        # Claude's custom config directory stores .claude.json inside that directory.
        config_dir = os.environ.get("CLAUDE_CONFIG_DIR")
        live_path = (Path(config_dir) if config_dir else Path.home()) / ".claude.json"
        existing = read_config(live_path).get("mcpServers", {})
    else:
        desired = read_config(ROOT / "codex/config.toml", toml=True)["mcp_servers"]
        live_path = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")) / "config.toml"
        existing = read_config(live_path, toml=True).get("mcp_servers", {})

    for name, server in desired.items():
        if name in existing:
            print(f"{agent}: keeping existing user MCP entry '{name}' ({live_path}).", flush=True)
            continue
        if agent == "claude":
            command = ["claude", "mcp", "add-json", "--scope", "user", name, json.dumps(server)]
        else:
            command = ["codex", "mcp", "add", name, "--", server["command"], *server.get("args", [])]
        print("+ " + shlex.join(command), flush=True)
        if not dry_run:
            # Run outside the dotfiles checkout: only user configuration should be involved.
            subprocess.run(command, cwd=Path.home(), check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--agent", choices=("claude", "codex", "both"), default="both")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    agents = ("claude", "codex") if args.agent == "both" else (args.agent,)
    try:
        for agent in agents:
            configure(agent, args.dry_run)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"MCP configuration failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
