from __future__ import annotations

import numpy as np
from scipy.stats import spearmanr

from neon_factory.gates import GateVerdict


def run_data_contract_and_skew_gate(
    offline_scores: np.ndarray,
    online_scores: np.ndarray,
    null_rates: dict[str, float],
    max_null_ceilings: dict[str, float],
    max_skew_abs_diff: float = 1e-5,
) -> GateVerdict:
    violations: list[str] = []
    max_diff = float(np.max(np.abs(offline_scores - online_scores)))
    if max_diff > max_skew_abs_diff:
        violations.append(f"Training-serving skew max_abs_diff={max_diff:.2e} > {max_skew_abs_diff:.2e}")

    for col, ceil in max_null_ceilings.items():
        actual = null_rates.get(col, 1.0)
        if actual > ceil:
            violations.append(f"Null ceiling breached on '{col}': {actual:.4f} > {ceil:.4f}")

    return GateVerdict(
        gate_name="data_contract_parity",
        passed=len(violations) == 0,
        metrics={"skew_max_abs_diff": max_diff},
        violations=violations,
    )


def run_inference_parity_and_sla_gate(
    python_scores: np.ndarray,
    compiled_scores: np.ndarray,
    p99_latency_ms: float,
    max_p99_sla_ms: float,
    max_abs_diff: float = 1e-5,
) -> GateVerdict:
    violations: list[str] = []
    diff = float(np.max(np.abs(python_scores - compiled_scores)))
    rho = float(spearmanr(python_scores, compiled_scores).statistic)
    if diff > max_abs_diff:
        violations.append(f"Inference parity max_abs_diff={diff:.2e} > {max_abs_diff:.2e}")
    if rho < 0.9999:
        violations.append(f"Spearman rank correlation {rho:.6f} < 0.9999")
    if p99_latency_ms > max_p99_sla_ms:
        violations.append(f"P99 latency {p99_latency_ms:.2f}ms > SLA {max_p99_sla_ms:.2f}ms")

    return GateVerdict(
        gate_name="inference_optimization",
        passed=len(violations) == 0,
        metrics={"parity_max_abs_diff": diff, "spearman_rho": round(rho, 6), "p99_latency_ms": p99_latency_ms},
        violations=violations,
    )


def run_devops_policy_gate(manifest: dict) -> GateVerdict:
    violations: list[str] = []
    image = str(manifest.get("image", ""))
    if "@sha256:" not in image:
        violations.append("Container image must be pinned by immutable @sha256: digest")
    if not manifest.get("runAsNonRoot", False):
        violations.append("SecurityContext must set runAsNonRoot: true")
    if not manifest.get("readOnlyRootFilesystem", False):
        violations.append("SecurityContext must set readOnlyRootFilesystem: true")
    if not manifest.get("zeroEgressNetworkPolicy", False):
        violations.append("NetworkPolicy must enforce zero public egress")
    if int(manifest.get("minReplicaCount", 0)) < 2:
        violations.append("KEDA minReplicaCount must be >= 2 for High Availability")

    return GateVerdict(
        gate_name="infra_gitops_release",
        passed=len(violations) == 0,
        metrics={"image": image, "minReplicaCount": manifest.get("minReplicaCount", 0)},
        violations=violations,
    )
