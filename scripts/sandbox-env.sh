#!/usr/bin/env bash
# Isolated HOME for manual testing (see MANUAL_TESTING.md).
#
# The app resolves ALL of its state from $HOME:
#   - lexiflow config/data: platformdirs.user_config_dir/user_data_dir,
#     which fall back to $HOME/.config and $HOME/.local/share
#   - legatoflow config (~/.config/legatoflow/config): Path.home() directly
#
# Overriding HOME for just this process gives a fully fresh, disposable
# environment (own DB, own job dirs, own provider API config) without
# touching real data. We activate the venv directly (not `uv run`) so
# uv's own cache/toolchain isn't affected by the HOME swap.
#
# Usage:
#   ./scripts/sandbox-env.sh              # launch CLI (cmdloop)
#   ./scripts/sandbox-env.sh -- <args>     # launch CLI with onecmd args
#   ./scripts/sandbox-env.sh tui           # launch TUI
#   ./scripts/sandbox-env.sh shell         # drop into a sandboxed shell
#   ./scripts/sandbox-env.sh reset         # wipe and recreate the sandbox

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
SANDBOX_HOME="$PROJECT_DIR/.sandbox-home"

if [[ "${1:-}" == "reset" ]]; then
    rm -rf "$SANDBOX_HOME"
    echo "Sandbox wiped: $SANDBOX_HOME"
    exit 0
fi

mkdir -p "$SANDBOX_HOME"

export HOME="$SANDBOX_HOME"
export XDG_CONFIG_HOME="$SANDBOX_HOME/.config"
export XDG_DATA_HOME="$SANDBOX_HOME/.local/share"
unset OPENAI_API_KEY REVAI_API_KEY SPEECHMATIX_API_KEY NOTEBOOKLM_STORAGE_PATH 2>/dev/null || true

source "$PROJECT_DIR/.venv/bin/activate"

cd "$SANDBOX_HOME"

case "${1:-}" in
    tui)
        exec lexiflow tui
        ;;
    shell)
        echo "Sandboxed HOME=$SANDBOX_HOME — type 'exit' to leave."
        exec "${SHELL:-bash}"
        ;;
    --)
        shift
        exec lexiflow cli "$@"
        ;;
    "")
        exec lexiflow cli
        ;;
    *)
        exec lexiflow cli "$@"
        ;;
esac
