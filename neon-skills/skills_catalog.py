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

# Skills already living in the repo's .claude/skills/ (not managed here).
REPO_NATIVE = {"architect-review", "neon-run"}

# upstream skill -> (source dir on this dev box, status, note). status: preload | deferred | rejected | library
_P, _D, _R, _L = "preload", "deferred", "rejected", "library"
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


def preload_set() -> list[str]:
    return sorted({s for a in AGENT_TASK_SKILLS for s in agent_skills(a)} - REPO_NATIVE)
