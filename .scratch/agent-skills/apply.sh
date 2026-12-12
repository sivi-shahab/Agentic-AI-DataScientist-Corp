#!/usr/bin/env bash
# Install the locked skills from neon-skills/ into THIS repo's .claude/skills/ and preload them per task into the 6 agents.
# Control-plane: a HUMAN runs this. Order-independent with .scratch/mrm-remediation and .scratch/ops-functions.
# Usage: bash .scratch/agent-skills/apply.sh [repo_root]
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "${1:-$HERE/../..}" && pwd)"
cd "$ROOT"

python3 neon-skills/vendor_skills.py install "$ROOT"   # copies + SHA-256 verifies against neon-skills/SKILLS.lock.json
python3 "$HERE/build_patch.py" "$ROOT"
patch -p1 --dry-run --quiet < "$HERE/agent-skills.patch"
patch -p1 --quiet < "$HERE/agent-skills.patch"
python3 scripts/sync_agent_runtimes.py
python3 neon-skills/check_skills.py "$ROOT"            # every skill must resolve inside this repo

PYTHONPATH="$ROOT/src" python3 -m unittest discover -s tests -q
python3 scripts/neon_doctor.py | python3 -c "import json,sys; d=json.load(sys.stdin); print('doctor healthy =', d['healthy']); sys.exit(0 if d['healthy'] else 1)"
