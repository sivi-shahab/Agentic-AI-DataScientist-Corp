# DataOps, DevOps, dan data engineering eksplisit (tetap 6 agent)

**Status:** STAGED, belum diterapkan. **Tanggal:** 2026-12-12

## Masalah
- DataOps ada sebagai fase `DATA_CONTRACT_PARITY` (`data-scientist`).
- DevOps ada sebagai fase `INFRA_GITOPS_RELEASE` (`ml-engineer`).
- Tugas data engineering (spesifikasi masked view, pipeline fitur, feature store, backfill) belum punya pemilik tertulis.

## Keputusan
Jumlah agent tetap 6 (dipilih user). Tidak ada agent, fase, gate, atau schema baru. Yang berubah hanya dua definisi agent: masing-masing mendapat satu section tambahan di akhir file.

| File | Section baru |
|---|---|
| `.claude/agents/data-scientist.md` | **DataOps & data engineering (hulu):** spesifikasi masked view untuk H1, kontrak data dan kualitas (freshness, volume, null, keunikan, rentang), lineage `source → masked view → SHA-256` |
| `.claude/agents/ml-engineer.md` | **DevOps & data engineering (hilir):** pipeline fitur berversi untuk offline/online, backfill point-in-time, feature store, CI test, rollback plan (`schemas/rollback_plan.schema.json`), canary/shadow |

| `.claude/agents/faang-principal-architect.md` | Fungsi 7 **IT Product Manager** (`product_brief` di `architect_approval.json`) dan fungsi 8 **AI Security** (`threat_model` di `architect_approval.json`, kontrol → `conditions`). Fungsi 9 **Skill assignment** per use case (`artifacts/skill_assignment.json` → `skill_assignment` di `architect_approval.json`; detail dan menu ada di patch agent-skills). Judul diubah dari "6 Expanded Functions" menjadi "9" |

Data governance **tidak** diberikan ke arsitek karena itu konflik kepentingan. Data governance sudah tersebar ke DPO (H1), `data-scientist`, hook, `security.py`, dan `mrm-reviewer`; lihat `docs/agents.md` § Data governance.

Field tambahan masuk ke artefak yang sudah ada (`architect_approval.json`, `problem_framing.json`, `data_contract.json`, `feature_spec.json`, `training_manifest.json`, `release_infra.json`). Artefak-artefak itu tidak punya JSON schema ketat, jadi tidak ada gate yang rusak.

Pembuatan masked view tetap dikerjakan **manusia** (tim data platform + DPO di H1). Agent hanya menulis spesifikasi dan memverifikasi.

## Cara menerapkan (oleh manusia)
```
bash .scratch/ops-functions/apply.sh
```
Langkahnya: build patch, `patch -p1` (dry-run dulu), sync ke `.agent/`, unittest, lalu neon_doctor.

Patch ini tidak bergantung pada urutan `.scratch/mrm-remediation/`, karena anchor-nya baris terakhir file yang tidak disentuh remediasi.

## Uji di salinan percobaan
| Skenario | Hasil |
|---|---|
| Hanya ops-functions | 12/12 test OK, doctor healthy |
| Remediasi MRM, lalu ops-functions | 21/21 test OK, doctor healthy. Section tersinkron ke `.claude/agents` dan `.agent/agents` |

## Belum dikerjakan
- Belum ada gate deterministik untuk field baru (misalnya memvalidasi `release_infra.rollback_plan` dengan schema). Tambahkan jika MRM memintanya.
