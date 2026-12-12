---
name: neon-insight
description: In-house playbook for turning EDA and model results into decision-grade insights for an Indonesian bank - so-what framing, segment drill-downs, effect sizes, Simpson's-paradox and survivorship checks, and the insight section of eda_summary.json / research_plan.json. Use for data-scientist EDA and SCIENTIFIC_RESEARCH, and before any storytelling or dashboard.
---

# Neon insight (from numbers to decisions)

An insight = **observation + evidence + so-what + action owner**. A chart or a statistic alone is not an insight.

## 1. Insight card (one per finding, stored in `eda_summary.json` → `insights[]`)
```json
{"id": "INS-03",
 "observation": "Default rate of the 2023-Q3 vintage is 1.8x the 2022 average at 6 MOB",
 "evidence": {"metric": "DPD30@6MOB", "value": 0.054, "baseline": 0.030, "n": 18420, "ci95": [0.051, 0.057]},
 "so_what": "Training on 2021-2022 only will under-predict PD for recent vintages",
 "action": "Add vintage as a stability check; weight recent quarters; flag to Risk Policy",
 "owner": "data-scientist -> faang-principal-architect",
 "confidence": "high", "caveats": ["immature label for 2024 vintages"]}
```
Rank insights by decision impact (money at risk × confidence), not by how interesting they are. Max 5 headline insights.

## 2. Standard drill-downs for credit data
| Question | Cut | Watch for |
|---|---|---|
| Is risk stable over time? | Vintage (application month/quarter) × MOB curve | Policy or product changes, COVID restructuring era |
| Where is risk concentrated? | Product, channel, region (province), income band, loan size band | Small segments: report only n >= 100 and suppress cells < 20 |
| Is the target well defined? | Bad-rate by DPD definition (30/60/90) and observation window | Labels not yet mature |
| Is the population drifting? | Approval rate, applicant mix vs reference | Through-the-door vs booked population differences |
| Which drivers matter? | Univariate IV / WoE trend, monotonicity | IV > 0.5 is suspicious: check leakage (`neon-leakage-oot`) |

## 3. Statistical hygiene before claiming anything
- Report effect size with a confidence interval and `n`, not just a p-value. Use Wilson intervals for rates.
- Multiple comparisons: if you scan > 10 segments, apply Benjamini-Hochberg or label findings exploratory.
- **Simpson's paradox:** re-check any segment effect within product × vintage before stating it.
- **Survivorship / selection bias:** booked loans only show past approvals; rejected applicants have no outcome. Say so.
- Correlation is not a lever: phrase drivers as "associated with", unless there is an experiment or a policy change.
- Compare against the right baseline (portfolio average of the same vintage and product), not the whole book.

## 4. Privacy (UU PDP)
Insights use aggregates only. No identifiers, no individual examples ("customer X"), no cells with fewer than 20
customers; generalize region to province if a regency cell is small. Run `scan_text_for_pii` on insight text.

## 5. Hand-off
Each headline insight either becomes a hypothesis in `research_plan.json` (falsifiable, with a lift target), an FMEA
risk, or an item for the architect. Then present it with `neon-viz-storytelling`.
