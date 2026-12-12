#!/usr/bin/env bash
# Apply the 17 -> 6 agent restructure. Touches control-plane paths, so a HUMAN runs this
# (the pre_tool_guard hook rightly blocks agents from doing it).
# Usage: bash .scratch/agent-restructure/apply.sh [repo_root]   (default: repo containing this script)
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "${1:-$HERE/../..}" && pwd)"
cd "$ROOT"

REMOVED=(problem-framer data-platform-ops data-profiler eda-analyst leakage-guard research-scientist
         feature-engineer model-builder dlops-engineer inference-engineer platform-devops drift-monitor
         explainability-fairness)

python3 "$HERE/build_patch.py" "$ROOT"
# GNU patch, not `git apply`: this folder is untracked inside the /root git repo,
# so git would resolve the patch paths from /root.
patch -p1 --dry-run --quiet < "$HERE/restructure.patch"
patch -p1 --quiet < "$HERE/restructure.patch"

cp "$HERE"/agents/{data-scientist,ml-engineer,evaluator-calibrator}.md .claude/agents/
for r in "${REMOVED[@]}"; do
  rm -f ".claude/agents/$r.md" ".agent/agents/$r.md"
done
python3 scripts/sync_agent_runtimes.py

echo "claude agents: $(ls .claude/agents/*.md | wc -l), agy agents: $(ls .agent/agents/*.md | wc -l)"
PYTHONPATH="$ROOT/src" python3 -m unittest discover -s tests -q
python3 scripts/neon_doctor.py
