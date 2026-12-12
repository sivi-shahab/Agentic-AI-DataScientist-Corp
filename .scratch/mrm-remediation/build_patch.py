#!/usr/bin/env python3
"""Generate remediation.patch for MRM findings MAJOR-1, MAJOR-2, MAJOR-4 (6-agent factory).

Read-only against the repo: writes only remediation.patch next to this script.
Every replacement asserts its exact source text, so a drifted repo fails loudly.
Usage: python3 .scratch/mrm-remediation/build_patch.py [repo_root]
"""
from __future__ import annotations

import difflib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE.parents[1]

# ---------------------------------------------------------------- MAJOR-1 gate
RECHECK_GATE = '''

def run_feature_leakage_recheck_gate(art_dir: Path) -> GateVerdict:
    """Independent leakage re-audit of the FINAL feature_spec.json (MRM MAJOR-1).

    The audit must come from `data-scientist` (not the builder `ml-engineer`) and is bound to the
    exact feature_spec.json bytes by SHA-256, so any feature change after the audit invalidates it.
    """
    # ponytail: skipped when no feature_spec.json exists (dry-run / non-feature runs), same pattern as
    # the other artifact gates; authorship is a string field until per-role artifact ACLs land (MAJOR-3).
    spec_path = art_dir / "feature_spec.json"
    audit_path = art_dir / "feature_leakage_audit.json"
    if not spec_path.exists():
        return GateVerdict(gate_name="feature_leakage_recheck", passed=True, metrics={"skipped": "no feature_spec.json"})
    spec_sha = hashlib.sha256(spec_path.read_bytes()).hexdigest()
    if not audit_path.exists():
        return GateVerdict(
            gate_name="feature_leakage_recheck",
            passed=False,
            metrics={"feature_spec_sha256": spec_sha},
            violations=["feature_leakage_audit.json missing: final feature_spec.json has no independent leakage re-audit"],
        )
    try:
        audit = json.loads(audit_path.read_text(encoding="utf-8"))
        problem = type(audit).__name__
    except json.JSONDecodeError as exc:
        audit, problem = None, str(exc)
    if not isinstance(audit, dict):
        return GateVerdict(
            gate_name="feature_leakage_recheck",
            passed=False,
            metrics={"feature_spec_sha256": spec_sha},
            violations=[f"feature_leakage_audit.json must be a JSON object ({problem})"],
        )

    violations: list[str] = []
    if audit.get("auditor_agent") != "data-scientist":
        violations.append(
            f"Feature leakage re-audit must be issued by 'data-scientist', got {audit.get('auditor_agent')!r} (no self-audit by the builder)"
        )
    if audit.get("feature_spec_sha256") != spec_sha:
        violations.append("feature_leakage_audit.json feature_spec_sha256 does not match the final feature_spec.json; re-audit required")
    if audit.get("passed") is not True:
        violations.append("Feature leakage re-audit did not pass")
    reported = audit.get("violations") or []
    if reported:
        violations.append(f"Feature leakage re-audit reports {len(reported)} unresolved violation(s)")
    return GateVerdict(
        gate_name="feature_leakage_recheck",
        passed=len(violations) == 0,
        metrics={"feature_spec_sha256": spec_sha},
        violations=violations,
    )


def run_evaluation_and_fairness_gate('''

CONSTITUTION_OLD = "manages all 5 subagents (`data-scientist`, `ml-engineer`, `evaluator-calibrator`, `mrm-reviewer`, `neon-supervisor`), acts as"
CONSTITUTION_NEW = "manages `data-scientist`, `ml-engineer`, and `neon-supervisor` (the independent validators `evaluator-calibrator` and `mrm-reviewer` report to the human Head of MRM, not to the architect), acts as"

DS_RECHECK_ITEM = (
    "7. `FEATURE_LEAKAGE_RECHECK` → `feature_leakage_audit.json`: independently re-run the leakage checks on "
    "`ml-engineer`'s FINAL `feature_spec.json` (point-in-time cutoff strictly `< application_ts` incl. SLIK OJK, "
    "post-outcome/target proxies `|corr|>0.95` or `AUC>0.98`, `cif_hash` overlap across partitions). Emit "
    "`{\"auditor_agent\": \"data-scientist\", \"feature_spec_sha256\": \"<sha256 of feature_spec.json bytes>\", "
    "\"passed\": <bool>, \"violations\": [...]}`. Never edit `feature_spec.json`; report violations so `ml-engineer` reworks it.\n"
)

