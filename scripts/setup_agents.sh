#!/usr/bin/env bash
set -euo pipefail

# ==============================================================================
# Neon AI Data Scientist Factory (v0.9.0) — Automated Agent & Pixel Agents Setup
# Supports Claude Code (.claude/), Antigravity (.agent/), & Pixel Agents UI
# ==============================================================================

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

WITH_PIXEL_AGENTS=false
AIRGAP_MODE=false
SKIP_PIP=false
NPM_REGISTRY=""
VSIX_PATH=""

usage() {
  cat <<EOF
Usage: ./scripts/setup_agents.sh [OPTIONS]

Options:
  --with-pixel-agents        Install/verify Pixel Agents CLI (requires Node.js 20+)
  --airgap                   Air-gapped mode (disable public PyPI/npm downloads)
  --npm-registry <URL>       Internal npm registry for offline pixel-agents install
  --vsix <PATH>              Install Pixel Agents VS Code extension from local .vsix
  --skip-pip                 Skip Python virtualenv pip install
  -h, --help                 Show this help message
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --with-pixel-agents) WITH_PIXEL_AGENTS=true; shift ;;
    --airgap) AIRGAP_MODE=true; shift ;;
    --npm-registry) NPM_REGISTRY="${2:-}"; shift 2 ;;
    --vsix) VSIX_PATH="${2:-}"; shift 2 ;;
    --skip-pip) SKIP_PIP=true; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "[ERROR] Unknown option: $1"; usage; exit 1 ;;
  esac
done

log_info() { printf "\033[1;34m[NEON-SETUP]\033[0m %s\n" "$1"; }
log_ok()   { printf "\033[1;32m[OK]\033[0m %s\n" "$1"; }
log_warn() { printf "\033[1;33m[WARN]\033[0m %s\n" "$1"; }
log_err()  { printf "\033[1;31m[ERROR]\033[0m %s\n" "$1"; }

echo "======================================================================"
echo " Neon AI Data Scientist Factory v0.9.0 — Agent & Pixel Agents Setup"
echo " Root: $ROOT_DIR"
echo "======================================================================"

# 1. Validate Python 3.11+ (<3.14)
log_info "1/7 Checking Python version..."
if ! command -v python3 >/dev/null 2>&1; then
  log_err "python3 not found. Please install Python 3.11 - 3.13."
  exit 1
fi
PY_VER=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
PY_OK=$(python3 -c 'import sys; print(int((3, 11) <= sys.version_info[:2] < (3, 14)))')
if [[ "$PY_OK" != "1" ]]; then
  log_err "Unsupported Python $PY_VER. Required: >=3.11 and <3.14."
  exit 1
fi
log_ok "Python $PY_VER detected."

# 2. Setup Virtual Environment & Package
if [[ "$SKIP_PIP" == "false" ]]; then
  log_info "2/7 Preparing virtual environment (.venv)..."
  if [[ ! -d ".venv" ]]; then
    python3 -m venv .venv
  fi
  # shellcheck disable=SC1091
  source .venv/bin/activate
  if [[ "$AIRGAP_MODE" == "true" ]]; then
    log_warn "Mode --airgap enabled: skipping public PyPI download. Install local wheels with: pip install --no-index --find-links=<wheelhouse> -e ."
  else
    pip install --upgrade pip >/dev/null
    pip install -e ".[dev]"
    log_ok "Installed neon-ds-factory into .venv."
  fi
else
  log_warn "2/7 Skipping pip installation (--skip-pip)."
fi

# 3. Executable permissions on hooks & scripts
log_info "3/7 Setting executable permissions on hooks & scripts..."
chmod +x \
  .claude/hooks/pre_tool_guard.py \
  .claude/hooks/post_tool_audit.py \
  scripts/neon_doctor.py \
  scripts/sync_agent_runtimes.py \
  scripts/setup_agents.sh
log_ok "Permissions configured."

