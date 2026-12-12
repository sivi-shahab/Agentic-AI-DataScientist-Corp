"""Single source of truth for Neon skills: agent -> task -> skill, and every upstream skill kept in neon-skills/vendor/.

Library layout (all inside this repo, nothing read from outside at runtime):
  neon-skills/inhouse/<name>/   written by us for this factory (preferred for core tasks)
  neon-skills/vendor/<name>/    verbatim copies of upstream skills (dev library; status in UPSTREAM)
Only skills referenced in AGENT_TASK_SKILLS are installed into .claude/skills/ and preloaded into agents.
"""
from pathlib import Path

LIB = Path(__file__).resolve().parent  # neon-skills/
_HOME = Path.home()
_USER = _HOME / ".claude/skills"
_PLUG = _HOME / ".claude/plugins/cache"
_PRIV = _PLUG / "privacy-data-protection-skills/privacy-skills-complete/1.0.0/skills"
_CCPP = _PLUG / "claude-code-plugins-plus"
_MLFLOW = _HOME / ".cache/uv/archive-v0/Qy5R7ZmhqPE7bglm/mlflow/assistant/skills"  # mlflow-skinny 3.16.1, Apache-2.0

AGENT_TASK_SKILLS: dict[str, dict[str, list[str]]] = {
    "faang-principal-architect": {
        "GATE_PRE_IMPL_APPROVAL (design review)": ["architect-review"],
        "Design decisions / ADR": ["architecture-decision-records"],
        "IT Product Manager (product_brief)": ["product-capability"],
        "AI Security (threat_model)": ["stride-analysis-patterns", "threat-mitigation-mapping", "attack-tree-construction"],
    },
    "data-scientist": {
        "PROBLEM_FRAMING + DATA_PROFILING (masked-view spec, UU PDP PII)": ["neon-pii-uupdp"],
        "DATA_CONTRACT_PARITY (DataOps, quality)": ["data-quality-frameworks"],
        "Lineage": ["data-lineage-tracking"],
        "EDA + SCIENTIFIC_RESEARCH": ["statistical-analysis"],
        "LEAKAGE_GUARD + FEATURE_LEAKAGE_RECHECK (OOT splits)": ["neon-leakage-oot"],
        "Insight (EDA -> decision-grade findings)": ["neon-insight"],
        "Visualization + storytelling (Risk Committee, MRM, business)": ["neon-viz-storytelling", "data-storytelling"],
        "Power BI dashboards (portfolio / model insight, on-prem PBIP)": ["neon-powerbi"],
    },
    "ml-engineer": {
        "FEATURE_ENGINEERING + MODELING + INFERENCE_OPTIMIZATION (MLOps)": ["neon-mlops"],
        "MODELING (MLflow tracking setup)": ["mlflow-onboarding"],
        "Feature pipeline orchestration": ["airflow-dag-patterns"],
        "INFRA_GITOPS_RELEASE (DevOps)": ["deployment-pipeline-design", "helm-chart-scaffolding", "k8s-security-policies"],
        "CI tests": ["python-testing-patterns"],
    },
    "evaluator-calibrator": {
        "EVALUATION_HOLDOUT (OOT, calibration)": ["statistical-analysis"],
        "EXPLAINABILITY_FAIRNESS (SHAP, reason codes)": ["neon-reason-codes"],
        "EXPLAINABILITY_FAIRNESS (AIR, equalized odds)": ["validating-ai-ethics-and-fairness"],
        "MONITORING (PSI/CSI drift, delayed labels)": ["neon-drift-psi"],
        "MONITORING (serving SLO)": ["slo-implementation"],
        "MONITORING (GenAI trace metrics)": ["querying-mlflow-metrics"],
        "GenAI red-team": ["llm-evaluation"],
    },
    "mrm-reviewer": {
        "MRM_REVIEW (security)": ["security-review"],
        "MRM_REVIEW (privacy, UU PDP)": ["ai-model-privacy-audit", "gdpr-data-handling", "neon-pii-uupdp"],
        "MRM_REVIEW (production readiness)": ["production-audit"],
    },
    "neon-supervisor": {
        "STALLED/BLOCKED diagnosis": ["incident-runbook-templates"],
        "Escalation handoff": ["on-call-handoff-patterns"],
        "Post-incident review": ["postmortem-writing"],
    },
}

