---
name: neon-viz-storytelling
description: In-house visualization and data-storytelling playbook for credit-risk work at an Indonesian bank - chart choice per question, standard model charts (ROC/KS, calibration, vintage, PSI, reason codes), accessible styling, SCQA story structure for Risk Committee / MRM / business, and privacy rules for every visual. Use for data-scientist EDA and SCIENTIFIC_RESEARCH outputs and for any deck or report.
---

# Neon visualization & storytelling

Start from the insight (`neon-insight`), then pick the chart, then write the story. Never the other way round.

## 1. Chart choice by question
| Question | Chart | Avoid |
|---|---|---|
| Trend over time | Line (vintage curves: x = months on book, one line per vintage) | 3D, dual y-axes |
| Compare categories | Horizontal bar, sorted by value | Pie with > 3 slices |
| Distribution | Histogram / ECDF; score distribution good vs bad overlaid | Bars of means without spread |
| Part of whole over time | 100% stacked bar (approval / reject / refer mix) | Stacked areas with many series |
| Relationship | Scatter with binned means; WoE trend line per bin | Raw scatter of 1M points |
| Uncertainty | Point + 95% CI error bar | Hiding `n` |

## 2. Standard model-risk charts (reuse, do not reinvent)
| Chart | Shows | Annotation required |
|---|---|---|
| ROC + Gini | Discrimination | Gini on train / val / OOT, floor 0.40 |
| KS plot | Max separation | KS value and score where it occurs, floor 0.30 |
| Calibration (reliability) | Predicted PD vs observed default rate per decile/grade | ECE; PD/actual ratio vs 0.9–1.1 band |
| Score PSI bars | Reference vs current bin shares | PSI value vs 0.10 / 0.25 lines |
| Vintage curve | Cumulative DPD30/90 by MOB per cohort | Label maturity cut-off |
| Reason-code frequency | Top adverse reasons (Bahasa Indonesia text) | Share of declines covered |
| Fairness | Approval rate and AIR by group | AIR >= 0.80 line |

## 3. Styling rules
- One message per chart; the title states the finding ("Vintage 2023-Q3 defaults 1.8x faster"), not the axis names.
- Colorblind-safe palette (Okabe-Ito / viridis); grey for context, one accent color for the point.
- Start bar axes at zero; label directly on the chart instead of a legend when possible.
- Always show `n`, the period, the data source and the masked view name in a footnote.
- Static export: PNG/SVG at 150+ DPI with matplotlib/plotly from the internal mirror, no web fonts or CDNs.

## 4. Story structure (SCQA) per audience
| Audience | Lead with | Length |
|---|---|---|
| Risk Committee / Direksi | Decision needed + money at risk + recommendation | 1 page / 5 slides |
| MRM / validators | Evidence, limits, assumptions, test results vs floors | Full appendix |
| Business (product, collections) | What changes for them, segment actions | 3–5 slides |
Situation → Complication → Question → Answer. Then 3 supporting insights max, each with one chart. End with the
decision requested, the owner, and the risks. State caveats (label maturity, selection bias) on the slide, not only
in the appendix. Write in Bahasa Indonesia for internal committees unless asked otherwise.

## 5. Privacy and governance for every visual
- Aggregates only; suppress cells < 20 customers; no names, NIK, NPWP, phone, email, account numbers, or
  free-text samples. No individual-level scatter of identifiable customers.
- Never show holdout/OOT numbers you did not get from `evaluator-calibrator`'s report.
- Charts that support a gate decision are saved as artifacts with the data hash they were built from.
