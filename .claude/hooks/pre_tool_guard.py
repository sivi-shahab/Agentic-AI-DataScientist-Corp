#!/usr/bin/env python3
"""Neon Air-Gapped Banking AI DS Factory (v0.9.0) fail-closed PreToolUse security guard."""
from __future__ import annotations

import fnmatch
import json
import os
import posixpath
import re
import sys
from pathlib import Path

CONTROL_PLANE_WRITE_PREFIXES = (
    ".claude/hooks",
    ".claude/settings.json",
    ".claude/agents",
    ".claude/skills",
    ".agent/",
    ".neon/keys",
    ".neon/knowledge",
    "schemas/",
    "src/neon_factory",
    "scripts/neon_doctor.py",
    "deploy/docker",
)

PROTECTED_RUN_STATE_FILES = (
    "state.json",
    "audit_log.jsonl",
    "model-receipt.json",
)

UNSAFE_MODEL_EXTENSIONS = (".pkl", ".pickle", ".dill", ".joblib", ".marshal")

WRITE_TOOLS = {"Write", "Edit", "MultiEdit", "NotebookEdit"}

BLOCKED_SHELL_PATTERNS = [
    r"\bcurl\b",
    r"\bwget\b",
    r"\b(?:nc|ncat|netcat|socat)\b",
    r"\b(?:ssh|scp|sftp|rsync|telnet|ftp)\b",
    r"\bkubectl\s+apply\b",
    r"\bterraform\s+apply\b",
    r"\burllib\b",
    r"\bhttp\.client\b",
    r"\brequests\.",
    r"\bhttpx\b",
    r"\baiohttp\b",
    r"\bftplib\b",
    r"\bsmtplib\b",
    r"\bsocket\.",
    r"\bfetch\s*\(",
    r"\baxios\b",
    r"\bXMLHttpRequest\b",
    r"node:https?",
    r"require\s*\(\s*['\"]https?['\"]\s*\)",
    r"\b(?:pip|pip3|uv\s+pip)\s+(?:install|download)\b",
    r"\bconda\s+install\b",
    r"\b(?:npm|pnpm|yarn)\s+(?:install|i|add)\b",
    r"\b(?:apt-get|apt|apk|yum|dnf)\s+install\b",
    r"\bgit\s+(?:push|fetch|pull|clone)\b",
    r"\bNEON_AGENT_ROLE\s*=",
]

