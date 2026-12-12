# Tutorial: End-to-End PSAK 71 Credit Scoring Run

1. **Inisialisasi & Diskusi Arsitek FAANG:** Jalankan `neon-orchestrator init` lalu diskusikan arsitektur dan risiko FMEA bersama `faang-principal-architect` (`neon-orchestrator discuss`).
2. **Problem Framing & Gate H1:** `data-scientist` menyusun `problem_framing.json`, lalu pipeline berhenti di `GATE_H1_DATA_ACCESS` menunggu persetujuan DPO.
3. **Profiling, EDA & Leakage Guard:** Setelah `approve --gate GATE_H1_DATA_ACCESS`, agen memverifikasi kontrak data, kebocoran temporal, dan proksi target.
4. **Scientific Research & Pre-Implementation Architect Approval:** `data-scientist` menyusun `research_plan.json` (FMEA + CRISP-ML(Q)), lalu `faang-principal-architect` meninjau dan mengeluarkan `architect_approval.json` pada `GATE_PRE_IMPL_APPROVAL` sebelum *feature engineering* & *modeling* dimulai.
5. **Modeling, Holdout & MRM Gate H2:** `evaluator-calibrator` mengevaluasi `.neon/holdout/`, `mrm-reviewer` memvalidasi kepatuhan, dan setelah `GATE_H2_PROMOTION` disetujui, `model-receipt.json` ditandatangani dengan Ed25519.
