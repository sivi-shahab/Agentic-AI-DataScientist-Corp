# neon-skills: pustaka skill agent di dalam repo

Semua skill agent Neon factory disimpan di sini. Repo ini tidak membutuhkan `~/.claude/skills`, cache plugin, atau cache `uv` lagi. Peta per tugas dan langkah menambah skill ada di `docs/agent-skills.md`.

```
neon-skills/
├── inhouse/                 skill yang kita tulis sendiri (diutamakan untuk tugas inti)
│   ├── neon-mlops/          ml-engineer: pipeline fitur PIT, MLflow internal, registry terikat gate, tanpa pickle, rilis GitOps
│   ├── neon-pii-uupdp/      data-scientist + mrm-reviewer: NIK/NPWP/+62, pseudonim HMAC, spesifikasi masked view H1
│   ├── neon-leakage-oot/    data-scientist: split OOT, point-in-time, ambang gate dari config.py
│   ├── neon-reason-codes/   evaluator-calibrator: WoE/TreeSHAP, reason code berbahasa Indonesia, uji aditivitas/stabilitas
│   └── neon-drift-psi/      evaluator-calibrator: PSI/CSI, label tertunda, eskalasi tanpa auto-retrain
├── vendor/                  salinan verbatim 105 skill upstream (pustaka dev); status di vendor/INDEX.md
│   └── UPSTREAM.lock.json   sumber asal + SHA-256 setiap skill upstream
├── skills_catalog.py        SUMBER KEBENARAN: agent → tugas → skill, dan status semua skill upstream
├── SKILLS.lock.json         SHA-256 dari 75 skill terpasang (preload + on-demand), sesuai bentuk saat di-install
├── vendor_skills.py         fetch | lock | install
└── check_skills.py          memastikan semua skill agent ada di .claude/skills repo ini dan cocok dengan lock
```

## Status skill upstream (`vendor/INDEX.md`)
| Status | Arti |
|---|---|
| `preload` | Lolos review dan dipasang ke agent sesuai tugasnya |
| `deferred` | Disimpan untuk dev (misalnya paket GenAI MLflow). Perlu dilokalkan dulu: juri internal, masking PII, tanpa Databricks |
| `rejected` | Disimpan hanya sebagai referensi. **Jangan pernah di-preload.** `lock` menolak skill berstatus ini |
| `library` | Belum di-review (misalnya `mlflow` dari Orchestra) |

Hanya skill `preload` dan `inhouse` yang masuk ke `.claude/skills/`. Skill `rejected` dan `deferred` tidak bisa dipanggil oleh sesi mana pun.

## Perintah
```
python3 neon-skills/vendor_skills.py fetch     # dev box: salin ulang upstream ke vendor/ (sudah dijalankan 2026-12-12)
python3 neon-skills/vendor_skills.py lock      # setelah mengubah katalog atau skill
bash .scratch/agent-skills/apply.sh            # MANUSIA: install ke .claude/skills + patch agent + test + doctor
python3 neon-skills/check_skills.py            # cek rutin
```

## Lisensi
Skill upstream tetap memakai lisensinya masing-masing:
- MLflow: Apache-2.0 © Databricks.
- `security-review`: CC BY-SA 4.0 (OWASP).
- `data-lineage-tracking` dan `ai-model-privacy-audit`: Apache-2.0.
- `validating-ai-ethics-and-fairness`: MIT.
- Sisanya: banyak yang tidak mencantumkan lisensi, jadi perlu dicek tim legal sebelum dipakai di produksi.

Skill di `inhouse/` adalah milik Neon.
