---
name: neon-reason-codes
description: In-house explainability playbook for credit decisions - SHAP / WoE points-below-max attribution, adverse-action reason codes in Bahasa Indonesia, stability checks, and the explainability part of explainability_fairness.json. Use for evaluator-calibrator EXPLAINABILITY_FAIRNESS.
---

# Neon explainability & reason codes

Replaces open-source explainability skills that were empty stubs with wildcard Bash grants.
Regulatory basis: the agent definitions cite POJK 11/2022; the credit-scoring meeting flagged POJK 22/2023 (consumer
protection) as the likely basis. Cite whichever Compliance confirms, and record it in the artifact.

## 1. Attribution method by model type
| Model | Method | Why |
|---|---|---|
| WoE logistic scorecard (`EXP-0`) | Points below max per characteristic: `max_points(char) - points(char, applicant)` | Exact, auditable, no approximation |
| GBM (LightGBM/XGBoost, monotone) | TreeSHAP with `feature_perturbation="interventional"` on a background sample from `train` (>= 1,000 rows, `seed=42`) | Exact for trees; interventional avoids leaking correlations |
| Other | KernelSHAP only with Architect approval; report the approximation error | Slow and approximate |
Attribute on the **log-odds** scale; never on the calibrated probability (calibration is monotone but not additive).

## 2. Reason codes (adverse action)
- Rank features by their negative contribution for **declined / adversely affected** applicants; return the top 4.
- Map each feature to a fixed, Compliance-approved code and Bahasa Indonesia text, e.g.
  `RC03 | Rasio utang terhadap pendapatan terlalu tinggi`. One feature -> one code; group correlated features
  (e.g. all utilization features) under one code so the customer is not told the same thing twice.
- Never use protected or proxy attributes (gender, religion, ethnicity, region-as-proxy) as a reason.
- Reason text must contain no PII and no raw values (run `scan_text_for_pii`); say "terlalu tinggi", not the number.

## 3. Checks for `explainability_fairness.json` (explainability part)
| Check | Pass criterion |
|---|---|
| Additivity | `abs(sum(SHAP) + base_value - model_logit) <= 1e-6` per row |
| Monotonic sanity | Sign of attribution matches the declared monotone constraint for every constrained feature |
| Stability | Top-4 reason set identical for >= 95% of rows when the background sample seed changes |
| Coverage | 100% of declined OOT applicants receive >= 1 reason code |
| Code table | Every model feature maps to exactly one reason code |
Report aggregate results only (global importance, pass rates), never per-applicant rows with identifiers.
