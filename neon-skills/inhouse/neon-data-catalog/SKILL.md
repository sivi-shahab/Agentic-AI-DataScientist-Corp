---
name: neon-data-catalog
description: In-house data catalog and lineage playbook for an air-gapped bank - on-prem DataHub (telemetry off), metadata ingestion recipes, ownership, glossary and UU PDP classification tags, dataset-to-model lineage via OpenLineage/dbt/Airflow, and how catalog entries map to factory artifacts. Use for data-scientist DATA_CONTRACT_PARITY, lineage and GATE_H1 preparation.
---

# Neon data catalog & lineage (DataHub on-prem)

Catalog = the bank's on-prem DataHub (quickstart exists on the dev box; production instance owned by the data
governance team). Agents read and propose metadata; the data governance team approves classification changes.

## 1. Air-gap settings (always)
- `datahub telemetry disable` (or `DATAHUB_TELEMETRY_ENABLED=false`) before any CLI use.
- GMS endpoint and token come from the environment / internal vault; never hard-code, never commit `~/.datahubenv`.
- Ingestion runs from recipes in git against internal sources only; no SaaS connectors.

## 2. What every dataset entry must have
| Field | Rule |
|---|---|
| Owner | Business owner + technical owner (data platform) |
| Domain | e.g. `Retail Credit` |
| Classification tags | `uupdp:specific` (health, biometric, financial, children), `uupdp:general`, `pii:masked`, `pii:none` per column |
| Glossary terms | Link columns to approved terms: `Kolektibilitas`, `DPD`, `Default 90DPD 12M`, `Outstanding` |
| Retention | Retention class + legal basis (retention schedule from data governance) |
| Freshness / contract | Link to the `data_contract.json` SLA (freshness, null ceilings, volume band) |

## 3. Ingestion recipe (example, internal Postgres masked schema)
```yaml
source:
  type: postgres
  config:
    host_port: ${MASKED_DB_HOST}:5432
    database: analytics
    schema_pattern: {allow: ["masked_.*"]}
    profiling: {enabled: false}        # no value profiling: values never leave the source
sink:
  type: datahub-rest
  config: {server: "${DATAHUB_GMS_URL}", token: "${DATAHUB_TOKEN}"}
```
Keep `profiling` off for anything that is not already masked; DataHub stores sample values otherwise.

## 4. Lineage chain we must be able to show (MRM / OJK)
`source table → masked view (H1) → feature set (feature_spec.json) → training run (MLflow) → model version
(registry) → scoring service → decision`. How each hop is captured:
| Hop | Mechanism |
|---|---|
| Source → masked view → marts | dbt `manifest.json` + `catalog.json` ingested into DataHub, or OpenLineage events from Airflow |
| Masked view → feature set | `feature_spec.json` lists input datasets by URN + snapshot SHA-256 |
| Feature set → run → model | MLflow run tags: `dataset_urns`, `feature_spec_sha256`, `git_sha`; model version links the run |
| Model → service | Release manifest image digest + model version in `release_infra.json` |
Record the URNs in `data_contract.json` (`lineage[]`) so the chain is checkable offline even if DataHub is down.

## 5. Agent rules
- Propose tags/terms/owners as a change file for data governance; do not edit production classifications directly.
- Never put sample values, row counts of tiny cells, or identifiers into descriptions or documentation fields.
