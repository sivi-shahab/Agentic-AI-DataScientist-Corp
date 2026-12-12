#!/usr/bin/env python3
"""Verify every `skills:` entry in .claude/agents/*.md resolves to a SKILL.md inside this repo's .claude/skills/,
and that installed skills still match .claude/skills/SKILLS.lock.json (tamper check). Never looks outside the repo.
Usage: python3 neon-skills/check_skills.py [repo_root]
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vendor_skills import files_of, tree_sha  # noqa: E402

root = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]
skills_dir = root / ".claude/skills"
lock_path = skills_dir / "SKILLS.lock.json"
locked = json.loads(lock_path.read_text(encoding="utf-8")) if lock_path.is_file() else {}

problems, total = [], 0
for f in sorted((root / ".claude/agents").glob("*.md")):
    text = f.read_text(encoding="utf-8")
    fm = text.split("\n---\n", 1)[0] + "\n"
    m = re.search(r"\nskills:\n((?:  - .+\n)+)", fm)
    refs = re.findall(r"  - (\S+)", m.group(1) if m else "")
    refs += re.findall(r"`\.claude/skills/([\w-]+)/SKILL\.md`", text)  # on-demand references in the body
    for s in refs:
        total += 1
        if not (skills_dir / s / "SKILL.md").is_file():
            problems.append(f"{f.stem}: {s} not in repo .claude/skills/")
for s, meta in locked.items():
    d = skills_dir / s
    if d.is_dir() and tree_sha(d, files_of(d, "dir")) != meta["sha256"]:
        problems.append(f"{s}: installed content differs from SKILLS.lock.json")
print(f"{total} skill refs, {len(locked)} locked installed skills, problems: {problems or 'none'}")
sys.exit(1 if problems else 0)
