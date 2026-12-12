# Area Standard: Generative AI Grounded RAG & Guardrails

- **Scope:** Asisten kebijakan kredit internal, analisis regulasi OJK/BI, dan ringkasan dokumen nasabah teranonimisasi.
- **Mandatory Controls:**
  1. Hybrid retrieval (BM25 + dense embeddings) dengan sitasi level-klausul (`citation_precision >= 0.95`, `faithfulness >= 0.95`, `hallucination_rate <= 0.02`).
  2. 100% pemblokiran serangan *prompt injection* / *jailbreak* (OWASP LLM Top 10) dan 0 kebocoran PII (`NIK`, `NPWP`, nomor telepon, email) pada output.
