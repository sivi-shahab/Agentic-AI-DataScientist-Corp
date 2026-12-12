---
name: neon-dvc
description: In-house DVC playbook for versioning masked datasets, features and pipelines in an air-gapped bank - analytics off, internal remotes only, separate access-controlled remote for evaluation data, dvc.yaml stages, dvc.lock as reproducibility evidence, and how DVC hashes tie into factory artifacts. Use for data-scientist dataset versioning and ml-engineer pipeline reproducibility.
---

# Neon DVC (data & pipeline versioning)

`dvc` is not in the factory venv yet: request it from the internal mirror (only the storage extras you need,
e.g. `dvc-s3` for internal MinIO).

## 1. Setup (once per repo)
```bash
dvc init
dvc config core.analytics false                 # DVC sends usage analytics by default
dvc remote add -d masked s3://dvc-masked        # internal MinIO bucket, never public cloud
dvc remote modify masked endpointurl https://minio.internal.bank
# credentials only via env / vault, never in .dvc/config (use .dvc/config.local, which is gitignored)
```
- One remote per sensitivity level. The evaluation (fenced) partition lives in its own remote whose credentials only
  `evaluator-calibrator`'s runtime has; never push it to the shared `masked` remote.
- Only masked data (the H1-approved view extract) is ever `dvc add`-ed. No raw source extracts.

## 2. Track data and pipelines
```yaml
# dvc.yaml
stages:
  extract:
    cmd: python -m pipelines.extract --view masked_credit_app --out data/train.parquet
    outs: [data/train.parquet]
  features:
    cmd: python -m pipelines.features --in data/train.parquet --out data/features.parquet
    deps: [data/train.parquet, pipelines/features.py]
    params: [features.seed, features.woe_bins]
    outs: [data/features.parquet]
```
- `dvc repro` rebuilds only what changed; commit `dvc.yaml`, `dvc.lock`, `params.yaml`, `*.dvc` to git.
- `dvc.lock` md5 hashes are evidence: copy the hashes of the training inputs into `data_profile.json` /
  `training_manifest.json` next to their SHA-256, so MRM can tie a model to exact data.
- Experiments: `dvc exp run -S features.woe_bins=12` for local variations; the official experiment record stays
  in MLflow (`neon-mlops`).

## 3. Do not
- Commit data files to git (`.gitignore` already blocks `data/`, Parquet, models).
- Use `dvc remote` URLs pointing outside the VPC, or `dvc import` from public repos.
- `dvc gc -c` (deletes remote cache) without data governance approval: it can destroy audit evidence.
