---
name: neon-dlt
description: In-house dlt (dlthub) ingestion playbook for an air-gapped bank - telemetry off, internal sources and destinations only, incremental merge loading, schema contracts that freeze columns, PII handling at extract time, and secrets management. Use for ml-engineer ingestion of masked sources into the analytics/feature zone.
---

# Neon dlt ingestion

`dlt` is not in the factory venv yet: request it (plus only the destination extras you need, e.g. `dlt[duckdb]`,
`dlt[postgres]`) from the internal mirror. Ingestion moves **already-masked** data between internal systems;
creating the masked view itself is done by the data platform team under `GATE_H1_DATA_ACCESS`.

## 1. Air-gap settings
```toml
# .dlt/config.toml (committed)
[runtime]
dlthub_telemetry = false        # dlt sends anonymous telemetry by default
log_level = "WARNING"
```
`.dlt/secrets.toml` is never committed; credentials come from env (`SOURCES__…`, `DESTINATION__…`) or the vault.
No verified sources that call SaaS APIs; no `dlt init` from the public sources repo.

## 2. Pipeline pattern: incremental merge with frozen schema
```python
import dlt

@dlt.resource(primary_key="application_id_hash", write_disposition="merge",
              schema_contract={"tables": "freeze", "columns": "freeze", "data_type": "freeze"})
def credit_applications(updated_at=dlt.sources.incremental("updated_at", initial_value="2021-01-01")):
    yield from read_masked_view("masked_credit_app", since=updated_at.last_value)   # internal DB-API read

pipeline = dlt.pipeline(pipeline_name="credit_app_ingest", destination="duckdb",   # or internal postgres
                        dataset_name="stg_credit")
info = pipeline.run(credit_applications())
```
- `merge` + `primary_key` makes re-runs idempotent; `incremental` keeps state in the destination.
- Frozen schema contract: a new or changed upstream column **fails the load** instead of silently evolving.
  Treat that as a data-contract change (`DATA_CONTRACT_PARITY` re-run), not something to auto-accept.
- Never add columns not in the H1-approved allow-list; never pass NIK/NPWP/phone/email even if upstream adds them.

## 3. Evidence for the factory
Store `info` load ids, row counts per table, and the schema version hash in the run artifacts; the row-count band
check belongs to `data_contract.json`. Loads into the production feature store are scheduled through the
orchestrator after approval, never ad hoc by the agent.
