"""Check preservation, backups, repeat runs and profile isolation without live writes."""

import contextlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch


AI = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("configure_communication", AI / "configure-communication.py")
communication = importlib.util.module_from_spec(spec)
spec.loader.exec_module(communication)


class CommunicationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="ai-communication-test-")
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        # Inject directories through the helper's environment reader, without
        # repurposing HOME or CODEX_HOME in the shell or process environment.
        env = {"CLAUDE_CONFIG_DIR": str(self.directory / "claude"), "CODEX_HOME": str(self.directory / "codex")}
        self.environment = patch.object(communication.os, "environ", env)
        self.environment.start()
        self.addCleanup(self.environment.stop)

    def write(self, relative, content):
        path = self.directory / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content.encode("utf-8"))
        return path

    def configure(self, agent="both", dry_run=False):
        with contextlib.redirect_stdout(io.StringIO()):
            communication.configure(agent, dry_run)

    def test_merges_settings_and_backs_up_original_content(self):
        original = '{"model":"custom","hooks":{"PreToolUse":[]},"env":{"KEY":"private"},"permissions":{"deny":["Read(.env)"]},"outputStyle":"Default"}\n'
        path = self.write("claude/settings.json", original)
        path.chmod(0o640)
        self.configure("claude")
        merged = json.loads(path.read_text())
        before = json.loads(original)
        for key in ("model", "hooks", "env", "permissions"):
            self.assertEqual(merged[key], before[key])
        self.assertEqual(merged["outputStyle"], "Concise")
        backups = list(path.parent.glob("settings.json.dotfiles-backup-*.bak"))
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_text(), original)
        self.assertEqual(backups[0].stat().st_mode & 0o777, 0o600)
        self.assertEqual(path.stat().st_mode & 0o777, 0o640)
        self.assertFalse((self.directory / "codex").exists())

    def test_preserves_other_instructions_and_repeat_run_is_noop(self):
        prefix = "# Existing preferences\r\n\r\n<!-- RTK_START -->Keep RTK<!-- RTK_END -->\r\n"
        path = self.write("codex/AGENTS.md", prefix)
        self.configure("codex")
        self.assertTrue(path.read_bytes().decode().startswith(prefix))
        before = {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in self.directory.rglob("*") if p.is_file()}
        self.configure("codex")
        after = {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in self.directory.rglob("*") if p.is_file()}
        self.assertEqual(before, after)
        self.assertEqual(path.read_text().count(communication.START), 1)
        self.assertEqual(path.read_text().count(communication.MEMORY_START), 1)
        self.assertFalse((self.directory / "claude").exists())

    def test_refreshes_only_managed_block(self):
        existing = f"Before\n{communication.START}\nOld preferences\n{communication.END}\nAfter\n"
        path = self.write("codex/AGENTS.md", existing)
        self.configure("codex")
        updated = path.read_text()
        self.assertTrue(updated.startswith("Before\n"))
        self.assertIn(f"{communication.END}\nAfter\n", updated)
        self.assertNotIn("Old preferences", updated)
        self.assertIn("**lite**", updated)

    def test_updates_active_override_and_base(self):
        path = self.write("codex/AGENTS.override.md", "Temporary preferences\n")
        self.configure("codex")
        self.assertTrue(path.read_text().startswith("Temporary preferences\n"))
        self.assertIn(communication.START, path.read_text())
        self.assertIn(communication.MEMORY_START, path.read_text())
        self.assertIn(communication.START, (path.parent / "AGENTS.md").read_text())

    def test_empty_override_stays_empty(self):
        path = self.write("codex/AGENTS.override.md", "\n")
        self.configure("codex")
        self.assertEqual(path.read_text(), "\n")

    def test_dry_run_creates_no_files_or_directories(self):
        self.configure(dry_run=True)
        self.assertEqual(list(self.directory.iterdir()), [])

    def test_invalid_files_prevent_all_writes(self):
        cases = [("claude/settings.json", "{invalid"), ("claude/settings.json", "[]"), ("codex/AGENTS.md", communication.START), ("codex/AGENTS.md", f"{communication.END}\n{communication.START}"), ("codex/AGENTS.md", f"{communication.START}\n{communication.START}\n{communication.END}"), ("codex/AGENTS.md", communication.MEMORY_START), ("claude/rules/ai-dotfiles-memory-bank.md", communication.MEMORY_END)]
        for relative, content in cases:
            with self.subTest(relative=relative, content=content):
                path = self.write(relative, content)
                before = sorted(str(p) for p in self.directory.rglob("*"))
                with self.assertRaises(ValueError):
                    self.configure()
                self.assertEqual(path.read_text(), content)
                self.assertEqual(before, sorted(str(p) for p in self.directory.rglob("*")))
                path.unlink()

    def test_upgrading_existing_profiles_adds_memory_without_changing_other_rules(self):
        body = communication.read_text(AI / "communication.md")
        previous = communication.merge_instructions("# Existing agreements\n", body)
        codex_path = self.write("codex/AGENTS.md", previous)
        claude_path = self.write("claude/rules/ai-dotfiles-communication.md", previous)
        unrelated = self.write("claude/rules/engineering.md", "Keep project conventions.\n")
        self.configure()
        self.assertTrue(codex_path.read_text().startswith(previous))
        self.assertEqual(claude_path.read_text(), previous)
        self.assertEqual(unrelated.read_text(), "Keep project conventions.\n")
        self.assertTrue((claude_path.parent / "ai-dotfiles-memory-bank.md").exists())
        self.assertFalse((self.directory / "memory-bank").exists())
        before = {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in self.directory.rglob("*") if p.is_file()}
        self.configure()
        after = {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in self.directory.rglob("*") if p.is_file()}
        self.assertEqual(before, after)

    def test_atomic_write_preserves_existing_symlink(self):
        target = self.write("shared-instructions.md", "Shared preferences\n")
        path = self.directory / "codex/AGENTS.md"
        path.parent.mkdir()
        path.symlink_to(target)
        self.configure("codex")
        self.assertTrue(path.is_symlink())
        self.assertTrue(target.read_text().startswith("Shared preferences\n"))
        self.assertIn(communication.START, target.read_text())


if __name__ == "__main__":
    unittest.main()