# On-demand tier: installed + locked in .claude/skills/ but NOT preloaded (keeps agent context small).
# The agent reads `.claude/skills/<name>/SKILL.md` with Read only when the task needs it.
ON_DEMAND: dict[str, dict[str, list[str]]] = {
    "data-scientist": {
        "Data warehouse (dbt Core)": ["neon-dbt", "using-dbt-for-analytics-engineering", "running-dbt-commands",
                                     "adding-dbt-unit-test"],
        "Local analytics on masked extracts (DuckDB)": ["neon-duckdb"],
        "Data catalog + lineage (DataHub, OpenLineage)": ["neon-data-catalog"],
        "Dataset / pipeline versioning (DVC)": ["neon-dvc"],
    },
    "ml-engineer": {
        "Ingestion (dlt)": ["neon-dlt"],
        "Batch processing (Spark)": ["spark-optimization"],
        "Streaming features (Kafka, Flink)": ["neon-streaming"],
        "AutoML challengers (AutoGluon)": ["neon-autogluon"],
        "Pipeline versioning (DVC)": ["neon-dvc"],
        "Deep learning training + DLOps (PyTorch)": ["neon-dl-training", "pytorch-patterns", "pytorch-lightning"],
        "Model compression (distillation, pruning)": ["knowledge-distillation", "model-pruning"],
        "NLP Bahasa Indonesia (complaints, chat, transcripts)": ["neon-nlp-id", "huggingface-tokenizers",
                                                                 "sentence-transformers"],
        "Speech-to-text (call center audio)": ["whisper"],
        "Computer vision e-KYC (KTP OCR, face match, liveness)": ["neon-cv-kyc", "segment-anything", "vision-sft"],
        "LLM fine-tuning (LoRA/QLoRA, SFT/DPO)": ["peft", "lora-qlora-recipes", "trl-fine-tuning"],
        "LLM serving on-prem": ["vllm", "llama-cpp", "gguf"],
        "RAG + structured output": ["neon-llm-rag", "rag-implementation", "embedding-strategies",
                                    "hybrid-search-implementation", "faiss", "qdrant", "prompt-engineering-patterns",
                                    "outlines", "instructor"],
    },
    "evaluator-calibrator": {
        "NLP evaluation (macro-F1, dialect slices)": ["neon-nlp-id"],
        "CV / e-KYC evaluation (CER/WER, APCER/BPCER)": ["neon-cv-kyc"],
        "GenAI evaluation + red-team": ["neon-llm-rag", "lm-evaluation-harness", "llamaguard", "prompt-guard"],
    },
}

# Skills already living in the repo's .claude/skills/ (not managed here).
REPO_NATIVE = {"architect-review", "neon-run"}

