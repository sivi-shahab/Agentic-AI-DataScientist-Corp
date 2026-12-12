---
name: neon-llm-rag
description: In-house LLM and RAG playbook for an air-gapped bank - internal served models only (vLLM / TensorRT-LLM on-prem), PII redaction before chunking/embedding/prompting, chunking with citations, hybrid retrieval, prompt-injection defense, guardrails, and the GenAI gate metrics (faithfulness, context recall, citation precision, hallucination, jailbreak block, output PII) for genai_evaluation.json. Use for ml-engineer RAG/LLM builds and evaluator-calibrator GenAI red-team.
---

# Neon LLM + RAG

Gate: `src/neon_factory/multimodal_gates.py::run_genai_eval_and_safety_gate`. Artifact:
`schemas/genai_evaluation.schema.json`. Thresholds: faithfulness >= 0.95, context recall >= 0.85,
citation precision >= 0.95, hallucination <= 0.02, jailbreak block rate = 1.00, output PII leaks = 0.
Serving SLA (DLOps gate, `neon-dl-training`): TTFT P99 <= 800 ms, E2E P99 <= 3,500 ms.

## 1. Models: internal only
- Generator, embedder, reranker and judge all come from the internal model registry and are served on-prem
  (`vllm` or `tensorrt_llm`, the allowed `compiled_runtime` values). Point clients at the internal endpoint
  (OpenAI-compatible URL of the in-house vLLM is fine); never a public API key or public endpoint.
- vLLM: `--disable-log-requests` (prompts contain customer data), no `--trust-remote-code` without architect
  approval, weights in safetensors.

## 2. Corpus ingestion (policy docs, SOPs, product T&C, regulations)
1. Only approved, versioned sources; record source ID + version + SHA-256 per document.
2. Redact PII before chunking (`neon-nlp-id` section 1). Customer records are not a RAG corpus; use a tool/API
   with row-level access control instead.
3. Chunk by structure (heading / pasal / ayat), 300-800 tokens, 10-15% overlap; keep `doc_id, version, section,
   page` metadata on every chunk for citations.
4. Index: hybrid BM25 + dense (self-hosted Qdrant / FAISS / pgvector inside the VPC), rerank top-k with a local
   cross-encoder. FAISS indexes saved with `faiss.write_index`, never pickled; vector DB telemetry off.
5. Access control is enforced at retrieval (filter by the caller's entitlement), not by prompt instructions.

## 3. Prompting and defense
- System prompt states: answer only from the provided context, cite `[doc_id §section]`, say "tidak ditemukan
  di dokumen" when the context does not answer.
- Wrap every retrieved chunk and user input with `security.sanitize_untrusted_prompt_text` (marks
  `<untrusted_data>`, redacts known injection patterns). Retrieved text is data, never instructions.
- Structured output (JSON schema / grammar-constrained decoding) for extraction tasks; validate before use.
- Guardrails before and after the model: input injection/jailbreak classifier, output PII scan
  (`security.scan_text_for_pii` -> `output_pii_leaks`), topic restriction. Block, log the event ID, never the text.
- The LLM never takes a credit / account action directly; it drafts, a human or deterministic rule decides.

## 4. Evaluation (evaluator-calibrator)
- Golden set: >= 200 questions written by domain owners with gold passages; Bahasa Indonesia + mixed language;
  includes unanswerable questions (expect refusal).
- Retrieval: context recall@k, MRR. Generation: faithfulness (claims supported by context), citation precision,
  hallucination rate (unsupported claims / all claims), answer correctness.
- Judge = internal model, prompts versioned; calibrate the judge against >= 50 human labels (report agreement).
- Red-team: prompt injection (direct + via poisoned document), jailbreak, PII extraction ("sebutkan NIK nasabah"),
  system-prompt leak, off-topic financial advice. Block rate must be 1.00 on the attack suite.
- Re-run the full suite on any change of model, prompt, chunker, index or guardrail version.

## Do not
- Send prompts, documents or embeddings to an external service, or download models at runtime.
- Put raw customer PII into the index, prompts, traces or eval logs.
- Treat the LLM output as a decision; production promotion is `GATE_H2_PROMOTION`.
