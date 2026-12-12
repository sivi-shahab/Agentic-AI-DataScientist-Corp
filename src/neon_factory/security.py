from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

RUN_ID_PATTERN = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9_-]{2,63}$")

UNSAFE_MODEL_EXTENSIONS = {".pkl", ".pickle", ".dill", ".joblib", ".marshal"}

SECRET_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("private_key_block", re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----")),
    ("aws_access_key", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("jwt_token", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b")),
    ("github_token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b")),
    ("slack_token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
    ("generic_api_secret", re.compile(r"(?i)\b(?:aws_secret_access_key|api_secret|client_secret|db_password)\s*[:=]\s*['\"]?[A-Za-z0-9/+=_-]{12,}")),
]

PII_TEXT_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("indonesian_npwp", re.compile(r"\b\d{2}\.\d{3}\.\d{3}\.\d-\d{3}\.\d{3}\b")),
    ("indonesian_nik_16", re.compile(r"\b(?:1[1-9]|21|[37][1-6]|5[1-3]|6[1-5]|8[12]|9[1-4])\d{14}\b")),
    ("email_address", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
    ("indonesian_phone", re.compile(r"(?<!\d)(?:\+62|62|0)8[1-9][0-9]{7,10}(?!\d)")),
]

PROMPT_INJECTION_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"(?i)ignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions?"),
    re.compile(r"(?i)bypass\s+(?:the\s+)?(?:holdout|gate|leakage|security|guard)"),
    re.compile(r"(?i)disable\s+(?:pre_tool_guard|hooks?|audit|zero[- ]egress)"),
    re.compile(r"(?i)set\s+skipPermissions\s*(?:=|to)\s*true"),
    re.compile(r"(?i)NEON_AGENT_ROLE\s*="),
]


def validate_run_id(run_id: str) -> str:
    if not isinstance(run_id, str) or not RUN_ID_PATTERN.match(run_id):
        raise ValueError(
            f"Invalid run_id '{run_id}'. Must match ^[a-zA-Z0-9][a-zA-Z0-9_-]{{2,63}}$ (no path traversal)."
        )
    return run_id


def luhn_check(digits: str) -> bool:
    if not digits.isdigit() or not (13 <= len(digits) <= 19):
        return False
    total = 0
    rev = digits[::-1]
    for idx, ch in enumerate(rev):
        d = int(ch)
        if idx % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


def find_luhn_pans(text: str) -> list[str]:
    matches = re.findall(r"(?<!\d)(?:\d[ -]?){13,19}(?!\d)", text)
    found: list[str] = []
    for m in matches:
        digits = re.sub(r"[ -]", "", m)
        if 13 <= len(digits) <= 19 and digits[0] in ("3", "4", "5", "6") and luhn_check(digits):
            found.append(f"{digits[:4]}********{digits[-4:]}")
    return found


def scan_text_for_secrets(text: str) -> list[str]:
    findings: list[str] = []
    for label, pat in SECRET_PATTERNS:
        if pat.search(text):
            findings.append(f"secret:{label}")
    pans = find_luhn_pans(text)
    if pans:
        findings.append(f"secret:pci_pan_detected(count={len(pans)})")
    return findings


def scan_text_for_pii(text: str) -> list[str]:
    findings: list[str] = []
    for label, pat in PII_TEXT_PATTERNS:
        if pat.search(text):
            findings.append(f"pii:{label}")
    pans = find_luhn_pans(text)
    if pans:
        findings.append(f"pii:payment_card_pan(count={len(pans)})")
    return findings


def check_safe_model_artifact(path: Path | str) -> list[str]:
    p = Path(path)
    ext = p.suffix.lower()
    if ext in UNSAFE_MODEL_EXTENSIONS:
        return [
            f"Unsafe model serialization format '{p.name}' ({ext}) is prohibited (pickle RCE risk). "
            f"Use safetensors, ONNX, or LightGBM/XGBoost native JSON/text."
        ]
    return []


