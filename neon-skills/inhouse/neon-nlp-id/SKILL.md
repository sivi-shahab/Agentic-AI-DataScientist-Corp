---
name: neon-nlp-id
description: In-house NLP playbook for Indonesian banking text (complaints, call-center transcripts, chat, documents) - UU PDP PII scrubbing before any training or embedding, Bahasa Indonesia normalization (slang, regional dialects, code-mixing), near-duplicate leakage, macro-F1 + calibration + dialect-slice parity, and the NLP gate. Use for ml-engineer text model building and evaluator-calibrator NLP evaluation.
---

# Neon NLP (Bahasa Indonesia)

Gate: `src/neon_factory/multimodal_gates.py::run_nlp_leakage_and_eval_gate`
(PII scan, char-5-gram Jaccard >= 0.85 = leak, macro-F1 >= 0.80, ECE <= 0.05, slice parity >= 0.80).

## 1. PII scrub first (before tokenizing, embedding, labeling or logging)
- Detect with `security.scan_text_for_pii` (NIK 16 digit, NPWP, phone, email) + `security.find_luhn_pans`
  (card numbers). Extend for free text: account numbers, names after "Bapak/Ibu/Sdr", addresses
  ("Jl.", "RT/RW", "Kel.", "Kec."), plate numbers. Keep extensions in code with tests, not ad-hoc regex in notebooks.
- Replace with typed placeholders that keep structure: `[NIK]`, `[PHONE]`, `[EMAIL]`, `[NAME]`, `[ACCOUNT]`. Never
  hash a NIK unsalted (16 digits is brute-forceable); never keep a raw/placeholder mapping file in the run dir.
- Logs, error messages, MLflow params and sample predictions only show scrubbed text.
- Transcripts from audio (ASR) are scrubbed the same way before they leave the ASR step.

## 2. Normalize Indonesian text
- Lowercase + unicode NFKC; keep digits as a class token after PII scrub.
- Slang / alay dictionary (e.g. "gak/ga/nggak" -> "tidak", "udh" -> "sudah", "tf" -> "transfer") versioned in the
  repo; measure the coverage it adds, do not over-normalize product names.
- Code-mixing (Indonesian/English/Javanese/Sundanese): tag language per message with a local model or a
  dictionary heuristic and keep it as `slice_attr` for parity.
- Tokenizer: use the base model's own tokenizer from the internal registry (`local_files_only=True`). Do not
  train a new tokenizer unless the architect approves.

## 3. Models (simplest first)
1. Baseline: TF-IDF (word 1-2 + char 3-5) + logistic regression, calibrated. Ships as ONNX or native coefficients.
2. Challenger: IndoBERT-class encoder fine-tuned (`neon-dl-training`), or sentence embeddings + linear head.
3. LLM zero/few-shot only as a labeling aid or challenger on an internal served model (`neon-llm-rag`).
Promote the challenger only if it beats the baseline on OOT with overlapping CIs and passes latency
(P99 <= 120 ms).

## 4. Leakage (complaints repeat a lot)
- Split OOT by time and group by customer/CIF + ticket thread (`neon-leakage-oot`); templates and
  auto-replies go to one side only.
- Dedup near-duplicates before split (MinHash or the gate's char-5-gram Jaccard >= 0.85); report counts.
- Remove label words leaked from the agent's closing notes ("status: fraud confirmed") from inputs.

## 5. Evaluation (evaluator-calibrator)
- Macro-F1 (not accuracy; classes are imbalanced), per-class P/R, confusion matrix.
- Calibration: ECE on predicted probability (`max_ece` 0.05); temperature scaling on a validation slice only.
- Slice parity on language/dialect, channel (call center / app / branch) and region: min ratio >= 0.80.
- Error analysis on 50 scrubbed misclassifications per major class.

## Do not
- Send customer text to any external API or public model; no Hugging Face Hub downloads.
- Embed or index raw (unscrubbed) text in any vector store.
- Use sentiment/complaint scores in a credit decision without MRM review (it becomes a model input).
