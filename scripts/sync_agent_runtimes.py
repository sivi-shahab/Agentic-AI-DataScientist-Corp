#!/usr/bin/env python3
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def sync_claude_to_agy(root: Path = ROOT) -> list[str]:
    src_dir = root / ".claude" / "agents"
    dst_dir = root / ".agent" / "agents"
    dst_dir.mkdir(parents=True, exist_ok=True)
    synced: list[str] = []
    for src in sorted(src_dir.glob("*.md")):
        raw = src.read_text(encoding="utf-8")
        header = f"<!-- AUTO-GENERATED FOR ANTIGRAVITY (AGY) FROM .claude/agents/{src.name} -->\n"
        (dst_dir / src.name).write_text(header + raw, encoding="utf-8")
        synced.append(src.name)
    return synced


if __name__ == "__main__":
    files = sync_claude_to_agy()
    print(json.dumps({"synced_to_antigravity": len(files), "files": files}, indent=2))
