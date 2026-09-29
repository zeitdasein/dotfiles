# AI agent configuration

Global tools and shared rules for backend development with Claude Code and Codex.
This directory contains installers and configuration fragments. Installed packages,
credentials and code indexes stay outside this checkout.

## Included

| Component | Purpose |
|---|---|
| [Matt Pocock skills](https://github.com/mattpocock/skills) | Design, specifications, tasks, implementation, review, debugging and architecture |
| [Context7](https://github.com/upstash/context7) | Library documentation through MCP |
| [codebase-memory-mcp](https://github.com/DeusData/codebase-memory-mcp) | Code graph, dependencies and impact analysis through MCP |
| [Semgrep](https://github.com/semgrep/semgrep) | Static analysis CLI |
| [RTK](https://github.com/rtk-ai/rtk) | Compact command output and global agent integrations |
| [Caveman](https://github.com/JuliusBrussee/caveman) | The `caveman` skill in Lite mode: short chat responses with complete sentences |
| [stop-slop](https://github.com/hardikpandya/stop-slop) | Clear documentation and specifications |
| [Memory Bank](https://docs.cline.bot/best-practices/memory-bank) | Shared project context in Markdown, maintained through agent instructions |

Matt Pocock skills: `grill-with-docs`, `to-spec`, `to-tickets`, `implement`,
`code-review`, `diagnosing-bugs`, `domain-modeling`,
`improve-codebase-architecture` and **`wayfinder`** for planning across sessions.

Dependencies and setup: `grilling`, `tdd`, `codebase-design`,
`setup-matt-pocock-skills`, `research` and `prototype`.
Selected skills are installed through [skills CLI](https://github.com/vercel-labs/skills).

## Requirements

- Linux, macOS or WSL; Bash, Git and `curl`.
- Node.js 18+ with `npx`; Python 3.11+.
- Installed and configured target CLIs: `claude` and/or `codex`.
  Claude Code 2.1.237+ is required for the built-in Concise style.
- [uv](https://docs.astral.sh/uv/getting-started/installation/) or
  [pipx](https://pipx.pypa.io/stable/installation/) if Semgrep is not installed.

## Installation

Run from the repository root:

```bash
./ai/install.sh --dry-run        # Preview without downloads or writes
./ai/install.sh                  # Install for both agents
./ai/install.sh --agent claude   # Claude Code only
./ai/install.sh --agent codex    # Codex only
```

Restart the agents after installation. Include `~/.local/bin` and the uv/pipx
tool directory in the `PATH` used to launch them.

## Configuration

| Source | Destination / behavior |
|---|---|
| [claude/mcp.json](claude/mcp.json) | Context7 registered in `~/.claude.json` through the Claude user-scope CLI |
| [codex/config.toml](codex/config.toml) | Context7 registered in `~/.codex/config.toml` through the Codex CLI |
| [claude/settings.json](claude/settings.json) | Merged into `~/.claude/settings.json`: Concise style; tips, away summaries and verbose output disabled |
| [communication.md](communication.md) | Claude global rules and a managed block in Codex global instructions |
| [memory-bank.md](memory-bank.md) | Claude global rules and a managed block in Codex global instructions |

Claude rule files are `~/.claude/rules/ai-dotfiles-communication.md` and
`ai-dotfiles-memory-bank.md`. Codex rules go into `~/.codex/AGENTS.md` and any
nonempty `AGENTS.override.md`. Helpers respect `CLAUDE_CONFIG_DIR` and `CODEX_HOME`.
With `CLAUDE_CONFIG_DIR`, Claude MCP configuration is stored in `.claude.json`
inside that directory.

Existing Context7 entries are kept. Settings merges preserve unrelated keys;
instruction updates preserve content outside managed blocks. Changed settings
and instruction files receive adjacent `.dotfiles-backup-*.bak` copies.
codebase-memory-mcp and RTK use their own installers for global integrations.

## Project setup

Run these requests in each working repository:

1. Configure local tasks and domain documentation:

   ```text
   Use setup-matt-pocock-skills. Use local Markdown tracking, GLOSSARY.md
   and docs/adr/. This repository is a backend monolith within a larger system.
   ```

   Setup writes `docs/agents/issue-tracker.md` and `docs/agents/domain.md`.
   Ensure both agents' project instructions link to them. Local task artifacts
   use `.scratch/<feature>/` according to the tracker configuration.

2. Initialize project memory:

   ```text
   Initialize memory bank from verified project facts and links to existing docs.
   ```

3. Index the project:

   ```text
   Use codebase-memory-mcp to index this repository.
   ```

### Memory Bank

The default location is `memory-bank/` in the working repository:

| File | Content |
|---|---|
| `projectbrief.md` | Purpose, scope and requirements |
| `productContext.md` | Problem solved and role in the larger system |
| `systemPatterns.md` | Architecture, module boundaries and integrations |
| `techContext.md` | Stack, setup, commands and constraints |
| `activeContext.md` | Current work, blockers and next steps |
| `progress.md` | Completed work, remaining work, checks and known issues |

Rules instruct agents to read these files when starting or resuming work and
update affected files after significant changes. Keep summaries short and link
to ADRs, specs, tasks and wayfinder maps. File size has no enforced limit.
Store verified facts and continuation context; exclude secrets and transcripts.

Before switching sessions, ask `Update memory bank`. In the new session, ask
`Read memory bank and continue`. Initialization and updates are requests to the
agent. Global rules apply to each existing project memory bank.

## Usage

Invoke skills by name: `/skill-name` in Claude, `$skill-name` in Codex, or ask in
plain language:

```text
Use grill-with-docs to design idempotent event processing.
Use to-spec and to-tickets to create a local specification and tasks.
Use implement to complete the first agreed task.
Use Context7 to check the library API for our installed version.
Use stop-slop to edit this specification.
```

Run a baseline static analysis scan from the working repository:

```bash
semgrep scan --config p/security-audit --metrics=off .
```

## Updates

Re-run the installer to refresh selected skills and reapply global configuration.
Existing Semgrep and RTK binaries keep their versions; codebase-memory-mcp
reconfigures its integrations. Upstream versions are not pinned.

```bash
uv tool upgrade semgrep         # Or: pipx upgrade semgrep
codebase-memory-mcp update      # Prints the upstream update command
```

Update RTK using its original installation method.

## Verification

Installer checks run offline without changing user configuration:

```bash
python3 -m unittest discover -s ai/tests -v
```

After installation, inspect the registered skills and servers:

```bash
npx --yes skills@latest list --global
claude mcp list
codex mcp list
```
