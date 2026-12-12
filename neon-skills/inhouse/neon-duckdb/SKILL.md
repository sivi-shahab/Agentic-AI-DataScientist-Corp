---
name: neon-duckdb
description: In-house DuckDB playbook for local analytics on masked extracts in an air-gapped bank - locked-down settings (no extension auto-download, no external access), Parquet-first workflow, profiling/EDA SQL patterns, and reproducibility. Use for data-scientist DATA_PROFILING and EDA on masked views.
---

# Neon DuckDB (local, locked down)

`duckdb` is not in the factory venv yet: request it from the internal package mirror. Never `INSTALL` extensions
from the internet; ship needed extensions (parquet is built in) through the mirror.

## 1. Always open a connection like this
```python
import duckdb
con = duckdb.connect(database=":memory:", config={
    "autoinstall_known_extensions": False,   # never download extensions
    "autoload_known_extensions": False,
    "threads": 8, "memory_limit": "8GB",
})
con.execute("SET allowed_directories = ['/data/masked/run-xyz']")  # only the masked extract dir
con.execute("SET enable_external_access = false")                  # after this, no new files/URLs
```
Never use `httpfs`, `read_csv('https://…')`, S3 secrets, or `ATTACH` to production databases.

## 2. Workflow
- Input = masked Parquet extracts of the H1-approved view. Never the holdout partition (evaluator only).
- Query Parquet in place: `SELECT … FROM read_parquet('…/train/*.parquet', hive_partitioning = true)`.
- Write intermediate results to Parquet under the run's artifact dir with `COPY … TO '…' (FORMAT parquet)`;
  record the SHA-256 of every input file in `data_profile.json`.
- Keep SQL in `.sql` files under version control; the notebook/script only executes them.

## 3. Profiling and EDA patterns
```sql
SUMMARIZE SELECT * FROM read_parquet('train/*.parquet');                -- min/max/nulls/approx_unique per column
SELECT date_trunc('month', application_ts) AS m, count(*) n, avg(bad) bad_rate
FROM t GROUP BY ALL ORDER BY m;                                          -- vintage bad rate
SELECT ntile(10) OVER (ORDER BY income) dec, count(*), avg(bad) FROM t GROUP BY ALL; -- monotonic trend check
SELECT count(*) FILTER (WHERE x IS NULL)::DOUBLE / count(*) FROM t;     -- null rate for the data contract
```
- Use `approx_count_distinct`/`approx_quantile` on large tables; `USING SAMPLE 10 PERCENT (bernoulli, 42)` for a
  repeatable sample (seed 42).
- Cells with fewer than 20 customers are suppressed before results leave the session (see `neon-insight`).

## 4. Do not
Store `.duckdb` files with data in git; print row-level results; run PII columns through `SUMMARIZE` output that
lands in artifacts (masked views should not contain them; if they do, stop and escalate to the DPO).
