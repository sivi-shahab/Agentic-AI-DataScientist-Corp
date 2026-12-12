#!/usr/bin/env bash
# Make DataOps / DevOps / data engineering explicit in data-scientist + ml-engineer. Control-plane: a HUMAN runs this.
# Order-independent with .scratch/mrm-remediation (different anchors).
# Usage: bash .scratch/ops-functions/apply.sh [repo_root]
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "${1:-$HERE/../..}" && pwd)"
cd "$ROOT"

python3 "$HERE/build_patch.py" "$ROOT"
patch -p1 --dry-run --quiet < "$HERE/ops-functions.patch"
patch -p1 --quiet < "$HERE/ops-functions.patch"
python3 scripts/sync_agent_runtimes.py

PYTHONPATH="$ROOT/src" python3 -m unittest discover -s tests -q
python3 scripts/neon_doctor.py | python3 -c "import json,sys; d=json.load(sys.stdin); print('doctor healthy =', d['healthy']); sys.exit(0 if d['healthy'] else 1)"
