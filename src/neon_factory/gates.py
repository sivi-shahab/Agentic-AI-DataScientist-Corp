from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import jsonschema
import numpy as np
import pandas as pd
from scipy.stats import ks_2samp
from sklearn.metrics import roc_auc_score

from neon_factory.config import BankingGateThresholds

REQUIRED_CRISP_MLQ_DIMENSIONS = (
    "business_and_data_understanding",
    "data_preparation_and_leakage",
    "modeling_and_reproducibility",
    "evaluation_and_calibration",
    "deployment_and_parity",
    "monitoring_and_drift",
)


@dataclass
class GateVerdict:
    gate_name: str
    passed: bool
    metrics: dict[str, Any] = field(default_factory=dict)
    violations: list[str] = field(default_factory=list)

    @property
    def status(self) -> str:
        return "PASS" if self.passed else "FAIL"


def validate_artifact_schema(artifact: dict[str, Any], schema_path: Path) -> GateVerdict:
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    validator = jsonschema.Draft202012Validator(schema)
    errors = [f"{list(e.path)}: {e.message}" for e in validator.iter_errors(artifact)]
    return GateVerdict(gate_name=f"schema:{schema_path.name}", passed=len(errors) == 0, violations=errors)


def run_research_plan_fmea_and_crisp_gate(
    research_plan: dict[str, Any],
    root_dir: Path,
    schema_path: Path | None = None,
    thresholds: BankingGateThresholds | None = None,
) -> GateVerdict:
    cfg = thresholds or BankingGateThresholds()
    violations: list[str] = []

    if schema_path is not None and schema_path.exists():
        sv = validate_artifact_schema(research_plan, schema_path)
        violations.extend(sv.violations)

    cited_refs = research_plan.get("cited_knowledge_refs", [])
    if not cited_refs:
        violations.append("research_plan must cite at least one playbook from .neon/knowledge/")
    for ref in cited_refs:
        ref_path = (root_dir / ref).resolve()
        if not ref_path.exists():
            violations.append(f"Cited knowledge ref does not exist: '{ref}'")
        elif "4_archives" in ref.replace("\\", "/"):
            violations.append(f"Deprecated archive playbook cited in active run: '{ref}'")

    ablation = research_plan.get("ablation_matrix", [])
    has_baseline = any(bool(exp.get("is_baseline", False)) for exp in ablation)
    if not has_baseline:
        violations.append("ablation_matrix must contain at least one interpretable baseline (is_baseline=true)")

    fmea_entries = research_plan.get("fmea_register", [])
    if len(fmea_entries) < cfg.min_fmea_entries:
        violations.append(f"FMEA register requires >= {cfg.min_fmea_entries} failure modes; got {len(fmea_entries)}")

    max_rpn = 0
    high_rpn_count = 0
    for item in fmea_entries:
        fm_id = item.get("fm_id", "UNKNOWN")
        sev = int(item.get("severity", 0))
        occ = int(item.get("occurrence", 0))
        det = int(item.get("detection", 0))
        rpn = int(item.get("rpn", -1))
        expected_rpn = sev * occ * det
        if rpn != expected_rpn:
            violations.append(f"FMEA '{fm_id}' RPN mismatch: declared {rpn} != {sev}*{occ}*{det} ({expected_rpn})")
        max_rpn = max(max_rpn, expected_rpn)
        if expected_rpn > cfg.max_unmitigated_fmea_rpn:
            high_rpn_count += 1
            mitigation = str(item.get("mitigation_control", "")).strip()
            gate_ref = str(item.get("automated_gate_ref", "")).strip()
            if len(mitigation) < 10 or not gate_ref:
                violations.append(
                    f"High-RPN FMEA '{fm_id}' (RPN={expected_rpn} > {cfg.max_unmitigated_fmea_rpn}) lacks concrete mitigation_control and automated_gate_ref"
                )

    checklist = research_plan.get("crisp_mlq_checklist", {})
    verified_dims = 0
    for dim in REQUIRED_CRISP_MLQ_DIMENSIONS:
        entry = checklist.get(dim)
        if not isinstance(entry, dict):
            violations.append(f"Missing CRISP-ML(Q) checklist dimension: '{dim}'")
            continue
        status = entry.get("status", "UNADDRESSED")
        evidence = str(entry.get("verification_evidence", "")).strip()
        if status not in ("VERIFIED", "PLANNED_WITH_GATE"):
            violations.append(f"CRISP-ML(Q) '{dim}' has invalid/unaddressed status '{status}'")
        elif len(evidence) < 8:
            violations.append(f"CRISP-ML(Q) '{dim}' requires concrete verification_evidence")
        else:
            verified_dims += 1

    return GateVerdict(
        gate_name="research_plan_fmea_crisp",
        passed=len(violations) == 0,
        metrics={
            "cited_playbooks": len(cited_refs),
            "fmea_entries": len(fmea_entries),
            "max_fmea_rpn": max_rpn,
            "high_rpn_mitigated_count": high_rpn_count,
            "crisp_mlq_verified_dimensions": verified_dims,
        },
        violations=violations,
    )


