#!/usr/bin/env python3
"""UU PDP hygiene: purge stale Claude Code session transcripts watched by Pixel Agents."""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path


def purge_transcripts(projects_dir: Path, max_age_hours: float = 24.0, dry_run: bool = False) -> dict:
    cutoff = time.time() - (max_age_hours * 3600.0)
    removed: list[str] = []
    if not projects_dir.exists():
        return {"projects_dir": str(projects_dir), "dry_run": dry_run, "removed_count": 0, "removed": []}

    for jf in sorted(projects_dir.rglob("*.jsonl")):
        try:
            if jf.stat().st_mtime < cutoff:
                removed.append(str(jf))
                if not dry_run:
                    jf.unlink()
        except OSError:
            continue
    return {
        "projects_dir": str(projects_dir),
        "max_age_hours": max_age_hours,
        "dry_run": dry_run,
        "removed_count": len(removed),
        "removed": removed,
    }


def main() -> int:
    ap = argparse.ArgumentParser(prog="purge-pixel-transcripts")
    ap.add_argument("--projects-dir", default=str(Path.home() / ".claude" / "projects"))
    ap.add_argument("--max-age-hours", type=float, default=24.0)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    res = purge_transcripts(Path(args.projects_dir), args.max_age_hours, args.dry_run)
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
