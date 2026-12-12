# Daftar Review Skill Agent

**Dibuat:** 2026-12-12 · **Status:** MENUNGGU REVIEW. Belum ada skill yang terpasang ke agent.
**Cara pakai:** centang `[x]` untuk skill yang disetujui, atau tulis alasan penolakan di kolom Keputusan. Setelah review selesai:
1. Sesuaikan `neon-skills/skills_catalog.py`.
2. Jalankan `python3 neon-skills/vendor_skills.py lock`.
3. Jalankan `bash .scratch/agent-skills/apply.sh`.

**Lokasi file skill:**
- in-house: `neon-skills/inhouse/<nama>/SKILL.md`
- upstream: `neon-skills/vendor/<nama>/SKILL.md`

**Kolom Install:**
- `SKILL.md` = hanya file itu yang dipasang.
- `folder` = seluruh isi folder dipasang.

**Prioritas review:**
- **P1:** skill in-house. Isinya aturan factory kita sendiri, jadi perlu dicek oleh pemilik proses.
- **P2:** skill upstream yang ada catatan risikonya.
- **P3:** sisanya.

---

## A. Skill preload per agent dan tugas (34 skill; ditambah 41 skill on-demand di A2 dan A3, total 75 terpasang)

### 1. `faang-principal-architect`: ±805 baris konteks
| ✓ | Tugas | Skill | Sumber | Baris | Install | Catatan review | Prioritas | Keputusan |
|---|---|---|---|---|---|---|---|---|
| [ ] | `GATE_PRE_IMPL_APPROVAL` | `architect-review` | sudah di repo | – | – | Sudah ada, tidak berubah | – | |
| [ ] | ADR / keputusan desain | `architecture-decision-records` | komunitas | 441 | SKILL.md | Ada blok `brew install adr-tools` (L374-394) yang harus diabaikan. Paling besar di agent ini | P3 | |
| [ ] | IT Product Manager | `product-capability` | ECC | 142 | SKILL.md | Merujuk template dan skill ECC lain yang tidak ada di repo | P3 | |
| [ ] | AI Security | `stride-analysis-patterns` | komunitas | 66 | SKILL.md | Bersih | P3 | |
| [ ] | AI Security | `threat-mitigation-mapping` | komunitas | 82 | SKILL.md | Bersih | P3 | |
| [ ] | AI Security | `attack-tree-construction` | komunitas | 74 | folder | Bersih. Contohnya account takeover, jadi attack tree khusus AI/ML belum ada | P3 | |

### 2. `data-scientist`: ±858 baris (setelah tambahan BI dan storytelling)
| ✓ | Tugas | Skill | Sumber | Baris | Install | Catatan review | Prioritas | Keputusan |
|---|---|---|---|---|---|---|---|---|
| [ ] | `PROBLEM_FRAMING` + `DATA_PROFILING` | **`neon-pii-uupdp`** | in-house | 47 | folder | Cek aturan masking per kolom, HMAC key di vault, dan pasal UU PDP 4(2). **Perlu review DPO** | **P1** | |
| [ ] | `DATA_CONTRACT_PARITY` | `data-quality-frameworks` | komunitas | 138 | SKILL.md | `pip install great_expectations` (pakai mirror internal); L85-120 rusak | P2 | |
| [ ] | Lineage | `data-lineage-tracking` | plugin privacy, Apache-2.0 | 145 | folder | Bersih; framing GDPR | P3 | |
| [ ] | `EDA` + `SCIENTIFIC_RESEARCH` | `statistical-analysis` | komunitas | 245 | SKILL.md | Bersih | P3 | |
| [ ] | `LEAKAGE_GUARD` + `FEATURE_LEAKAGE_RECHECK` | **`neon-leakage-oot`** | in-house | 42 | folder | Cek jendela split, aturan isolasi `cif_hash`, daftar jebakan SLIK/restrukturisasi | **P1** | |
| [ ] | Insight | **`neon-insight`** | in-house | ±45 | folder | Format kartu insight, supresi sel < 20 nasabah, cek Simpson dan selection bias | **P1** | |
| [ ] | Visualisasi + storytelling | **`neon-viz-storytelling`** | in-house | ±60 | folder | Chart standar model-risk (ROC/KS, kalibrasi, vintage, PSI, AIR); SCQA per audiens (Komite Risiko, MRM, bisnis) | **P1** | |
| [ ] | Storytelling | `data-storytelling` | komunitas | 71 | SKILL.md | Contoh-contohnya SaaS (churn, MRR); strukturnya bagus | P3 | |
| [ ] | Dashboard Power BI | **`neon-powerbi`** | in-house | ±85 | folder | On-prem PBIP + Report Server, star schema, DAX credit risk (default rate, NPL, PSI), RLS fail-closed. **Ditulis ulang dengan kata-kata sendiri, karena skill Power BI komunitas berlisensi GPL-3.0 dan berbasis Service/Fabric (tidak di-vendor)** | **P1** | |