# 4. Ensure .neon/ (PARA + Diataxis) & .pixel-agents/ directories
log_info "4/7 Ensuring .neon/ and .pixel-agents/ directory structures..."
mkdir -p \
  .neon/runs \
  .neon/holdout \
  .neon/graph \
  .neon/knowledge/1_projects \
  .neon/knowledge/2_areas \
  .neon/knowledge/3_resources/tutorials \
  .neon/knowledge/3_resources/how_to_guides \
  .neon/knowledge/3_resources/reference \
  .neon/knowledge/3_resources/explanation \
  .neon/knowledge/4_archives \
  .pixel-agents
log_ok "Directory structures ready."

# 5. Verify .claude/settings.json guard hooks & zero-egress deny rules
log_info "5/7 Verifying security hooks and zero-egress policy in .claude/settings.json..."
if ! grep -q "pre_tool_guard.py" .claude/settings.json || ! grep -q "post_tool_audit.py" .claude/settings.json; then
  log_err "Security hooks pre_tool_guard.py / post_tool_audit.py missing from .claude/settings.json!"
  exit 1
fi
if ! grep -q "WebSearch" .claude/settings.json || ! grep -q "Bash(curl \*)" .claude/settings.json; then
  log_err "Zero-egress permissions.deny rules incomplete in .claude/settings.json!"
  exit 1
fi
log_ok "PreToolUse/PostToolUse hooks and zero-egress policy verified."

# 6. Sync 6 agents (.claude/agents -> .agent/agents)
log_info "6/7 Syncing 6 Claude Code agents to Antigravity (.agent/agents/)..."
python3 scripts/sync_agent_runtimes.py
log_ok "Dual-runtime agent sync completed."

# 7. Verify Claude Code CLI & Pixel Agents
log_info "7/7 Checking Claude Code CLI and Pixel Agents..."
if command -v claude >/dev/null 2>&1; then
  log_ok "Claude Code CLI found: $(claude --version 2>/dev/null || echo 'installed')"
else
  log_warn "Claude Code CLI not found in PATH. Install it before running --mode claude."
fi

if [[ -n "$VSIX_PATH" ]]; then
  if command -v code >/dev/null 2>&1; then
    code --install-extension "$VSIX_PATH"
    log_ok "Pixel Agents VS Code extension installed from $VSIX_PATH."
  else
    log_warn "'code' CLI not found; install $VSIX_PATH manually via VS Code."
  fi
fi

if [[ "$WITH_PIXEL_AGENTS" == "true" ]]; then
  if ! command -v node >/dev/null 2>&1; then
    log_err "Node.js not found. Pixel Agents Standalone CLI requires Node.js 20+."
    exit 1
  fi
  NODE_MAJOR=$(node -v | sed 's/^v//' | cut -d'.' -f1)
  if (( NODE_MAJOR < 20 )); then
    log_err "Node.js $(node -v) is too old. Required: Node.js >= 20."
    exit 1
  fi
  log_ok "Node.js $(node -v) is compatible with Pixel Agents."

  if [[ "$AIRGAP_MODE" == "true" && -z "$NPM_REGISTRY" ]]; then
    log_warn "Mode --airgap without --npm-registry: skipping public npm install -g pixel-agents."
  else
    if [[ -n "$NPM_REGISTRY" ]]; then
      npm install --global pixel-agents --registry "$NPM_REGISTRY"
    else
      npm install --global pixel-agents
    fi
    log_ok "Pixel Agents CLI installed. Start via: pixel-agents --host 127.0.0.1 --port 3100"
  fi
fi

# Diagnostics & Unit Tests
log_info "Running neon_doctor.py..."
PYTHONPATH=src python3 scripts/neon_doctor.py

log_info "Running end-to-end unit tests..."
PYTHONPATH=src python3 -m unittest discover -s tests -v

echo ""
log_ok "Setup complete! Next steps:"
echo "  1. Import office layout : .pixel-agents/office_layout_neon_factory.json"
echo "  2. Launch Pixel UI      : pixel-agents --host 127.0.0.1 --port 3100"
echo "  3. Initialize first run : PYTHONPATH=src python3 src/neon_factory/orchestrator.py init --run-id run-kta-001 --problem examples/prds/01_credit_scoring_psak71.md"
