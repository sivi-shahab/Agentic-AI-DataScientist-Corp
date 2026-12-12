---
description: Execute, resume, or approve human gates (H1/H2/H3) on Neon AI Data Scientist Factory in Antigravity (AGY).
---

1. Init: `PYTHONPATH=src python3 src/neon_factory/orchestrator.py init --run-id <RUN_ID> --problem <PRD_PATH>`
2. Discuss with FAANG Principal Architect: `PYTHONPATH=src python3 src/neon_factory/orchestrator.py discuss --run-id <RUN_ID> --topic "<TOPIC>" --mode agy`
3. Run: `PYTHONPATH=src python3 src/neon_factory/orchestrator.py run --run-id <RUN_ID> --mode agy`
4. Pre-Impl Architect Approval: `PYTHONPATH=src python3 src/neon_factory/orchestrator.py architect-approve --run-id <RUN_ID> --target-phase FEATURE_ENGINEERING --verdict APPROVED --rationale "<RATIONALE>"`
5. Approve Human Gate: `PYTHONPATH=src python3 src/neon_factory/orchestrator.py approve --run-id <RUN_ID> --gate <GATE> --approver <ID> --reason "<REASON>"`
6. Verify Receipt: `PYTHONPATH=src python3 src/neon_factory/orchestrator.py verify --receipt .neon/runs/<RUN_ID>/model-receipt.json`
