# Neon Offline Knowledge Base Index (PARA + Diátaxis Architecture)

This knowledge base combines **PARA** (*Projects, Areas, Resources, Archives*) for lifecycle ownership with **Diátaxis** (*Tutorials, How-To Guides, Reference, Explanation*) inside `3_resources/` so subagents load only the exact cognitive mode required.

## 1. `1_projects/` — Active Initiative Context
- `1_projects/README.md`: Conventions for active sprint notes and links to `.neon/runs/<run_id>/`.

## 2. `2_areas/` — Ongoing Banking Domain Standards
- `2_areas/credit_scoring_psak71.md`: OJK POJK 11/2022 & PSAK 71 12-Month PD / LGD / EAD standards.
- `2_areas/fraud_aml_biface.md`: BI-FAST / QRIS real-time fraud (`P99 <= 50ms`) & PPATK STR standards.
- `2_areas/ekyc_cv_docai.md`: OCR KTP/NPWP (`CER <= 3%`) & ISO/IEC 30107-3 passive liveness (`APCER <= 1%`, `BPCER <= 3%`).
- `2_areas/genai_rag_compliance.md`: Grounded RAG citations (`>= 95%`), hallucination ceiling (`<= 2%`), and OWASP LLM Top 10 defenses.

## 3. `3_resources/` — Reusable Engineering Knowledge (Diátaxis)
- **Tutorials (Learning-oriented):**
  - `3_resources/tutorials/01_end_to_end_psak71_walkthrough.md`
- **How-To Guides (Task-oriented):**
  - `3_resources/how_to_guides/01_probability_calibration_and_woe.md`
  - `3_resources/how_to_guides/02_dlops_tensorrt_vllm_quantization.md`
- **Reference (Information-oriented specifications):**
  - `3_resources/reference/01_gate_thresholds_and_schemas.md`
  - `3_resources/reference/02_mrm_validation_checklist.md`
- **Explanation (Understanding-oriented regulatory & architectural rationale):**
  - `3_resources/explanation/01_uu_pdp_and_sr11_7_architecture.md`
  - `3_resources/explanation/02_faang_principal_architecture_principles.md`

## 4. `4_archives/` — Retired Models & Deprecated Playbooks
- `4_archives/README.md`: Governance policy for superseded playbooks (blocked from citation in active `research_plan.json`).
