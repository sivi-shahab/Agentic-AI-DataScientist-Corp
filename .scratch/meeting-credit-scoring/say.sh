#!/usr/bin/env bash
# Send a (possibly long, multi-line) message to a role's tmux session and submit it.
# Usage: say.sh <role> <message-file>
set -euo pipefail
s="neon-$1"
tmux load-buffer -b "msg-$1" "$2"
tmux paste-buffer -d -b "msg-$1" -t "$s"
sleep 1
tmux send-keys -t "$s" C-m
