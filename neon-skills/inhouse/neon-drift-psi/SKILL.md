---
name: neon-drift-psi
description: In-house model monitoring playbook for credit scoring - PSI/CSI computation, score and feature drift thresholds, delayed-label performance tracking, calibration drift, and escalation (no auto-retrain). Use for the MONITORING phase (monitoring_spec.json).
---

# Neon drift monitoring (PSI/CSI, delayed labels)

Replaces open-source monitoring skills that covered only infrastructure metrics or auto-retrained on drift.

## 1. PSI / CSI
`PSI = sum_i (a_i - e_i) * ln(a_i / e_i)` over bins, where `e_i` = share in the reference (validation fold of the
approved model) and `a_i` = share in the monitored window.
- Bins: 10 deciles of the **reference** score; reuse the same edges forever for that model version. Features: the
  WoE bins from `feature_spec.json` (CSI). Add a separate bin for missing.
- Empty bins: floor shares at `1e-4` before the log; report the floor count.
- Minimum window size: 1,000 applications; below that, report "insufficient volume", not a PSI.

## 2. Thresholds (`monitoring_spec.json`)
| Signal | Warning | Critical | Source |
|---|---|---|---|
| Score PSI | 0.10 | 0.25 | agent definition; gate `max_psi` = 0.20 in `config.py` for release |
| Feature CSI (top features) | 0.10 | 0.25 | |
| Approval-rate shift | ±5 pp vs reference | ±10 pp | Risk Policy to confirm |
| Embedding cosine drift (text/RAG) | 0.15 | | agent definition |
| Calibration: predicted PD / observed DR | outside 0.9–1.1 portfolio | outside 0.8–1.2 per grade | meeting decision |
| Discrimination on matured cohorts | Gini drop > 5 pp vs validation | below floor 0.40 | `min_gini` |

## 3. Delayed labels
- Early-warning proxies (available in 3–6 months): DPD30 at 3 months-on-book, DPD60 at 6 MOB, first-payment default.
- Full-label performance (Gini/KS on `default_90dpd_12m`) only for cohorts with >= 12 months on book.
- Always report by monthly application cohort, never pooled across maturities.

## 4. Escalation (never automatic)
- Warning: note in the monthly monitoring report to `mrm-reviewer`.
- Critical, or two consecutive warnings: open an incident to `faang-principal-architect` + Head of MRM.
- Any retrain is a new run through the whole pipeline (`GATE_PRE_IMPL_APPROVAL` ... `GATE_H2_PROMOTION`); any cut-off
  change needs `GATE_H3_THRESHOLD_CHANGE`. No auto-retrain, auto-rollback, or auto-threshold-adjust.
- Monitoring outputs are aggregates only; no applicant-level rows or identifiers leave the scoring zone.
