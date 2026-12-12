# Remediasi MRM: MAJOR-1, MAJOR-2, MAJOR-4

**Status:** STAGED. Sudah diuji di salinan repo, belum diterapkan.
**Tanggal:** 2026-12-12
**Sumber temuan:** review read-only `mrm-reviewer` dan `faang-principal-architect` atas struktur 6 agent (lihat `../agent-restructure/README.md` bagian 9).
**Kenapa di-staging:** semua file target adalah path control-plane yang dikunci `pre_tool_guard.py`, jadi **manusia** yang menjalankan `apply.sh`.

**Tidak termasuk paket ini:** MAJOR-3 (ACL artefak per role di hook dan tanda tangan Ed25519 pada artefak verdict). Itu mengubah hook keamanan dan sebaiknya di-review terpisah.

---

## 1. Ringkasan perubahan

| Temuan | Masalah | Perbaikan |
|---|---|---|
| **MAJOR-1** | Leakage hanya diaudit sebelum fitur dibangun. Fitur final buatan `ml-engineer` tidak pernah dicek ulang oleh pihak lain. | Fase baru **`FEATURE_LEAKAGE_RECHECK`** antara `FEATURE_ENGINEERING` dan `MODELING`, dikerjakan `data-scientist`. Ada gate deterministik baru `run_feature_leakage_recheck_gate`. |
| **MAJOR-2** | `ml-engineer` menetapkan ambang drift untuk modelnya sendiri. | Fase `MONITORING` dipindah ke `evaluator-calibrator`. |
| **MAJOR-4** | Validator (`evaluator-calibrator`, `mrm-reviewer`) melapor ke arsitek yang juga mengarahkan pengembangan. | Keduanya melapor ke **Head of MRM (manusia)**. Arsitek hanya berkoordinasi dan tidak boleh mengarahkan, menyetel, atau membatalkan hasil validasi. |

### Alur fase setelah remediasi

```
... SCIENTIFIC_RESEARCH (data-scientist)
 → GATE_PRE_IMPL_APPROVAL (faang-principal-architect)
 → FEATURE_ENGINEERING (ml-engineer)              maker
 → FEATURE_LEAKAGE_RECHECK (data-scientist)       checker  ← BARU
 → MODELING (ml-engineer)
 → EVALUATION_HOLDOUT, EXPLAINABILITY_FAIRNESS (evaluator-calibrator)
 → INFERENCE_OPTIMIZATION (ml-engineer)
 → MRM_REVIEW (mrm-reviewer) → GATE_H2_PROMOTION (manusia)
 → INFRA_GITOPS_RELEASE (ml-engineer)
 → MONITORING (evaluator-calibrator)              ← DIPINDAH
```

## 2. Gate baru: `run_feature_leakage_recheck_gate(art_dir)`

File `src/neon_factory/gates.py`, dipanggil di `_run_phase_deterministic_gates` saat fase `FEATURE_LEAKAGE_RECHECK`. Jika `feature_spec.json` ada, gate ini mewajibkan `feature_leakage_audit.json`:

```json
{
  "auditor_agent": "data-scientist",
  "feature_spec_sha256": "<sha256 dari byte feature_spec.json>",
  "passed": true,
  "violations": []
}
```

Gate gagal (run menjadi `STALLED`) jika:
- file audit hilang atau bukan objek JSON;
- `auditor_agent` bukan `data-scientist`, yaitu pembuat fitur mengaudit dirinya sendiri;
- `feature_spec_sha256` tidak cocok dengan `feature_spec.json` saat ini, artinya fitur diubah setelah diaudit;
- `passed` bukan `true`, atau `violations` tidak kosong.

**Batasan yang diketahui:**
- Gate dilewati jika `feature_spec.json` tidak ada (misalnya mode dry-run). Ini mengikuti pola gate artefak lain di repo.
- `auditor_agent` masih berupa string. Selama MAJOR-3 belum dikerjakan, agent yang punya Write secara teknis masih bisa memalsukan field itu. Ikatan hash memastikan audit merujuk ke fitur final, tetapi tidak membuktikan siapa penulisnya.

## 3. Daftar perubahan per file (13 file di `remediation.patch`)

