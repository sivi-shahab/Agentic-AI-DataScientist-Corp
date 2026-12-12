# Reference: Deterministic Gate Thresholds & JSON Schemas

| Domain | Metrik / Aturan | Ambang Batas | Modul Penegak |
| :--- | :--- | :--- | :--- |
| **FMEA & CRISP-ML(Q)** | `RPN` tanpa mitigasi / CRISP-ML(Q) | `RPN <= 35` (atau wajib mitigasi + gate), 6/6 dimensi valid | `gates.py` (`run_research_plan_fmea_and_crisp_gate`) |
| **FAANG Pre-Impl Gate** | Bar-Raiser 5-point check & direktif agen | 5/5 checks `true` & `verdict == APPROVED` | `gates.py` (`run_architect_pre_implementation_gate`) |
| **Tabular Risk** | ROC-AUC / Gini / KS / ECE / PSI / DI | `>= 0.70` / `>= 0.40` / `>= 0.25` / `<= 0.05` / `<= 0.20` / `>= 0.80` | `gates.py` (`run_evaluation_and_fairness_gate`) |
| **NLP Bahasa** | Macro-F1 / 5-gram Jaccard / Slice Parity | `>= 0.80` / `< 0.85` / `>= 0.80` | `multimodal_gates.py` |
| **CV & e-KYC** | OCR CER / WER / APCER / BPCER | `<= 0.03` / `<= 0.08` / `<= 0.01` / `<= 0.03` | `multimodal_gates.py` |
| **GenAI RAG** | Faithfulness / Citation / Hallucination / JB | `>= 0.95` / `>= 0.95` / `<= 0.02` / `100%` | `multimodal_gates.py` |
| **DLOps GPU** | Seed Std / VRAM / Parity / TTFT P99 / Drift | `<= 0.005` / `<= 90%` / `<= 1e-4` / `<= 800ms` / `<= 0.15` | `dlops_gates.py` |
