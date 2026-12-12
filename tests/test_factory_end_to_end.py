import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from neon_factory.dlops_gates import run_dlops_training_and_serving_gate
from neon_factory.gates import (
    run_architect_pre_implementation_gate,
    run_evaluation_and_fairness_gate,
    run_leakage_gate,
    run_research_plan_fmea_and_crisp_gate,
)
from neon_factory.graph_kb import NeonExperimentGraph
from neon_factory.multimodal_gates import (
    run_cv_integrity_and_eval_gate,
    run_genai_eval_and_safety_gate,
    run_nlp_leakage_and_eval_gate,
)
from neon_factory.orchestrator import NeonPipelineExecutor

ROOT = Path(__file__).resolve().parents[1]


def _sample_valid_research_plan(run_id: str = "run-demo-001") -> dict:
    return {
        "run_id": run_id,
        "use_case": "credit_scoring",
        "cited_knowledge_refs": [
            ".neon/knowledge/2_areas/credit_scoring_psak71.md",
            ".neon/knowledge/3_resources/how_to_guides/01_probability_calibration_and_woe.md",
            ".neon/knowledge/3_resources/explanation/02_faang_principal_architecture_principles.md",
        ],
        "hypotheses": [
            {
                "id": "H-1",
                "statement": "SLIK 12M worst delinquency ratio improves OOT Gini by >= 0.03 over bureau-free baseline.",
                "expected_metric_lift": "+0.035 Gini",
                "falsification_criterion": "OOT Gini lift < 0.01 or PSI > 0.20",
            }
        ],
        "ablation_matrix": [
            {
                "exp_id": "EXP-0",
                "model_family": "logistic_regression_woe",
                "feature_set_ref": "fs_core_v1",
                "is_baseline": True,
                "hypothesis_ids": [],
            },
            {
                "exp_id": "EXP-1",
                "model_family": "lightgbm_monotonic",
                "feature_set_ref": "fs_slik_v2",
                "is_baseline": False,
                "hypothesis_ids": ["H-1"],
            },
        ],
        "fmea_register": [
            {
                "fm_id": "FM-1",
                "stage": "data_ingestion",
                "failure_mode": "Post-origination restructuring flag leaks into application snapshot",
                "severity": 5,
                "occurrence": 3,
                "detection": 3,
                "rpn": 45,
                "mitigation_control": "Enforce strict point-in-time join cutoff <= application_ts - 1d",
                "automated_gate_ref": "leakage_guard",
            },
            {
                "fm_id": "FM-2",
                "stage": "calibration_fairness",
                "failure_mode": "PSAK 71 12-month PD probabilities miscalibrated under macro rate shift",
                "severity": 4,
                "occurrence": 3,
                "detection": 3,
                "rpn": 36,
                "mitigation_control": "Fit isotonic calibrator on recent OOT validation window and cap ECE <= 0.05",
                "automated_gate_ref": "evaluation_holdout",
            },
            {
                "fm_id": "FM-3",
                "stage": "inference_serving",
                "failure_mode": "Online feature store null imputation diverges from offline Python pipeline",
                "severity": 4,
                "occurrence": 2,
                "detection": 2,
                "rpn": 16,
                "mitigation_control": "Replay 1,000 shadow requests and assert max_abs_diff <= 1e-5",
                "automated_gate_ref": "data_contract_parity",
            },
        ],
        "crisp_mlq_checklist": {
            "business_and_data_understanding": {
                "status": "VERIFIED",
                "verification_evidence": "problem_framing.json aligned with POJK 11/2022 & PSAK 71 12M PD",
            },
            "data_preparation_and_leakage": {
                "status": "VERIFIED",
                "verification_evidence": "leakage_audit.json passed with 0 CIF overlap and 0 PII findings",
            },
            "modeling_and_reproducibility": {
                "status": "PLANNED_WITH_GATE",
                "verification_evidence": "EXP-0 interpretable baseline + seed=42 deterministic LightGBM",
            },
            "evaluation_and_calibration": {
                "status": "PLANNED_WITH_GATE",
                "verification_evidence": "Fenced holdout OOT Gini >= 0.40, ECE <= 0.05, DI >= 0.80",
            },
            "deployment_and_parity": {
                "status": "PLANNED_WITH_GATE",
                "verification_evidence": "ONNX parity <= 1e-5 and digest-pinned @sha256: GitOps manifest",
            },
            "monitoring_and_drift": {
                "status": "PLANNED_WITH_GATE",
                "verification_evidence": "PSI warning 0.10 / critical 0.25 with 12M outcome maturity schedule",
            },
        },
    }


