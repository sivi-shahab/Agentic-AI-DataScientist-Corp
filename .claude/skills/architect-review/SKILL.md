---
name: architect-review
description: Discuss architecture/tasks with the 15-year FAANG Principal AI Data Scientist Manager and issue Pre-Implementation Approval before coding/training.
---

# `/architect-review` — FAANG Principal AI DS Manager (Discussion & Pre-Implementation Approval)

1. **Interactive Thought-Partner Discussion:**
   `PYTHONPATH=src python3 src/neon_factory/orchestrator.py discuss --run-id <RUN_ID> --topic "<QUESTION_OR_DESIGN_PROPOSAL>" --mode claude`
2. **Record Explicit Pre-Implementation Approval / Rework Decision:**
   `PYTHONPATH=src python3 src/neon_factory/orchestrator.py architect-approve --run-id <RUN_ID> --target-phase FEATURE_ENGINEERING --verdict APPROVED --rationale "<BAR_RAISER_RATIONALE>"`