### 3. `ml-engineer`: ±1.231 baris (paling besar)
| ✓ | Tugas | Skill | Sumber | Baris | Install | Catatan review | Prioritas | Keputusan |
|---|---|---|---|---|---|---|---|---|
| [ ] | `FEATURE_ENGINEERING` + `MODELING` + `INFERENCE_OPTIMIZATION` | **`neon-mlops`** | in-house | 55 | folder | Cek tahapan registry ↔ gate, format model tanpa pickle, dan alur rilis GitOps | **P1** | |
| [ ] | `MODELING` (setup MLflow) | `mlflow-onboarding` | MLflow resmi, Apache-2.0 | 262 | SKILL.md | `autolog()` memakai pickle, jadi wajib `log_models=False` (sudah diatur di `neon-mlops`). Ada URL docs dan blok Databricks | P2 | |
| [ ] | Orkestrasi pipeline fitur | `airflow-dag-patterns` | komunitas | 115 | SKILL.md | Contoh `email_on_failure`. File referensinya (tidak dipasang) memakai S3/HTTP | P3 | |
| [ ] | `INFRA_GITOPS_RELEASE` | `deployment-pipeline-design` | komunitas | 106 | SKILL.md | **SKILL.md menyebut auto-rollback (L30, L41)**, yang bertentangan dengan H2 | P2 | |
| [ ] | `INFRA_GITOPS_RELEASE` | `helm-chart-scaffolding` | komunitas | 68 | SKILL.md | `helm dependency update`; hanya `lint`/`template` yang boleh dipakai | P2 | |
| [ ] | `INFRA_GITOPS_RELEASE` | `k8s-security-policies` | komunitas | 347 | SKILL.md | Deskripsinya menyebut PSP yang sudah usang; isinya memakai PSS | P3 | |
| [ ] | CI test | `python-testing-patterns` | komunitas | 278 | SKILL.md | `pip install pytest-cov`, `freezegun` (pakai mirror internal) | P3 | |

