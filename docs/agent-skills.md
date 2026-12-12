# Skill Agent: Peta per Tugas dan Cara Menambah Skill

**Terakhir diperbarui:** 2026-12-12
**Prinsip:** factory ini adalah **satu repo mandiri**. Semua skill disimpan di `neon-skills/` di dalam repo. Agent hanya membaca skill yang sudah di-install ke `.claude/skills/` repo ini, dan isinya dipin dengan SHA-256. Skill tidak pernah dibaca dari `~/.claude`, cache plugin, cache `uv`, atau internet.

**Sumber kebenaran:** `neon-skills/skills_catalog.py`. Struktur folder dijelaskan di `neon-skills/README.md`.

**Daftar terbaru untuk direview (per agent dan tugas, termasuk tingkat on-demand):** `neon-skills/REVIEW.md`. Isinya 75 skill terpasang: 34 di-preload dan 41 on-demand (termasuk NLP, CV, DL, dan LLM/RAG). Ada 19 skill in-house. Tabel di bagian 1 di bawah adalah snapshot awal.

**Tingkat on-demand:** skill dipasang dan dikunci di `.claude/skills`, tetapi tidak di-preload ke konteks agent. File agent hanya mencantumkan path-nya, dan agent membacanya dengan Read **hanya jika `faang-principal-architect` meng-assign skill itu untuk use case run tersebut** (`artifacts/skill_assignment.json`, lihat REVIEW.md bagian A4). Skill ini didaftarkan di `ON_DEMAND` dalam `skills_catalog.py`, dengan status upstream `on_demand`.

**Status:** pustaka `neon-skills/` sudah terisi. Pemasangan ke `.claude/skills` dan ke agent **belum diterapkan**; tunggu `bash .scratch/agent-skills/apply.sh` dijalankan.

---

## 1. Peta skill per tugas (30 skill yang di-preload)

| Agent | Tugas / fase | Skill |
|---|---|---|
| `faang-principal-architect` | `GATE_PRE_IMPL_APPROVAL` (review desain) | `architect-review` (sudah ada di repo) |
| | Keputusan desain / ADR | `architecture-decision-records` |
| | IT Product Manager (`product_brief`) | `product-capability` |
| | AI Security (`threat_model`) | `stride-analysis-patterns`, `threat-mitigation-mapping`, `attack-tree-construction` |
| `data-scientist` | `PROBLEM_FRAMING` + `DATA_PROFILING` (spesifikasi masked view, PII UU PDP) | **`neon-pii-uupdp`** |
| | `DATA_CONTRACT_PARITY` (DataOps) | `data-quality-frameworks` |
| | Lineage | `data-lineage-tracking` |
| | `EDA` + `SCIENTIFIC_RESEARCH` | `statistical-analysis` |
| | `LEAKAGE_GUARD` + `FEATURE_LEAKAGE_RECHECK` | **`neon-leakage-oot`** |
| `ml-engineer` | `FEATURE_ENGINEERING` + `MODELING` + `INFERENCE_OPTIMIZATION` (MLOps) | **`neon-mlops`** |
| | `MODELING`: setup MLflow (skill resmi MLflow) | `mlflow-onboarding` (selalu `autolog(log_models=False)`) |
| | Orkestrasi pipeline fitur | `airflow-dag-patterns` |
| | `INFRA_GITOPS_RELEASE` (DevOps) | `deployment-pipeline-design`, `helm-chart-scaffolding`, `k8s-security-policies` |
| | CI test | `python-testing-patterns` |
| `evaluator-calibrator` | `EVALUATION_HOLDOUT` (OOT, kalibrasi) | `statistical-analysis` |
| | `EXPLAINABILITY_FAIRNESS`: SHAP dan reason code | **`neon-reason-codes`** |
| | `EXPLAINABILITY_FAIRNESS`: AIR dan equalized odds | `validating-ai-ethics-and-fairness` |
| | `MONITORING`: drift PSI/CSI, label tertunda | **`neon-drift-psi`** |
| | `MONITORING`: SLO serving | `slo-implementation` |
| | `MONITORING`: GenAI (token, latensi, skor juri) | `querying-mlflow-metrics` (skill resmi MLflow) |
| | Red-team GenAI | `llm-evaluation` |
| `mrm-reviewer` | `MRM_REVIEW`: keamanan | `security-review` |
| | `MRM_REVIEW`: privasi (UU PDP) | `ai-model-privacy-audit`, `gdpr-data-handling`, **`neon-pii-uupdp`** |
| | `MRM_REVIEW`: kesiapan produksi | `production-audit` |
| `neon-supervisor` | Diagnosis `STALLED`/`BLOCKED` | `incident-runbook-templates` |
| | Handoff eskalasi | `on-call-handoff-patterns` |
| | Review pasca-insiden | `postmortem-writing` |

