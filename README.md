# Dotfiles

Personal configuration for AI coding agents and VS Code.

## Contents

| Directory | Configuration |
|---|---|
| [ai/](ai/README.md) | Global skills, MCP servers, CLI tools and shared rules for Claude Code and Codex |
| [vscode/](vscode/) | Editor settings and extensions |

## Installation

Check the [AI requirements](ai/README.md#requirements), then run from this checkout:

```bash
./ai/install.sh --dry-run
./ai/install.sh
```

Use `--agent claude` or `--agent codex` to configure one agent.
See [AI configuration](ai/README.md) for project setup, usage and updates.
