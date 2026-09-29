#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
agent=both
dry_run=false

usage() {
    cat <<'USAGE'
Usage: ./ai/install.sh [options]

Install global backend tools for Claude Code and/or Codex.

  --agent both|claude|codex  Target agents (default: both)
  --dry-run                 Print actions without downloads or changes
  --help                    Show this help

Base: selected Matt Pocock skills (including wayfinder) + Context7
      + codebase-memory-mcp + Semgrep + RTK
      + caveman (lite) + stop-slop + global communication and memory-bank rules.
Prerequisites: Bash, Node.js 18+, Git, Python 3.11+, curl, target agent CLIs;
uv or pipx when Semgrep is not already installed.
USAGE
}

fail() {
    printf 'Error: %s\n' "$*" >&2
    exit 1
}

while [[ $# -gt 0 ]]; do
    case "$1" in
        --agent)
            [[ $# -ge 2 ]] || fail '--agent requires both, claude or codex'
            agent="$2"
            shift 2
            ;;
        --dry-run) dry_run=true; shift ;;
        --help|-h) usage; exit 0 ;;
        *) fail "Unknown option: $1" ;;
    esac
done

case "$agent" in
    both) skills_agents=(claude-code codex); cbm_clients=claude,codex ;;
    claude) skills_agents=(claude-code); cbm_clients=claude ;;
    codex) skills_agents=(codex); cbm_clients=codex ;;
    *) fail "Unknown agent: $agent" ;;
esac

skills=(
    grill-with-docs
    to-spec
    to-tickets
    implement
    code-review
    diagnosing-bugs
    domain-modeling
    improve-codebase-architecture
    # Dependencies used by the selected skills, plus per-repo setup.
    grilling
    tdd
    codebase-design
    setup-matt-pocock-skills
    wayfinder
    # Dependencies used by wayfinder.
    research
    prototype
)

# Native installers use ~/.local/bin; expose it for the rest of this run.
export PATH="$HOME/.local/bin:$PATH"

require() {
    command -v "$1" >/dev/null 2>&1 || fail "Missing prerequisite: $1 (see ai/README.md)"
}

if [[ "$dry_run" == false ]]; then
    for prerequisite in node npx git python3 curl; do require "$prerequisite"; done
    node -e 'process.exit(Number(process.versions.node.split(".")[0]) >= 18 ? 0 : 1)' || fail 'Node.js 18+ is required'
    python3 -c 'import tomllib' || fail 'Python 3.11+ is required'
    [[ "$agent" == codex ]] || require claude
    [[ "$agent" == claude ]] || require codex
    if ! command -v semgrep >/dev/null 2>&1; then
        command -v uv >/dev/null 2>&1 || command -v pipx >/dev/null 2>&1 || fail 'Install uv or pipx for Semgrep'
    fi
    case "$(uname -s)" in
        Linux|Darwin) ;;
        *) fail 'This installer supports Linux/macOS; use WSL on Windows' ;;
    esac
    # Catch malformed settings or managed instruction blocks before installing.
    python3 "$script_dir/configure-communication.py" --agent "$agent" --dry-run
fi

run() {
    printf '+'
    printf ' %q' "$@"
    printf '\n'
    if [[ "$dry_run" == false ]]; then "$@"; fi
}

installer_tmp=''
cleanup() {
    if [[ -n "$installer_tmp" ]]; then rm -f -- "$installer_tmp"; fi
}
trap cleanup EXIT

upstream_install() {
    local url="$1"
    shift
    if [[ "$dry_run" == true ]]; then
        printf '+ Download %s to a temporary file, then run: bash <installer>' "$url"
        if [[ $# -gt 0 ]]; then printf ' %q' "$@"; fi
        printf '\n'
        return
    fi
    installer_tmp="$(mktemp "${TMPDIR:-/tmp}/ai-dotfiles-installer.XXXXXX")"
    curl --fail --silent --show-error --location --proto '=https' --proto-redir '=https' "$url" -o "$installer_tmp"
    bash "$installer_tmp" "$@"
    rm -f -- "$installer_tmp"
    installer_tmp=''
}

printf 'Installing global AI tools for: %s\n' "$agent"

# Keep installation state in the user home, independent of the calling repo.
if [[ "$dry_run" == false ]]; then cd -- "$HOME"; fi

run npx --yes skills@latest add mattpocock/skills \
    --global --agent "${skills_agents[@]}" --skill "${skills[@]}" --yes
run npx --yes skills@latest add JuliusBrussee/caveman \
    --global --agent "${skills_agents[@]}" --skill caveman --yes
run npx --yes skills@latest add hardikpandya/stop-slop \
    --global --agent "${skills_agents[@]}" --skill stop-slop --yes

if [[ "$dry_run" == true ]]; then
    run python3 "$script_dir/configure-mcp.py" --agent "$agent"
    printf '  MCP entries come from ai/claude/mcp.json and ai/codex/config.toml; existing user entries are kept.\n'
else
    python3 "$script_dir/configure-mcp.py" --agent "$agent"
fi

if command -v codebase-memory-mcp >/dev/null 2>&1; then
    run codebase-memory-mcp install -y "--clients=$cbm_clients"
else
    upstream_install https://raw.githubusercontent.com/DeusData/codebase-memory-mcp/main/install.sh \
        "--clients=$cbm_clients"
fi

if command -v semgrep >/dev/null 2>&1; then
    printf 'Semgrep already installed; keeping its version.\n'
elif command -v uv >/dev/null 2>&1 || [[ "$dry_run" == true ]]; then
    run uv tool install semgrep
else
    run pipx install semgrep
fi

if rtk_command="$(command -v rtk)"; then
    : # Keep the existing binary, including package-manager installations.
else
    upstream_install https://raw.githubusercontent.com/rtk-ai/rtk/develop/install.sh
    rtk_command="${RTK_INSTALL_DIR:-$HOME/.local/bin}/rtk"
fi
[[ "$agent" == codex ]] || run "$rtk_command" init --global
[[ "$agent" == claude ]] || run "$rtk_command" init --global --codex

# Apply after upstream integrations so their hooks and instruction blocks survive.
run python3 "$script_dir/configure-communication.py" --agent "$agent"

if [[ "$dry_run" == true ]]; then
    printf '\nDry run complete; no downloads or changes made.\n'
else
    printf '\nDone. Restart the agents. Run setup-matt-pocock-skills in each working repo with local Markdown tracking.\n'
    printf 'See %s/README.md for project setup, usage and updates.\n' "$script_dir"
fi
