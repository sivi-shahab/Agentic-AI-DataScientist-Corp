# Neon AI Data Scientist Factory: 6 Agent dan Tugasnya

**Terakhir diperbarui:** 2026-12-12
**Sumber kebenaran:** `.claude/agents/*.md` (definisi agent) dan `PHASE_TO_AGENT` di `src/neon_factory/orchestrator.py` (siapa memegang fase apa). Jika dokumen ini berbeda dengan kedua sumber itu, yang benar adalah kodenya.

> **Status remediasi MRM:** perubahan yang ditandai ➜ di bawah sudah di-staging di `.scratch/mrm-remediation/`, tetapi **belum diterapkan**. Setelah `bash .scratch/mrm-remediation/apply.sh` dijalankan, perbarui dokumen ini dengan menghapus tanda ➜ dan memindahkan isinya ke teks utama.
>
> **Status fungsi DataOps/DevOps/data engineering:** bagian yang ditandai ✚ sudah di-staging di `.scratch/ops-functions/`, tetapi **belum diterapkan**. Patch ini bisa diterapkan sebelum atau sesudah remediasi MRM. Setelah `bash .scratch/ops-functions/apply.sh` dijalankan, hapus tanda ✚.

## Di mana DataOps, DevOps, dan data engineering?

Ketiganya **tidak punya agent sendiri**. Fungsinya dibagi ke dua agent yang sudah ada, supaya pembagian maker-checker tidak berubah:

| Fungsi | Pemilik | Fase / artefak |
|---|---|---|
| Data engineering hulu: spesifikasi masked view untuk H1 | `data-scientist` | `PROBLEM_FRAMING` → `problem_framing.json` ✚ |
| DataOps: kontrak data, kualitas, kesegaran, lineage | `data-scientist` | `DATA_CONTRACT_PARITY` → `data_contract.json` |
| Data engineering hilir: pipeline fitur, feature store offline/online, backfill | `ml-engineer` | `FEATURE_ENGINEERING` → `feature_spec.json` ✚ |
| DevOps: CI, GitOps, rollback, canary/shadow | `ml-engineer` | `INFRA_GITOPS_RELEASE` → `release_infra.json` ✚ |
| Pembuatan masked view dan akses ke sistem sumber | **Manusia** (tim data platform + DPO) | `GATE_H1_DATA_ACCESS` |

Agent tidak pernah menulis ke sistem sumber. Agent hanya menulis spesifikasi dan memverifikasi hasilnya.

## Data governance

Data governance sudah ada, tetapi tersebar dan **sengaja tidak diberikan ke arsitek**. Arsitek adalah pihak yang ingin modelnya jalan, jadi tidak boleh sekaligus menjadi penjaga datanya.

| Kontrol | Pemilik |
|---|---|
| Persetujuan akses data dan masked view (`GATE_H1_DATA_ACCESS`) | DPO (manusia) |
| Scan PII, hash dataset, kontrak data, lineage ✚ | `data-scientist` |
| Pagar holdout, blokir `.neon/keys`, blokir egress | hook `pre_tool_guard.py` (deterministik) |
| Scanner PII/secret/prompt injection, larangan pickle | `src/neon_factory/security.py` |
| Audit kepatuhan UU PDP/OJK atas semua artefak | `mrm-reviewer` |

Yang belum ada: register katalog data (pemilik data, klasifikasi, masa retensi per tabel). Ini sebaiknya milik tim data governance manusia, bukan agent.

---

## Ringkasan

| # | Agent | Peran | Model | Tool | Fase pipeline |
|---|---|---|---|---|---|
| 1 | `faang-principal-architect` | Arsitek dan pemberi persetujuan teknis | opus | Read, Write, Bash, Glob, Grep | `GATE_PRE_IMPL_APPROVAL`, `discuss()` |
| 2 | `data-scientist` | Semua pekerjaan sebelum implementasi | opus | Read, Write, Bash, Glob, Grep | `PROBLEM_FRAMING` → `SCIENTIFIC_RESEARCH` |
| 3 | `ml-engineer` | Pembangun setelah approval | sonnet | Read, Write, Edit, Bash, Glob, Grep | `FEATURE_ENGINEERING`, `MODELING`, `INFERENCE_OPTIMIZATION`, `INFRA_GITOPS_RELEASE`, `MONITORING` ➜ tanpa `MONITORING` |
| 4 | `evaluator-calibrator` | Validator lini kedua | sonnet | Read, Write, Bash, Glob, Grep | `EVALUATION_HOLDOUT`, `EXPLAINABILITY_FAIRNESS` ➜ + `MONITORING` |
| 5 | `mrm-reviewer` | Auditor MRM independen | opus | Read, Write, Glob, Grep | `MRM_REVIEW` |
| 6 | `neon-supervisor` | Pengawas pipeline | opus | Read, Bash, Glob, Grep | eskalasi saat `STALLED`/`BLOCKED` |

