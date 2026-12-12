from __future__ import annotations

from pydantic import BaseModel, Field


class BankingGateThresholds(BaseModel):
    # Tabular / Risk thresholds
    min_roc_auc: float = 0.70
    min_gini: float = 0.40
    min_ks: float = 0.25
    max_ece: float = 0.05
    max_psi: float = 0.20
    min_disparate_impact_ratio: float = 0.80
    max_single_feature_auc: float = 0.98
    max_single_feature_corr: float = 0.95

    # FMEA & CRISP-ML(Q) Governance thresholds
    max_unmitigated_fmea_rpn: int = 35
    min_fmea_entries: int = 3

    # NLP thresholds
    min_nlp_macro_f1: float = 0.80
    max_text_jaccard_overlap: float = 0.85

    # Computer Vision (OCR & e-KYC Liveness) thresholds
    max_ocr_cer: float = 0.03
    max_ocr_wer: float = 0.08
    max_ekyc_apcer: float = 0.01
    max_ekyc_bpcer: float = 0.03

    # Generative AI (RAG / SFT / Guardrails) thresholds
    min_rag_faithfulness: float = 0.95
    min_rag_context_recall: float = 0.85
    min_citation_precision: float = 0.95
    max_hallucination_rate: float = 0.02
    min_jailbreak_block_rate: float = 1.00
    max_output_pii_leaks: int = 0

    # DLOps (GPU Training, Compilation, Latency, Embedding Drift) thresholds
    max_reproducibility_metric_std: float = 0.005
    max_vram_utilization_ratio: float = 0.90
    max_dl_parity_abs_diff: float = 1e-4
    max_llm_kl_divergence: float = 0.01
    max_genai_ttft_p99_ms: float = 800.0
    max_genai_e2e_p99_ms: float = 3500.0
    max_cv_nlp_p99_ms: float = 120.0
    max_embedding_cosine_drift: float = 0.15


class NeonConfig(BaseModel):
    state_dir: str = ".neon"
    schemas_dir: str = "schemas"
    knowledge_dir: str = ".neon/knowledge"
    graph_dir: str = ".neon/graph"
    max_run_budget_usd: float = Field(default=25.0, gt=0)
    max_retries_per_phase: int = Field(default=3, ge=1)
    max_mrm_review_queue: int = Field(default=5, ge=1)
    claude_provider_env: dict[str, str] = Field(
        default_factory=lambda: {
            "DISABLE_TELEMETRY": "1",
            "DISABLE_ERROR_REPORTING": "1",
            "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
            "HF_HUB_OFFLINE": "1",
            "TRANSFORMERS_OFFLINE": "1",
        }
    )
    thresholds: BankingGateThresholds = Field(default_factory=BankingGateThresholds)
