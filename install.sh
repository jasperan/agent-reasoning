#!/usr/bin/env bash
set -euo pipefail

# ============================================================
# agent-reasoning — One-Command Installer
# Add a reasoning strategy to any Ollama model by changing its name
#
# Usage:
#   curl -fsSL https://raw.githubusercontent.com/jasperan/agent-reasoning/main/install.sh | bash
#
# Override install location:
#   curl -fsSL ... | PROJECT_DIR=/opt/myapp bash
# ============================================================

REPO_URL="https://github.com/jasperan/agent-reasoning.git"
PROJECT="agent-reasoning"
BRANCH="main"
INSTALL_DIR="${PROJECT_DIR:-$(pwd)/$PROJECT}"

# ── Colors ──────────────────────────────────────────────────
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
AMBER='\033[38;5;179m'
BOLD='\033[1m'
NC='\033[0m'

info()    { echo -e "${BLUE}→${NC} $1"; }
success() { echo -e "${GREEN}✓${NC} $1"; }
warn()    { echo -e "${YELLOW}!${NC} $1"; }
fail()    { echo -e "${RED}✗ $1${NC}"; exit 1; }
command_exists() { command -v "$1" &>/dev/null; }

print_banner() {
    echo ""
    echo -e "${AMBER}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo -e "${BOLD}  agent-reasoning${NC}"
    echo -e "  Add a reasoning strategy to any Ollama model by changing its name"
    echo -e "${AMBER}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo ""
}

clone_repo() {
    if grep -qs "^name = \"$PROJECT\"" "$INSTALL_DIR/pyproject.toml"; then
        info "Updating the copy in $INSTALL_DIR..."
        # Without its own .git, git would update a repository further up.
        { [ -e "$INSTALL_DIR/.git" ] && git -C "$INSTALL_DIR" pull -q origin "$BRANCH"; } ||
            warn "Could not update it. Using the version that is there."
    elif [ -e "$INSTALL_DIR" ] && { [ ! -d "$INSTALL_DIR" ] || [ -n "$(ls -A "$INSTALL_DIR")" ]; }; then
        fail "$INSTALL_DIR already exists and is not $PROJECT. Nothing was changed. Choose a new folder with PROJECT_DIR."
    else
        info "Cloning repository..."
        git clone --depth 1 -b "$BRANCH" "$REPO_URL" "$INSTALL_DIR" || fail "Clone failed. Check your internet connection."
    fi
    success "Repository ready at $INSTALL_DIR"
}

check_prereqs() {
    info "Checking prerequisites..."
    command_exists git || fail "Git is required — https://git-scm.com/"
    success "Git $(git --version | cut -d' ' -f3)"

    PYTHON=""
    for cmd in python3 python; do
        if command_exists "$cmd"; then
            ver=$("$cmd" -c 'import sys; v=sys.version_info; print(f"{v.major}.{v.minor}")' 2>/dev/null) || continue
            major=${ver%%.*}
            minor=${ver##*.}
            if [ "$major" -gt 3 ] || { [ "$major" -eq 3 ] && [ "$minor" -ge 10 ]; }; then
                PYTHON="$cmd"
                break
            fi
        fi
    done
    [ -n "$PYTHON" ] || fail "Python 3.10+ is required — https://www.python.org/downloads/"
    success "Python $($PYTHON --version | cut -d' ' -f2)"

    if command_exists ollama; then
        success "Ollama $(ollama --version 2>/dev/null | head -1)"
    else
        warn "Ollama not found — install from https://ollama.com/download"
        warn "The strategies run on an Ollama model, so start Ollama before the first question"
    fi
}

install_deps() {
    cd "$INSTALL_DIR"
    info "Installing dependencies..."
    if command_exists uv; then
        uv sync --extra server -q || fail "uv sync failed"
    else
        warn "uv not found (https://docs.astral.sh/uv/); falling back to venv + pip"
        [ -d ".venv" ] || $PYTHON -m venv .venv
        .venv/bin/pip install --upgrade pip -q
        .venv/bin/pip install -e ".[server]" -q || fail "Could not install dependencies"
    fi
    success "Dependencies installed"
}

main() {
    print_banner
    check_prereqs
    clone_repo
    install_deps
    print_done
}

print_done() {
    echo ""
    echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo -e "  ${BOLD}Installation complete!${NC}"
    echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo ""
    echo -e "  ${BOLD}Location:${NC}  $INSTALL_DIR"
    echo ""
    echo -e "  ${BOLD}Next:${NC}"
    echo "    ollama pull qwen3.5:4b"
    echo "    cd \"$INSTALL_DIR\" && source .venv/bin/activate"
    echo "    python agent_cli.py        # ask a question in the terminal"
    echo "    agent-reasoning-server     # the gateway, on http://localhost:8080"
    echo "    (cd tui && go build -o agent-tui .) && ./tui/agent-tui   # the terminal UI, needs Go 1.26+"
    echo ""
}

main "$@"