**Alur:**

```
data-scientist (merancang)
  → faang-principal-architect (menyetujui: architect_approval.json)
  → ml-engineer (membangun)
  → evaluator-calibrator (menguji di holdout)
  → mrm-reviewer (mengaudit)
  → manusia (GATE_H2 promosi, GATE_H3 cut-off)

neon-supervisor mengawasi seluruh alur.
```

---

## 1. `faang-principal-architect`: arsitek dan pemberi persetujuan teknis

- **Model / tool:** opus · Read, Write, Bash, Glob, Grep (tanpa Edit)
- **Fase:** `GATE_PRE_IMPL_APPROVAL`, plus sesi diskusi `discuss()`

**Tugas:**
- Menjadi teman diskusi untuk problem framing, desain, dan trade-off (tabular vs DL vs RAG).
- Mereview `problem_framing.json`, `data_profile.json`, `leakage_audit.json`, dan `research_plan.json` (FMEA RPN dan CRISP-ML(Q)).
- Menerbitkan `architect_approval.json` dengan verdict `APPROVED`, `APPROVED_WITH_CONDITIONS`, atau `REJECTED_REWORK`, beserta `delegated_agent_directives` untuk `ml-engineer`. `gates.py` mewajibkan `reviewer_agent` bernilai `faang-principal-architect`.
- Menengahi konflik antar agent, misalnya akurasi vs latensi P99.
- Mencegah over-engineering: scorecard WoE-logistic dulu, GBM/DL hanya jika lift-nya terbukti.
- Menjaga experiment graph (`neon-graph recommend`) supaya eksperimen yang sudah terbukti gagal tidak diulang.
- ✚ **IT Product Manager:** menyusun objek `product_brief` di `architect_approval.json`. Isinya: masalah bisnis dan pemiliknya, KPI bisnis (baseline dan target), batas minimum KPI model, scope dan non-goals, peta stakeholder (Risk, Credit Ops, IT, Compliance, DPO), acceptance criteria per rilis, rencana rollout shadow → canary → full, serta budget. Target produk **tidak boleh** menurunkan batas metrik, fairness, atau gate. Tenggat waktu tidak boleh menjadi alasan untuk approve.
- ✚ **AI Security (threat model saat desain, lini pertama):** menyusun objek `threat_model` di `architect_approval.json`. Ancaman yang dicakup: data poisoning, membership inference, ekstraksi model lewat API skor, input aplikasi yang dimanipulasi, prompt injection/jailbreak (GenAI), supply chain model, secret di kode/log, dan PII di log atau reason code. Setiap ancaman harus punya kontrol konkret yang diturunkan menjadi `conditions` untuk `ml-engineer`. Verifikasi independennya tetap di `evaluator-calibrator` (red-team) dan `mrm-reviewer`.
- ✚ **Skill assignment per use case:** setelah business problem didiskusikan, architect memilih skill on-demand mana yang dipakai tiap agent dan menulis `artifacts/skill_assignment.json`. Versi finalnya dikonfirmasi sebagai `skill_assignment` di `architect_approval.json`. Agent lain hanya membaca skill on-demand yang di-assign kepadanya. Contoh: credit scoring tabular tidak mendapat skill NLP/CV/LLM.

**Batasan:**
- Tidak boleh mem-bypass human gate H1/H2/H3.
- ➜ Setelah remediasi, hanya mengelola `data-scientist`, `ml-engineer`, dan `neon-supervisor`. Ia berkoordinasi dengan validator (`evaluator-calibrator`, `mrm-reviewer`), tetapi tidak boleh mengarahkan atau membatalkan temuan mereka.

## 2. `data-scientist`: semua pekerjaan sebelum implementasi

- **Model / tool:** opus · Read, Write, Bash, Glob, Grep (tanpa Edit)
- **Fase:** `PROBLEM_FRAMING`, `DATA_CONTRACT_PARITY`, `DATA_PROFILING`, `EDA`, `LEAKAGE_GUARD`, `SCIENTIFIC_RESEARCH`

