# PARA — Projects (`1_projects/`)

Active time-bound initiatives map 1-to-1 with `.neon/runs/<run_id>/`.
- When a run completes `GATE_H2_PROMOTION` and seals `model-receipt.json`, ingest its artifacts into `.neon/graph/experiment_graph.json` via `neon-graph ingest --run-dir .neon/runs/<run_id>` and archive superseded notes into `4_archives/`.