### 4. `evaluator-calibrator`: ±894 baris
| ✓ | Tugas | Skill | Sumber | Baris | Install | Catatan review | Prioritas | Keputusan |
|---|---|---|---|---|---|---|---|---|
| [ ] | `EVALUATION_HOLDOUT` | `statistical-analysis` | komunitas | 245 | SKILL.md | Sama dengan skill di `data-scientist` | P3 | |
| [ ] | `EXPLAINABILITY_FAIRNESS` (reason code) | **`neon-reason-codes`** | in-house | 36 | folder | **Dasar regulasinya belum pasti: POJK 11/2022 atau 22/2023, perlu dikonfirmasi Compliance.** Kode RC dan teksnya harus disetujui Compliance | **P1** | |
| [ ] | `EXPLAINABILITY_FAIRNESS` (AIR) | `validating-ai-ethics-and-fairness` | plugin, MIT | 89 | SKILL.md | `pip install fairlearn/aif360`; menyarankan threshold adjustment (harus lewat H3); memberi `allowed-tools: Bash(python:*)` | P2 | |
| [ ] | `MONITORING` (drift) | **`neon-drift-psi`** | in-house | 38 | folder | **Ambang approval-rate ±5/10 pp perlu dikonfirmasi Risk Policy**; jendela proxy DPD30/60 | **P1** | |
| [ ] | `MONITORING` (SLO serving) | `slo-implementation` | komunitas | 274 | SKILL.md | Bersih; fokus ke infrastruktur | P3 | |
| [ ] | `MONITORING` (GenAI) | `querying-mlflow-metrics` | MLflow resmi | 67 | folder | Script `fetch_metrics.py` POST ke server yang diberikan. Pastikan hanya server internal | P2 | |
| [ ] | Red-team GenAI | `llm-evaluation` | komunitas | 145 | SKILL.md | Juri LLM dan bobot BERTScore harus lokal. Belum relevan untuk credit scoring | P3 | |

### 5. `mrm-reviewer`: ±848 baris
| ✓ | Tugas | Skill | Sumber | Baris | Install | Catatan review | Prioritas | Keputusan |
|---|---|---|---|---|---|---|---|---|
| [ ] | `MRM_REVIEW` keamanan | `security-review` | OWASP, CC BY-SA 4.0 | 312 | SKILL.md | Memberi `allowed-tools` Bash dan Task, tetapi `mrm-reviewer` tidak punya Bash, jadi tidak berpengaruh | P3 | |
| [ ] | `MRM_REVIEW` privasi | `ai-model-privacy-audit` | plugin privacy, Apache-2.0 | 209 | SKILL.md | Tool dari GitHub (pakai mirror). Canary injection butuh H1. Memakai held-out data, padahal holdout hanya untuk evaluator | P2 | |
| [ ] | `MRM_REVIEW` privasi | `gdpr-data-handling` | komunitas | 73 | SKILL.md | Tenggat GDPR tidak berlaku; petakan ke UU PDP | P3 | |
| [ ] | `MRM_REVIEW` privasi | **`neon-pii-uupdp`** | in-house | 47 | folder | Sama dengan skill di `data-scientist` | **P1** | |
| [ ] | `MRM_REVIEW` kesiapan produksi | `production-audit` | komunitas | 207 | SKILL.md | Berorientasi web app; lensa SR 11-7/OJK belum ada | P3 | |

### 6. `neon-supervisor`: ±438 baris
| ✓ | Tugas | Skill | Sumber | Baris | Install | Catatan review | Prioritas | Keputusan |
|---|---|---|---|---|---|---|---|---|
| [ ] | Diagnosis `STALLED`/`BLOCKED` | `incident-runbook-templates` | komunitas | 135 | SKILL.md | Contoh `aws eks update-kubeconfig`; rollback harus lewat git revert | P2 | |
| [ ] | Handoff eskalasi | `on-call-handoff-patterns` | komunitas | 70 | SKILL.md | Menyebut Slack, PagerDuty, Loom; ganti ke kanal internal | P3 | |
| [ ] | Review pasca-insiden | `postmortem-writing` | komunitas | 233 | SKILL.md | Template 1 hilang (format rusak) | P3 | |

---

## A2. Skill on-demand (terpasang dan terkunci, TIDAK di-preload; agent membacanya saat tugas membutuhkan)

Skill on-demand tidak menambah konteks agent. Daftarnya ditulis di file agent dalam bentuk path `.claude/skills/<nama>/SKILL.md`. Tidak satu pun tool di bawah ini terpasang di venv factory; semuanya harus diminta lewat mirror internal.

