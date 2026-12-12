#!/usr/bin/env python3
"""Generate ops-functions.patch: make DataOps / DevOps / data engineering explicit in the 6-agent factory.

Also adds IT Product Manager + AI Security (design-time threat model) to faang-principal-architect.md.
No new agent, phase, or schema. Anchors are lines .scratch/mrm-remediation does not touch, so this patch
applies before or after the remediation patch. Writes only ops-functions.patch next to this script.
Usage: python3 .scratch/ops-functions/build_patch.py [repo_root]
"""
from __future__ import annotations

import difflib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE.parents[1]

DS_SECTION = """
## DataOps & data engineering (upstream) — owned by you, no separate agent

- **Masked-view spec (data engineering, before `GATE_H1_DATA_ACCESS`):** in `problem_framing.json` list every source table, join key (`cif_hash`, never raw NIK/NPWP), the column allow-list, the masking rule per PII column, and the as-of/`available_ts` column. The human data platform team builds the masked views from this spec and the DPO signs H1. You never build or write to source systems.
- **Data contract & quality (DataOps, `DATA_CONTRACT_PARITY`):** in `data_contract.json`, per masked view: schema with dtypes, freshness SLA (SLIK OJK `<= 35` days), volume band (row count vs the previous snapshot), null ceilings, uniqueness of the key, and the valid range for the target and amount fields. A breached contract fails the phase; never patch the data to make it pass.
- **Lineage:** record `source_table → masked_view → snapshot SHA-256` in `data_contract.json` so `data_profile.json` hashes can be traced back to the source.
"""

MLE_SECTION = """
## DevOps & data engineering (downstream) — owned by you, no separate agent

- **Feature pipeline & store (data engineering, `FEATURE_ENGINEERING`):** in `feature_spec.json`, define features as versioned code: the offline (training) and online (serving) materialization path, point-in-time backfill keyed on `application_ts`, the refresh schedule, and the feature-store entity key (`cif_hash`). Both paths must come from the same code; offline/online parity `<= 1e-5`.
- **CI (DevOps):** every pipeline, training, and serving change ships with tests you run locally (unit tests for transforms and a parity test on a frozen sample). Record the test command and its result in `training_manifest.json`.
- **Release & rollback (DevOps, `INFRA_GITOPS_RELEASE`):** `release_infra.json` must include a rollback plan valid against `schemas/rollback_plan.schema.json`, pin the previous model image by `@sha256:`, and use canary or shadow rollout before full traffic. Release happens only through GitOps after `GATE_H2_PROMOTION`.
"""

ARCH_LAST = (
    "6. **Pre-MRM & Human Gate Readiness Coach:** Ensure all artifacts satisfy `mrm-reviewer` and human approvers "
    "(`GATE_H1_DATA_ACCESS`, `GATE_H2_PROMOTION`, `GATE_H3_THRESHOLD_CHANGE`)—never bypassing human regulatory authority.\n"
)
ARCH_SECTION = """7. **IT Product Manager (Working Backwards):** Own the product side of every use case. Turn the PRD into a `product_brief` object inside `architect_approval.json`: business problem and owner, business KPI with baseline and target, model KPI floors, explicit scope and non-goals, stakeholder map (Risk, Credit Ops, IT, Compliance, DPO), acceptance criteria per release, rollout plan (shadow → canary → full), and budget. Product targets never lower metric floors, fairness thresholds, or gates set by MRM, Risk Policy, or the constitution; a deadline is never a reason to approve.
8. **AI Security (design-time threat model, first line):** Before approval, threat-model the design and record it as a `threat_model` object in `architect_approval.json`: data poisoning, training-data leakage / membership inference, model extraction via the scoring API, adversarial or manipulated applicant inputs, prompt injection and jailbreak (GenAI), model supply chain (internal registry only, safetensors/ONNX, no pickle), secrets in code/logs, and PII in logs or reason codes. Each threat needs a concrete control (e.g. rate limiting, score rounding, `src/neon_factory/security.py` scanners, Ed25519-signed artifacts, zero-egress NetworkPolicy) that is turned into `conditions` for `ml-engineer`. Independent verification stays with `evaluator-calibrator` (red-team) and `mrm-reviewer`; never mark your own threat model as verified.
9. **Skill assignment (per use case):** After the business problem is discussed, pick which on-demand skills each agent uses for this run and write `artifacts/skill_assignment.json`; confirm it as `skill_assignment` in `architect_approval.json`. Details and the skill menu are in "Skills per task" below.
"""

# file -> list of (old, new); old must occur exactly once
EDITS = {
    ".claude/agents/data-scientist.md": [(
        "Use Bash only for read-only analysis of masked data views (hashing, profiling, EDA). Never install packages or reach the network.\n",
        "Use Bash only for read-only analysis of masked data views (hashing, profiling, EDA). Never install packages or reach the network.\n" + DS_SECTION,
    )],
    ".claude/agents/ml-engineer.md": [(
        "Serialize models only as safetensors, ONNX, or native JSON (never pickle/joblib).\n",
        "Serialize models only as safetensors, ONNX, or native JSON (never pickle/joblib).\n" + MLE_SECTION,
    )],
    ".claude/agents/faang-principal-architect.md": [
        ("## Your 6 Expanded Functions\n", "## Your 9 Expanded Functions\n"),
        (ARCH_LAST, ARCH_LAST + ARCH_SECTION),
    ],
}


def main() -> int:
    chunks = []
    for rel, reps in EDITS.items():
        old = (ROOT / rel).read_text(encoding="utf-8")
        assert "DataOps &" not in old and "IT Product Manager" not in old, f"{rel}: already applied"
        new = old
        for a, b in reps:
            assert new.count(a) == 1, f"{rel}: anchor drifted: {a[:60]!r}"
            new = new.replace(a, b)
        chunks.append("".join(difflib.unified_diff(
            old.splitlines(keepends=True), new.splitlines(keepends=True), f"a/{rel}", f"b/{rel}")))
    (HERE / "ops-functions.patch").write_text("".join(chunks), encoding="utf-8")
    print(f"wrote ops-functions.patch ({len(chunks)} files)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