# upstream skill -> (source dir on this dev box, status, note).
# status: preload | on_demand | deferred | rejected | library   (only preload/on_demand can be installed)
_P, _O, _D, _R, _L = "preload", "on_demand", "deferred", "rejected", "library"
INSTALLABLE = {_P, _O}
UPSTREAM: dict[str, tuple[Path, str, str]] = {
    # ~/.claude/skills (community, mostly no license stated)
    "architecture-decision-records": (_USER / "architecture-decision-records", _P, "skip the brew adr-tools block"),
    "product-capability": (_USER / "product-capability", _P, "ECC hand-off skills may be absent"),
    "stride-analysis-patterns": (_USER / "stride-analysis-patterns", _P, ""),
    "threat-mitigation-mapping": (_USER / "threat-mitigation-mapping", _P, ""),
    "attack-tree-construction": (_USER / "attack-tree-construction", _P, "add AI/ML attack trees"),
    "data-quality-frameworks": (_USER / "data-quality-frameworks", _P, "GX from internal mirror; L85-120 garbled"),
    "statistical-analysis": (_USER / "statistical-analysis", _P, ""),
    "airflow-dag-patterns": (_USER / "airflow-dag-patterns", _P, "references use S3/HTTP sensors"),
    "deployment-pipeline-design": (_USER / "deployment-pipeline-design", _P, "references deploy imperatively"),
    "helm-chart-scaffolding": (_USER / "helm-chart-scaffolding", _P, "helm lint/template only"),
    "k8s-security-policies": (_USER / "k8s-security-policies", _P, "PSP obsolete; GitOps only"),
    "python-testing-patterns": (_USER / "python-testing-patterns", _P, "plugins from internal mirror"),
    "slo-implementation": (_USER / "slo-implementation", _P, ""),
    "llm-evaluation": (_USER / "llm-evaluation", _P, "local judge/BERTScore weights only"),
    "security-review": (_USER / "security-review", _P, "OWASP, CC BY-SA 4.0"),
    "gdpr-data-handling": (_USER / "gdpr-data-handling", _P, "map to UU PDP"),
    "production-audit": (_USER / "production-audit", _P, "web-app oriented"),
    "incident-runbook-templates": (_USER / "incident-runbook-templates", _P, "rollback = git revert"),
    "on-call-handoff-patterns": (_USER / "on-call-handoff-patterns", _P, "replace SaaS channels"),
    "postmortem-writing": (_USER / "postmortem-writing", _P, "template 1 missing"),
    "product-lens": (_USER / "product-lens", _D, "startup framing; mode 3 implies installs"),
    "data-storytelling": (_USER / "data-storytelling", _P, "SaaS examples; references/ not installed"),
    "kpi-dashboard-design": (_USER / "kpi-dashboard-design", _L, "SaaS KPIs, red/green; distilled into neon-powerbi"),
    "dashboard-builder": (_USER / "dashboard-builder", _R, "Grafana ops monitoring, not credit risk"),
    "academic-plotting": (_USER / "academic-plotting", _R, "calls Gemini cloud API; matplotlib part distilled"),
    "mlflow": (_USER / "mlflow", _L, "Orchestra Research, MIT; not reviewed; 704 lines"),
    "gitops-workflow": (_USER / "gitops-workflow", _R, "public-URL kubectl apply, curl|bash install, prints admin secret"),
    "ml-pipeline-workflow": (_USER / "ml-pipeline-workflow", _R, "auto deploy/rollback/retrain bypasses H2/H3"),
    "dataset-curation": (_USER / "dataset-curation", _R, "LLM fine-tuning only; see neon-leakage-oot"),
    "quantized-export": (_USER / "quantized-export", _R, "LLM-only quantization; see neon-mlops"),
    "prometheus-configuration": (_USER / "prometheus-configuration", _R, "infra metrics only; see neon-drift-psi"),
    # plugin caches
    "data-lineage-tracking": (_PRIV / "data-lineage-tracking", _P, "Apache-2.0"),
    "ai-model-privacy-audit": (_PRIV / "ai-model-privacy-audit", _P, "Apache-2.0; no canary injection without H1"),
    "pii-detection-pipeline": (_PRIV / "pii-detection-pipeline", _R, "raw matches kept, unsalted hash, US-only, Macie; see neon-pii-uupdp"),
    "validating-ai-ethics-and-fairness": (_CCPP / "ai-ethics-validator/1.24.0/skills/validating-ai-ethics-and-fairness", _P, "MIT; threshold change = H3"),
    "explaining-machine-learning-models": (_CCPP / "model-explainability-tool/1.21.0/skills/explaining-machine-learning-models", _R, "stub, Bash(cmd:*); see neon-reason-codes"),
    "engineering-features-for-machine-learning": (_CCPP / "feature-engineering-toolkit/1.23.0/skills/engineering-features-for-machine-learning", _R, "stub, Bash(cmd:*); see neon-mlops"),
    "visualizing-data": (_PLUG / "ai-design-components/ui-data-skills/76551b7b19eb/skills/visualizing-data", _L,
                         "MIT; React/web oriented; npm installs"),
    "creating-data-visualizations": (
        _CCPP / "data-visualization-creator/1.21.0/skills/creating-data-visualizations", _R, "stub, Bash(cmd:*)"),
    # dbt Labs official skills (dbt-agent-marketplace/dbt 1.4.1, Apache-2.0)
    **{s: (_PLUG / "dbt-agent-marketplace/dbt/1.4.1/skills" / s, _O, "Apache-2.0; skip dbt Cloud/MCP/hub sections")
       for s in ["using-dbt-for-analytics-engineering", "running-dbt-commands", "adding-dbt-unit-test"]},
    "troubleshooting-dbt-job-errors": (_PLUG / "dbt-agent-marketplace/dbt/1.4.1/skills/troubleshooting-dbt-job-errors",
                                       _L, "Apache-2.0; dbt Cloud API centric; Iron Rule distilled into neon-dbt"),
    "using-dbt-state": (_PLUG / "dbt-agent-marketplace/dbt/1.4.1/skills/using-dbt-state", _R,
                        "paid SaaS, sends SQL to dbt Labs"),
    "dbt-transformation-patterns": (_USER / "dbt-transformation-patterns", _L,
                                    "carries raw email to marts, deprecated tests:; distilled into neon-dbt"),
    "spark-optimization": (_USER / "spark-optimization", _O, "replace s3:// with internal paths"),
    "spark-engineer": (_PLUG / "fullstack-dev-skills/fullstack-dev-skills/0.4.20/skills/spark-engineer", _L,
                       "MIT; L121 partition advice wrong (use 128-256 MB / 2-4 tasks per core)"),
    "streaming-data": (_PLUG / "ai-design-components/infrastructure-skills/76551b7b19eb/skills/streaming-data", _L,
                       "MIT; min.isr=1 + in-memory dedup anti-patterns, deprecated Flink API; see neon-streaming"),
    "ingesting-data": (_PLUG / "ai-design-components/infrastructure-skills/76551b7b19eb/skills/ingesting-data", _L,
                       "MIT; AWS/SaaS centric, plaintext DB password example; see neon-dlt"),
    "building-automl-pipelines": (_CCPP / "automl-pipeline-builder/1.25.0/skills/building-automl-pipelines", _R,
                                  "no AutoGluon, reads raw rows, pickle export; see neon-autogluon"),
    # using-duckdb (power-bi-agentic-development/etl) is GPL-3.0 + Fabric-only: NOT vendored; see neon-duckdb.
    # Power BI skills (power-bi-agentic-development 26.40.6) are GPL-3.0 and Service/Fabric-centric: NOT vendored.
    # Their guidance is rewritten in our own words in inhouse/neon-powerbi.
    "implementing-mlops": (_PLUG / "ai-design-components/devops-skills/76551b7b19eb/skills/implementing-mlops", _R, "auto retrain/rollback, pickle, SaaS; see neon-mlops"),
    # official MLflow skills (github.com/mlflow/skills) from the local mlflow-skinny 3.16.1 package
    "mlflow-onboarding": (_MLFLOW / "mlflow-onboarding", _P, "autolog(log_models=False); drop Databricks/doc URLs"),
    "querying-mlflow-metrics": (_MLFLOW / "querying-mlflow-metrics", _P, "internal tracking server only"),
    **{s: (_MLFLOW / s, _D, "GenAI pack: localise judges/PII/Databricks first") for s in [
        "agent-evaluation", "build-a-scorer", "instrumenting-with-mlflow-tracing", "fix-agent-issue", "debug-agent",
        "analyze-mlflow-trace", "analyze-mlflow-chat-session", "retrieving-mlflow-traces"]},
    "mlflow-agent": (_MLFLOW / "mlflow-agent", _R, "router only"),
    "searching-mlflow-docs": (_MLFLOW / "searching-mlflow-docs", _R, "fetches the public docs site"),
    "sagemaker-mlflow": (_MLFLOW / "sagemaker-mlflow", _R, "AWS"),
    # NLP / CV / DL / LLM batch (2026-12-12). Shared rule for all: public pip/git clone -> internal mirror, hub IDs ->
    # internal registry paths + HF_HUB_OFFLINE=1, no trust_remote_code, telemetry off, PII masked first (see neon-*).
    "pytorch-patterns": (_USER / "pytorch-patterns", _O, "no license; L292/394 .pt state_dict -> safetensors"),
    "pytorch-lightning": (_USER / "pytorch-lightning", _O, "MIT; L186 .ckpt is pickle: internal only, ship safetensors/ONNX"),
    "knowledge-distillation": (_USER / "knowledge-distillation", _O, "MIT; L30-38 git clone + wandb, L63/324 hub IDs"),
    "model-pruning": (_USER / "model-pruning", _O, "MIT; L30-40 git clone wanda/sparsegpt -> internal mirror"),
    "huggingface-tokenizers": (_USER / "huggingface-tokenizers", _O, "MIT; hub IDs -> local paths"),
    "sentence-transformers": (_USER / "sentence-transformers", _O, "MIT; hub names -> local; OpenAI only a comparison"),
    "segment-anything": (_USER / "segment-anything", _O, "MIT; L58-74 wget pickle .pth: use HF SamModel local/ONNX"),
    "whisper": (_USER / "whisper", _O, "MIT; L56/76 OpenAI CDN pickle -> faster-whisper local; L62/66 print raw transcripts; L245 OpenAI"),
    "vision-sft": (_USER / "vision-sft", _O, "no license; conceptual VLM LoRA; local base model"),
    "clip": (_USER / "clip", _L, "MIT; clip.load downloads pickled JIT .pt (core API); low KYC value"),
    "blip-2": (_USER / "blip-2", _L, "MIT; hub-heavy multi-GB captioning, weak for KTP OCR"),
    "llava": (_USER / "llava", _L, "MIT; archived repo clone, Gradio demo.launch could expose KTP/selfie"),
    "peft": (_USER / "peft", _O, "MIT; L220 push_to_hub: forbidden, keep save_pretrained"),
    "lora-qlora-recipes": (_USER / "lora-qlora-recipes", _O, "no license; L25/164 point to skills we do not have"),
    "trl-fine-tuning": (_USER / "trl-fine-tuning", _O, "MIT; load_dataset hub -> local json; report_to='none'"),
    "unsloth": (_USER / "unsloth", _R, "stub; refs = scraped docs with push_to_hub + wandb"),
    "vllm": (_USER / "vllm", _O, "MIT; L312-314 suggests trust-remote-code: forbidden; docker :latest -> internal image"),
    "llama-cpp": (_USER / "llama-cpp", _O, "MIT; brew/git clone/huggingface-cli -> internal mirror; CPU fallback"),
    "gguf": (_USER / "gguf", _O, "MIT; git clone + huggingface-cli -> internal; OpenAI client localhost only"),
    "speculative-decoding": (_USER / "speculative-decoding", _L, "MIT; research repos, refs torch.load w/o weights_only"),
    "long-context": (_USER / "long-context", _L, "MIT; RoPE/YaRN research, not needed for policy RAG"),
    "outlines": (_USER / "outlines", _O, "MIT; L222-224 models.openai forbidden; hub IDs -> local"),
    "instructor": (_USER / "instructor", _O, "MIT; ~20 cloud examples: only from_openai(base_url=internal vLLM)"),
    "dspy": (_USER / "dspy", _L, "MIT; cloud LM default, outdated APIs, optimizers burn many LM calls"),
    "rag-implementation": (_USER / "rag-implementation", _O, "no license; L66-90 cloud quickstart -> local LLM/bge/Qdrant"),
    "embedding-strategies": (_USER / "embedding-strategies", _O, "no license; L25-31/57 push Voyage/OpenAI -> local model"),
    "hybrid-search-implementation": (_USER / "hybrid-search-implementation", _O, "no license; mask NIK before BM25"),
    "faiss": (_USER / "faiss", _O, "MIT; L173-177 allow_dangerous_deserialization (pickle) forbidden: write_index"),
    "qdrant": (_USER / "qdrant", _O, "MIT; L416 Qdrant Cloud forbidden; set QDRANT__TELEMETRY_DISABLED=true"),
    "chroma": (_USER / "chroma", _L, "MIT; telemetry on by default, default ONNX model downloads, OpenAI; Qdrant/FAISS cover it"),
    "prompt-engineering-patterns": (_USER / "prompt-engineering-patterns", _O, "no license; ChatAnthropic quickstart -> internal endpoint"),
    "lm-evaluation-harness": (_USER / "lm-evaluation-harness", _O, "MIT; local pretrained= paths + HF_*_OFFLINE; --allow_code_execution sandbox only"),
    "llamaguard": (_USER / "llamaguard", _O, "MIT skill, Llama license weights (legal); no huggingface-cli login"),
    "prompt-guard": (_USER / "prompt-guard", _O, "MIT skill, Llama license weights (legal); 512-token truncation"),
    "nemo-guardrails": (_USER / "nemo-guardrails", _L, "MIT; engine openai/gpt-4, dangling refs, Presidio lacks NIK/NPWP"),
    **{s: (_CCPP / p, _R, "MIT; stub, Bash(cmd:*), no code") for s, p in {
        "processing-computer-vision-tasks": "computer-vision-processor/1.21.0/skills/processing-computer-vision-tasks",
        "analyzing-text-with-nlp": "nlp-text-analyzer/1.22.0/skills/analyzing-text-with-nlp",
        "analyzing-text-sentiment": "sentiment-analysis-tool/1.22.0/skills/analyzing-text-sentiment",
        "optimizing-deep-learning-models": "deep-learning-optimizer/1.23.0/skills/optimizing-deep-learning-models",
        "adapting-transfer-learning-models": "transfer-learning-adapter/1.22.0/skills/adapting-transfer-learning-models",
        "building-neural-networks": "neural-network-builder/1.20.0/skills/building-neural-networks"}.items()},
}

