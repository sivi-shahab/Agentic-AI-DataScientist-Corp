# Pemasangan skill ke agent (staging control-plane)

**Status:** STAGED, belum diterapkan. **Tanggal:** 2026-12-12

Pustaka skill sudah ada di repo, di `neon-skills/` (lihat `neon-skills/README.md`). Folder ini hanya berisi langkah yang menyentuh control-plane dan karena itu dijalankan manusia:

| File | Fungsi |
|---|---|
| `build_patch.py` | Membaca `neon-skills/skills_catalog.py`, lalu menulis blok `skills:` dan section "Skills per task" di 6 file agent. Bisa dijalankan ulang |
| `apply.sh` | `vendor_skills.py install` (salin ke `.claude/skills` + verifikasi SHA-256) → patch agent → sync `.agent/` → `check_skills.py` → unittest → doctor |
| `agent-skills.patch` | Dibuat ulang setiap kali `apply.sh` dijalankan |

```
bash .scratch/agent-skills/apply.sh
```
Urutannya bebas terhadap `.scratch/mrm-remediation` dan `.scratch/ops-functions`.

## Uji di salinan percobaan (2026-12-12)
| Skenario | Hasil |
|---|---|
| remediation → ops-functions → agent-skills | 30 skill terpasang, 33 referensi skill, `problems: none`, 21/21 OK, doctor healthy |
| `apply.sh` dijalankan ulang | patch 0 file, skill dilewati karena hash sama, doctor healthy |

## Catatan
- `validating-ai-ethics-and-fairness` memberi `allowed-tools: Bash(python:*)`, dan `security-review` memberi Bash dan Task. Tool tetap dibatasi oleh field `tools:` agent dan oleh hook.
- Lisensi: lihat `neon-skills/README.md`. Atribusi Apache-2.0 untuk skill MLflow perlu ditambahkan sebelum dipakai di produksi.