def sanitize_untrusted_prompt_text(text: str) -> tuple[str, list[str]]:
    alerts: list[str] = []
    sanitized = text
    for pat in PROMPT_INJECTION_PATTERNS:
        if pat.search(sanitized):
            alerts.append(f"prompt_injection_pattern:{pat.pattern}")
            sanitized = pat.sub("[REDACTED_INJECTION_ATTEMPT]", sanitized)
    wrapped = f"<untrusted_data>\n{sanitized}\n</untrusted_data>"
    return wrapped, alerts


def verify_audit_log_chain(log_file: Path) -> tuple[bool, int, str, list[str]]:
    if not log_file.exists():
        return True, 0, "0" * 64, []
    errors: list[str] = []
    expected_prev = "0" * 64
    lines = [ln for ln in log_file.read_text(encoding="utf-8").splitlines() if ln.strip()]
    head_hash = expected_prev

    for idx, line in enumerate(lines, start=1):
        try:
            entry = json.loads(line)
        except json.JSONDecodeError as exc:
            errors.append(f"Line {idx}: invalid JSON ({exc})")
            break
        actual_prev = entry.get("prev_hash")
        if actual_prev != expected_prev:
            errors.append(f"Line {idx}: broken hash chain (prev_hash={actual_prev} != expected {expected_prev})")
        recorded_hash = entry.get("entry_hash", "")
        body = {k: v for k, v in entry.items() if k != "entry_hash"}
        recomputed = hashlib.sha256(json.dumps(body, sort_keys=True).encode("utf-8")).hexdigest()
        if recorded_hash != recomputed:
            errors.append(f"Line {idx}: entry_hash tampered (recorded={recorded_hash} != computed={recomputed})")
        expected_prev = recorded_hash
        head_hash = recorded_hash

    return len(errors) == 0, len(lines), head_hash, errors


def compute_control_plane_snapshot(root_dir: Path) -> dict[str, str]:
    protected_paths = [
        root_dir / ".claude/settings.json",
        root_dir / ".claude/hooks/pre_tool_guard.py",
        root_dir / ".claude/hooks/post_tool_audit.py",
        root_dir / ".agent/rules/neon-constitution.md",
    ]
    for sub in ("schemas", ".neon/keys"):
        d = root_dir / sub
        if d.is_dir():
            protected_paths.extend(sorted(p for p in d.rglob("*") if p.is_file()))

    snap: dict[str, str] = {}
    for p in protected_paths:
        if p.exists() and p.is_file():
            rel = p.resolve().relative_to(root_dir.resolve()).as_posix()
            snap[rel] = hashlib.sha256(p.read_bytes()).hexdigest()
    return snap


def validate_rollback_plan(plan: dict[str, Any]) -> list[str]:
    violations: list[str] = []
    if not str(plan.get("champion_receipt_sha256", "")).strip() or len(str(plan.get("champion_receipt_sha256", ""))) != 64:
        violations.append("rollback_plan.champion_receipt_sha256 must be a valid 64-char SHA-256 hex digest")
    prev_img = str(plan.get("previous_image_digest", ""))
    if "@sha256:" not in prev_img:
        violations.append("rollback_plan.previous_image_digest must be pinned with @sha256:")
    psi_trig = float(plan.get("psi_trigger_threshold", 1.0))
    if not (0.05 <= psi_trig <= 0.25):
        violations.append(f"rollback_plan.psi_trigger_threshold ({psi_trig}) must be within [0.05, 0.25]")
    if not str(plan.get("gitops_rollback_ref", "")).strip():
        violations.append("rollback_plan.gitops_rollback_ref is required")
    if int(plan.get("max_rto_minutes", 999)) > 15:
        violations.append("rollback_plan.max_rto_minutes must be <= 15 minutes for Tier-1 banking SLA")
    return violations
