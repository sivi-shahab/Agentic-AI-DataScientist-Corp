#!/usr/bin/env python3
"""Tamper-evident SHA-256 hash-chained PostToolUse audit logger (v0.9.0)."""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

RUN_ID_PATTERN = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9_-]{2,63}$")

SECRET_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----"),
    re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),
    re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b"),
    re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"),
    re.compile(r"(?i)\b(?:aws_secret_access_key|api_secret|client_secret|db_password)\s*[:=]\s*['\"]?[A-Za-z0-9/+=_-]{12,}"),
]


def _count_secret_alerts(text: str) -> int:
    count = 0
    for pat in SECRET_PATTERNS:
        if pat.search(text):
            count += 1
    return count


def main() -> int:
    raw = sys.stdin.read().strip()
    if not raw:
        return 0
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        return 0

    run_id = os.environ.get("NEON_RUN_ID", "").strip()
    if not run_id or not RUN_ID_PATTERN.match(run_id):
        return 0

    state_dir = Path(os.environ.get("NEON_STATE_DIR", ".neon"))
    run_dir = state_dir / "runs" / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    log_file = run_dir / "audit_log.jsonl"

    prev_hash = "0" * 64
    if log_file.exists():
        lines = [ln for ln in log_file.read_text(encoding="utf-8").splitlines() if ln.strip()]
        if lines:
            prev_hash = json.loads(lines[-1]).get("entry_hash", prev_hash)

    tool_input = payload.get("tool_input", {}) or {}
    tool_response = payload.get("tool_response", "")
    input_canonical = json.dumps(tool_input, sort_keys=True, ensure_ascii=False)
    input_sha256 = hashlib.sha256(input_canonical.encode("utf-8")).hexdigest()
    alert_count = _count_secret_alerts(input_canonical + "\n" + str(tool_response))

    entry = {
        "ts_utc": datetime.now(timezone.utc).isoformat(),
        "run_id": run_id,
        "runtime": os.environ.get("NEON_RUNTIME", "claude"),
        "agent_role": os.environ.get("NEON_AGENT_ROLE", "unknown"),
        "tool_name": payload.get("tool_name", ""),
        "tool_input_sha256": input_sha256,
        "secret_alert_count": alert_count,
        "prev_hash": prev_hash,
    }
    digest = hashlib.sha256(json.dumps(entry, sort_keys=True).encode("utf-8")).hexdigest()
    entry["entry_hash"] = digest

    with log_file.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
