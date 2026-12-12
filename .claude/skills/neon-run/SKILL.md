---
name: neon-run
description: Execute, resume, approve human gates (H1/H2/H3), and verify Ed25519 receipts for Neon AI Data Scientist Factory runs.
---

# `/neon-run` — Neon AI Data Scientist Factory
- Init: `PYTHONPATH=src python3 src/neon_factory/orchestrator.py init --run-id <RUN_ID> --problem <PRD_PATH>`
- Discuss with FAANG Architect: `PYTHONPATH=src python3 src/neon_factory/orchestrator.py discuss --run-id <RUN_ID> --topic "<TOPIC>" --mode claude`
- Run: `PYTHONPATH=src python3 src/neon_factory/orchestrator.py run --run-id <RUN_ID> --mode claude`
- Pre-Implementation Architect Approval: `PYTHONPATH=src python3 src/neon_factory/orchestrator.py architect-approve --run-id <RUN_ID> --target-phase FEATURE_ENGINEERING --verdict APPROVED --rationale "<RATIONALE>"`
- Approve Human Gate: `PYTHONPATH=src python3 src/neon_factory/orchestrator.py approve --run-id <RUN_ID> --gate <GATE_H1_DATA_ACCESS|GATE_H2_PROMOTION|GATE_H3_THRESHOLD_CHANGE> --approver <ID> --reason "<REASON>"`
- Verify Receipt: `PYTHONPATH=src python3 src/neon_factory/orchestrator.py verify --receipt .neon/runs/<RUN_ID>/model-receipt.json`