EVAL_MONITORING_ITEM = (
    "3. `MONITORING` → `monitoring_spec.json`: as the independent validator (not the model builder), define PSI "
    "warning (`0.10`)/critical (`0.25`) on the score and top features, `embedding_cosine_drift` (`0.15`), RAG "
    "citation/hallucination telemetry, delayed-label maturity windows (12 months for `default_90dpd_12m`) with "
    "early proxies, and retrain/rollback triggers escalated to MRM.\n"
)

# (old, new, expected_count) per file
TEXT_EDITS: dict[str, list[tuple[str, str, int]]] = {
    # ---- MAJOR-1 + MAJOR-2: code
    "src/neon_factory/gates.py": [
        ("import json\nfrom dataclasses", "import hashlib\nimport json\nfrom dataclasses", 1),
        ("\n\ndef run_evaluation_and_fairness_gate(", RECHECK_GATE, 1),
    ],
    "src/neon_factory/orchestrator.py": [
        ('    FEATURE_ENGINEERING = "FEATURE_ENGINEERING"\n',
         '    FEATURE_ENGINEERING = "FEATURE_ENGINEERING"\n    FEATURE_LEAKAGE_RECHECK = "FEATURE_LEAKAGE_RECHECK"\n', 1),
        ('    Phase.FEATURE_ENGINEERING: "ml-engineer",\n',
         '    Phase.FEATURE_ENGINEERING: "ml-engineer",\n    Phase.FEATURE_LEAKAGE_RECHECK: "data-scientist",\n', 1),
        ('    Phase.MONITORING: "ml-engineer",\n', '    Phase.MONITORING: "evaluator-calibrator",\n', 1),
        ("    Phase.FEATURE_ENGINEERING: Phase.MODELING,\n",
         "    Phase.FEATURE_ENGINEERING: Phase.FEATURE_LEAKAGE_RECHECK,\n    Phase.FEATURE_LEAKAGE_RECHECK: Phase.MODELING,\n", 1),
        ("    run_architect_pre_implementation_gate,\n    run_research_plan_fmea_and_crisp_gate,\n",
         "    run_architect_pre_implementation_gate,\n    run_feature_leakage_recheck_gate,\n    run_research_plan_fmea_and_crisp_gate,\n", 1),
        ("        if curr == Phase.INFRA_GITOPS_RELEASE:\n",
         "        if curr == Phase.FEATURE_LEAKAGE_RECHECK:\n"
         "            violations.extend(run_feature_leakage_recheck_gate(art_dir).violations)\n\n"
         "        if curr == Phase.INFRA_GITOPS_RELEASE:\n", 1),
    ],
    # ---- agent definitions
    ".claude/agents/data-scientist.md": [
        ("audits leakage, and designs the falsifiable research plan (problem_framing, data_contract, data_profile, eda_summary, leakage_audit, research_plan JSON).",
         "audits leakage (including an independent re-audit of ml-engineer's final feature_spec), and designs the falsifiable research plan (problem_framing, data_contract, data_profile, eda_summary, leakage_audit, research_plan, feature_leakage_audit JSON).", 1),
        ("You own every phase **before** `GATE_PRE_IMPL_APPROVAL`.",
         "You own every phase **before** `GATE_PRE_IMPL_APPROVAL`, plus the independent `FEATURE_LEAKAGE_RECHECK` checker phase after `ml-engineer` builds features.", 1),
        ("\nUse Bash only for read-only analysis", DS_RECHECK_ITEM + "\nUse Bash only for read-only analysis", 1),
    ],
    ".claude/agents/ml-engineer.md": [
        ("generates hardened GitOps manifests, and configures drift monitoring (feature_spec, training_manifest, dlops_manifest, inference_benchmark, release_infra, monitoring_spec JSON).",
         "and generates hardened GitOps manifests (feature_spec, training_manifest, dlops_manifest, inference_benchmark, release_infra JSON). Does not own leakage re-audit or drift monitoring.", 1),
        ("final holdout evaluation belongs to `evaluator-calibrator`.\n",
         "final holdout evaluation belongs to `evaluator-calibrator`.\n"
         "Maker-checker: after `FEATURE_ENGINEERING`, `data-scientist` independently re-audits your final `feature_spec.json` "
         "(`FEATURE_LEAKAGE_RECHECK`, hash-bound); any later change to `feature_spec.json` invalidates that audit. "
         "Drift monitoring thresholds belong to `evaluator-calibrator`, not you.\n", 1),
        ("5. `MONITORING` → `monitoring_spec.json`: PSI warning (`0.10`)/critical (`0.25`), `embedding_cosine_drift` (`0.15`), RAG citation/hallucination telemetry, delayed-label maturity windows.\n",
         "", 1),
    ],
    ".claude/agents/evaluator-calibrator.md": [
        ("and fairness audits (evaluation_report.json, explainability_fairness.json).",
         "fairness audits, and independent post-production drift monitoring (evaluation_report.json, explainability_fairness.json, monitoring_spec.json).", 1),
        ("(reporting to `faang-principal-architect`).",
         "(second line of defense, reporting to the human Head of MRM; `faang-principal-architect` coordinates with you but may not direct, tune, or overrule your evaluation).", 1),
        ("Disparate Impact Ratio `>= 0.80`.\n", "Disparate Impact Ratio `>= 0.80`.\n" + EVAL_MONITORING_ITEM, 1),
    ],
    # ---- MAJOR-4: reporting lines
    ".claude/agents/mrm-reviewer.md": [
        ("(reporting to `faang-principal-architect`).",
         "(independent validator reporting directly to the human Head of MRM, owner of `GATE_H2_PROMOTION`; `faang-principal-architect` may not direct, overrule, or edit your verdict).", 1),
    ],
    ".claude/agents/faang-principal-architect.md": [
        ("Manage all 5 subagents (`data-scientist`, `ml-engineer`, `evaluator-calibrator`, `mrm-reviewer`, `neon-supervisor`).",
         "Manage `data-scientist`, `ml-engineer`, and `neon-supervisor`. Coordinate with, but never direct, tune, or overrule, the independent validators `evaluator-calibrator` and `mrm-reviewer` (they report to the human Head of MRM).", 1),
    ],
    "CLAUDE.md": [(CONSTITUTION_OLD, CONSTITUTION_NEW, 1)],
    "AGENTS.md": [(CONSTITUTION_OLD, CONSTITUTION_NEW, 1)],
    ".agent/rules/neon-constitution.md": [(CONSTITUTION_OLD, CONSTITUTION_NEW, 1)],
    "README.md": [
        ("cross-agent manager across all 5 subagents",
         "cross-agent manager for `data-scientist`, `ml-engineer`, and `neon-supervisor` (validators `evaluator-calibrator`/`mrm-reviewer` report to the Head of MRM)", 1),
    ],
    # ---- Pixel roster phase labels
    ".pixel-agents/roster_neon_6_agents.json": [
        ('"phase": "PROBLEM_FRAMING -> SCIENTIFIC_RESEARCH"', '"phase": "PROBLEM_FRAMING -> SCIENTIFIC_RESEARCH, FEATURE_LEAKAGE_RECHECK"', 1),
        ('"phase": "FEATURE_ENGINEERING -> MONITORING"', '"phase": "FEATURE_ENGINEERING -> INFRA_GITOPS_RELEASE"', 1),
        ('"phase": "EVALUATION_HOLDOUT & EXPLAINABILITY_FAIRNESS"', '"phase": "EVALUATION_HOLDOUT, EXPLAINABILITY_FAIRNESS & MONITORING"', 1),
    ],
}