**Kode dan tes**
- `src/neon_factory/gates.py`: `import hashlib` dan fungsi `run_feature_leakage_recheck_gate`.
- `src/neon_factory/orchestrator.py`:
  - `Phase.FEATURE_LEAKAGE_RECHECK`
  - `PHASE_TO_AGENT`: recheck ke `data-scientist`, `MONITORING` ke `evaluator-calibrator`
  - `NEXT_PHASE`: `FEATURE_ENGINEERING → FEATURE_LEAKAGE_RECHECK → MODELING`
  - import gate dan pemanggilannya di `_run_phase_deterministic_gates`
- `tests/test_feature_leakage_recheck.py` **(baru, 9 tes)**: lulus, dilewati, audit hilang, fitur berubah setelah audit, self-audit, audit melaporkan violation, JSON rusak, wiring fase, dan pemilik `MONITORING`.

**Definisi agent** (`.agent/agents/` dibuat ulang oleh `sync_agent_runtimes.py`)
- `data-scientist.md`: tugas nomor 7 `FEATURE_LEAKAGE_RECHECK`. Tidak boleh mengedit `feature_spec.json`, hanya melaporkan.
- `ml-engineer.md`: tugas `MONITORING` dihapus. Ditambah catatan maker-checker: setiap perubahan fitur setelah audit membatalkan audit itu.
- `evaluator-calibrator.md`: tugas nomor 3 `MONITORING`, termasuk maturity 12 bulan untuk `default_90dpd_12m` dan pemicu retrain/rollback ke MRM. Jalur lapor ke Head of MRM.
- `mrm-reviewer.md`: jalur lapor langsung ke Head of MRM (pemilik H2). Arsitek tidak boleh mengarahkan atau mengubah verdict.
- `faang-principal-architect.md`: mengelola `data-scientist`, `ml-engineer`, dan `neon-supervisor` saja. Hanya berkoordinasi dengan validator.

**Konstitusi dan dokumentasi**
- `CLAUDE.md`, `AGENTS.md`, `.agent/rules/neon-constitution.md`: poin 3 menyebut validator melapor ke Head of MRM.
- `README.md`: deskripsi peran arsitek.
- `.pixel-agents/roster_neon_6_agents.json`: label fase untuk `data-scientist`, `ml-engineer`, dan `evaluator-calibrator`.

## 4. Verifikasi (di salinan repo `/tmp`, tanpa `.neon/holdout` dan `.neon/keys`)

| Cek | Sebelum | Sesudah |
|---|---|---|
| `python3 -m unittest discover -s tests` | 12/12 OK | 21/21 OK |
| Tes e2e orchestrator (dry-run melewati fase baru sampai `VERIFIED` dan receipt) | OK | OK |
| `scripts/neon_doctor.py` → `healthy` | True | True |

## 5. Cara menerapkan (oleh manusia)

```bash
cd /root/AI_DS_Factory/neon-ds-factory
tar czf /tmp/neon-before-mrm-remediation.tgz .claude/agents .agent src/neon_factory tests .pixel-agents CLAUDE.md AGENTS.md README.md
bash .scratch/mrm-remediation/apply.sh
```

`apply.sh` menjalankan langkah berikut:
1. `build_patch.py` membuat ulang patch. Skrip ini gagal jika teks sumber berubah.
2. `patch -p1 --dry-run`, lalu `patch -p1`.
3. `sync_agent_runtimes.py`.
4. unittest dan doctor.

**Rollback:** restore dari tar, atau `patch -p1 -R < .scratch/mrm-remediation/remediation.patch`, lalu jalankan lagi `sync_agent_runtimes.py`.

**Run yang sedang berjalan:** `run-kta-001` (menunggu `GATE_H1_DATA_ACCESS`) belum melewati `FEATURE_ENGINEERING`, jadi otomatis memakai alur baru. Fase `FEATURE_LEAKAGE_RECHECK` hanya dibuat lewat `NEXT_PHASE`, jadi tidak ada state lama yang perlu dimigrasi.

## 6. Isi folder ini

| File | Fungsi |
|---|---|
| `README.md` | dokumen ini |
| `build_patch.py` | membuat `remediation.patch`; setiap penggantian dicek ada/tidaknya |
| `remediation.patch` | hasil generate (13 file) |
| `test_feature_leakage_recheck.py` | sumber tes baru (disalin ke `tests/` oleh patch) |
| `apply.sh` | penerapan + verifikasi |

Untuk uji coba di salinan repo, pakai ulang `../agent-restructure/make_trial_copy.py /tmp/<dir>` lalu `bash apply.sh /tmp/<dir>`.