Skill **tebal** ditulis in-house di `neon-skills/inhouse/`. Skill ini menggantikan kandidat open-source yang ditolak.

## 2. Pustaka upstream (`neon-skills/vendor/`, 105 skill; status terbaru di `vendor/INDEX.md`)

Semua kandidat disalin verbatim untuk keperluan dev. Statusnya tercatat per skill di `neon-skills/vendor/INDEX.md`:

| Status | Jumlah | Contoh |
|---|---|---|
| `preload` | 25 | lihat tabel bagian 1. Ditambah 5 skill in-house, jadi total 30 skill terpasang (`architect-review` sudah ada di repo) |
| `deferred` | 9 | paket GenAI MLflow (`agent-evaluation`, `build-a-scorer`, `instrumenting-with-mlflow-tracing`, …), `product-lens` |
| `rejected` | 12 | `gitops-workflow`, `ml-pipeline-workflow`, `implementing-mlops`, `pii-detection-pipeline`, `explaining-machine-learning-models`, `searching-mlflow-docs`, `sagemaker-mlflow`, … |
| `library` | 1 | `mlflow` (Orchestra, belum di-review) |

Skill resmi MLflow (`github.com/mlflow/skills`) **tidak diunduh**. Isinya diambil dari paket lokal `mlflow-skinny` 3.16.1 (Apache-2.0 © Databricks) dan sekarang sudah tersimpan di `neon-skills/vendor/`, sehingga tidak bergantung pada cache `uv` lagi.

Yang harus dilokalkan sebelum paket GenAI MLflow dipakai:
- Juri `openai:/…`/`anthropic:/…` diganti ke gateway LLM internal.
- Alur Databricks dan `pip install` otomatis dihapus.
- Trace mentah tidak boleh ditulis ke `/tmp` atau CSV tanpa masking.
- Redaksi NIK/NPWP/+62 diwajibkan, memakai `neon-pii-uupdp`.
- `mlflow.trace.user` tidak boleh berisi identitas mentah.

Simpan versi yang sudah dilokalkan sebagai skill in-house baru, misalnya `inhouse/neon-genai-eval/`.

---

## 3. Cara menambah skill, langkah demi langkah

Contoh kasus: `ml-engineer` butuh skill untuk feature store.

### Langkah 1: Mulai dari tugasnya
Lihat fase atau tugas di `docs/agents.md`. Satu tugas sebaiknya dilayani 1–2 skill. Kalau tugas itu inti dan tidak ada kandidat yang lolos review, langsung lompat ke langkah 4b.

### Langkah 2: Cari di pustaka repo dulu
```
cat neon-skills/vendor/INDEX.md          # 105 skill upstream yang sudah ada di repo
ls neon-skills/inhouse
```
Kalau belum ada di repo, cari skill yang sudah terpasang di mesin dev. **Jangan mengunduh apa pun.**
```
ls ~/.claude/skills | grep -i feature
find ~/.claude/plugins/cache -path "*/skills/*/SKILL.md" | grep -i feature
```