| ✓ | Agent | Tugas | Skill | Sumber | Catatan review | Prioritas | Keputusan |
|---|---|---|---|---|---|---|---|
| [ ] | data-scientist | Data warehouse | **`neon-dbt`** | in-house | dbt Core saja (tanpa Cloud/MCP/hub); lapisan stg→int→mart; PII berhenti di staging; contract pada mart dan `feat_*`; tier test | **P1** | |
| [ ] | data-scientist | Data warehouse | `using-dbt-for-analytics-engineering`, `running-dbt-commands`, `adding-dbt-unit-test` | dbt Labs resmi, Apache-2.0 | Bagian dbt Cloud/MCP/hub harus diabaikan; isinya berkualitas tinggi (4–5/5) | P2 | |
| [ ] | data-scientist | Analitik lokal | **`neon-duckdb`** | in-house | `autoinstall/autoload` extension mati, `enable_external_access=false`, hanya Parquet masked. Pengganti `using-duckdb` (GPL, Fabric-only) | **P1** | |
| [ ] | data-scientist | Data catalog + lineage | **`neon-data-catalog`** | in-house | DataHub on-prem (telemetri mati, profiling nilai mati); tag klasifikasi UU PDP; rantai lineage source→view→fitur→run→model→service | **P1** | |
| [ ] | data-scientist, ml-engineer | Versioning data/pipeline | **`neon-dvc`** | in-house | `core.analytics false`; remote MinIO internal; remote data evaluasi terpisah dengan ACL sendiri; hash `dvc.lock` jadi bukti audit | **P1** | |
| [ ] | ml-engineer | Ingestion | **`neon-dlt`** | in-house | `dlthub_telemetry=false`; merge incremental; schema contract dibekukan (kolom baru = load gagal) | **P1** | |
| [ ] | ml-engineer | Spark | `spark-optimization` | komunitas | AQE, partisi 128–256 MB, skew/salting. Path `s3://` diganti ke internal | P2 | |
| [ ] | ml-engineer | Kafka/Flink | **`neon-streaming`** | in-house | EOS, min ISR 2, sink idempotent durable, Schema Registry BACKWARD, API `KafkaSource`/`KafkaSink`. Mengoreksi anti-pattern di `streaming-data` | **P1** | |
| [ ] | ml-engineer | AutoML | **`neon-autogluon`** | in-house | Hanya sebagai challenger; tanpa bagging acak lintas waktu; **predictor AutoGluon tidak boleh dikirim (pickle)**; model pemenang di-fit ulang lalu diekspor native/ONNX | **P1** | |

**Disimpan sebagai library saja:** `troubleshooting-dbt-job-errors`, `dbt-transformation-patterns` (membawa email mentah sampai ke mart), `spark-engineer` (saran partisi salah), `streaming-data`, `ingesting-data`, `kpi-dashboard-design`, `visualizing-data`.

**Ditolak:** `using-dbt-state` (SaaS berbayar), `building-automl-pipelines`, `academic-plotting` (Gemini API), `creating-data-visualizations`, `dashboard-builder`.

**Tidak di-vendor (GPL-3.0):** 8 skill Power BI dan `using-duckdb`. Isinya sudah diringkas ulang di `neon-powerbi` dan `neon-duckdb`.

## A3. NLP, computer vision, deep learning, dan LLM/RAG (on-demand, ditambahkan 2026-12-12)

Semua skill di bagian ini on-demand dan **hanya dibaca jika di-assign architect** (lihat A4). Vetting dilakukan per file. Ada satu aturan bersama untuk semua skill vendor, yang juga ditulis di paragraf OVERRIDE setiap agent: `pip`/`git clone` diarahkan ke mirror internal, ID model di hub diganti path registry internal (`HF_HUB_OFFLINE=1`), tanpa `push_to_hub`/`trust_remote_code`, telemetri mati, PII di-mask sebelum training/embedding/prompt. Jika ada skill vendor dan skill `neon-*` untuk tugas yang sama, skill `neon-*` yang berlaku.

