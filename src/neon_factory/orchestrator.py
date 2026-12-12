from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

from neon_factory.config import NeonConfig
from neon_factory.gates import (
    run_architect_pre_implementation_gate,
    run_research_plan_fmea_and_crisp_gate,
    validate_artifact_schema,
)
from neon_factory.graph_kb import NeonExperimentGraph
from neon_factory.ops_gates import run_devops_policy_gate
from neon_factory.runtime_adapters import MultiRuntimeDispatcher
from neon_factory.security import (
    check_safe_model_artifact,
    compute_control_plane_snapshot,
    scan_text_for_secrets,
    validate_rollback_plan,
    validate_run_id,
    verify_audit_log_chain,
)


class Phase(str, Enum):
    INIT = "INIT"
    PROBLEM_FRAMING = "PROBLEM_FRAMING"
    GATE_H1_DATA_ACCESS = "GATE_H1_DATA_ACCESS"
    DATA_CONTRACT_PARITY = "DATA_CONTRACT_PARITY"
    DATA_PROFILING = "DATA_PROFILING"
    EDA = "EDA"
    LEAKAGE_GUARD = "LEAKAGE_GUARD"
    SCIENTIFIC_RESEARCH = "SCIENTIFIC_RESEARCH"
    GATE_PRE_IMPL_APPROVAL = "GATE_PRE_IMPL_APPROVAL"
    FEATURE_ENGINEERING = "FEATURE_ENGINEERING"
    MODELING = "MODELING"
    EVALUATION_HOLDOUT = "EVALUATION_HOLDOUT"
    EXPLAINABILITY_FAIRNESS = "EXPLAINABILITY_FAIRNESS"
    INFERENCE_OPTIMIZATION = "INFERENCE_OPTIMIZATION"
    MRM_REVIEW = "MRM_REVIEW"
    GATE_H2_PROMOTION = "GATE_H2_PROMOTION"
    GATE_H3_THRESHOLD_CHANGE = "GATE_H3_THRESHOLD_CHANGE"
    INFRA_GITOPS_RELEASE = "INFRA_GITOPS_RELEASE"
    MONITORING = "MONITORING"
    COMPLETED = "COMPLETED"


PHASE_TO_AGENT: dict[Phase, str] = {
    Phase.PROBLEM_FRAMING: "data-scientist",
    Phase.DATA_CONTRACT_PARITY: "data-scientist",
    Phase.DATA_PROFILING: "data-scientist",
    Phase.EDA: "data-scientist",
    Phase.LEAKAGE_GUARD: "data-scientist",
    Phase.SCIENTIFIC_RESEARCH: "data-scientist",
    Phase.GATE_PRE_IMPL_APPROVAL: "faang-principal-architect",
    Phase.FEATURE_ENGINEERING: "ml-engineer",
    Phase.MODELING: "ml-engineer",
    Phase.EVALUATION_HOLDOUT: "evaluator-calibrator",
    Phase.EXPLAINABILITY_FAIRNESS: "evaluator-calibrator",
    Phase.INFERENCE_OPTIMIZATION: "ml-engineer",
    Phase.MRM_REVIEW: "mrm-reviewer",
    Phase.INFRA_GITOPS_RELEASE: "ml-engineer",
    Phase.MONITORING: "ml-engineer",
}

