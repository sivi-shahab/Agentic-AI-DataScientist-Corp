from __future__ import annotations

import numpy as np

from neon_factory.config import BankingGateThresholds
from neon_factory.gates import GateVerdict


def compute_embedding_cosine_drift(ref_embeddings: np.ndarray, cur_embeddings: np.ndarray) -> float:
    ref_mean = np.mean(ref_embeddings, axis=0)
    cur_mean = np.mean(cur_embeddings, axis=0)
    denom = float(np.linalg.norm(ref_mean) * np.linalg.norm(cur_mean))
    if denom == 0.0:
        return 0.0
    cos_sim = float(np.dot(ref_mean, cur_mean) / denom)
    return max(0.0, 1.0 - cos_sim)


def run_dlops_training_and_serving_gate(
    modality: str,
    seed_run_metrics: list[float],
    nan_inf_step_count: int,
    peak_vram_gb: float,
    total_vram_gb: float,
    compiled_runtime: str,
    parity_max_abs_diff: float,
    llm_kl_divergence: float | None,
    p99_e2e_ms: float,
    ttft_p99_ms: float | None,
    ref_embeddings: np.ndarray,
    cur_embeddings: np.ndarray,
    thresholds: BankingGateThresholds | None = None,
) -> GateVerdict:
    cfg = thresholds or BankingGateThresholds()
    violations: list[str] = []

    if len(seed_run_metrics) < 2:
        violations.append("DLOps reproducibility requires >= 2 deterministic seed runs")
        metric_std = 0.0
    else:
        metric_std = float(np.std(seed_run_metrics))
        if metric_std > cfg.max_reproducibility_metric_std:
            violations.append(
                f"Non-deterministic DL training: metric std {metric_std:.5f} > {cfg.max_reproducibility_metric_std}"
            )

    if nan_inf_step_count > 0:
        violations.append(f"Mixed-precision numerical instability: {nan_inf_step_count} NaN/Inf gradient steps")

    vram_ratio = (peak_vram_gb / total_vram_gb) if total_vram_gb > 0 else 1.0
    if vram_ratio > cfg.max_vram_utilization_ratio:
        violations.append(
            f"GPU VRAM ceiling exceeded: {peak_vram_gb:.2f}GB/{total_vram_gb:.2f}GB ({vram_ratio:.1%} > {cfg.max_vram_utilization_ratio:.0%})"
        )

    allowed_runtimes = {"tensorrt", "onnx_runtime_gpu", "triton", "vllm", "tensorrt_llm"}
    if compiled_runtime not in allowed_runtimes:
        violations.append(f"Unsupported DLOps compiled runtime '{compiled_runtime}'; expected one of {sorted(allowed_runtimes)}")

    if parity_max_abs_diff > cfg.max_dl_parity_abs_diff:
        violations.append(
            f"Compiled DL parity failure: max_abs_diff={parity_max_abs_diff:.2e} > {cfg.max_dl_parity_abs_diff:.2e}"
        )

    if modality == "generative_text":
        if llm_kl_divergence is not None and llm_kl_divergence > cfg.max_llm_kl_divergence:
            violations.append(f"Quantized/compiled LLM KL divergence {llm_kl_divergence:.4f} > {cfg.max_llm_kl_divergence}")
        if ttft_p99_ms is None or ttft_p99_ms > cfg.max_genai_ttft_p99_ms:
            violations.append(f"GenAI TTFT P99 SLA breach: {ttft_p99_ms}ms > {cfg.max_genai_ttft_p99_ms}ms")
        if p99_e2e_ms > cfg.max_genai_e2e_p99_ms:
            violations.append(f"GenAI end-to-end P99 SLA breach: {p99_e2e_ms:.1f}ms > {cfg.max_genai_e2e_p99_ms:.1f}ms")
    else:
        if p99_e2e_ms > cfg.max_cv_nlp_p99_ms:
            violations.append(f"DL ({modality}) P99 inference SLA breach: {p99_e2e_ms:.1f}ms > {cfg.max_cv_nlp_p99_ms:.1f}ms")

    emb_drift = compute_embedding_cosine_drift(ref_embeddings, cur_embeddings)
    if emb_drift > cfg.max_embedding_cosine_drift:
        violations.append(f"Latent embedding cosine drift {emb_drift:.4f} > maximum {cfg.max_embedding_cosine_drift}")

    return GateVerdict(
        gate_name="dlops_training_and_serving",
        passed=len(violations) == 0,
        metrics={
            "reproducibility_std": round(metric_std, 6),
            "vram_utilization_ratio": round(vram_ratio, 4),
            "compiled_runtime": compiled_runtime,
            "parity_max_abs_diff": parity_max_abs_diff,
            "p99_e2e_ms": p99_e2e_ms,
            "ttft_p99_ms": ttft_p99_ms,
            "embedding_cosine_drift": round(emb_drift, 6),
        },
        violations=violations,
    )
