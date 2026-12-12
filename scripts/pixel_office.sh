#!/usr/bin/env bash
# Keep the 6 Neon agents present (idle) in the Pixel Agents office: one tmux session per role.
# Pixel only seats a session after its first hook event, so each new session gets one short
# no-tool check-in prompt; after that it can stay idle indefinitely at no further cost.
# Usage: scripts/pixel_office.sh up|down|status
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ROLES=(faang-principal-architect mrm-reviewer neon-supervisor data-scientist ml-engineer evaluator-calibrator)
CHECKIN="Standby check-in untuk Pixel office. Jangan pakai tool apa pun. Balas satu kata saja: siap"

up() {
  for r in "${ROLES[@]}"; do
    s="neon-$r"
    if tmux has-session -t "$s" 2>/dev/null; then echo "$s: already running"; continue; fi
    tmux new-session -d -s "$s" -x 200 -y 50 -c "$ROOT" "claude --agent $r -n $r"
    for _ in $(seq 1 60); do tmux capture-pane -p -t "$s" | grep -q "❯" && break; sleep 1; done
    # Type, pause, then submit: a fast text+Enter burst is treated as a paste and not submitted.
    tmux send-keys -t "$s" -l "$CHECKIN"; sleep 1; tmux send-keys -t "$s" C-m
    echo "$s: started"
  done
}

down() {
  for r in "${ROLES[@]}"; do
    tmux kill-session -t "neon-$r" 2>/dev/null && echo "neon-$r: stopped" || true
  done
}

status() { tmux ls 2>/dev/null | grep '^neon-' || echo "no neon sessions"; }

case "${1:-status}" in
  up) up ;;
  down) down ;;
  status) status ;;
  *) echo "usage: $0 up|down|status" >&2; exit 1 ;;
esac