**Tugas dan artefak per fase:**

| Fase | Artefak | Isi |
|---|---|---|
| `PROBLEM_FRAMING` | `problem_framing.json` | Modalitas, pemetaan regulasi (OJK, PSAK 71, UU PDP, ISO 30107-3), strategi split, spesifikasi akses data UU PDP |
| `DATA_CONTRACT_PARITY` | `data_contract.json` | Kontrak data, SLA kesegaran, batas null, skew offline/online `≤ 1e-5` |
| `DATA_PROFILING` | `data_profile.json` | Hash SHA-256 dataset, scan PII UU PDP |
| `EDA` | `eda_summary.json` | Stabilitas vintage, class imbalance, slice teks/dialek, kualitas gambar |
| `LEAKAGE_GUARD` | `leakage_audit.json` | Overlap temporal, `cif_hash` lintas partisi, target proxy (`\|corr\|>0.95` / `AUC>0.98`), near-duplicate teks, pHash gambar |
| `SCIENTIFIC_RESEARCH` | `research_plan.json` | Hipotesis yang bisa difalsifikasi, baseline EXP-0, FMEA (RPN = S×O×D, mitigasi untuk RPN > 35), 6 dimensi CRISP-ML(Q), kutipan playbook `.neon/knowledge/` (bukan `4_archives/`) |
| ➜ `FEATURE_LEAKAGE_RECHECK` (baru) | `feature_leakage_audit.json` | Audit ulang leakage atas `feature_spec.json` final buatan `ml-engineer`, diikat dengan hash SHA-256 |

✚ **DataOps dan data engineering hulu:**
- Spesifikasi masked view dicatat di `problem_framing.json`: tabel sumber, join key `cif_hash`, allow-list kolom, aturan masking per kolom PII, dan kolom `available_ts`. Tim data platform membangun view-nya, lalu DPO menandatangani H1.
- `data_contract.json` per view memuat skema dan dtype, SLA kesegaran (SLIK ≤ 35 hari), rentang volume, batas null, keunikan key, dan rentang valid target serta nominal. Jika kontrak dilanggar, fase gagal. Data tidak boleh ditambal agar lolos.
- Lineage: `source_table → masked_view → SHA-256 snapshot`.

**Batasan:**
- Tidak membangun fitur atau model.
- Tidak membaca `.neon/holdout/**`.
- Bash hanya untuk analisis read-only atas view data yang dimasking.

## 3. `ml-engineer`: pembangun setelah approval

- **Model / tool:** sonnet · Read, Write, Edit, Bash, Glob, Grep
- **Fase:** `FEATURE_ENGINEERING`, `MODELING`, `INFERENCE_OPTIMIZATION`, `INFRA_GITOPS_RELEASE`, `MONITORING` ➜ (`MONITORING` dipindah ke `evaluator-calibrator`)

**Tugas dan artefak per fase:**

| Fase | Artefak | Isi |
|---|---|---|
| `FEATURE_ENGINEERING` | `feature_spec.json` | Fitur point-in-time, binning WoE, scrubber teks UU PDP, dedup pHash, chunker RAG. Transformer di-fit hanya pada train (`seed=42`), parity `≤ 1e-5` |
| `MODELING` | `training_manifest.json` (+ `dlops_manifest.json` untuk GPU/DL) | EXP-0 dulu, lalu challenger, log MLflow, kalibrasi di fold validasi. DLOps: ≥2 seed (std ≤ 0.005), VRAM ≤ 90%, parity terkompilasi ≤ 1e-4 |
| `INFERENCE_OPTIMIZATION` | `inference_benchmark.json` | Artefak ONNX/Treelite, parity `≤ 1e-5`, Spearman `≥ 0.9999`, P99, biaya per 1 juta prediksi |
| `INFRA_GITOPS_RELEASE` | `release_infra.json` | Manifest GitOps `@sha256:`, non-root, read-only rootfs, NetworkPolicy zero-egress, KEDA `minReplicaCount ≥ 2` |
| `MONITORING` ➜ pindah | `monitoring_spec.json` | PSI 0,10/0,25, drift embedding, telemetri RAG, window label tertunda |

