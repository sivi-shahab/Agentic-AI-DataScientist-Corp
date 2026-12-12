---
description: Build local Codebase AST Graph (Graphify) and Neon Experiment Lineage Graph.
---

// turbo
1. `graphify update . || graphify .`
// turbo
2. `for d in .neon/runs/*; do [ -f "$d/state.json" ] && PYTHONPATH=src python3 src/neon_factory/graph_kb.py ingest --run-dir "$d"; done`
