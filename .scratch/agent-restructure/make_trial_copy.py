#!/usr/bin/env python3
"""Copy the repo to a throwaway dir for a dry run of apply.sh.

Excludes the fenced holdout data and signing keys (never copied), plus caches/venvs.
Usage: python3 .scratch/agent-restructure/make_trial_copy.py /tmp/neon-trial
"""
import shutil
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[2]
DST = Path(sys.argv[1]).resolve()
FENCED = {SRC / ".neon" / "holdout", SRC / ".neon" / "keys"}
SKIP_NAMES = {".venv", "node_modules", "__pycache__", ".pytest_cache", ".scratch"}


def ignore(dirpath: str, names: list[str]) -> set[str]:
    return {n for n in names if n in SKIP_NAMES or Path(dirpath, n) in FENCED}


shutil.rmtree(DST, ignore_errors=True)
shutil.copytree(SRC, DST, ignore=ignore, symlinks=True)
print(f"copied {SRC} -> {DST}")
