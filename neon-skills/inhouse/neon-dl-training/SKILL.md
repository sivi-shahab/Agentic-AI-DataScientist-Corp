---
name: neon-dl-training
description: In-house deep learning training and DLOps playbook for an air-gapped bank - local/internal model weights only, safetensors not pickle, deterministic multi-seed runs, VRAM ceiling, compiled-runtime parity, latency SLA and the dlops_manifest.json the DLOps gate checks. Use for ml-engineer PyTorch / fine-tuning / compilation work on text, vision, multimodal or generative_text modalities.
---

# Neon DL training (DLOps)

Gate: `src/neon_factory/dlops_gates.py::run_dlops_training_and_serving_gate`. Artifact:
`schemas/dlops_manifest.schema.json`. Thresholds: `src/neon_factory/config.py` (never edit them in a run; a change
is a `GATE_H3_THRESHOLD_CHANGE`).

## 1. Weights and packages: internal only
- Base models come from the internal model registry / `.neon/knowledge/` mirror as a local directory. Load with a
  local path and refuse network:
  ```python
  import os; os.environ["HF_HUB_OFFLINE"] = "1"; os.environ["TRANSFORMERS_OFFLINE"] = "1"
  model = AutoModel.from_pretrained("/models/registry/indobert-base/v3", local_files_only=True,
                                    use_safetensors=True)          # no trust_remote_code
  ```
- Never `trust_remote_code=True` (runs code shipped with the weights). If a model needs it, the architect must
  approve the vendored modeling code first.
- Python packages from the internal mirror (`uv pip install --index-url <internal>`), pinned in the lock file.
- Telemetry off: `WANDB_MODE=disabled`, `HF_HUB_DISABLE_TELEMETRY=1`; experiment tracking goes to internal MLflow
  (`neon-mlops`).

## 2. Serialization: no pickle anywhere
| Do | Do not |
|---|---|
| `safetensors.torch.save_file(model.state_dict(), "model.safetensors")` | `torch.save(model, ...)` (whole-model pickle) |
| `torch.load(p, weights_only=True)` for legacy checkpoints, then convert | `torch.load(p)` (arbitrary code execution) |
| ONNX / TensorRT engine for serving | `.pt` / `.pth` / `.bin` / `.ckpt` as the shipped artifact |
| `save_pretrained(..., safe_serialization=True)` | Lightning `.ckpt` as release artifact (export state_dict -> safetensors) |

Run `security.check_safe_model_artifact(path)` on every artifact before logging it. Note: it only blocks
`.pkl/.pickle/.dill/.joblib/.marshal` today; treat `.pt/.pth/.bin/.ckpt` as blocked by this playbook anyway.

## 3. Reproducibility (gate: `max_reproducibility_metric_std` 0.005, >= 2 seeds)
```python
import os, random, numpy as np, torch
def seed_all(s: int):
    random.seed(s); np.random.seed(s); torch.manual_seed(s); torch.cuda.manual_seed_all(s)
    os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"
    torch.use_deterministic_algorithms(True); torch.backends.cudnn.benchmark = False
```
- Train the final config with at least 3 seeds; report the primary metric per seed as `seed_run_metrics`.
- Count NaN/Inf loss steps (`nan_inf_step_count`); any non-zero count must be explained in the manifest notes.
- DataLoader: `generator=torch.Generator().manual_seed(s)`, `worker_init_fn` seeding workers.
- Splits come from `neon-leakage-oot` (OOT by time, grouped by CIF); never random-split customers.

## 4. Fine-tuning (LoRA / QLoRA)
- Prefer adapters (PEFT LoRA) over full fine-tune; save adapters with `save_pretrained(safe_serialization=True)`.
- Training data must be PII-scrubbed first (`neon-nlp-id` section 1); keep a hash list of training doc IDs for
  the RAG/eval overlap check.
- Log base-model registry version + adapter SHA-256 in `training_manifest.json`.

## 5. Compile, verify parity, measure
1. Export: ONNX (`torch.onnx.export`, opset pinned) -> `onnx_runtime_gpu` / `tensorrt`; LLMs -> `vllm` /
   `tensorrt_llm` (the only `compiled_runtime` enum values).
2. Parity on >= 1,000 held-in samples: `parity_max_abs_diff` <= 1e-4 (logits). For quantized LLMs report
   token-level KL vs fp16: `llm_kl_divergence` <= 0.01.
3. VRAM: `peak_vram_gb / total_vram_gb` <= 0.90 (`torch.cuda.max_memory_allocated`).
4. Latency on the target GPU profile, warm, production batch size: text/vision P99 <= 120 ms;
   generative_text TTFT P99 <= 800 ms and E2E P99 <= 3,500 ms.
5. Embedding drift baseline: save reference embeddings of a fixed probe set; `embedding_cosine_drift` <= 0.15.

## 6. dlops_manifest.json (all required)
`run_id, modality (text|vision|multimodal|generative_text), gpu_profile, compiled_runtime,
reproducibility_std, vram_utilization_ratio, p99_e2e_ms, ttft_p99_ms (null unless generative_text),
embedding_cosine_drift, verdict (PASS|FAIL)`. Verdict comes from the gate, never hand-set.

## Do not
- Download from Hugging Face Hub, `push_to_hub`, or call any external inference API.
- Ship the training framework's checkpoint; ship the compiled artifact plus a safetensors source of truth.
- Retrain or redeploy automatically on drift: open a rework request; promotion is `GATE_H2_PROMOTION`.
