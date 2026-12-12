---
name: neon-cv-kyc
description: In-house computer vision playbook for bank e-KYC - KTP OCR (CER/WER), selfie-to-KTP face match and liveness / presentation attack detection (ISO/IEC 30107-3 APCER/BPCER), image PII handling (no unmasked KTP/selfie leaves the secure zone), pHash + CIF leakage checks, subgroup parity and the CV gate. Use for ml-engineer CV model work and evaluator-calibrator CV evaluation.
---

# Neon CV for e-KYC

Gate: `src/neon_factory/multimodal_gates.py::run_cv_integrity_and_eval_gate` with
`task_type` `cv_document_ocr` (CER <= 0.03, WER <= 0.08) or `cv_ekyc_liveness` (APCER <= 0.01,
BPCER <= 0.03), plus zero train/eval image-hash overlap, zero CIF overlap, subgroup parity >= 0.80.

## 1. Images are biometric data (UU PDP: data pribadi spesifik)
- Agents never open, print, render or log a raw KTP/selfie. Work on IDs, hashes, metrics and masked crops only.
- Raw images stay in the secure image store; training jobs read them in-place (mounted, read-only) under the
  H1-approved access. No copies into run dirs, notebooks, MLflow artifacts or tickets.
- Any image that must be shown to a human (error review) is masked: NIK digits, name, address, signature and
  face blurred except the region under review; reviews happen inside the secure zone.
- OCR outputs are PII (NIK, name, birth date): treat them like masked text (`neon-nlp-id` section 1).

## 2. Data hygiene and leakage
- Perceptual hash (pHash 64-bit) every image; near-duplicates (Hamming <= 6) are one group.
- Split by CIF (one customer only in train or eval) and by time; pass `train_image_hashes`,
  `holdout_image_hashes`, `train_cifs`, `holdout_cifs` to the gate.
- Attack samples (prints, screen replays, masks) are split by attack instrument and session, not by frame;
  keep a never-seen attack type in eval to measure generalization.

## 3. Tasks and models
| Task | Baseline | Metric |
|---|---|---|
| KTP field OCR | detector + recognizer from internal registry; field-level regex validation (NIK 16 digits, date) | CER, WER, field exact-match |
| Face match selfie vs KTP | embedding model + cosine threshold | FMR / FNMR at the operating point |
| Liveness / PAD | passive single-frame PAD model, active challenge as fallback | APCER (per attack type, report max), BPCER |
- Weights: internal registry, safetensors / ONNX only (`neon-dl-training`); no Hub downloads.
- Operating thresholds (face-match, PAD score) are decision thresholds: changing them is `GATE_H3_THRESHOLD_CHANGE`.

## 4. Evaluation (evaluator-calibrator)
- ISO/IEC 30107-3 vocabulary: APCER per presentation attack instrument species (report the worst), BPCER on
  bona fide; plot DET curve; state the operating point.
- Subgroup parity of pass rates on lighting (low / normal / backlit), device tier, age band, gender, region;
  min ratio >= 0.80 (`subgroup_pass_rates`). Small cells (< 100) are reported, not gated.
- OCR: CER/WER on the field level, separately for old vs new KTP layouts and photo vs scan.
- Latency P99 <= 120 ms per image on the target profile.

## Do not
- Use cloud OCR / face APIs or public pretrained weights pulled at runtime.
- Augment eval data, or tune the threshold on the fenced evaluation set.
- Store face embeddings next to identity data without the same protection as the image (they are biometric).