| ✓ | Agent | Tugas | Skill | Sumber | Catatan review | Prioritas | Keputusan |
|---|---|---|---|---|---|---|---|
| [ ] | ml-engineer | DL training + DLOps | **`neon-dl-training`** | in-house | Bobot dari registry internal; safetensors/ONNX (tanpa `.pt/.bin/.ckpt`); ≥3 seed deterministik; paritas compile ≤1e-4; VRAM ≤0,90; SLA latensi; `dlops_manifest.json` | **P1** | |
| [ ] | ml-engineer | DL training | `pytorch-patterns`, `pytorch-lightning` | komunitas / MIT | `.pt` state_dict → safetensors; `.ckpt` Lightning hanya internal | P2 | |
| [ ] | ml-engineer | Kompresi model | `knowledge-distillation`, `model-pruning` | MIT | git clone + wandb + hub ID → mirror internal; untuk biaya serving | P3 | |
| [ ] | ml-engineer, evaluator | NLP Bahasa Indonesia | **`neon-nlp-id`** | in-house | Scrub PII teks (NIK/NPWP/HP/email/rekening/alamat) dengan placeholder bertipe; normalisasi slang/dialek/code-mixing; baseline TF-IDF+LR dulu; dedup Jaccard 0,85; macro-F1 ≥0,80, ECE, paritas slice dialek ≥0,80 | **P1** | |
| [ ] | ml-engineer | NLP | `huggingface-tokenizers`, `sentence-transformers` | MIT | Ganti hub ID dengan path lokal; model multilingual cocok untuk keluhan | P2 | |
| [ ] | ml-engineer | Speech-to-text call center | `whisper` | MIT | `load_model` mengunduh pickle dari CDN OpenAI → pakai faster-whisper lokal; L62/66 mencetak transkrip mentah (PII); L245 OpenAI harus dihapus | P2 | |
| [ ] | ml-engineer, evaluator | CV e-KYC | **`neon-cv-kyc`** | in-house | Agent tidak pernah membuka KTP/selfie mentah; pHash + split per CIF; OCR CER ≤0,03/WER ≤0,08; PAD APCER ≤0,01/BPCER ≤0,03 (ISO 30107-3); paritas subgroup pencahayaan/perangkat; threshold = H3 | **P1** | |
| [ ] | ml-engineer | CV | `segment-anything`, `vision-sft` | MIT / tanpa lisensi | SAM: jangan `wget` `.pth` (pickle), pakai HF SamModel lokal atau ONNX; vision-sft konseptual | P3 | |
| [ ] | ml-engineer | Fine-tuning LLM | `peft`, `lora-qlora-recipes`, `trl-fine-tuning` | MIT / tanpa lisensi | `push_to_hub` dilarang; dataset hub → JSON lokal; `report_to="none"`; lora-recipes merujuk skill yang tidak kita punya | P2 | |
| [ ] | ml-engineer | Serving LLM on-prem | `vllm`, `llama-cpp`, `gguf` | MIT | vLLM menyarankan `trust-remote-code` (L312-314): dilarang; image docker `:latest` → image internal; llama.cpp untuk fallback CPU | P2 | |
| [ ] | ml-engineer, evaluator | LLM + RAG | **`neon-llm-rag`** | in-house | Hanya LLM yang di-serve internal; PII di-redact sebelum chunk/embed; chunk per pasal/ayat dengan sitasi; hybrid BM25+dense+rerank; ACL saat retrieval; `sanitize_untrusted_prompt_text`; metrik gate GenAI + suite red-team | **P1** | |
| [ ] | ml-engineer | RAG | `rag-implementation`, `embedding-strategies`, `hybrid-search-implementation`, `faiss`, `qdrant`, `prompt-engineering-patterns` | komunitas / MIT | Quickstart cloud (Anthropic/Voyage/Pinecone/Cohere) → model lokal; FAISS `allow_dangerous_deserialization` (pickle) dilarang; Qdrant: `QDRANT__TELEMETRY_DISABLED=true`, tanpa Qdrant Cloud | P2 | |
| [ ] | ml-engineer | Output terstruktur | `outlines`, `instructor` | MIT | Hanya `from_openai(base_url=<vLLM internal>)`; `models.openai(api_key=…)` dilarang | P2 | |
| [ ] | evaluator-calibrator | Evaluasi + red-team GenAI | `lm-evaluation-harness`, `llamaguard`, `prompt-guard` | MIT (skill); **bobot Llama Community License** | Path `pretrained=` lokal; `--allow_code_execution` hanya di sandbox; tanpa `huggingface-cli login`; Prompt-Guard memotong di 512 token | P2 | |

