---
name: neon-powerbi
description: In-house Power BI playbook for an air-gapped Indonesian bank - PBIP-as-code in git, star-schema semantic model over masked aggregate views, DAX patterns for credit-risk KPIs (default rate, NPL, approval rate, Gini/KS, PSI), fail-closed RLS, report layout rules, and review checklist. Power BI Desktop / Report Server on-prem only. Use for data-scientist insight and portfolio/model dashboards.
---

# Neon Power BI (on-prem, PBIP, aggregates only)

Written in our own words from a review of the community Power BI skills (GPL-3.0, Service/Fabric-centric, not vendored).
Scope: Power BI Desktop + Power BI Report Server inside the VPC. **No** Power BI Service, Fabric, `publish`,
publish-to-web, `az`/`fab` logins, AppSource visuals, or downloading schemas/docs.

## 1. Project as code (PBIP in git)
- Save as **PBIP**, never commit PBIX. Never unzip or patch a PBIX; convert with Desktop *Save As → PBIP*.
- `.gitignore`: `.pbi/localSettings.json`, `.pbi/cache.abf` (**cache.abf holds data: a PII leak if committed**).
- `.gitattributes`: UTF-8 without BOM, normalized line endings. Page/visual/bookmark folder names `^[\w-]+$`.
- Reports bind to the model by path (thick PBIP), not to a published dataset. Release to Report Server goes through
  the normal GitOps change after review; the agent never deploys.
- Renames: model first, then every report reference (visuals, filters, sort, conditional formatting, DAX queries).
  Validate by opening in Desktop before commit; hand-edited TMDL is unvalidated until it loads.

## 2. Data sources (Power Query)
- Source = **masked, aggregated views only** (segment × month grain). No borrower-level rows, no NIK/NPWP/phone/
  email/name columns, no `cif_hash` in visuals. Cells < 20 customers are suppressed upstream.
- Server/database are shared M parameters (no hard-coded endpoints). Fold early: select columns and filter rows first,
  custom columns last; avoid `Table.Buffer`; incremental refresh filters `RangeStart <= d < RangeEnd`.
- Name steps descriptively; debug with `Table.FirstN(..., 100)` on a dev view, never on production data.

## 3. Semantic model (TMDL)
- Star schema: monthly portfolio/score snapshot fact + conformed dims (Date, Product, Segment, Rating band, Region
  at province level, Model version). No fact-to-fact joins. Mark the date table; disable auto date/time.
- Every measure: format string (IDR currency, `0.0%` rates), display folder, description (`///` line directly above).
- Keys, rates, dates: `summarizeBy: none`; only additive amounts `sum`. Set `discourageImplicitMeasures`.
- Never change existing `lineageTag` values. Ratios are measures, never calculated columns.

## 4. DAX patterns for credit risk
```dax
Default Rate := DIVIDE ( [Bad Accounts], [Matured Accounts] )
NPL Ratio := DIVIDE ( CALCULATE ( [Outstanding], 'Rating'[Kolektibilitas] IN { 3, 4, 5 } ), [Outstanding] )
Approval Rate := DIVIDE ( [Approved Applications], [Applications] )
Default Rate PY := CALCULATE ( [Default Rate], DATEADD ( 'Date'[Date], -1, YEAR ) )
Score PSI :=
    SUMX ( VALUES ( 'Score Bin'[Bin] ),
        VAR e = MAX ( 1e-4, [Ref Share] )  VAR a = MAX ( 1e-4, [Cur Share] )
        RETURN ( a - e ) * LN ( a / e ) )
```
- Always `'Table'[Column]` and bare `[Measure]`; `DIVIDE()` for every ratio; VARs for repeated sub-expressions.
- Column predicates inside `CALCULATE` (not `FILTER(Table, ...)`); `KEEPFILTERS` when intersecting.
- Model metrics (Gini, KS, calibration) come **pre-computed** from `evaluator-calibrator` artifacts; the dashboard
  displays them, it never recomputes them on holdout data. Thresholds are shown as reference lines, never edited
  in the report (threshold changes = `GATE_H3_THRESHOLD_CHANGE`).

## 5. Security
- RLS fails closed: mapping table keyed on `USERPRINCIPALNAME()`; never `IF(..., TRUE())`. Test a known user and an
  unmapped user (must return 0 rows). Roles in `roles/<Role>.tmdl`. OLS for sensitive columns; perspectives are not
  security. Report Server admins bypass RLS: keep that group small.
- Disable "export underlying data"; apply the bank's sensitivity label; access via AD security groups, viewer-only.

## 6. Report layout
- Write a one-page brief first: audience, 2–5 decision questions, pages (one intent each), refresh cadence.
- Page 1280×720, margin 24, gap 16. Top-left: <= 5 KPIs showing actual, target, gap and trend. Middle: trend (~60%)
  + breakdown (~40%). Bottom: matrix at segment grain. <= 3 slicers, <= 15 visuals per page.
- Drop any metric whose 20% move would not change a decision. Conditional formatting on the gap, not the value.
- Avoid: gauges, card walls, unsorted bars, "Sum of X" titles, dual axes, 3D, pies > 4 slices, red/green-only
  encoding (use blue/orange + icons). Segoe UI, >= 12 pt; theme colors, not inline hex. Alt text on every visual.
- Dynamic titles use `SELECTEDVALUE ( col, "Beberapa segmen" )`. Enable slicer Apply buttons for heavy pages.

## 7. Review checklist (before hand-over)
| Area | Check |
|---|---|
| Privacy | No identifiers or borrower rows anywhere in model or visuals; cache.abf not in git; export disabled |
| Correctness | Measures reconcile with the source artifact (same numbers as `evaluation_report.json` / risk MIS) |
| Security | RLS tested known + unmapped user; label applied; groups viewer-only |
| Design | Titles state the finding, axes start at zero, default sort set, equal spacing, alt text |
| Docs | Purpose, questions answered, audience, data sources and refresh owner in the README of the PBIP |
