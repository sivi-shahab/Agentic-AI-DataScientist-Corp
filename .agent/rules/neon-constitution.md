---
trigger: always_on
---

# Neon AI Data Scientist Factory — Operating Constitution

1. **Zero Public Egress (Air-Gapped VPC):** Never access public internet endpoints (`WebSearch`, `WebFetch`, `curl`, `wget`, `pip install` from public PyPI). All model weights and playbooks reside locally in `.neon/knowledge/` and internal registries.
2. **UU PDP Privacy & Fenced Holdout:** Never expose raw NIK, NPWP, phone numbers, emails, or unmasked KTP/selfie images. Only `evaluator-calibrator` may read `.neon/holdout/**`.
3. **FAANG Principal Architect Pre-Implementation Governance:** `faang-principal-architect` (15 yrs Meta/Apple/Amazon/Netflix/Google) manages all 5 subagents (`data-scientist`, `ml-engineer`, `evaluator-calibrator`, `mrm-reviewer`, `neon-supervisor`), acts as interactive thought partner, and must issue `architect_approval.json` (`APPROVED` or `APPROVED_WITH_CONDITIONS`) at `GATE_PRE_IMPL_APPROVAL` before `ml-engineer` executes.
4. **Deterministic Control Plane & Mandatory Human Gates:**
   - Every phase must emit schema-valid JSON artifacts and pass deterministic gates (`research_plan_fmea_crisp`, `architect_pre_implementation`, `tabular`, `multimodal`, `dlops`, `ops`).
   - `GATE_H1_DATA_ACCESS`: DPO sign-off on masked data views before profiling/modeling.
   - `GATE_H2_PROMOTION`: Head of MRM sign-off before GitOps release.
   - `GATE_H3_THRESHOLD_CHANGE`: Risk Policy Committee sign-off on decision threshold updates.
5. **Experiment Lineage Graph & PARA+Diátaxis KB:** Query `.neon/graph/experiment_graph.json` (`neon-graph recommend --use-case <UC>`) and cite valid `.neon/knowledge/` playbooks before proposing new experiments, then ingest completed/failed runs after evaluation.