✚ **DevOps dan data engineering hilir:**
- `feature_spec.json` mendefinisikan fitur sebagai kode berversi. Jalur offline (training) dan online (serving) memakai kode yang sama. Isinya juga mencakup backfill point-in-time atas `application_ts`, jadwal refresh, dan entity key `cif_hash` di feature store.
- CI: setiap perubahan disertai unit test transform dan parity test pada sampel beku. Perintah dan hasil test dicatat di `training_manifest.json`.
- `release_infra.json` memuat rollback plan yang sesuai `schemas/rollback_plan.schema.json`, image model sebelumnya yang di-pin `@sha256:`, serta rollout canary/shadow sebelum trafik penuh.

**Batasan:**
- Hanya jalan setelah `architect_approval.json` terbit, dan wajib mengikuti directive serta conditions di dalamnya.
- Tidak membaca holdout.
- Tidak memakai pickle/joblib (hanya safetensors, ONNX, atau JSON).
- Tidak menjalankan `kubectl apply`. Rilis hanya lewat GitOps setelah H2.

## 4. `evaluator-calibrator`: validator lini kedua

- **Model / tool:** sonnet · Read, Write, Bash, Glob, Grep (tanpa Edit)
- **Fase:** `EVALUATION_HOLDOUT`, `EXPLAINABILITY_FAIRNESS` ➜ + `MONITORING`

**Tugas dan artefak per fase:**

| Fase | Artefak | Isi |
|---|---|---|
| `EVALUATION_HOLDOUT` | `evaluation_report.json` | Metrik OOT, kalibrasi, fairness, metrik CV/NLP, red-team GenAI |
| `EXPLAINABILITY_FAIRNESS` | `explainability_fairness.json` | SHAP global/lokal, reason code Bahasa Indonesia, audit fairness demografi/dialek/pencahayaan (DIR `≥ 0.80`) |
| ➜ `MONITORING` | `monitoring_spec.json` | Ambang PSI/drift ditetapkan validator independen, bukan pembangun model. Termasuk maturity label 12 bulan dan pemicu retrain/rollback ke MRM |

**Batasan:**
- **Satu-satunya agent yang boleh membaca `.neon/holdout/**`** (read-only). Aturan ini ditegakkan hook `pre_tool_guard.py` lewat `NEON_AGENT_ROLE`.
- Tidak mengubah fitur atau model.
- Tidak mengembalikan metrik holdout ke `ml-engineer` sebagai sinyal tuning.
- ➜ Setelah remediasi, melapor ke Head of MRM (manusia), bukan ke arsitek.

## 5. `mrm-reviewer`: auditor Model Risk Management independen

- **Model / tool:** opus · Read, Write, Glob, Grep (tanpa Bash dan Edit)
- **Fase:** `MRM_REVIEW`, sebelum `GATE_H2_PROMOTION`

**Tugas:**
- Mengaudit semua artefak run terhadap `.neon/knowledge/3_resources/reference/02_mrm_validation_checklist.md`.
- Memverifikasi `fmea_register`, `crisp_mlq_checklist`, `architect_approval.json`, audit log, dan kepatuhan OJK/BI/UU PDP.
- Menerbitkan `mrm_verdict.json`. `APPROVED_FOR_GATE_H2` hanya jika tidak ada temuan BLOCKER.

**Batasan:**
- Keputusan promosi tetap di tangan Head of MRM (manusia) di H2.
- ➜ Setelah remediasi, melapor langsung ke Head of MRM. Arsitek tidak boleh mengarahkan atau mengubah verdict-nya.

## 6. `neon-supervisor`: pengawas pipeline

- **Model / tool:** opus · Read, Bash, Glob, Grep (tanpa Write dan Edit)
- **Fase:** tidak memegang fase. Ia menjadi target eskalasi saat agent gagal mencapai `max_retries_per_phase`.

**Tugas:**
- Mendiagnosis run `STALLED`/`BLOCKED` dari `.neon/runs/<run_id>/state.json`, `audit_log.jsonl`, dan `.neon/graph/experiment_graph.json`.
- Mengatur rework yang dibatasi jumlah retry.
- Memeriksa kesiapan receipt Ed25519.

**Batasan:**
- Read-only. Tidak bisa mengubah `state.json` (dilindungi hook).
- Tidak boleh mem-bypass gate H1/H2/H3.
- Tidak membaca holdout.

---

## Keputusan yang tetap di tangan manusia

| Gate | Pemilik | Yang diputuskan |
|---|---|---|
| `GATE_H1_DATA_ACCESS` | DPO | View data yang dimasking, sebelum profiling dan modeling |
| `GATE_H2_PROMOTION` | Head of MRM | Promosi model sebelum rilis GitOps |
| `GATE_H3_THRESHOLD_CHANGE` | Risk Policy Committee | Cut-off / ambang keputusan kredit |

