"""Offline checks: native registration, preserving user config, and installer scope."""

import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


AI = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("configure_mcp", AI / "configure-mcp.py")
mcp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mcp)


class MCPTests(unittest.TestCase):
    def test_fragments_describe_the_same_server(self):
        claude = mcp.read_config(AI / "claude/mcp.json")["mcpServers"]["context7"]
        codex = mcp.read_config(AI / "codex/config.toml", toml=True)["mcp_servers"]["context7"]
        self.assertEqual(claude["command"], codex["command"])
        self.assertEqual(claude["args"], codex["args"])

    def test_registers_through_user_scoped_native_commands(self):
        for agent in ("claude", "codex"):
            desired = mcp.read_config(AI / ("claude/mcp.json" if agent == "claude" else "codex/config.toml"), toml=agent == "codex")
            with self.subTest(agent=agent), patch.object(mcp, "read_config", side_effect=[desired, {}]), patch.object(mcp.subprocess, "run") as run, contextlib.redirect_stdout(io.StringIO()):
                mcp.configure(agent)
            command = run.call_args.args[0]
            self.assertEqual(command[0], agent)
            self.assertEqual(run.call_args.kwargs, {"cwd": Path.home(), "check": True})
            if agent == "claude":
                self.assertEqual(command[2:6], ["add-json", "--scope", "user", "context7"])
                self.assertEqual(json.loads(command[-1]), desired["mcpServers"]["context7"])
            else:
                self.assertEqual(command[2:], ["add", "context7", "--", "npx", "-y", "@upstash/context7-mcp@latest"])

    def test_keeps_custom_existing_entries(self):
        for agent, key in (("claude", "mcpServers"), ("codex", "mcp_servers")):
            existing = {key: {"context7": {"url": "https://example.invalid/custom"}, "other": {"command": "custom"}}}
            before = json.dumps(existing)
            with self.subTest(agent=agent), patch.object(mcp, "read_config", side_effect=[{key: {"context7": {}}}, existing]), patch.object(mcp.subprocess, "run") as run, contextlib.redirect_stdout(io.StringIO()):
                mcp.configure(agent)
            run.assert_not_called()
            self.assertEqual(json.dumps(existing), before)

    def test_preview_does_not_run_agent_cli(self):
        for agent in ("claude", "codex"):
            key = "mcpServers" if agent == "claude" else "mcp_servers"
            desired = {key: {"context7": {"command": "npx", "args": []}}}
            with self.subTest(agent=agent), patch.object(mcp, "read_config", side_effect=[desired, {}]), patch.object(mcp.subprocess, "run") as run, contextlib.redirect_stdout(io.StringIO()):
                mcp.configure(agent, dry_run=True)
            run.assert_not_called()

    def test_invalid_config_stops_before_registration(self):
        for agent, error in (("claude", json.JSONDecodeError("invalid", "", 0)), ("codex", ValueError("invalid TOML"))):
            key = "mcpServers" if agent == "claude" else "mcp_servers"
            with self.subTest(agent=agent), patch.object(mcp, "read_config", side_effect=[{key: {}}, error]), patch.object(mcp.subprocess, "run") as run:
                with self.assertRaises(ValueError):
                    mcp.configure(agent)
            run.assert_not_called()


class InstallerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="ai-dotfiles-test-")
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.log = self.directory / "commands.jsonl"
        self.env = dict(os.environ, PATH=f"{self.directory}:{os.environ['PATH']}", DOTFILES_TEST_LOG=str(self.log))
        # No real downloads, installs, agent CLI calls or writes to user configuration.
        for command in ("node", "npx", "python3", "curl", "uv", "semgrep", "codebase-memory-mcp", "rtk"):
            executable = self.directory / command
            executable.write_text(
                f"#!{sys.executable}\n"
                "import json, os, sys\n"
                "from pathlib import Path\n"
                "with open(os.environ['DOTFILES_TEST_LOG'], 'a') as log:\n"
                "    log.write(json.dumps([Path(sys.argv[0]).name, *sys.argv[1:]]) + '\\n')\n"
                "if Path(sys.argv[0]).name == os.environ.get('DOTFILES_TEST_FAIL'):\n"
                "    sys.exit(1)\n"
            )
            executable.chmod(0o755)

    def invoke(self, *args):
        return subprocess.run(["/bin/bash", str(AI / "install.sh"), *args], env=self.env, text=True, capture_output=True)

    def commands(self):
        return [json.loads(line) for line in self.log.read_text().splitlines()] if self.log.exists() else []

    def test_dry_run_has_no_command_side_effects_for_each_agent(self):
        for agent in ("both", "claude", "codex"):
            with self.subTest(agent=agent):
                result = self.invoke("--dry-run", "--agent", agent)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("wayfinder research prototype", result.stdout)
        self.assertEqual(self.commands(), [])

    def test_codex_selection_is_global_and_scopes_other_installers(self):
        result = self.invoke("--agent", "codex")
        self.assertEqual(result.returncode, 0, result.stderr)
        commands = self.commands()
        skills = next(command for command in commands if command[0] == "npx")
        self.assertEqual(skills[skills.index("--agent") + 1], "codex")
        self.assertNotIn("claude-code", skills)
        self.assertIn("--global", skills)
        self.assertIn("wayfinder", skills)
        for repository, skill in (("JuliusBrussee/caveman", "caveman"), ("hardikpandya/stop-slop", "stop-slop")):
            self.assertIn(["npx", "--yes", "skills@latest", "add", repository, "--global", "--agent", "codex", "--skill", skill, "--yes"], commands)
        self.assertIn(["codebase-memory-mcp", "install", "-y", "--clients=codex"], commands)
        self.assertIn(["rtk", "init", "--global", "--codex"], commands)
        self.assertNotIn(["rtk", "init", "--global"], commands)
        self.assertIn(["python3", str(AI / "configure-communication.py"), "--agent", "codex"], commands)

    def test_failed_preflight_stops_before_installation(self):
        self.env["DOTFILES_TEST_FAIL"] = "node"
        result = self.invoke()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Node.js 18+", result.stderr)
        self.assertEqual([command[0] for command in self.commands()], ["node"])

    def test_invalid_options_stop_before_installation(self):
        for args in (("--agent", "invalid"), ("--agent",), ("--unknown",)):
            with self.subTest(args=args):
                result = self.invoke(*args)
                self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.commands(), [])


if __name__ == "__main__":
    unittest.main()
