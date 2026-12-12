#!/usr/bin/env python3
"""Generate restructure.patch (17 -> 6 agents) from the current repo state.

Read-only against the repo: writes only restructure.patch next to this script.
Every replacement asserts its source text exists, so a drifted repo fails loudly.
Usage: python3 .scratch/agent-restructure/build_patch.py [repo_root]
"""
from __future__ import annotations

import difflib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE.parents[1]

OLD_TO_NEW = {
    "problem-framer": "data-scientist",
    "data-platform-ops": "data-scientist",
    "data-profiler": "data-scientist",
    "eda-analyst": "data-scientist",
    "leakage-guard": "data-scientist",
    "research-scientist": "data-scientist",
    "feature-engineer": "ml-engineer",
    "model-builder": "ml-engineer",
    "dlops-engineer": "ml-engineer",
    "inference-engineer": "ml-engineer",
    "platform-devops": "ml-engineer",
    "drift-monitor": "ml-engineer",
    "explainability-fairness": "evaluator-calibrator",
}

CONSTITUTION_OLD = "manages all 16 specialist agents, acts as interactive thought partner, and must issue `architect_approval.json` (`APPROVED` or `APPROVED_WITH_CONDITIONS`) at `GATE_PRE_IMPL_APPROVAL` before `feature-engineer` or `model-builder` execute."
CONSTITUTION_NEW = "manages all 5 subagents (`data-scientist`, `ml-engineer`, `evaluator-calibrator`, `mrm-reviewer`, `neon-supervisor`), acts as interactive thought partner, and must issue `architect_approval.json` (`APPROVED` or `APPROVED_WITH_CONDITIONS`) at `GATE_PRE_IMPL_APPROVAL` before `ml-engineer` executes."

