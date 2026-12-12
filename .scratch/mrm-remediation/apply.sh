#!/usr/bin/env bash
# Apply MRM remediation (MAJOR-1, MAJOR-2, MAJOR-4). Touches control-plane paths, so a HUMAN runs this.
# Usage: bash .scratch/mrm-remediation/apply.sh [repo_root]   (default: repo containing this script)
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "${1:-$HERE/../..}" && pwd)"
cd "$ROOT"

python3 "$HERE/build_patch.py" "$ROOT"
# GNU patch, not `git apply`: this folder is untracked inside the /root git repo.
patch -p1 --dry-run --quiet < "$HERE/remediation.patch"
patch -p1 --quiet < "$HERE/remediation.patch"
python3 scripts/sync_agent_runtimes.py

PYTHONPATH="$ROOT/src" python3 -m unittest discover -s tests -q
python3 scripts/neon_doctor.py | python3 -c "import json,sys; d=json.load(sys.stdin); print('doctor healthy =', d['healthy']); sys.exit(0 if d['healthy'] else 1)"