### Langkah 3: Review dengan membaca file
Baca `SKILL.md` sampai habis, beserta semua file yang akan ikut tersalin. Satu jawaban "ya" pada checklist ini berarti skill harus **ditolak** atau dipasang sebagai `skill_md` saja:
- [ ] Ada `pip`/`npm`/`brew`/`helm repo add` dari registry publik, URL publik, atau SaaS/public cloud?
- [ ] Ada `kubectl apply`, `helm install`, `argocd sync --force`, atau deploy imperatif lain?
- [ ] Ada auto-deploy, auto-rollback, auto-retrain, atau perubahan threshold tanpa gate manusia (H2/H3)?
- [ ] Ada serialisasi pickle/joblib, termasuk default `mlflow.sklearn`, `autolog`, atau `pyfunc`?
- [ ] Menyimpan atau menampilkan PII mentah, atau memakai hash tanpa salt untuk NIK/NPWP?
- [ ] Frontmatter memberi `allowed-tools` yang luas, misalnya `Bash(cmd:*)`?
- [ ] Hanya kerangka kosong, atau tidak cocok dengan domain?

Untuk skill besar, gunakan subagent read-only yang hanya memakai Read/Glob. Kalau hook memblokir sebuah perintah, **jangan** pecah string atau ganti tool untuk lolos. Pakai Read, atau minta izin ke manusia.

### Langkah 4a: Skill upstream yang lolos
Tambahkan entri ke `UPSTREAM` di `neon-skills/skills_catalog.py`:
```python
"feature-store-xyz": (_USER / "feature-store-xyz", _P, "catatan review singkat"),
```
Lalu jalankan `python3 neon-skills/vendor_skills.py fetch`. Skill akan disalin ke `neon-skills/vendor/`, dan `INDEX.md` serta `UPSTREAM.lock.json` ikut diperbarui. Kalau semua file skill sudah dibaca, tambahkan namanya ke `FULL_DIR_REVIEWED`. Kalau tidak, hanya `SKILL.md` yang di-install.

### Langkah 4b: Tulis skill in-house (diutamakan untuk tugas inti)
Buat `neon-skills/inhouse/neon-<nama>/SKILL.md` dengan frontmatter `name` dan `description`, lalu isi dengan gaya `neon-mlops`:
- Ambang diambil dari `src/neon_factory/config.py`, bukan dikarang.
- Artefak dan fase merujuk ke nama yang ada di orchestrator.
- Gate manusia dan aturan zero-egress ditulis eksplisit.
- Pakai ulang helper yang sudah ada, misalnya `security.py`.

Skill in-house selalu di-install satu folder penuh.

### Langkah 5: Petakan ke tugas
Di `AGENT_TASK_SKILLS`, pada file yang sama:
```python
"ml-engineer": {
    ...
    "FEATURE_ENGINEERING (feature store)": ["neon-feature-store"],
},
```

### Langkah 6: Jaga anggaran konteks
Isi skill yang di-preload langsung masuk ke konteks agent. Pegangan kasarnya ≤ ~2.000 baris per agent. Skill di atas 500 baris hanya dipakai kalau benar-benar menjadi inti tugas.

### Langkah 7: Kunci hash-nya
```
python3 neon-skills/vendor_skills.py lock
```
Perintah ini gagal kalau skill belum ada di `neon-skills/`, atau kalau statusnya bukan `preload`. Jadi skill `rejected` tidak mungkin terpasang.

### Langkah 8: Uji di salinan percobaan
```
python3 .scratch/agent-restructure/make_trial_copy.py /tmp/neon-trial
bash .scratch/agent-skills/apply.sh /tmp/neon-trial
```
Hasil yang diharapkan:
- `installed N skills`
- `problems: none`
- semua unittest OK
- `doctor healthy = True`

### Langkah 9: Terapkan (manusia)
`.claude/skills` dan `.claude/agents` adalah control-plane, jadi langkah ini dijalankan manusia:
```
bash .scratch/agent-skills/apply.sh
```
Aman dijalankan ulang: skill yang hash-nya sama dilewati, dan patch agent yang sudah sesuai menghasilkan 0 file.

### Langkah 10: Catat
Perbarui tabel bagian 1 di dokumen ini. `vendor/INDEX.md` diperbarui otomatis oleh `fetch`.

### Pemeriksaan rutin
```
python3 neon-skills/check_skills.py
```
Gagal kalau ada skill yang dirujuk agent tetapi tidak ada di repo, atau kalau isi skill yang terpasang berbeda dari lock.