Aturan 4-eyes: initiator run tidak boleh menyetujui gate miliknya sendiri, dan approver H1 ≠ approver H2.

## Pemisahan tugas (SR 11-7, three lines of defense)

| Lini | Agent | Prinsip |
|---|---|---|
| Lini 1 (pengembang) | `data-scientist`, `ml-engineer` | Merancang dan membangun. ➜ Fitur final diaudit ulang oleh pihak yang bukan pembuatnya |
| Lini 2 (validasi) | `evaluator-calibrator` | Satu-satunya yang memegang holdout dan menguji secara independen |
| Lini 2/3 (audit) | `mrm-reviewer` | Audit independen sebelum H2 |
| Persetujuan teknis | `faang-principal-architect` | Gerbang sebelum implementasi |
| Kontrol | `neon-supervisor` + hook | Pengawasan read-only. Hook menegakkan fence holdout, zero-egress, dan proteksi control-plane |

Temuan MRM yang masih terbuka: **MAJOR-3**, yaitu kepemilikan artefak belum dikunci per role di hook. Lihat `.scratch/agent-restructure/README.md` bagian 9.

---

## ✚ Skill yang di-preload

Skill dipetakan **per tugas**, lalu di-vendor ke `.claude/skills/` di repo ini dan dipin SHA-256. Agent tidak membaca skill dari luar repo. Statusnya masih staging di `.scratch/agent-skills/` dan belum diterapkan. Peta lengkap, daftar penolakan, dan langkah menambah skill ada di **`docs/agent-skills.md`**. Konstitusi dan hook tetap lebih tinggi daripada isi skill.

## Berinteraksi dengan agent

**Di kantor Pixel Agents (selalu ada, walau idle):** keenam agent berjalan sebagai sesi tmux terpisah.

```bash
scripts/pixel_office.sh status          # lihat sesi yang hidup
scripts/pixel_office.sh up              # nyalakan yang belum jalan
scripts/pixel_office.sh down            # matikan semua
tmux attach -t neon-<nama-agent>        # mengobrol langsung, misalnya: tmux attach -t neon-ml-engineer
                                        # keluar tanpa mematikan sesi: Ctrl-b lalu d
```

**Catatan:**
- Pixel hanya bisa mengetik ke sesi yang ia luncurkan sendiri. Untuk sesi tmux, gunakan `tmux attach`.
- Pixel 1.6.0 tidak menampilkan label role di atas karakter untuk sesi biasa. Nama role terlihat di prompt (`@ml-engineer`) dan nama sesi.
- Jangan `cd` ke subfolder di dalam sesi agent. Hook di `.claude/settings.json` memakai path relatif, jadi `cd` mengunci semua tool di sesi itu. Pulihkan dengan `! cd /root/AI_DS_Factory/neon-ds-factory`. Perbaikan permanennya adalah memakai `$CLAUDE_PROJECT_DIR` di perintah hook, dan itu perubahan control-plane oleh manusia.

## Riwayat

- **2026-12-12:** restrukturisasi 17 → 6 agent (`.scratch/agent-restructure/README.md`).
- **2026-12-12:** review MRM pasca-restrukturisasi menemukan 0 BLOCKER dan 4 MAJOR. Perbaikan MAJOR-1/2/4 di-staging di `.scratch/mrm-remediation/README.md`.
- **2026-12-12:** rapat credit scoring PSAK 71 dipimpin arsitek. Notulennya di `.scratch/meeting-credit-scoring/04_notulen.md`.
- **2026-12-12:** fungsi DataOps, DevOps, dan data engineering dibuat eksplisit di `data-scientist` dan `ml-engineer` tanpa menambah agent. Arsitek juga mendapat jobdesk IT Product Manager dan AI Security. Perubahannya di-staging di `.scratch/ops-functions/README.md`.
- **2026-12-12:** skill dipetakan per tugas dan di-vendor ke repo ini: pustaka `neon-skills/` dibuat. Isinya 5 skill in-house (`neon-mlops`, `neon-pii-uupdp`, `neon-leakage-oot`, `neon-reason-codes`, `neon-drift-psi`) dan 47 skill upstream verbatim, termasuk skill resmi MLflow. Sebanyak 30 skill di-preload per tugas. Detailnya di `docs/agent-skills.md`.
