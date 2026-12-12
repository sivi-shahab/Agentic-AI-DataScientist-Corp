# Neon — Air-Gapped Banking AI Data Scientist Factory (`v0.9.0`)

Production-grade multi-agent AI Data Scientist Factory designed for Indonesian Banking (`OJK POJK 11/2022`, `PSAK 71`, `UU PDP`, `BI-FAST/QRIS`, `ISO/IEC 30107-3`) featuring:
- **FAANG Principal AI Data Scientist Manager (`faang-principal-architect`):** 15 years of leadership across **Meta, Apple, Amazon, Netflix, and Google**. Acts as an interactive sparring/thought partner (`discuss`), cross-agent manager across all 5 subagents, and mandatory **Pre-Implementation Approval Authority** (`GATE_PRE_IMPL_APPROVAL` -> `architect_approval.json`) before heavy feature engineering, modeling, or deployment begins.
- **Visual Mission Control via [Pixel Agents](https://github.com/pixel-agents-hq/pixel-agents):** Real-time pixel-art office interface to observe all 6 Claude Code agents and sub-agents, receive Human Gate approval bubbles, and monitor context health bars.
- **Modalities:** Tabular Risk & Fraud/AML, DLOps (GPU DDP/FSDP/LoRA, TensorRT, Triton, vLLM), NLP (Bahasa Indonesia), Computer Vision (OCR & e-KYC Liveness), and Generative AI (Citation-Grounded RAG & Red-Team Guardrails).
- **Knowledge Architecture (PARA + Diátaxis + Zettelkasten):** Structured offline playbooks under `.neon/knowledge/` (`1_projects`, `2_areas`, `3_resources/{tutorials,how_to_guides,reference,explanation}`, `4_archives`) paired with deterministic causal experiment lineage (`neon_factory.graph_kb`).
- **Automated FMEA & CRISP-ML(Q) Governance:** Schema-enforced Failure Mode & Effects Analysis (`RPN = Severity × Occurrence × Detection`) and 6-phase CRISP-ML(Q) checklist verification inside `research_plan.json`.
- **Dual-Runtime Execution & Cryptographic Governance:** Native support for **Claude Code** (`.claude/`) and **Antigravity / AGY** (`.agent/`), SHA-256 tamper-evident audit hash chain, Ed25519 signed `model-receipt.json`, and mandatory Human Gates (`H1`, `H2`, `H3`).

---

## End-to-End Orchestration Flow

```mermaid
flowchart LR
    classDef gov fill:#291f14,stroke:#f59e0b,stroke-width:2px,color:#fef3c7
    classDef human fill:#381a27,stroke:#f43f5e,stroke-width:2px,color:#ffe4e6
    classDef design fill:#1e293b,stroke:#38bdf8,stroke-width:2px,color:#f8fafc
    classDef impl fill:#1e293b,stroke:#10b981,stroke-width:2px,color:#ecfdf5
    classDef rail fill:#181529,stroke:#a855f7,stroke-width:1.5px,stroke-dasharray:5 5,color:#f3e8ff

    subgraph L1["LANE 1: GOVERNANCE & APPROVAL GATES"]
        ARCH_D["faang-principal-architect<br/>Sparring: discuss()"]:::gov
        GH1{{"GATE_H1_DATA_ACCESS<br/>Human Gate #1: DPO (UU PDP)"}}:::human
        G_IMPL{{"GATE_PRE_IMPL_APPROVAL<br/>5 FAANG Bar-Raiser Checks"}}:::gov
        GH2{{"GATE_H2_PROMOTION (+H3)<br/>Human Gate #2: Head of MRM"}}:::human
    end

    subgraph L2["LANE 2: FRAMING, DATA & SCIENTIFIC DESIGN"]
        PF["1. PROBLEM_FRAMING<br/>data-scientist"]:::design
        DATA["2. CONTRACT, PROFILE & EDA<br/>Skew<=1e-5, SHA-256, PII Scan"]:::design
        LEAK["3. LEAKAGE_GUARD<br/>Temporal, CIF, Proxy, Jaccard, pHash"]:::design
        RES["4. SCIENTIFIC_RESEARCH<br/>EXP-0 + FMEA (RPN) + 6/6 CRISP-ML(Q)"]:::design
    end

    subgraph L3["LANE 3: IMPLEMENTATION, HOLDOUT & OPS"]
        BUILD["5. FE & MODELING / DLOPS<br/>seed=42, ECE<=0.05, VRAM<=90%"]:::impl
        EVAL["6. EVALUATION_HOLDOUT<br/>Sole Reader .neon/holdout/**"]:::gov
        XAI["7. XAI, FAIRNESS & PARITY<br/>SHAP, DI>=0.80, ONNX/vLLM"]:::impl
        MRM["8. MRM_REVIEW<br/>Independent Audit SR 11-7"]:::design
        PROD["9. GITOPS & DRIFT<br/>@sha256:, Zero-Egress, PSI Drift"]:::impl
    end

    subgraph L4["LANE 4: AIR-GAP SECURITY, KB & AUDIT RAIL"]
        HOOKS["pre_tool_guard.py & post_tool_audit.py<br/>Zero-Egress + Holdout Lock + SHA-256 Chain"]:::rail
        KB["PARA + Diátaxis KB & NeonExperimentGraph<br/>.neon/knowledge/ & experiment_graph.json"]:::rail
        SEAL(["COMPLETED: Ed25519 model-receipt.json"]):::impl
    end

    ARCH_D <-. "discuss()" .-> PF
    PF --> GH1
    GH1 -- "Approved" --> DATA
    DATA --> LEAK
    LEAK --> RES
    KB <-. "Playbooks & Lineage" .-> RES
    RES -- "FMEA & CRISP Pass" --> G_IMPL
    G_IMPL -- "REJECTED_REWORK" --> RES
    G_IMPL -- "APPROVED + Directives" --> BUILD
    BUILD --> EVAL
    HOOKS -. "Fenced Holdout Lock" .-> EVAL
    EVAL --> XAI
    XAI --> MRM
    MRM --> GH2
    GH2 -- "Gate H2 Approved" --> PROD
    PROD --> SEAL
    SEAL --> KB
```

---

## Automated Agent & Pixel Agents Setup

### Linux / macOS
```bash
chmod +x scripts/setup_agents.sh
./scripts/setup_agents.sh --with-pixel-agents

# Air-gapped banking environment:
./scripts/setup_agents.sh --airgap --npm-registry https://npm.bank.internal
```

### Windows (PowerShell)
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\scripts\setup_agents.ps1 -WithPixelAgents

# Air-gapped banking environment:
.\scripts\setup_agents.ps1 -Airgap -NpmRegistry "https://npm.bank.internal"
```

---

## Visual Mission Control: Pixel Agents

### Option A — VS Code Extension
1. Install **Pixel Agents** from VS Code Marketplace / Open VSX (or offline via `code --install-extension pixel-agents-*.vsix`).
2. Open the **Pixel Agents** panel beside your VS Code terminal.
3. Configure Settings:
   - `Show Workspace Folders` -> **ON**
   - `Watch All Sessions` -> **ON**
   - `Skip Permissions` -> **OFF (MANDATORY)** *(never enable `--dangerously-skip-permissions` on banking/UU PDP workloads)*.
4. Import `.pixel-agents/office_layout_neon_factory.json` via **`Layout` -> Import JSON**.

### Option B — Standalone CLI (Browser / `tmux` / Non-VS Code)
```bash
# Bind strictly to localhost loopback (banking air-gap safe)
pixel-agents --host 127.0.0.1 --port 3100

# Read-only monitor mode (no browser terminal)
pixel-agents --host 127.0.0.1 --port 3100 --no-terminal
```

---

## 4 Named Areas & 6-Agent Office Roster

| Pixel Agents Named Area | Agents | Neon Factory Agent Roles |
| :--- | :---: | :--- |
| **`Governance & Bar-Raiser`** | 3 | `faang-principal-architect`, `mrm-reviewer`, `neon-supervisor` |
| **`Data & Research Lab`** | 1 | `data-scientist` |
| **`Build & Holdout Vault`** | 2 | `ml-engineer`, `evaluator-calibrator` |
| **`XAI & GitOps Ops`** | 0 | _(kosong: XAI kini di `evaluator-calibrator`, GitOps/drift di `ml-engineer`)_ |

---

## Quickstart
```bash
PYTHONPATH=src python3 scripts/neon_doctor.py
PYTHONPATH=src python3 -m unittest discover -s tests -v
PYTHONPATH=src python3 src/neon_factory/orchestrator.py init --run-id run-kta-001 --problem examples/prds/01_credit_scoring_psak71.md
PYTHONPATH=src python3 src/neon_factory/orchestrator.py discuss --run-id run-kta-001 --topic "Review PSAK 71 PD baseline vs LightGBM" --mode claude
PYTHONPATH=src python3 src/neon_factory/orchestrator.py run --run-id run-kta-001 --mode claude
```

---

## Security & Guardrail Hardening (`v0.9.0`)

- **Fail-Closed `pre_tool_guard.py`:** Canonical path resolution blocks holdout traversal (`../.neon/holdout`, wildcards, shell `cd`), protects the entire control plane (`.claude/hooks/`, `.claude/settings.json`, `.neon/keys/`, `state.json`, `audit_log.jsonl`, `schemas/`, `src/neon_factory/`), blocks Python/Node network egress & `pip/npm` public installs, blocks `NEON_AGENT_ROLE` spoofing, blocks pickle RCE model writes (`.pkl`, `.joblib`), and blocks raw secret/PCI-PAN writes.
- **Trusted Ed25519 Key Anchor & Sealed Audit Chain:** `verify_receipt()` rejects self-signed receipt forgery by validating signatures strictly against the trusted workspace key (or explicit `--trusted-key`) and re-verifies the entire SHA-256 chain of `audit_log.jsonl` (including `tool_input_sha256` and `secret_alert_count`).
- **4-Eyes Separation of Duties & Circuit Breakers:** `approve_gate()` blocks initiator self-approval and enforces DPO (`GATE_H1_DATA_ACCESS`) != Head of MRM (`GATE_H2_PROMOTION`). `step()` enforces `max_run_budget_usd` (`BUDGET_STOP`), `max_retries_per_phase` escalation to `neon-supervisor`, control-plane snapshot integrity across both `claude` and `agy` runtimes, and `rollback_plan.json` validation.
- **Multi-Stage Zero-Egress Container & Supply Chain:** `Dockerfile.airgap` strips `curl`, `wget`, `git`, `ssh`, and `pip` from the final runtime image and isolates `.neon/holdout` into a dedicated `holdout-eval` compose profile.
- **Offline SBOM & UU PDP Transcript Hygiene:**
  ```bash
  PYTHONPATH=src python3 scripts/generate_sbom.py
  python3 scripts/purge_pixel_transcripts.py --max-age-hours 24 --dry-run
  ```