**Disimpan sebagai library saja:** `clip` (`clip.load` mengunduh `.pt` JIT pickle), `blip-2`, `llava` (Gradio `launch()` bisa mengekspos KTP/selfie), `speculative-decoding`, `long-context`, `dspy` (LM default cloud, API usang), `chroma` (telemetri aktif secara default; Qdrant/FAISS sudah cukup), `nemo-guardrails` (engine openai/gpt-4, Presidio tanpa NIK/NPWP).

**Ditolak:** `unsloth` (stub; referensinya dump dokumentasi berisi `push_to_hub` dan wandb), serta 6 stub plugin `Bash(cmd:*)` tanpa kode: `processing-computer-vision-tasks`, `analyzing-text-with-nlp`, `analyzing-text-sentiment`, `optimizing-deep-learning-models`, `adapting-transfer-learning-models`, `building-neural-networks`.

## A4. Assignment skill per use case oleh architect (fungsi 9 `faang-principal-architect`)

Tidak semua skill dipakai di setiap use case. Alurnya:

1. Business problem didiskusikan (`PROBLEM_FRAMING`).
2. Architect memilih skill on-demand untuk tiap agent dan menulis `artifacts/skill_assignment.json`: `{run_id, use_case, assignments: {<agent>: [{skill, task, reason}]}, gaps: [...]}`.
3. Saat `GATE_PRE_IMPL_APPROVAL`, assignment final disalin ke `architect_approval.json` sebagai `skill_assignment`.
4. Agent lain hanya membaca skill on-demand yang di-assign kepadanya. Jika butuh skill lain, atau assignment belum ada, agent harus bertanya ke architect dulu. Skill preload selalu berlaku.

Contoh: untuk use case credit scoring tabular, architect tidak meng-assign skill NLP/CV/LLM sama sekali. Untuk triase keluhan nasabah, architect meng-assign `neon-nlp-id` (+`sentence-transformers`) ke ml-engineer dan evaluator.

Menu skill dirender otomatis dari `ON_DEMAND` di `skills_catalog.py` ke file architect.

---

## B. Skill yang dibutuhkan tetapi BELUM ADA (usulan ditulis in-house)

| Agent | Tugas | Kebutuhan | Kenapa belum ada | Keputusan |
|---|---|---|---|---|
| `faang-principal-architect` | AI Security | Attack tree khusus AI/ML: poisoning, model inversion, ekstraksi model lewat API skor, kebocoran holdout | Skill yang ada generik (contoh account takeover) | |
| `ml-engineer` | `FEATURE_ENGINEERING` | Feature store (offline/online, materialisasi, TTL) secara detail | `neon-mlops` hanya membahas prinsip; kandidat upstream (Feast/Tecton di `implementing-mlops`) ditolak | |
| `ml-engineer` | `INFRA_GITOPS_RELEASE` | GitOps Argo/Flux internal: app-of-apps, canary/blue-green, sync hanya setelah H2 | `gitops-workflow` ditolak (install dari internet, `kubectl apply` URL publik) | |
| `ml-engineer` | `INFERENCE_OPTIMIZATION` | Ekspor ONNX/Treelite untuk model tabular, uji paritas | `quantized-export` khusus LLM | |
| `evaluator-calibrator` | `EVALUATION_HOLDOUT` | Kalibrasi PD (Platt/isotonic), ECE, uji Hosmer-Lemeshow/binomial per grade | Belum ada kandidat | |
| `evaluator-calibrator` | Red-team GenAI | Evaluasi GenAI dengan juri internal (lokalisasi paket MLflow `agent-evaluation`/`build-a-scorer`) | 9 skill MLflow GenAI ditunda | |
| `mrm-reviewer` | `MRM_REVIEW` | Checklist validasi SR 11-7 + POJK/SEOJK manajemen risiko model | `production-audit` berorientasi web app | |
| `neon-supervisor` | Diagnosis | Runbook khusus factory: gate gagal, rework loop, verifikasi receipt Ed25519 | Skill yang ada generik | |

