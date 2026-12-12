#!/usr/bin/env python3
"""Generate an offline CycloneDX-compatible SBOM + Control-Plane SHA-256 inventory."""
from __future__ import annotations

import hashlib
import importlib.metadata
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def build_sbom(root: Path = ROOT) -> dict:
    components = []
    for dist in sorted(importlib.metadata.distributions(), key=lambda d: d.metadata.get("Name", "").lower()):
        name = dist.metadata.get("Name", "unknown")
        version = dist.version
        components.append({"type": "library", "name": name, "version": version})

    critical_files = {}
    for rel in (
        ".claude/settings.json",
        ".claude/hooks/pre_tool_guard.py",
        ".claude/hooks/post_tool_audit.py",
        ".agent/rules/neon-constitution.md",
        "deploy/docker/Dockerfile.airgap",
        "src/neon_factory/orchestrator.py",
        "src/neon_factory/security.py",
        "src/neon_factory/gates.py",
    ):
        p = root / rel
        if p.exists():
            critical_files[rel] = hashlib.sha256(p.read_bytes()).hexdigest()

    return {
        "bomFormat": "CycloneDX",
        "specVersion": "1.5",
        "generatedAtUtc": datetime.now(timezone.utc).isoformat(),
        "metadata": {
            "component": {
                "type": "application",
                "name": "neon-ds-factory",
                "version": "0.9.0",
            }
        },
        "components": components,
        "controlPlaneSha256": critical_files,
    }


if __name__ == "__main__":
    out_path = Path(sys.argv[1]) if len(sys.argv) > 1 else (ROOT / ".neon/sbom.cdx.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sbom = build_sbom()
    out_path.write_text(json.dumps(sbom, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"sbom_written": str(out_path), "components": len(sbom["components"])}, indent=2))