NEXT_PHASE: dict[Phase, Phase] = {
    Phase.INIT: Phase.PROBLEM_FRAMING,
    Phase.PROBLEM_FRAMING: Phase.GATE_H1_DATA_ACCESS,
    Phase.GATE_H1_DATA_ACCESS: Phase.DATA_CONTRACT_PARITY,
    Phase.DATA_CONTRACT_PARITY: Phase.DATA_PROFILING,
    Phase.DATA_PROFILING: Phase.EDA,
    Phase.EDA: Phase.LEAKAGE_GUARD,
    Phase.LEAKAGE_GUARD: Phase.SCIENTIFIC_RESEARCH,
    Phase.SCIENTIFIC_RESEARCH: Phase.GATE_PRE_IMPL_APPROVAL,
    Phase.GATE_PRE_IMPL_APPROVAL: Phase.FEATURE_ENGINEERING,
    Phase.FEATURE_ENGINEERING: Phase.MODELING,
    Phase.MODELING: Phase.EVALUATION_HOLDOUT,
    Phase.EVALUATION_HOLDOUT: Phase.EXPLAINABILITY_FAIRNESS,
    Phase.EXPLAINABILITY_FAIRNESS: Phase.INFERENCE_OPTIMIZATION,
    Phase.INFERENCE_OPTIMIZATION: Phase.MRM_REVIEW,
    Phase.MRM_REVIEW: Phase.GATE_H2_PROMOTION,
    Phase.GATE_H2_PROMOTION: Phase.INFRA_GITOPS_RELEASE,
    Phase.GATE_H3_THRESHOLD_CHANGE: Phase.INFRA_GITOPS_RELEASE,
    Phase.INFRA_GITOPS_RELEASE: Phase.MONITORING,
    Phase.MONITORING: Phase.COMPLETED,
}