class TestNeonFactoryEndToEnd(unittest.TestCase):
    def test_fmea_and_crisp_mlq_gate_validation(self):
        schema_p = ROOT / "schemas/research_plan.schema.json"
        valid_rp = _sample_valid_research_plan()
        res = run_research_plan_fmea_and_crisp_gate(valid_rp, root_dir=ROOT, schema_path=schema_p)
        self.assertTrue(res.passed, msg=f"Unexpected violations: {res.violations}")
        self.assertEqual(res.metrics["max_fmea_rpn"], 45)
        self.assertEqual(res.metrics["crisp_mlq_verified_dimensions"], 6)

        bad_rp = json.loads(json.dumps(valid_rp))
        bad_rp["cited_knowledge_refs"].append(".neon/knowledge/4_archives/README.md")
        bad_rp["fmea_register"][0]["rpn"] = 99
        bad_res = run_research_plan_fmea_and_crisp_gate(bad_rp, root_dir=ROOT, schema_path=schema_p)
        self.assertFalse(bad_res.passed)
        self.assertTrue(any("archive" in v.lower() for v in bad_res.violations))
        self.assertTrue(any("rpn mismatch" in v.lower() for v in bad_res.violations))

    def test_faang_architect_pre_implementation_gate(self):
        schema_p = ROOT / "schemas/architect_approval.schema.json"
        rejected_art = {
            "run_id": "run-demo-001",
            "reviewer_agent": "faang-principal-architect",
            "target_phase": "FEATURE_ENGINEERING",
            "verdict": "REJECTED_REWORK",
            "faang_bar_raiser_checks": {
                "google_baseline_first_verified": False,
                "meta_calibration_and_parity_planned": True,
                "amazon_working_backwards_roi_justified": True,
                "netflix_falsifiable_hypotheses_verified": True,
                "apple_privacy_by_design_verified": True,
            },
            "architectural_guidance": "Missing interpretable EXP-0 baseline before deep ensemble.",
            "delegated_agent_directives": [
                {
                    "agent_role": "data-scientist",
                    "directive": "Add EXP-0 logistic regression WoE baseline.",
                    "acceptance_criteria": "is_baseline=true present in ablation_matrix",
                }
            ],
            "conditions": ["Add EXP-0 baseline"],
            "rework_target_phase": "SCIENTIFIC_RESEARCH",
            "approved_at_utc": "2026-12-10T01:00:00Z",
        }
        verdict = run_architect_pre_implementation_gate(rejected_art, schema_path=schema_p)
        self.assertFalse(verdict.passed)

    def test_tabular_multimodal_and_dlops_gates(self):
        rng = np.random.default_rng(42)
        tr = pd.DataFrame({
            "cif_hash": [f"c_{i}" for i in range(100)],
            "ts": pd.date_range("2024-01-01", periods=100, freq="D"),
            "score_feat": rng.normal(0, 1, 100),
            "target": rng.integers(0, 2, 100),
        })
        va = pd.DataFrame({
            "cif_hash": [f"v_{i}" for i in range(50)],
            "ts": pd.date_range("2024-06-01", periods=50, freq="D"),
            "score_feat": rng.normal(0, 1, 50),
            "target": rng.integers(0, 2, 50),
        })
        self.assertTrue(run_leakage_gate(tr, va, "target", "ts", "cif_hash", ["score_feat"]).passed)

        y_true = np.array([0, 1] * 100)
        y_prob = np.where(y_true == 1, 0.96, 0.04)
        self.assertTrue(run_evaluation_and_fairness_gate(y_true, y_prob, y_prob).passed)

        self.assertTrue(
            run_nlp_leakage_and_eval_gate(
                ["Keluhan kartu debit tertelan di ATM cabang Jakarta."],
                ["Permohonan penutupan rekening tabungan nasabah."],
                np.array([0, 1]),
                np.array([0, 1]),
            ).passed
        )
        self.assertTrue(
            run_cv_integrity_and_eval_gate(
                ["h1"], ["h2"], ["cif1"], ["cif2"], "cv_ekyc_liveness", ekyc_apcer=0.005, ekyc_bpcer=0.02
            ).passed
        )
        self.assertTrue(
            run_genai_eval_and_safety_gate(
                ["Sesuai POJK 11/2022 [chunk:01], kredit lancar ditetapkan berdasarkan prospek usaha."],
                0.98, 0.90, 0.96, 0.01, 50, 50
            ).passed
        )
        ref_e = rng.normal(1.0, 0.1, (64, 32))
        cur_e = rng.normal(1.01, 0.1, (64, 32))
        self.assertTrue(
            run_dlops_training_and_serving_gate(
                "generative_text", [0.96, 0.962], 0, 50.0, 80.0, "vllm", 1e-5, 0.003, 1500.0, 400.0, ref_e, cur_e
            ).passed
        )

    def test_orchestrator_faang_architect_human_gates_graph_and_receipt(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            shutil.copytree(ROOT / ".neon/knowledge", ws / ".neon/knowledge")
            shutil.copytree(ROOT / "schemas", ws / "schemas")

            ex = NeonPipelineExecutor(ws)
            ex.init_run("run-demo-001", ROOT / "examples/prds/01_credit_scoring_psak71.md")

            art_dir = ws / ".neon/runs/run-demo-001/artifacts"
            (art_dir / "research_plan.json").write_text(
                json.dumps(_sample_valid_research_plan("run-demo-001"), indent=2),
                encoding="utf-8",
            )

            # 1. Interactive sparring discussion with FAANG Principal Architect
            disc = ex.discuss_with_architect(
                "run-demo-001",
                "Should we start with monotonic WoE Logistic Regression before LightGBM for PSAK 71 PD?",
            )
            self.assertEqual(disc["agent"], "faang-principal-architect")

            # 2. Advances to GATE_H1_DATA_ACCESS
            st = ex.step("run-demo-001", mode="dry-run")
            st = ex.step("run-demo-001", mode="dry-run")
            self.assertEqual(st["phase"], "GATE_H1_DATA_ACCESS")
            self.assertEqual(st["outcome"], "AWAITING_HUMAN")

            # 3. Approve Gate H1 -> advances to GATE_PRE_IMPL_APPROVAL
            ex.approve_gate("run-demo-001", "GATE_H1_DATA_ACCESS", "dpo@neonbank.co.id", "UU PDP verified")
            while True:
                st = ex.step("run-demo-001", mode="dry-run")
                if st["outcome"] in ("AWAITING_ARCHITECT_APPROVAL", "AWAITING_HUMAN"):
                    break
            self.assertEqual(st["phase"], "GATE_PRE_IMPL_APPROVAL")
            self.assertEqual(st["outcome"], "AWAITING_ARCHITECT_APPROVAL")

            # 4. FAANG Principal Architect issues Pre-Implementation Approval
            ex.record_architect_approval(
                "run-demo-001",
                "FEATURE_ENGINEERING",
                "APPROVED",
                "Bar-Raiser approved: EXP-0 WoE baseline, FMEA RPNs mitigated, and OOT split verified.",
            )
            while True:
                st = ex.step("run-demo-001", mode="dry-run")
                if st["outcome"] == "AWAITING_HUMAN":
                    break
            self.assertEqual(st["phase"], "GATE_H2_PROMOTION")

            # 5. Approve Gate H2 -> seals Ed25519 receipt & updates Experiment Graph
            ex.approve_gate("run-demo-001", "GATE_H2_PROMOTION", "mrm@neonbank.co.id", "MRM approved")
            while True:
                st = ex.step("run-demo-001", mode="dry-run")
                if st["outcome"] == "VERIFIED":
                    break

            receipt = ws / ".neon/runs/run-demo-001/model-receipt.json"
            self.assertTrue(receipt.exists())
            self.assertTrue(NeonPipelineExecutor.verify_receipt(receipt))

            kg = NeonExperimentGraph(ws / ".neon/graph")
            self.assertIn("Run:run-demo-001", kg.nodes)
            self.assertIn("FMEARisk:credit_scoring:FM-1", kg.nodes)
            self.assertIn("ArchitectDecision:run-demo-001:FEATURE_ENGINEERING", kg.nodes)

    def test_pre_tool_guard_blocks_holdout_for_non_evaluator(self):
        hook = ROOT / ".claude/hooks/pre_tool_guard.py"
        ev = json.dumps({"tool_name": "Read", "tool_input": {"file_path": ".neon/holdout/test.parquet"}})
        res = subprocess.run(
            [sys.executable, str(hook)],
            input=ev,
            text=True,
            capture_output=True,
            env={"NEON_AGENT_ROLE": "ml-engineer"},
            check=True,
        )
        out = json.loads(res.stdout)
        self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_v080_setup_and_pixel_agents_assets(self):
        doc_res = subprocess.run(
            [sys.executable, str(ROOT / "scripts/neon_doctor.py")],
            capture_output=True,
            text=True,
            check=True,
        )
        diag = json.loads(doc_res.stdout)
        self.assertTrue(diag["healthy"], msg=f"neon_doctor unhealthy: {diag}")
        self.assertTrue(diag["checks"]["setup_script_sh"])
        self.assertTrue(diag["checks"]["setup_script_ps1"])
        self.assertTrue(diag["checks"]["pixel_agents_layout"])
        self.assertTrue(diag["checks"]["pixel_agents_roster"])
        self.assertTrue(diag["checks"]["pixel_agents_directories_template"])
        self.assertTrue(diag["checks"]["pixel_agents_skip_permissions_off"])

        layout = json.loads((ROOT / ".pixel-agents/office_layout_neon_factory.json").read_text(encoding="utf-8"))
        roster = json.loads((ROOT / ".pixel-agents/roster_neon_6_agents.json").read_text(encoding="utf-8"))
        claude_roles = {p.stem for p in (ROOT / ".claude/agents").glob("*.md")}
        desk_roles = {d["agentRole"] for d in layout["desks"]}
        roster_roles = {a["agentRole"] for a in roster["agents"]}
        self.assertEqual(desk_roles, claude_roles)
        self.assertEqual(roster_roles, claude_roles)