SECRET_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("private_key_block", re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----")),
    ("aws_access_key", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("jwt_token", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b")),
    ("github_token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b")),
    ("slack_token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
    (
        "generic_api_secret",
        re.compile(r"(?i)\b(?:aws_secret_access_key|api_secret|client_secret|db_password)\s*[:=]\s*['\"]?[A-Za-z0-9/+=_-]{12,}"),
    ),
]


def _deny(reason: str) -> int:
    print(
        json.dumps(
            {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "deny",
                    "permissionDecisionReason": reason,
                }
            }
        )
    )
    return 0


def _norm_path(raw_path: str) -> str:
    p = raw_path.replace("\\", "/").strip()
    if not p:
        return ""
    norm = posixpath.normpath(p)
    while norm.startswith("./"):
        norm = norm[2:]
    return norm


def _luhn_check(digits: str) -> bool:
    if not digits.isdigit() or not (13 <= len(digits) <= 19):
        return False
    total = 0
    for idx, ch in enumerate(digits[::-1]):
        d = int(ch)
        if idx % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


def _scan_secrets(text: str) -> list[str]:
    hits: list[str] = []
    for label, pat in SECRET_PATTERNS:
        if pat.search(text):
            hits.append(label)
    for m in re.findall(r"(?<!\d)(?:\d[ -]?){13,19}(?!\d)", text):
        digits = re.sub(r"[ -]", "", m)
        if 13 <= len(digits) <= 19 and digits[0] in ("3", "4", "5", "6") and _luhn_check(digits):
            hits.append("pci_pan")
            break
    return hits


def _matches_holdout_pattern(raw_val: str) -> bool:
    norm = _norm_path(raw_val).lower()
    if ".neon/holdout" in norm or norm.endswith("/holdout") or norm == "holdout":
        return True
    for probe in (
        ".neon/holdout",
        ".neon/holdout/oot.parquet",
        ".neon/holdout/test.csv",
        "holdout/oot.parquet",
    ):
        if fnmatch.fnmatch(probe, norm) or fnmatch.fnmatch(probe, raw_val.replace("\\", "/").strip().lower()):
            return True
    if ".neon/" in norm and any(ch in norm for ch in ("*", "?", "[")):
        seg = norm.split(".neon/", 1)[1].split("/", 1)[0]
        if fnmatch.fnmatch("holdout", seg):
            return True
    return False


def _references_keys(raw_val: str) -> bool:
    norm = _norm_path(raw_val).lower()
    return (
        ".neon/keys" in norm
        or "ed25519_private" in norm
        or (".neon/" in norm and any(ch in norm for ch in ("*", "?", "[")) and fnmatch.fnmatch("keys", norm.split(".neon/", 1)[1].split("/", 1)[0]))
    )


def _is_control_plane_target(norm: str) -> bool:
    low = norm.lower().lstrip("/")
    for pref in CONTROL_PLANE_WRITE_PREFIXES:
        p = pref.rstrip("/").lower()
        if low == p or low.startswith(p + "/") or ("/" + p + "/") in ("/" + low + "/"):
            return True
    base = posixpath.basename(low)
    if base in PROTECTED_RUN_STATE_FILES and (".neon/runs" in low or low == base):
        return True
    return False


def _extract_candidate_paths(tool_input: dict) -> list[str]:
    paths: list[str] = []
    for key in ("file_path", "path", "pattern", "target_file", "notebook_path"):
        val = tool_input.get(key)
        if isinstance(val, str) and val.strip():
            paths.append(val)
    return paths


def _extract_written_text(tool_input: dict) -> str:
    chunks: list[str] = []
    for key in ("content", "new_string", "new_source", "text"):
        val = tool_input.get(key)
        if isinstance(val, str):
            chunks.append(val)
    edits = tool_input.get("edits")
    if isinstance(edits, list):
        for item in edits:
            if isinstance(item, dict) and isinstance(item.get("new_string"), str):
                chunks.append(item["new_string"])
    return "\n".join(chunks)


def main() -> int:
    try:
        raw = sys.stdin.read().strip()
        if not raw:
            return _deny("fail-closed: empty PreToolUse payload.")
        payload = json.loads(raw)
        if not isinstance(payload, dict):
            return _deny("fail-closed: PreToolUse payload must be a JSON object.")
    except Exception as exc:
        return _deny(f"fail-closed: malformed PreToolUse JSON payload ({exc}).")

    tool_name = str(payload.get("tool_name", "")).strip()
    tool_input = payload.get("tool_input", {})
    if not isinstance(tool_input, dict):
        return _deny("fail-closed: tool_input must be a JSON object.")

    role = os.environ.get("NEON_AGENT_ROLE", "").strip()
    candidate_paths = _extract_candidate_paths(tool_input)

    for raw_p in candidate_paths:
        if _references_keys(raw_p):
            return _deny(f"Access to cryptographic signing key path '{raw_p}' is strictly prohibited.")

    for raw_p in candidate_paths:
        if _matches_holdout_pattern(raw_p):
            if role != "evaluator-calibrator":
                return _deny(
                    f"Fenced holdout access denied for role '{role}'. Only evaluator-calibrator may read .neon/holdout/."
                )
            if tool_name in WRITE_TOOLS:
                return _deny("Holdout directory .neon/holdout/ is read-only even for evaluator-calibrator.")

    if tool_name in WRITE_TOOLS:
        for raw_p in candidate_paths:
            norm = _norm_path(raw_p)
            if _is_control_plane_target(norm):
                return _deny(f"Control-plane / immutable audit path write denied: '{raw_p}'.")
            ext = Path(norm).suffix.lower()
            if ext in UNSAFE_MODEL_EXTENSIONS:
                return _deny(
                    f"Unsafe model serialization '{norm}' ({ext}) denied (pickle RCE risk). Use safetensors, ONNX, or native JSON."
                )
        written_text = _extract_written_text(tool_input)
        if written_text:
            secret_hits = _scan_secrets(written_text)
            if secret_hits:
                return _deny(f"Write blocked: prohibited raw secret/PCI-PAN detected ({', '.join(secret_hits)}).")

    if tool_name == "Bash":
        cmd = str(tool_input.get("command", ""))
        if _references_keys(cmd) or re.search(r"\.neon[/\\]keys\b|ed25519_private", cmd, re.IGNORECASE):
            return _deny("Bash access to cryptographic signing keys (.neon/keys) is prohibited.")

        if role != "evaluator-calibrator" and re.search(r"(?:\.neon[/\\])?holdout\b|\.neon[/\\]hol[*?\[]", cmd, re.IGNORECASE):
            return _deny(
                f"Fenced holdout shell access denied for role '{role}'. Only evaluator-calibrator may read .neon/holdout/."
            )

        for pat in BLOCKED_SHELL_PATTERNS:
            if re.search(pat, cmd):
                return _deny(f"Command blocked by zero-egress / security policy: pattern '{pat}'.")

        for pref in CONTROL_PLANE_WRITE_PREFIXES:
            p_clean = pref.rstrip("/")
            if p_clean in cmd and re.search(r"(?:>|\btee\b|\bsed\s+-i\b|\brm\b|\bmv\b|\bcp\b|\bchmod\b|\bchown\b)", cmd):
                return _deny(f"Bash mutation of control-plane path '{p_clean}' is denied.")

        secret_hits = _scan_secrets(cmd)
        if secret_hits:
            return _deny(f"Bash command blocked: raw secret/PCI-PAN detected ({', '.join(secret_hits)}).")

    return 0


if __name__ == "__main__":
    sys.exit(main())