---

## C. Pertanyaan yang perlu dijawab saat review

1. **Regulasi reason code:** POJK 11/2022 atau POJK 22/2023? (berdampak ke `neon-reason-codes`)
2. **Ambang monitoring:** apakah approval-rate shift ±5 pp (warning) dan ±10 pp (critical) disetujui Risk Policy? (berdampak ke `neon-drift-psi`)
3. **ECE:** gate di `config.py` memakai 0,05, sedangkan keputusan rapat credit scoring 0,02. Mana yang berlaku?
4. **Lisensi:** banyak skill komunitas tidak mencantumkan lisensi. Apakah tetap boleh dipakai internal, atau ditulis ulang in-house?
5. **Konteks `ml-engineer`** sekitar 1.231 baris. Apakah `k8s-security-policies` (347 baris) dan `python-testing-patterns` (278 baris) perlu di-preload, atau cukup disimpan di pustaka?
6. **Paket GenAI MLflow:** dilokalkan sekarang, atau ditunda sampai ada use case GenAI/RAG?
7. **Isi `vendor/`:** apakah skill yang ditolak (sekarang 17) tetap disimpan di repo sebagai referensi, atau dihapus?
8. ~~**Kepemilikan tool data engineering**~~ **DIPUTUSKAN 2026-12-12 (user): tetap di `data-scientist`.** dbt, DuckDB, data catalog/lineage, dan DVC dipegang `data-scientist`; dlt, Spark, Kafka/Flink, dan AutoGluon dipegang `ml-engineer`. Sudah sesuai dengan `skills_catalog.py`, jadi tidak ada perubahan konfigurasi.
9. **Paket mirror:** tool mana yang disetujui masuk mirror internal? Saat ini dbt-core, duckdb, dvc, dlt, pyspark, confluent-kafka, apache-flink, autogluon, dan datahub CLI belum ada di venv. AutoGluon membawa dependensi besar.
10. **Celah di `security.py` (control-plane, perlu manusia):** `UNSAFE_MODEL_EXTENSIONS` hanya memblokir `.pkl/.pickle/.dill/.joblib/.marshal`. Format PyTorch `.pt/.pth/.bin/.ckpt` juga berbasis pickle tetapi masih lolos `check_safe_model_artifact`. Apakah ditambahkan? (`neon-dl-training` sudah memperlakukannya sebagai terlarang.)
11. **Lisensi bobot Llama:** LlamaGuard dan Prompt-Guard memakai Llama Community License. Apakah Legal menyetujui pemakaian internal di bank?
12. **Schema `skill_assignment`:** saat ini berupa field tambahan tanpa schema, dan tidak dicek gate. Apakah perlu dibuat `schemas/skill_assignment.schema.json` + pemeriksaan (nama skill harus ada di `ON_DEMAND` agent tersebut)?
13. **Mirror untuk DL/LLM:** torch, transformers, peft, trl, vllm, faster-whisper, sentence-transformers, faiss, qdrant-client, onnxruntime-gpu, plus registry model internal (IndoBERT, LLM generator, embedder, reranker, judge). Mana yang disetujui?