class NeonPipelineExecutor:
    def __init__(self, root_dir: Path, config: NeonConfig | None = None):
        self.root_dir = root_dir.resolve()
        self.cfg = config or NeonConfig()
        self.state_dir = self.root_dir / self.cfg.state_dir
        self.runs_dir = self.state_dir / "runs"
        self.keys_dir = self.state_dir / "keys"
        self.graph = NeonExperimentGraph(self.root_dir / self.cfg.graph_dir)
        self.dispatcher = MultiRuntimeDispatcher(self.root_dir, self.cfg.claude_provider_env, self.cfg.state_dir)

    def _run_dir(self, run_id: str) -> Path:
        validate_run_id(run_id)
        return self.runs_dir / run_id

    def _ensure_signing_key(self) -> Ed25519PrivateKey:
        env_key = os.environ.get("NEON_SIGNING_KEY_PATH")
        priv_path = Path(env_key) if env_key else (self.keys_dir / "ed25519_private.pem")
        pub_path = priv_path.parent / "ed25519_public.pem"

        if priv_path.exists():
            passphrase = os.environ.get("NEON_SIGNING_KEY_PASSPHRASE")
            pwd = passphrase.encode("utf-8") if passphrase else None
            return serialization.load_pem_private_key(priv_path.read_bytes(), password=pwd)  # type: ignore[return-value]

        priv_path.parent.mkdir(parents=True, exist_ok=True)
        sk = Ed25519PrivateKey.generate()
        passphrase = os.environ.get("NEON_SIGNING_KEY_PASSPHRASE")
        encryption = (
            serialization.BestAvailableEncryption(passphrase.encode("utf-8"))
            if passphrase
            else serialization.NoEncryption()
        )
        priv_path.write_bytes(
            sk.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, encryption)
        )
        try:
            priv_path.chmod(0o600)
        except OSError:
            pass
        pub_path.write_bytes(
            sk.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)
        )
        return sk

    def init_run(self, run_id: str, problem_path: Path, initiator: str = "system-initiator") -> dict[str, Any]:
        run_dir = self._run_dir(run_id)
        (run_dir / "artifacts").mkdir(parents=True, exist_ok=True)
        prd_text = problem_path.read_text(encoding="utf-8")
        (run_dir / "problem_statement.md").write_text(prd_text, encoding="utf-8")
        state = {
            "run_id": run_id,
            "initiator": initiator,
            "phase": Phase.PROBLEM_FRAMING.value,
            "outcome": "RUNNING",
            "spend_usd": 0.0,
            "decision_threshold": 0.5,
            "retries": {},
            "approvals": {},
            "created_at_utc": datetime.now(timezone.utc).isoformat(),
        }
        (run_dir / "state.json").write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
        return state

    def discuss_with_architect(self, run_id: str, topic: str, mode: str = "dry-run") -> dict[str, Any]:
        run_dir = self._run_dir(run_id)
        run_dir.mkdir(parents=True, exist_ok=True)
        notes_path = run_dir / "architect_discussions.jsonl"

        cli_res = None
        if mode in ("claude", "agy"):
            cli_res = self.dispatcher.execute(
                runtime=mode,
                run_id=run_id,
                agent_role="faang-principal-architect",
                prompt=(
                    f"Act as 15-year FAANG Principal AI Data Scientist Manager (Meta/Apple/Amazon/Netflix/Google). "
                    f"Discuss and challenge the user topic for run_id={run_id}."
                ),
                untrusted_context=topic,
            )

        record = {
            "ts_utc": datetime.now(timezone.utc).isoformat(),
            "run_id": run_id,
            "agent": "faang-principal-architect",
            "topic": topic,
            "faang_sparring_checklist": [
                "Google Rule #1: Is there an interpretable baseline (EXP-0) before complex models?",
                "Meta Hygiene: Are point-in-time joins, calibration (ECE <= 0.05), and offline-online parity guaranteed?",
                "Amazon Working Backwards: Does the expected business/regulatory lift justify GPU/infra cost?",
                "Netflix Causal Rigor: What quantitative result falsifies this hypothesis?",
                "Apple Privacy-by-Design: Is raw PII masked per UU PDP and holdout strictly fenced?",
            ],
            "runtime_output": cli_res["stdout"] if cli_res else "DRY_RUN_DISCUSSION_LOGGED",
        }
        with notes_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record) + "\n")
        return record

    def record_architect_approval(
        self,
        run_id: str,
        target_phase: str,
        verdict: str,
        rationale: str,
        conditions: list[str] | None = None,
        directives: list[dict[str, str]] | None = None,
        rework_target_phase: str | None = None,
        bar_raiser_checks: dict[str, bool] | None = None,
    ) -> dict[str, Any]:
        run_dir = self._run_dir(run_id)
        art_dir = run_dir / "artifacts"
        art_dir.mkdir(parents=True, exist_ok=True)
        state_path = run_dir / "state.json"
        state = json.loads(state_path.read_text(encoding="utf-8"))

        default_pass = verdict in ("APPROVED", "APPROVED_WITH_CONDITIONS")
        checks = bar_raiser_checks or {
            "google_baseline_first_verified": default_pass,
            "meta_calibration_and_parity_planned": default_pass,
            "amazon_working_backwards_roi_justified": default_pass,
            "netflix_falsifiable_hypotheses_verified": default_pass,
            "apple_privacy_by_design_verified": default_pass,
        }

        artifact = {
            "run_id": run_id,
            "reviewer_agent": "faang-principal-architect",
            "target_phase": target_phase,
            "verdict": verdict,
            "faang_bar_raiser_checks": checks,
            "architectural_guidance": rationale,
            "delegated_agent_directives": directives
            or [
                {
                    "agent_role": "ml-engineer",
                    "directive": "Fit all transformers strictly on train partition with point-in-time cutoffs.",
                    "acceptance_criteria": "Offline-vs-online parity max_abs_diff <= 1e-5",
                },
                {
                    "agent_role": "ml-engineer",
                    "directive": "Train EXP-0 interpretable baseline before challenger models with seed=42.",
                    "acceptance_criteria": "Calibrated validation ECE <= 0.05",
                },
            ],
            "conditions": conditions or [],
            "rework_target_phase": rework_target_phase,
            "approved_at_utc": datetime.now(timezone.utc).isoformat(),
        }
        (art_dir / "architect_approval.json").write_text(json.dumps(artifact, indent=2) + "\n", encoding="utf-8")

        state["approvals"][f"ARCHITECT_{target_phase}"] = {
            "approver": "faang-principal-architect",
            "verdict": verdict,
            "rationale": rationale,
            "approved_at_utc": artifact["approved_at_utc"],
        }

        if Phase(state["phase"]) == Phase.GATE_PRE_IMPL_APPROVAL:
            if verdict in ("APPROVED", "APPROVED_WITH_CONDITIONS") and all(checks.values()):
                state["phase"] = NEXT_PHASE[Phase.GATE_PRE_IMPL_APPROVAL].value
                state["outcome"] = "RUNNING"
            else:
                state["phase"] = rework_target_phase or Phase.SCIENTIFIC_RESEARCH.value
                state["outcome"] = "REWORK_REQUIRED"

        state_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
        return artifact

    def approve_gate(
        self,
        run_id: str,
        gate: str,
        approver: str,
        reason: str,
        new_threshold: float | None = None,
    ) -> dict[str, Any]:
        run_dir = self._run_dir(run_id)
        state_path = run_dir / "state.json"
        state = json.loads(state_path.read_text(encoding="utf-8"))

        approver_clean = approver.strip().lower()
        initiator_clean = str(state.get("initiator", "")).strip().lower()
        if not approver_clean:
            raise ValueError("Human gate approver identity cannot be empty.")
        if initiator_clean and approver_clean == initiator_clean:
            raise PermissionError(
                f"4-Eyes Separation of Duties violated: initiator '{approver}' cannot self-approve '{gate}'."
            )

        existing_approvals = state.get("approvals", {})
        if gate == Phase.GATE_H2_PROMOTION.value:
            h1_approver = str(existing_approvals.get(Phase.GATE_H1_DATA_ACCESS.value, {}).get("approver", "")).strip().lower()
            if h1_approver and h1_approver == approver_clean:
                raise PermissionError(
                    "4-Eyes Separation of Duties violated: GATE_H2_PROMOTION (Head of MRM) must be approved by a different officer than GATE_H1_DATA_ACCESS (DPO)."
                )

        state["approvals"][gate] = {
            "approver": approver,
            "reason": reason,
            "approved_at_utc": datetime.now(timezone.utc).isoformat(),
        }
        if new_threshold is not None:
            state["decision_threshold"] = float(new_threshold)
        curr = Phase(state["phase"])
        if curr.value == gate:
            state["phase"] = NEXT_PHASE[curr].value
            state["outcome"] = "RUNNING"
        state_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
        return state

    def _scan_artifacts_security(self, art_dir: Path) -> list[str]:
        violations: list[str] = []
        if not art_dir.exists():
            return violations
        for f in sorted(art_dir.rglob("*")):
            if not f.is_file():
                continue
            violations.extend(check_safe_model_artifact(f))
            if f.suffix.lower() in (".json", ".md", ".txt", ".yaml", ".yml"):
                txt = f.read_text(encoding="utf-8", errors="ignore")
                for hit in scan_text_for_secrets(txt):
                    violations.append(f"Artifact '{f.name}' contains prohibited secret/PAN: {hit}")
        return violations

    def seal_receipt(self, run_id: str) -> Path:
        run_dir = self._run_dir(run_id)
        art_dir = run_dir / "artifacts"
        state = json.loads((run_dir / "state.json").read_text(encoding="utf-8"))

        sec_violations = self._scan_artifacts_security(art_dir)
        if sec_violations:
            raise ValueError(f"Cannot seal receipt due to security violations: {sec_violations}")

        audit_file = run_dir / "audit_log.jsonl"
        chain_ok, audit_count, audit_head, chain_errors = verify_audit_log_chain(audit_file)
        if not chain_ok:
            raise ValueError(f"Cannot seal receipt: audit_log.jsonl chain tampered: {chain_errors}")

        sk = self._ensure_signing_key()
        pub_pem = sk.public_key().public_bytes(
            serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
        ).decode("utf-8")

        artifact_hashes = {}
        for f in sorted(art_dir.glob("*.json")):
            artifact_hashes[f.name] = hashlib.sha256(f.read_bytes()).hexdigest()

        body = {
            "run_id": run_id,
            "sealed_at_utc": datetime.now(timezone.utc).isoformat(),
            "approvals": state.get("approvals", {}),
            "decision_threshold": state.get("decision_threshold", 0.5),
            "artifact_sha256": artifact_hashes,
            "audit_entry_count": audit_count,
            "audit_chain_head_sha256": audit_head,
        }
        canonical = json.dumps(body, sort_keys=True).encode("utf-8")
        sig_b64 = base64.b64encode(sk.sign(canonical)).decode("utf-8")
        receipt = {
            **body,
            "signature_algorithm": "Ed25519",
            "public_key_pem": pub_pem,
            "signature_b64": sig_b64,
        }
        receipt_path = run_dir / "model-receipt.json"
        receipt_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
        self.graph.ingest_run(run_dir)
        return receipt_path

    @staticmethod
    def verify_receipt(
        receipt_path: Path,
        trusted_public_key_path: Path | None = None,
    ) -> bool:
        receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
        sig = base64.b64decode(receipt["signature_b64"])
        body = {
            k: v
            for k, v in receipt.items()
            if k not in ("signature_algorithm", "public_key_pem", "signature_b64")
        }
        canonical = json.dumps(body, sort_keys=True).encode("utf-8")

        # Trust anchor resolution: NEVER blindly trust embedded public_key_pem.
        key_path = trusted_public_key_path
        if key_path is None:
            inferred = receipt_path.resolve().parents[2] / "keys" / "ed25519_public.pem"
            if inferred.exists():
                key_path = inferred
        if key_path is None or not key_path.exists():
            raise ValueError(
                "Trusted Ed25519 public key not found. Pass trusted_public_key_path (--trusted-key) to prevent self-signed receipt forgery."
            )

        trusted_pem = key_path.read_bytes()
        pk = serialization.load_pem_public_key(trusted_pem)
        assert isinstance(pk, Ed25519PublicKey)
        pk.verify(sig, canonical)

        art_dir = receipt_path.parent / "artifacts"
        for fname, expected_sha in receipt.get("artifact_sha256", {}).items():
            actual_sha = hashlib.sha256((art_dir / fname).read_bytes()).hexdigest()
            if actual_sha != expected_sha:
                raise ValueError(f"Artifact tampered: {fname}")

        # Verify audit_log.jsonl chain continuity against sealed head
        expected_head = receipt.get("audit_chain_head_sha256")
        expected_count = receipt.get("audit_entry_count", 0)
        audit_file = receipt_path.parent / "audit_log.jsonl"
        if expected_head is not None and (audit_file.exists() or expected_count > 0):
            chain_ok, actual_count, actual_head, errs = verify_audit_log_chain(audit_file)
            if not chain_ok:
                raise ValueError(f"Audit log chain tampered: {errs}")
            if actual_count != expected_count or actual_head != expected_head:
                raise ValueError(
                    f"Audit log head mismatch: expected ({expected_count}, {expected_head}), got ({actual_count}, {actual_head})"
                )

        return True

    def _run_phase_deterministic_gates(self, curr: Phase, art_dir: Path) -> list[str]:
        violations = self._scan_artifacts_security(art_dir)

        if curr == Phase.PROBLEM_FRAMING and (art_dir / "problem_framing.json").exists():
            pf = json.loads((art_dir / "problem_framing.json").read_text(encoding="utf-8"))
            sv = validate_artifact_schema(pf, self.root_dir / self.cfg.schemas_dir / "problem_framing.schema.json")
            violations.extend(sv.violations)

        if curr == Phase.SCIENTIFIC_RESEARCH and (art_dir / "research_plan.json").exists():
            rp = json.loads((art_dir / "research_plan.json").read_text(encoding="utf-8"))
            verdict = run_research_plan_fmea_and_crisp_gate(
                rp,
                root_dir=self.root_dir,
                schema_path=self.root_dir / self.cfg.schemas_dir / "research_plan.schema.json",
                thresholds=self.cfg.thresholds,
            )
            violations.extend(verdict.violations)

        if curr == Phase.INFRA_GITOPS_RELEASE:
            gm_path = art_dir / "gitops_manifest.json"
            if gm_path.exists():
                gm = json.loads(gm_path.read_text(encoding="utf-8"))
                gv = run_devops_policy_gate(gm)
                violations.extend(gv.violations)
            rb_path = art_dir / "rollback_plan.json"
            if rb_path.exists():
                rb = json.loads(rb_path.read_text(encoding="utf-8"))
                violations.extend(validate_rollback_plan(rb))

        return violations

    def step(self, run_id: str, mode: str = "dry-run") -> dict[str, Any]:
        run_dir = self._run_dir(run_id)
        art_dir = run_dir / "artifacts"
        state_path = run_dir / "state.json"
        state = json.loads(state_path.read_text(encoding="utf-8"))
        curr = Phase(state["phase"])

        # Circuit breaker: hard budget stop
        if float(state.get("spend_usd", 0.0)) >= self.cfg.max_run_budget_usd:
            state["outcome"] = "BUDGET_STOP"
            state["last_gate_violations"] = [
                f"Run spend ${state['spend_usd']:.2f} reached/exceeded max_run_budget_usd ${self.cfg.max_run_budget_usd:.2f}"
            ]
            state_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
            return state

        if curr in (Phase.GATE_H1_DATA_ACCESS, Phase.GATE_H2_PROMOTION, Phase.GATE_H3_THRESHOLD_CHANGE):
            state["outcome"] = "AWAITING_HUMAN"
            state_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
            return state

        if curr == Phase.GATE_PRE_IMPL_APPROVAL:
            aa_path = art_dir / "architect_approval.json"
            if not aa_path.exists():
                if mode in ("claude", "agy"):
                    snap_before = compute_control_plane_snapshot(self.root_dir)
                    res = self.dispatcher.execute(
                        runtime=mode,
                        run_id=run_id,
                        agent_role="faang-principal-architect",
                        prompt=(
                            f"Review problem_framing.json, leakage_audit.json, and research_plan.json for run_id={run_id}. "
                            f"Emit artifacts/architect_approval.json for target_phase=FEATURE_ENGINEERING."
                        ),
                    )
                    state["spend_usd"] = round(float(state.get("spend_usd", 0.0)) + float(res.get("cost_usd", 0.0)), 4)
                    if compute_control_plane_snapshot(self.root_dir) != snap_before:
                        state["outcome"] = "SECURITY_VIOLATION"
                        state["last_gate_violations"] = ["Control-plane file tampered during faang-principal-architect execution."]
                        state_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
                        return state
                if not aa_path.exists():
                    state["outcome"] = "AWAITING_ARCHITECT_APPROVAL"
                    state_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
                    return state

            aa = json.loads(aa_path.read_text(encoding="utf-8"))
            verdict = run_architect_pre_implementation_gate(
                aa,
                expected_target_phase="FEATURE_ENGINEERING",
                schema_path=self.root_dir / self.cfg.schemas_dir / "architect_approval.schema.json",
            )
            if not verdict.passed:
                state["outcome"] = "REJECTED_BY_ARCHITECT"
                state["last_gate_violations"] = verdict.violations
                state_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
                return state

            state["phase"] = NEXT_PHASE[curr].value
            state["outcome"] = "RUNNING"
            state_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
            return state

        if curr == Phase.COMPLETED:
            state["outcome"] = "VERIFIED"
            state_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
            self.seal_receipt(run_id)
            return state

        agent_role = PHASE_TO_AGENT[curr]
        if mode in ("claude", "agy"):
            snap_before = compute_control_plane_snapshot(self.root_dir)
            prd_ctx = (run_dir / "problem_statement.md").read_text(encoding="utf-8") if (run_dir / "problem_statement.md").exists() else None
            res = self.dispatcher.execute(
                runtime=mode,
                run_id=run_id,
                agent_role=agent_role,
                prompt=f"Execute phase {curr.value} for run_id={run_id}.",
                untrusted_context=prd_ctx if curr == Phase.PROBLEM_FRAMING else None,
            )
            state["spend_usd"] = round(float(state.get("spend_usd", 0.0)) + float(res.get("cost_usd", 0.0)), 4)

            if compute_control_plane_snapshot(self.root_dir) != snap_before:
                state["outcome"] = "SECURITY_VIOLATION"
                state["last_gate_violations"] = [
                    f"Control-plane integrity violation detected after agent '{agent_role}' in phase '{curr.value}'."
                ]
                state_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
                return state

            if res.get("exit_code", 0) != 0:
                retries = state.setdefault("retries", {})
                retries[curr.value] = int(retries.get(curr.value, 0)) + 1
                if retries[curr.value] >= self.cfg.max_retries_per_phase:
                    state["outcome"] = "STALLED"
                    state["escalated_to"] = "neon-supervisor"
                    state["last_gate_violations"] = [
                        f"Agent '{agent_role}' failed {retries[curr.value]} times (exit_code={res['exit_code']}); escalated to neon-supervisor."
                    ]
                state_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
                return state

        violations = self._run_phase_deterministic_gates(curr, art_dir)
        if violations:
            state["outcome"] = "STALLED"
            state["last_gate_violations"] = violations
            state_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
            return state

        state["phase"] = NEXT_PHASE[curr].value
        state_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
        if Phase(state["phase"]) == Phase.COMPLETED:
            return self.step(run_id, mode=mode)
        return state


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="neon-orchestrator")
    p.add_argument("--root", default=".")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init")
    p_init.add_argument("--run-id", required=True)
    p_init.add_argument("--problem", required=True)
    p_init.add_argument("--initiator", default="system-initiator")

    p_run = sub.add_parser("run")
    p_run.add_argument("--run-id", required=True)
    p_run.add_argument("--mode", choices=["claude", "agy", "dry-run"], default="claude")

    p_disc = sub.add_parser("discuss")
    p_disc.add_argument("--run-id", required=True)
    p_disc.add_argument("--topic", required=True)
    p_disc.add_argument("--mode", choices=["claude", "agy", "dry-run"], default="dry-run")

    p_arch = sub.add_parser("architect-approve")
    p_arch.add_argument("--run-id", required=True)
    p_arch.add_argument("--target-phase", default="FEATURE_ENGINEERING")
    p_arch.add_argument("--verdict", choices=["APPROVED", "APPROVED_WITH_CONDITIONS", "REJECTED_REWORK"], required=True)
    p_arch.add_argument("--rationale", required=True)

    p_app = sub.add_parser("approve")
    p_app.add_argument("--run-id", required=True)
    p_app.add_argument("--gate", required=True)
    p_app.add_argument("--approver", required=True)
    p_app.add_argument("--reason", required=True)
    p_app.add_argument("--new-threshold", type=float, default=None)

    p_ver = sub.add_parser("verify")
    p_ver.add_argument("--receipt", required=True)
    p_ver.add_argument("--trusted-key", default=None, help="Path to trusted Ed25519 public key PEM")

    args = p.parse_args(argv)
    ex = NeonPipelineExecutor(Path(args.root))

    if args.cmd == "init":
        print(json.dumps(ex.init_run(args.run_id, Path(args.problem), initiator=args.initiator), indent=2))
        return 0
    if args.cmd == "discuss":
        print(json.dumps(ex.discuss_with_architect(args.run_id, args.topic, mode=args.mode), indent=2))
        return 0
    if args.cmd == "architect-approve":
        print(json.dumps(ex.record_architect_approval(args.run_id, args.target_phase, args.verdict, args.rationale), indent=2))
        return 0
    if args.cmd == "run":
        while True:
            st = ex.step(args.run_id, mode=args.mode)
            if st["outcome"] in (
                "AWAITING_HUMAN",
                "AWAITING_ARCHITECT_APPROVAL",
                "REJECTED_BY_ARCHITECT",
                "REWORK_REQUIRED",
                "VERIFIED",
                "STALLED",
                "BUDGET_STOP",
                "SECURITY_VIOLATION",
            ):
                print(json.dumps(st, indent=2))
                return 0
    if args.cmd == "approve":
        print(json.dumps(ex.approve_gate(args.run_id, args.gate, args.approver, args.reason, args.new_threshold), indent=2))
        return 0
    if args.cmd == "verify":
        tk = Path(args.trusted_key) if args.trusted_key else None
        ok = ex.verify_receipt(Path(args.receipt), trusted_public_key_path=tk)
        print(json.dumps({"verified": ok, "receipt": args.receipt}))
        return 0 if ok else 1
    return 1


if __name__ == "__main__":
    sys.exit(main())