# How a preloaded VENDOR skill is installed: SKILL.md only unless every file was reviewed. In-house = whole dir.
FULL_DIR_REVIEWED = {"attack-tree-construction", "data-lineage-tracking", "querying-mlflow-metrics"}


def library_path(skill: str) -> Path:
    inhouse = LIB / "inhouse" / skill
    return inhouse if inhouse.is_dir() else LIB / "vendor" / skill


def install_mode(skill: str) -> str:
    return "dir" if (LIB / "inhouse" / skill).is_dir() or skill in FULL_DIR_REVIEWED else "skill_md"


def agent_skills(agent: str) -> list[str]:
    """Flatten an agent's task map into a de-duplicated, ordered skill list."""
    return list(dict.fromkeys(s for skills in AGENT_TASK_SKILLS[agent].values() for s in skills))


def on_demand_skills(agent: str) -> list[str]:
    return list(dict.fromkeys(s for skills in ON_DEMAND.get(agent, {}).values() for s in skills))


def preload_set() -> list[str]:
    """Every skill installed into .claude/skills/: preloaded + on-demand."""
    wanted = {s for a in AGENT_TASK_SKILLS for s in agent_skills(a)}
    wanted |= {s for a in ON_DEMAND for s in on_demand_skills(a)}
    return sorted(wanted - REPO_NATIVE)