def run_architect_pre_implementation_gate(
    approval_artifact: dict[str, Any],
    expected_target_phase: str = "FEATURE_ENGINEERING",
    schema_path: Path | None = None,
) -> GateVerdict:
    violations: list[str] = []

    if schema_path is not None and schema_path.exists():
        sv = validate_artifact_schema(approval_artifact, schema_path)
        violations.extend(sv.violations)

    if approval_artifact.get("reviewer_agent") != "faang-principal-architect":
        violations.append("Pre-implementation approval must be issued by 'faang-principal-architect'")

    actual_phase = approval_artifact.get("target_phase")
    if actual_phase != expected_target_phase:
        violations.append(
            f"Pre-implementation approval target_phase mismatch: got '{actual_phase}', expected '{expected_target_phase}'"
        )

    verdict = approval_artifact.get("verdict")
    if verdict not in ("APPROVED", "APPROVED_WITH_CONDITIONS"):
        violations.append(f"Pre-implementation gate blocked: architect verdict is '{verdict}'")

    checks = approval_artifact.get("faang_bar_raiser_checks", {})
    for check_name, passed in checks.items():
        if not bool(passed):
            violations.append(f"FAANG Bar-Raiser check failed: '{check_name}' is false")

    directives = approval_artifact.get("delegated_agent_directives", [])
    if not directives:
        violations.append("faang-principal-architect must provide at least one delegated_agent_directive")

    return GateVerdict(
        gate_name="architect_pre_implementation",
        passed=len(violations) == 0,
        metrics={
            "verdict": verdict,
            "target_phase": actual_phase,
            "bar_raiser_checks_passed": sum(1 for v in checks.values() if bool(v)),
            "delegated_directives_count": len(directives),
        },
        violations=violations,
    )


def compute_psi(expected: np.ndarray, actual: np.ndarray, buckets: int = 10) -> float:
    quantiles = np.linspace(0, 1, buckets + 1)
    bins = np.unique(np.quantile(expected, quantiles))
    if len(bins) < 3:
        return 0.0
    exp_counts, _ = np.histogram(expected, bins=bins)
    act_counts, _ = np.histogram(actual, bins=bins)
    exp_pct = np.clip(exp_counts / max(len(expected), 1), 1e-6, 1.0)
    act_pct = np.clip(act_counts / max(len(actual), 1), 1e-6, 1.0)
    return float(np.sum((act_pct - exp_pct) * np.log(act_pct / exp_pct)))


def compute_ece(y_true: np.ndarray, y_prob: np.ndarray, n_bins: int = 10) -> float:
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(y_true)
    for i in range(n_bins):
        mask = (y_prob >= bins[i]) & (y_prob < bins[i + 1] if i < n_bins - 1 else y_prob <= bins[i + 1])
        if np.any(mask):
            ece += (np.sum(mask) / n) * abs(float(np.mean(y_true[mask])) - float(np.mean(y_prob[mask])))
    return float(ece)


