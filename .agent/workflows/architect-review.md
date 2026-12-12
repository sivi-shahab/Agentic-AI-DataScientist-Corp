---
description: Collaborate with the FAANG Principal AI Data Scientist Manager (15 yrs Meta/Apple/Amazon/Netflix/Google) for brainstorming and Pre-Implementation Approval.
---

1. Discuss design, trade-offs, or FMEA risks before implementation:
   `PYTHONPATH=src python3 src/neon_factory/orchestrator.py discuss --run-id <RUN_ID> --topic "<TOPIC>" --mode agy`
2. Record formal Pre-Implementation Approval (`APPROVED`, `APPROVED_WITH_CONDITIONS`, or `REJECTED_REWORK`):
   `PYTHONPATH=src python3 src/neon_factory/orchestrator.py architect-approve --run-id <RUN_ID> --target-phase FEATURE_ENGINEERING --verdict APPROVED --rationale "<RATIONALE>"`
