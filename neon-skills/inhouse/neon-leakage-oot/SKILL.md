---
name: neon-leakage-oot
description: In-house leakage and out-of-time split playbook for Indonesian credit scoring - temporal OOT splits, point-in-time checks, target-proxy and cif_hash overlap tests, and the exact thresholds enforced by the factory gates. Use for data-scientist LEAKAGE_GUARD and FEATURE_LEAKAGE_RECHECK, and SCIENTIFIC_RESEARCH split design.
---

# Neon leakage guard & OOT splits

Thresholds come from `src/neon_factory/config.py`; if this file and the config disagree, the config wins.

## 1. Split design (record in `problem_framing.json` and `research_plan.json`)
- Split by **application date**, never randomly. Default for a 12-month default target:
  `train` = oldest window, `validation` = next 6 months, `OOT` (= holdout, read only by `evaluator-calibrator`) = the
  most recent mature window. Example (credit-scoring meeting, `.scratch/meeting-credit-scoring/04_notulen.md`): train 2021-01..2023-06, val 2023-07..2023-12, OOT 2024.
- **Label maturity:** an application is labelable only when `application_ts + performance_window <= snapshot_date`
  (12 months for `default_90dpd_12m`). Immature rows are excluded, not labeled good.
- **Customer isolation:** a `cif_hash` appears in exactly one partition. When a customer has applications in
  several windows, keep the row in the earliest partition it falls in, and drop it from later ones (record the count).

## 2. Checks and gate thresholds (`leakage_audit.json`)
| Check | Fails when | Config key |
|---|---|---|
| Temporal overlap | any `application_ts` in train >= min(val) or val >= min(OOT) | (structural) |
| Point-in-time | any feature with `available_ts >= application_ts`; SLIK snapshot older than 35 days at `application_ts` | (structural) |
| Shared customer | `cif_hash` overlap between any two partitions > 0 | (structural) |
| Target proxy (correlation) | `abs(corr(feature, target)) > 0.95` | `max_single_feature_corr` |
| Target proxy (single-feature AUC) | `AUC(feature alone) > 0.98` | `max_single_feature_auc` |
| Text near-duplicate | 5-gram Jaccard >= 0.85 across partitions | `max_text_jaccard_overlap` |
| Image duplicate | identical pHash across partitions | (structural) |
Also flag (warning, needs a written justification) any single-feature AUC > 0.80 and any feature whose name or
lineage points to post-disbursement data: `dpd_*`, `collect*`, `writeoff*`, `restruktur*`, `kol_*` after
`application_ts`, `payment_*` of the same facility.

## 3. Post-outcome traps specific to Indonesian credit data
- SLIK OJK `kolektibilitas` of the **same** facility is post-outcome; only other facilities, snapshot before application.
- Restructuring flags (POJK covid-relief era) are outcomes, not predictors, for the facility being scored.
- Reject inference: rejected applicants have no label; never impute them as good. Document the bias instead.
- Pre-approved / top-up offers are decided by an older model: the offer flag leaks that model's score.

## 4. FEATURE_LEAKAGE_RECHECK (after `ml-engineer` builds features)
Re-run sections 2–3 on the FINAL `feature_spec.json`; write `feature_leakage_audit.json` with
`auditor_agent: "data-scientist"`, `feature_spec_sha256` (SHA-256 of the file bytes), `passed`, `violations`.
Never edit `feature_spec.json`; report and let `ml-engineer` rework. Never soften a finding to unblock a plan.