# (old, new, expected_count) per file. expected_count=None means "at least once".
TEXT_EDITS: dict[str, list[tuple[str, str, int | None]]] = {
    ".claude/agents/faang-principal-architect.md": [
        ("**before** `feature-engineer`, `model-builder`, `dlops-engineer`, or `platform-devops` begin heavy execution.",
         "**before** `ml-engineer` begins heavy execution (feature engineering, modeling, DLOps, GitOps).", 1),
        ("Manage all 16 specialist subagents (`problem-framer` through `drift-monitor`). Resolve deadlocks (e.g., accuracy vs. P99 latency, or `leakage-guard` rejections vs. `feature-engineer` proposals)",
         "Manage all 5 subagents (`data-scientist`, `ml-engineer`, `evaluator-calibrator`, `mrm-reviewer`, `neon-supervisor`). Resolve deadlocks (e.g., accuracy vs. P99 latency, or `data-scientist` leakage rejections vs. `ml-engineer` feature proposals)", 1),
    ],
    "src/neon_factory/orchestrator.py": [
        *[(f'Phase.{ph}: "{old}",', f'Phase.{ph}: "{OLD_TO_NEW[old]}",', 1) for ph, old in [
            ("PROBLEM_FRAMING", "problem-framer"),
            ("DATA_CONTRACT_PARITY", "data-platform-ops"),
            ("DATA_PROFILING", "data-profiler"),
            ("EDA", "eda-analyst"),
            ("LEAKAGE_GUARD", "leakage-guard"),
            ("SCIENTIFIC_RESEARCH", "research-scientist"),
            ("FEATURE_ENGINEERING", "feature-engineer"),
            ("MODELING", "model-builder"),
            ("EXPLAINABILITY_FAIRNESS", "explainability-fairness"),
            ("INFERENCE_OPTIMIZATION", "inference-engineer"),
            ("INFRA_GITOPS_RELEASE", "platform-devops"),
            ("MONITORING", "drift-monitor"),
        ]],
        ('"agent_role": "feature-engineer",', '"agent_role": "ml-engineer",', 1),
        ('"agent_role": "model-builder",', '"agent_role": "ml-engineer",', 1),
    ],
    "src/neon_factory/runtime_adapters.py": [
        ('opus_roles = {"faang-principal-architect", "neon-supervisor", "problem-framer", "research-scientist", "mrm-reviewer"}',
         'opus_roles = {"faang-principal-architect", "neon-supervisor", "data-scientist", "mrm-reviewer"}', 1),
    ],
    "scripts/neon_doctor.py": [
        ("roster_neon_17_agents.json", "roster_neon_6_agents.json", 1),
        ('len(layout.get("desks", [])) == 17', 'len(layout.get("desks", [])) == 6', 1),
        ("len(roster_roles) == 17", "len(roster_roles) == 6", 1),
        ('checks["claude_agents_count"] == 17', 'checks["claude_agents_count"] == 6', 1),
        ('checks["agy_agents_count"] == 17', 'checks["agy_agents_count"] == 6', 1),
    ],
    "tests/test_factory_end_to_end.py": [
        ("roster_neon_17_agents.json", "roster_neon_6_agents.json", 1),
        ('"agent_role": "research-scientist"', '"agent_role": "data-scientist"', 1),
        ('{"NEON_AGENT_ROLE": "model-builder"}', '{"NEON_AGENT_ROLE": "ml-engineer"}', 1),
    ],
    "tests/test_security_hardening.py": [
        ('role: str = "model-builder"', 'role: str = "ml-engineer"', 1),
        ('role="feature-engineer"', 'role="ml-engineer"', 1),
        ('"NEON_AGENT_ROLE": "data-profiler"', '"NEON_AGENT_ROLE": "data-scientist"', 1),
    ],
    "scripts/setup_agents.sh": [
        ("# 6. Sync 17 agents", "# 6. Sync 6 agents", 1),
        ("Syncing 17 Claude Code agents", "Syncing 6 Claude Code agents", 1),
    ],
    "scripts/setup_agents.ps1": [
        ("# 5. Sync 17 agents", "# 5. Sync 6 agents", 1),
        ("Syncing 17 Claude Code agents", "Syncing 6 Claude Code agents", 1),
    ],
    "CLAUDE.md": [(CONSTITUTION_OLD, CONSTITUTION_NEW, 1)],
    "AGENTS.md": [(CONSTITUTION_OLD, CONSTITUTION_NEW, 1)],
    ".agent/rules/neon-constitution.md": [(CONSTITUTION_OLD, CONSTITUTION_NEW, 1)],
    "README.md": [
        ("cross-agent manager across all 16 specialists", "cross-agent manager across all 5 subagents", 1),
        ("observe all 17 Claude Code agents", "observe all 6 Claude Code agents", 1),
        ('PF["1. PROBLEM_FRAMING<br/>problem-framer"]', 'PF["1. PROBLEM_FRAMING<br/>data-scientist"]', 1),
        ("## 4 Named Areas & 17-Agent Office Roster", "## 4 Named Areas & 6-Agent Office Roster", 1),
        ("| 6 | `problem-framer`, `data-platform-ops`, `data-profiler`, `eda-analyst`, `leakage-guard`, `research-scientist` |",
         "| 1 | `data-scientist` |", 1),
        ("| 4 | `feature-engineer`, `model-builder`, `dlops-engineer`, `evaluator-calibrator` |",
         "| 2 | `ml-engineer`, `evaluator-calibrator` |", 1),
        ("| 4 | `explainability-fairness`, `inference-engineer`, `platform-devops`, `drift-monitor` |",
         "| 0 | _(kosong: XAI kini di `evaluator-calibrator`, GitOps/drift di `ml-engineer`)_ |", 1),
    ],
    ".neon/knowledge/4_archives/README.md": [
        ("Agen `research-scientist` dilarang", "Agen `data-scientist` dilarang", 1),
    ],
    ".neon/knowledge/3_resources/explanation/01_uu_pdp_and_sr11_7_architecture.md": [
        ("Agen pengembang (`feature-engineer`, `model-builder`)", "Agen pengembang (`ml-engineer`)", 1),
    ],
    ".neon/knowledge/3_resources/tutorials/01_end_to_end_psak71_walkthrough.md": [
        ("`problem-framer` menyusun", "`data-scientist` menyusun", 1),
        ("`research-scientist` menyusun", "`data-scientist` menyusun", 1),
    ],
    ".pixel-agents/directories.template.json": [
        ('"problem-framer",\n        "research-scientist",', '"data-scientist",\n        "ml-engineer",', 1),
    ],
}

NEW_ROSTER_ENTRIES = {
    "data-scientist": {"displayName": "data-scientist", "modelTier": "opus",
                       "areaId": "area_data_research", "deskId": "desk_04",
                       "phase": "PROBLEM_FRAMING -> SCIENTIFIC_RESEARCH"},
    "ml-engineer": {"displayName": "ml-engineer", "modelTier": "sonnet",
                    "areaId": "area_build_holdout", "deskId": "desk_05",
                    "phase": "FEATURE_ENGINEERING -> MONITORING"},
}
NEW_DESKS = {
    "data-scientist": {"id": "desk_04", "areaId": "area_data_research", "x": 20, "y": 4, "facing": "south", "label": "data-scientist"},
    "ml-engineer": {"id": "desk_05", "areaId": "area_build_holdout", "x": 5, "y": 12, "facing": "south", "label": "ml-engineer"},
}


