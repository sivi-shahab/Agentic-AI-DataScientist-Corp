#!/usr/bin/env python3
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _check_pixel_agents_assets(root: Path) -> dict:
    layout_path = root / ".pixel-agents/office_layout_neon_factory.json"
    roster_path = root / ".pixel-agents/roster_neon_6_agents.json"
    dirs_path = root / ".pixel-agents/directories.template.json"

    layout_ok = False
    roster_ok = False
    dirs_ok = False
    skip_perms_disabled = False

    if layout_path.exists():
        try:
            layout = json.loads(layout_path.read_text(encoding="utf-8"))
            layout_ok = len(layout.get("areas", [])) == 4 and len(layout.get("desks", [])) == 6
            skip_perms_disabled = layout.get("securityProfile", {}).get("skipPermissions") is False
        except Exception:
            layout_ok = False

    if roster_path.exists():
        try:
            roster = json.loads(roster_path.read_text(encoding="utf-8"))
            roster_roles = {a["agentRole"] for a in roster.get("agents", [])}
            claude_roles = {p.stem for p in (root / ".claude/agents").glob("*.md")}
            roster_ok = len(roster_roles) == 6 and roster_roles == claude_roles
        except Exception:
            roster_ok = False

    if dirs_path.exists():
        try:
            dirs = json.loads(dirs_path.read_text(encoding="utf-8"))
            entries = dirs.get("directories", [])
            dirs_ok = len(entries) >= 1 and all(
                d.get("settings", {}).get("skipPermissions") is False for d in entries
            )
        except Exception:
            dirs_ok = False

    return {
        "pixel_agents_layout": layout_ok,
        "pixel_agents_roster": roster_ok,
        "pixel_agents_directories_template": dirs_ok,
        "pixel_agents_skip_permissions_off": skip_perms_disabled,
    }


def _check_security_hardening(root: Path) -> dict:
    pre_hook = root / ".claude/hooks/pre_tool_guard.py"
    pre_txt = pre_hook.read_text(encoding="utf-8") if pre_hook.exists() else ""
    dockerfile = root / "deploy/docker/Dockerfile.airgap"
    df_txt = dockerfile.read_text(encoding="utf-8") if dockerfile.exists() else ""
    runtime_stage = df_txt.split("AS runtime", 1)[1] if "AS runtime" in df_txt else df_txt

    # Verify runtime stage removes curl/wget and does not install them
    no_curl_in_runtime = ("apt-get install" in runtime_stage and "curl" not in runtime_stage.split("rm -rf")[0])

    # Optional check of user home ~/.pixel-agents if present
    user_px_safe = True
    user_settings = Path.home() / ".pixel-agents" / "settings.json"
    if user_settings.exists():
        try:
            us = json.loads(user_settings.read_text(encoding="utf-8"))
            if us.get("skipPermissions") is True:
                user_px_safe = False
        except Exception:
            user_px_safe = False

    return {
        "security_module": (root / "src/neon_factory/security.py").exists(),
        "rollback_plan_schema": (root / "schemas/rollback_plan.schema.json").exists(),
        "sbom_generator": (root / "scripts/generate_sbom.py").exists(),
        "transcript_purge_script": (root / "scripts/purge_pixel_transcripts.py").exists(),
        "pre_tool_guard_fail_closed": ("fail-closed" in pre_txt and "CONTROL_PLANE_WRITE_PREFIXES" in pre_txt),
        "dockerfile_hardened_runtime": ("AS runtime" in df_txt and no_curl_in_runtime),
        "pixel_agents_user_runtime_safe": user_px_safe,
    }


def run_diagnostics(root: Path = ROOT) -> dict:
    kb_root = root / ".neon/knowledge"
    para_dirs_ok = all(
        (kb_root / sub).is_dir()
        for sub in [
            "1_projects",
            "2_areas",
            "3_resources/tutorials",
            "3_resources/how_to_guides",
            "3_resources/reference",
            "3_resources/explanation",
            "4_archives",
        ]
    )
    px_checks = _check_pixel_agents_assets(root)
    sec_checks = _check_security_hardening(root)
    checks = {
        "claude_settings": (root / ".claude/settings.json").exists(),
        "pre_tool_guard": (root / ".claude/hooks/pre_tool_guard.py").exists(),
        "post_tool_audit": (root / ".claude/hooks/post_tool_audit.py").exists(),
        "faang_principal_architect": (root / ".claude/agents/faang-principal-architect.md").exists(),
        "claude_agents_count": len(list((root / ".claude/agents").glob("*.md"))),
        "agy_agents_count": len(list((root / ".agent/agents").glob("*.md"))),
        "schemas_count": len(list((root / "schemas").glob("*.json"))),
        "research_plan_schema": (root / "schemas/research_plan.schema.json").exists(),
        "architect_approval_schema": (root / "schemas/architect_approval.schema.json").exists(),
        "para_diataxis_structure": para_dirs_ok,
        "knowledge_docs_count": len(list(kb_root.rglob("*.md"))),
        "setup_script_sh": (root / "scripts/setup_agents.sh").exists(),
        "setup_script_ps1": (root / "scripts/setup_agents.ps1").exists(),
        **px_checks,
        **sec_checks,
    }
    ok = (
        checks["claude_settings"]
        and checks["pre_tool_guard"]
        and checks["post_tool_audit"]
        and checks["faang_principal_architect"]
        and checks["claude_agents_count"] == 6
        and checks["agy_agents_count"] == 6
        and checks["schemas_count"] >= 6
        and checks["research_plan_schema"]
        and checks["architect_approval_schema"]
        and checks["para_diataxis_structure"]
        and checks["knowledge_docs_count"] >= 14
        and checks["setup_script_sh"]
        and checks["setup_script_ps1"]
        and checks["pixel_agents_layout"]
        and checks["pixel_agents_roster"]
        and checks["pixel_agents_directories_template"]
        and checks["pixel_agents_skip_permissions_off"]
        and checks["security_module"]
        and checks["rollback_plan_schema"]
        and checks["sbom_generator"]
        and checks["transcript_purge_script"]
        and checks["pre_tool_guard_fail_closed"]
        and checks["dockerfile_hardened_runtime"]
        and checks["pixel_agents_user_runtime_safe"]
    )
    return {"healthy": ok, "checks": checks}


if __name__ == "__main__":
    res = run_diagnostics()
    print(json.dumps(res, indent=2))
    sys.exit(0 if res["healthy"] else 1)