NEW_FILES = {"tests/test_feature_leakage_recheck.py": HERE / "test_feature_leakage_recheck.py"}


def _diff(path: str, old: str | None, new: str) -> str:
    a = old.splitlines(keepends=True) if old is not None else []
    header = f"diff --git a/{path} b/{path}\n" + ("new file mode 100644\n" if old is None else "")
    body = "".join(difflib.unified_diff(a, new.splitlines(keepends=True), f"a/{path}" if old is not None else "/dev/null", f"b/{path}"))
    return header + body


def main() -> int:
    chunks: list[str] = []
    errors: list[str] = []
    for rel, edits in TEXT_EDITS.items():
        src = (ROOT / rel).read_text(encoding="utf-8")
        out = src
        for old, new, expected in edits:
            n = out.count(old)
            if n != expected:
                errors.append(f"{rel}: expected {expected} x {old[:70]!r}, found {n}")
                continue
            out = out.replace(old, new)
        if out != src:
            chunks.append(_diff(rel, src, out))
    for rel, src_file in NEW_FILES.items():
        if (ROOT / rel).exists():
            errors.append(f"{rel}: already exists")
            continue
        chunks.append(_diff(rel, None, src_file.read_text(encoding="utf-8")))
    if errors:
        print("build_patch FAILED (repo drifted from expected text):", *errors, sep="\n  ")
        return 1
    (HERE / "remediation.patch").write_text("".join(chunks), encoding="utf-8")
    print(f"wrote {HERE / 'remediation.patch'} ({len(chunks)} files)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