def _json_dump(obj) -> str:
    return json.dumps(obj, indent=2) + "\n"


def _new_roster(old: dict) -> dict:
    kept = [a for a in old["agents"] if a["agentRole"] not in OLD_TO_NEW]
    by_role = {a["agentRole"]: a for a in old["agents"]}
    added = []
    for role, meta in NEW_ROSTER_ENTRIES.items():
        outfit_src = {"data-scientist": "research-scientist", "ml-engineer": "model-builder"}[role]
        added.append({"agentRole": role, **{k: meta[k] for k in ("displayName", "modelTier", "areaId", "deskId")},
                      "outfit": by_role[outfit_src]["outfit"], "phase": meta["phase"]})
    agents = kept[:3] + added + kept[3:]
    for i, a in enumerate(agents, 1):
        a["displayName"] = a["agentRole"]  # user request: show the agent's own name
        a["deskId"] = f"desk_{i:02d}"
        if a["agentRole"] == "evaluator-calibrator":
            a["phase"] = "EVALUATION_HOLDOUT & EXPLAINABILITY_FAIRNESS"
    return {**old, "rosterName": "Neon Banking AI Data Scientist Factory (6 Agents)", "agents": agents}


def _new_layout(old: dict) -> dict:
    desks = [d for d in old["desks"] if d["agentRole"] not in OLD_TO_NEW]
    head, tail = desks[:3], desks[3:]
    added = [{**{k: v for k, v in NEW_DESKS[r].items() if k in ("id", "areaId")}, "agentRole": r,
              **{k: v for k, v in NEW_DESKS[r].items() if k not in ("id", "areaId")}} for r in NEW_DESKS]
    desks = head + added + tail
    for i, d in enumerate(desks, 1):
        d["id"] = f"desk_{i:02d}"
        d["label"] = d["agentRole"]  # user request: show the agent's own name
    areas = [{**a, "assignedAgents": [d["agentRole"] for d in desks if d["areaId"] == a["id"]]} for a in old["areas"]]
    return {**old, "areas": areas, "desks": desks}


def _diff(path: str, old: str | None, new: str | None) -> str:
    a = old.splitlines(keepends=True) if old is not None else []
    b = new.splitlines(keepends=True) if new is not None else []
    header = f"diff --git a/{path} b/{path}\n"
    if old is None:
        header += "new file mode 100644\n"
    elif new is None:
        header += "deleted file mode 100644\n"
    body = "".join(difflib.unified_diff(a, b, f"a/{path}" if old is not None else "/dev/null",
                                        f"b/{path}" if new is not None else "/dev/null", n=3))
    return header + body if body else ""


def main() -> int:
    chunks: list[str] = []
    errors: list[str] = []

    for rel, edits in TEXT_EDITS.items():
        src = (ROOT / rel).read_text(encoding="utf-8")
        out = src
        for old, new, expected in edits:
            n = out.count(old)
            if n == 0 or (expected is not None and n != expected):
                errors.append(f"{rel}: expected {expected} x {old[:70]!r}, found {n}")
                continue
            out = out.replace(old, new)
        if out != src:
            chunks.append(_diff(rel, src, out))

    roster_old_path = ".pixel-agents/roster_neon_17_agents.json"
    roster_new_path = ".pixel-agents/roster_neon_6_agents.json"
    roster_src = (ROOT / roster_old_path).read_text(encoding="utf-8")
    chunks.append(_diff(roster_old_path, roster_src, None))
    chunks.append(_diff(roster_new_path, None, _json_dump(_new_roster(json.loads(roster_src)))))

    layout_path = ".pixel-agents/office_layout_neon_factory.json"
    layout_src = (ROOT / layout_path).read_text(encoding="utf-8")
    chunks.append(_diff(layout_path, layout_src, _json_dump(_new_layout(json.loads(layout_src)))))

    if errors:
        print("build_patch FAILED (repo drifted from expected text):", *errors, sep="\n  ")
        return 1
    (HERE / "restructure.patch").write_text("".join(chunks), encoding="utf-8")
    print(f"wrote {HERE / 'restructure.patch'} ({len([c for c in chunks if c])} files)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