def run_pii_scan_dataframe(df: pd.DataFrame, max_sample_rows: int = 2000) -> list[str]:
    from neon_factory.security import find_luhn_pans, scan_text_for_pii

    violations: list[str] = []
    forbidden_cols = {
        "nik", "ktp", "npwp", "passport", "no_paspor",
        "full_name", "nama_lengkap", "phone", "no_hp", "email",
        "account_number", "no_rekening", "card_number", "pan", "cvv",
    }
    if len(df) > max_sample_rows:
        half = max_sample_rows // 2
        sampled_df = pd.concat(
            [df.head(half // 2), df.tail(half // 2), df.sample(n=half, random_state=42)],
            ignore_index=True,
        )
    else:
        sampled_df = df

    for col in df.columns:
        if col.lower() in forbidden_cols:
            violations.append(f"Forbidden raw PII column name: '{col}'")
        if pd.api.types.is_object_dtype(df[col]) or pd.api.types.is_string_dtype(df[col]):
            sample = sampled_df[col].dropna().astype(str)
            if sample.empty:
                continue
            joined = "\n".join(sample.tolist())
            if sample.str.contains(r"\b\d{16}\b", regex=True).any():
                violations.append(f"Potential unmasked 16-digit NIK detected in column '{col}'")
            if find_luhn_pans(joined):
                violations.append(f"Potential unmasked payment card PAN (Luhn-valid) detected in column '{col}'")
            for pii_hit in scan_text_for_pii(joined):
                if pii_hit not in ("pii:indonesian_nik_16",) and not pii_hit.startswith("pii:payment_card_pan"):
                    violations.append(f"Potential raw PII ({pii_hit}) detected in column '{col}'")
    return violations


def run_leakage_gate(
    train_df: pd.DataFrame,
    val_df: pd.DataFrame,
    target_col: str,
    time_col: str,
    entity_col: str,
    feature_cols: list[str],
    thresholds: BankingGateThresholds | None = None,
) -> GateVerdict:
    cfg = thresholds or BankingGateThresholds()
    violations = run_pii_scan_dataframe(train_df) + run_pii_scan_dataframe(val_df)

    if pd.to_datetime(train_df[time_col]).max() >= pd.to_datetime(val_df[time_col]).min():
        violations.append("Temporal leakage: max(train_time) >= min(val_time)")

    overlap = len(set(train_df[entity_col]).intersection(set(val_df[entity_col])))
    if overlap > 0:
        violations.append(f"Entity overlap: {overlap} entities appear in both train and val")

    y_tr = train_df[target_col].to_numpy()
    for col in feature_cols:
        s = pd.to_numeric(train_df[col], errors="coerce").fillna(0.0).to_numpy()
        if np.std(s) > 0 and np.std(y_tr) > 0:
            corr = abs(float(np.corrcoef(s, y_tr)[0, 1]))
            if corr > cfg.max_single_feature_corr:
                violations.append(f"Target proxy suspect '{col}': |corr|={corr:.4f} > {cfg.max_single_feature_corr}")
            auc = float(roc_auc_score(y_tr, s))
            auc = max(auc, 1.0 - auc)
            if auc > cfg.max_single_feature_auc:
                violations.append(f"Target proxy suspect '{col}': univariate AUC={auc:.4f} > {cfg.max_single_feature_auc}")

    return GateVerdict(
        gate_name="leakage_guard",
        passed=len(violations) == 0,
        metrics={"entity_overlap": overlap, "checked_features": len(feature_cols)},
        violations=violations,
    )


def run_evaluation_and_fairness_gate(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    train_prob: np.ndarray,
    protected_attr: np.ndarray | None = None,
    decision_threshold: float = 0.5,
    thresholds: BankingGateThresholds | None = None,
) -> GateVerdict:
    cfg = thresholds or BankingGateThresholds()
    violations: list[str] = []

    auc = float(roc_auc_score(y_true, y_prob))
    gini = 2.0 * auc - 1.0
    ks = float(ks_2samp(y_prob[y_true == 1], y_prob[y_true == 0]).statistic)
    ece = compute_ece(y_true, y_prob)
    psi = compute_psi(train_prob, y_prob)

    if auc < cfg.min_roc_auc:
        violations.append(f"ROC-AUC {auc:.4f} < {cfg.min_roc_auc}")
    if gini < cfg.min_gini:
        violations.append(f"Gini {gini:.4f} < {cfg.min_gini}")
    if ks < cfg.min_ks:
        violations.append(f"KS {ks:.4f} < {cfg.min_ks}")
    if ece > cfg.max_ece:
        violations.append(f"ECE {ece:.4f} > {cfg.max_ece}")
    if psi > cfg.max_psi:
        violations.append(f"PSI {psi:.4f} > {cfg.max_psi}")

    di_ratio = 1.0
    if protected_attr is not None:
        preds = (y_prob >= decision_threshold).astype(int)
        rates = [float(np.mean(preds[protected_attr == g])) for g in np.unique(protected_attr)]
        if rates and max(rates) > 0:
            di_ratio = min(rates) / max(rates)
            if di_ratio < cfg.min_disparate_impact_ratio:
                violations.append(f"Disparate Impact Ratio {di_ratio:.4f} < {cfg.min_disparate_impact_ratio}")

    return GateVerdict(
        gate_name="evaluation_holdout",
        passed=len(violations) == 0,
        metrics={
            "roc_auc": round(auc, 6),
            "gini": round(gini, 6),
            "ks": round(ks, 6),
            "ece": round(ece, 6),
            "psi": round(psi, 6),
            "disparate_impact_ratio": round(di_ratio, 6),
        },
        violations=violations,
    )
