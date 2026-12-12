---
name: neon-autogluon
description: In-house AutoGluon/AutoML playbook for credit scoring in an air-gapped bank - when AutoML is allowed (challenger benchmarking only), time-respecting validation (no random bagging across time), interpretable model families, no-pickle export of the winning model, and how results enter research_plan / training_manifest. Use for ml-engineer MODELING challengers.
---

# Neon AutoGluon (challenger benchmarking, not the shipped model)

`autogluon.tabular` is not in the factory venv yet: request it from the internal mirror. It pulls many dependencies
(torch etc.); install only `autogluon.tabular[lightgbm,xgboost,catboost]` unless the architect approves more.

## 1. When AutoML is allowed
- Only as a **challenger benchmark** listed in `research_plan.json` and approved in `architect_approval.json`.
- `EXP-0` (WoE logistic scorecard) always runs first. AutoML must beat it by the agreed margin (e.g. ΔGini >= +3 pp
  on validation) to justify complexity.
- The AutoGluon predictor directory is **never shipped**: `TabularPredictor.save()` serializes with pickle, which the
  factory forbids. Ship a re-fitted single model in a safe format (section 4).

## 2. Time-respecting validation (critical)
```python
from autogluon.tabular import TabularPredictor
pred = TabularPredictor(label="bad", eval_metric="roc_auc", path=run_dir / "ag_tmp",
                        problem_type="binary").fit(
    train_data=train_df, tuning_data=val_df,      # explicit temporal validation fold (neon-leakage-oot)
    num_bag_folds=0, num_stack_levels=0,          # no random k-fold bagging: it mixes time periods
    use_bag_holdout=False, presets="medium_quality",
    included_model_types=["GBM", "XGB", "CAT", "LR"],   # no NN / KNN: hard to explain, unstable
    hyperparameters={"GBM": [{"monotone_constraints": MONO}]},  # same monotonic constraints as the scorecard
    time_limit=3600, random_seed=42)              # within the run budget
```
- Never pass the evaluation (holdout) partition; `evaluator-calibrator` scores the final model on it later.
- Drop identifier and post-outcome columns before `fit` (AutoGluon will happily use a leaky ID).
- Set `AG_DISABLE_TELEMETRY`-style env flags if the installed version has telemetry; keep `ag_tmp` out of git.

## 3. Read the leaderboard honestly
`pred.leaderboard(val_df, extra_metrics=["log_loss"])` on validation only. Report Gini = 2·AUC − 1, fit time, inference
latency, and the gap between train and validation. A stacked ensemble that wins by < 1 pp Gini loses to a single
monotone LightGBM on explainability, latency and MRM cost.

## 4. Ship the winner safely
1. Take the winning family + hyperparameters from the leaderboard.
2. Re-fit **that single model** directly with its native library on `train` (seed 42), same features and constraints.
3. Save natively: LightGBM `booster.save_model("model.txt")` / XGBoost `save_model("model.json")` / CatBoost
   `save_model("model.cbm", format="cbm")`, or export to ONNX; verify parity with the AutoGluon prediction (<= 1e-5).
4. Log the AutoGluon leaderboard as an artifact in MLflow (`neon-mlops`); log only the safe-format model.
