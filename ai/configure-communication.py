#!/usr/bin/env python3
"""Merge global writing and memory-bank rules, preserving unrelated configuration."""

import argparse
import json
import os
from pathlib import Path
import stat
import sys
import tempfile


ROOT = Path(__file__).resolve().parent
START = "<!-- AI_DOTFILES_COMMUNICATION_START -->"
END = "<!-- AI_DOTFILES_COMMUNICATION_END -->"
MEMORY_START = "<!-- AI_DOTFILES_MEMORY_BANK_START -->"
MEMORY_END = "<!-- AI_DOTFILES_MEMORY_BANK_END -->"


def read_text(path):
    # Keep line endings outside our block unchanged.
    return path.read_bytes().decode("utf-8") if path.exists() else ""


def merge_instructions(existing, body, start_marker=START, end_marker=END):
    block = f"{start_marker}\n{body.strip()}\n{end_marker}"
    if start_marker not in existing and end_marker not in existing:
        separator = "" if not existing else ("\n" if existing.endswith("\n") else "\n\n")
        return existing + separator + block + "\n"
    if existing.count(start_marker) != 1 or existing.count(end_marker) != 1:
        raise ValueError("Duplicate or incomplete instruction markers; fix them before retrying")
    start, end = existing.index(start_marker), existing.index(end_marker)
    if end < start:
        raise ValueError("Reversed instruction markers; fix them before retrying")
    return existing[:start] + block + existing[end + len(end_marker):]


def changes(agent):
    body = read_text(ROOT / "communication.md")
    memory_body = read_text(ROOT / "memory-bank.md")
    planned = []
    if agent in ("both", "claude"):
        claude_dir = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude").expanduser()
        settings_path = claude_dir / "settings.json"
        existing = read_text(settings_path)
        settings = json.loads(existing) if existing else {}
        if not isinstance(settings, dict):
            raise ValueError(f"Expected a JSON object in {settings_path}")
        desired = json.loads(read_text(ROOT / "claude/settings.json"))
        if any(key not in settings or settings[key] != value for key, value in desired.items()):
            settings.update(desired)
            planned.append((settings_path, json.dumps(settings, ensure_ascii=False, indent=2) + "\n"))
        rules_path = claude_dir / "rules/ai-dotfiles-communication.md"
        planned.append((rules_path, merge_instructions(read_text(rules_path), body)))
        memory_path = claude_dir / "rules/ai-dotfiles-memory-bank.md"
        planned.append((memory_path, merge_instructions(read_text(memory_path), memory_body, MEMORY_START, MEMORY_END)))
    if agent in ("both", "codex"):
        codex_dir = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex").expanduser()
        paths = [codex_dir / "AGENTS.md"]
        override = codex_dir / "AGENTS.override.md"
        # Keep defaults effective both while an override is active and after removal.
        if read_text(override).strip():
            paths.append(override)
        for path in paths:
            updated = merge_instructions(read_text(path), body)
            updated = merge_instructions(updated, memory_body, MEMORY_START, MEMORY_END)
            planned.append((path, updated))
    return [(path, content) for path, content in planned if read_text(path) != content]


def write_file(path, content):
    # Resolve an existing symlink so atomic replacement preserves the link itself.
    target = path.resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    mode = stat.S_IMODE(target.stat().st_mode) if target.exists() else 0o600
    if target.exists():
        fd, backup = tempfile.mkstemp(prefix=f"{target.name}.dotfiles-backup-", suffix=".bak", dir=target.parent)
        with os.fdopen(fd, "wb") as stream:
            stream.write(target.read_bytes())
        print(f"  Backup: {backup}")
    fd, temporary = tempfile.mkstemp(prefix=f".{target.name}.dotfiles-", dir=target.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(content.encode("utf-8"))
            os.fchmod(stream.fileno(), mode)
        os.replace(temporary, target)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def configure(agent, dry_run=False):
    # Validate every selected file before making any writes.
    planned = changes(agent)
    for path, content in planned:
        print(f"{'Would update' if dry_run else 'Update'}: {path}")
        if not dry_run:
            write_file(path, content)
    if not planned:
        print("Global preferences already configured.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--agent", choices=("both", "claude", "codex"), default="both")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    try:
        configure(args.agent, args.dry_run)
    except (OSError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
