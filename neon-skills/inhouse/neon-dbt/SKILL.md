---
name: neon-dbt
description: In-house dbt (data warehouse) playbook for an air-gapped bank - dbt Core only (no dbt Cloud/MCP/hub), staging-intermediate-mart layering over masked sources, PII never past staging, model contracts on marts and feature tables, tiered tests and unit tests, safe command habits, and root-cause discipline. Use for data-scientist data-warehouse / feature-mart work; read the vendored dbt Labs skills for depth.
---

# Neon dbt (Core, masked sources, contracts)

Distilled from the official dbt Labs agent skills (Apache-2.0, vendored on-demand) plus bank rules.
`dbt-core` + the adapter (e.g. `dbt-postgres`) come from the internal mirror. **No** dbt Cloud, dbt MCP,
`dbt-state` service, or `dbt deps` from hub.getdbt.com: packages are vendored in `dbt_packages/` via the mirror.

## 1. Layering
| Layer | Name | Rule |
|---|---|---|
| Sources | `sources.yml` | Only H1-approved masked views; `freshness: {warn_after, error_after}` + `loaded_at_field` on every source |
| Staging | `stg_<src>__<entity>` | 1:1 with source; rename, cast, **drop or hash PII here** (HMAC done upstream); nothing else |
| Intermediate | `int_<purpose>` | Business logic: joins, windows, as-of (point-in-time) joins on `application_ts` |
| Marts | `fct_*`, `dim_*`, `feat_*` | Consumed by Power BI, monitoring and the feature pipeline; `contract: {enforced: true}` |
Never go source → mart directly. Always `ref()`/`source()`; CTEs; no hard-coded dates (`var()`); repeated logic in macros.
Before adding a model, ask whether a column on an existing intermediate model is enough.

## 2. Contracts and breaking changes
- Every mart / `feat_*` model declares columns with `data_type` and `contract: {enforced: true}`; consumers
  (feature pipeline, Power BI model) depend on the contract, not on whatever SQL produces.
- Renaming, retyping or removing a contracted column is a breaking change: ship a new model `version` with a
  migration window; never edit in place. Feature tables changing = `DATA_CONTRACT_PARITY` re-run.

## 3. Tests (use `data_tests:`, not deprecated `tests:`)
| Tier | What | When |
|---|---|---|
| 1 | `unique` + `not_null` on primary keys; `relationships` on foreign keys | Always |
| 2 | `accepted_values` / `not_null` on columns where discovery proved it | After profiling |
| 3 | One `expression_is_true` business invariant per model (e.g. `outstanding >= 0`) | Marts |
| 4 | Unit tests (`unit_tests:`, dict format, only relevant columns) for regex, date math, windows, multi-branch CASE, bug fixes | Complex logic |
Unit-test fixtures use synthetic IDs only, never sampled rows. Scope tests on big tables with `where`. Do not put
`not_null` on every column.

## 4. Command habits
- `dbt build --select <model>+` (runs tests too); never unscoped `dbt run`. Preview with `dbt ls --select … --output json`.
- Add `--warn-error-options '{"error": ["NoNodesForSelectionCriteria"]}'` so a selector typo fails.
- `--defer --state <path-to-prod-manifest-from-internal-CI>` to avoid rebuilding upstream.
- `dbt show --limit 20` only on masked dev schemas; never paste its output into artifacts or fixtures.
- Never `--empty` against shared or prod schemas (overwrites tables with zero rows). Exclude unit tests in prod:
  `--exclude-resource-type unit_test`.
- Triage from `target/run_results.json` (`status != "success"`).

## 5. Failures
Never change a test to make it pass without the root cause; "flaky" is a bug. Classify (infrastructure / code /
data), compile the failing test SQL, inspect failing rows on masked views, diff recent git changes vs upstream data.
Prevent recurrence with a unit test (logic) or data test (data). If the cause is unknown, write a findings note for
the architect; do not guess-fix.

## 6. Lineage
`manifest.json` + `catalog.json` from each CI build are ingested into DataHub (`neon-data-catalog`); feature marts
reference their dbt model unique IDs in `feature_spec.json`.
