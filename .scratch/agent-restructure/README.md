# Restrukturisasi Agent: 17 → 6

**Status:** APPLIED. Sudah diterapkan ke repo: `.claude/agents/` berisi 6 agent dan `PHASE_TO_AGENT` memakai role baru. Sebelumnya diuji di salinan repo.
**Review pasca-apply (2026-12-12):** arsitek dan MRM menemukan 0 BLOCKER dan 4 MAJOR. Rinciannya ada di bagian 9.
**Tanggal:** 2026-12-12
**Kenapa di-staging:** semua file yang berubah adalah path *control-plane* yang dikunci oleh `.claude/hooks/pre_tool_guard.py` (`.claude/agents`, `src/neon_factory`, `.agent/`, `.neon/knowledge`, `scripts/neon_doctor.py`). Agent memang tidak boleh mengubahnya, jadi **manusia** yang menjalankan `apply.sh`.

---

## 1. Pemetaan agent

| # | Agent baru | Model | Asal (agent lama) | Fase orchestrator |
|---|---|---|---|---|
| 1 | `faang-principal-architect` | opus | tetap | `GATE_PRE_IMPL_APPROVAL` + `discuss()` |
| 2 | `mrm-reviewer` | opus | tetap | `MRM_REVIEW` |
| 3 | `neon-supervisor` | opus | tetap | eskalasi STALLED/BLOCKED |
| 4 | `data-scientist` **(baru)** | opus | `problem-framer`, `data-platform-ops`, `data-profiler`, `eda-analyst`, `leakage-guard`, `research-scientist` | `PROBLEM_FRAMING`, `DATA_CONTRACT_PARITY`, `DATA_PROFILING`, `EDA`, `LEAKAGE_GUARD`, `SCIENTIFIC_RESEARCH` |
| 5 | `ml-engineer` **(baru)** | sonnet | `feature-engineer`, `model-builder`, `dlops-engineer`, `inference-engineer`, `platform-devops`, `drift-monitor` | `FEATURE_ENGINEERING`, `MODELING`, `INFERENCE_OPTIMIZATION`, `INFRA_GITOPS_RELEASE`, `MONITORING` |
| 6 | `evaluator-calibrator` | sonnet | tetap + `explainability-fairness` | `EVALUATION_HOLDOUT`, `EXPLAINABILITY_FAIRNESS` |

13 file agent lama dihapus dari `.claude/agents/` dan `.agent/agents/`.

## 2. Alasan desain: pemisahan tugas (SR 11-7, three lines of defense)

- **Yang tidak digabung:**
  - `faang-principal-architect` tetap terpisah: `gates.py:139` mewajibkan `reviewer_agent == "faang-principal-architect"`.
  - `mrm-reviewer` tetap terpisah: validator MRM harus independen.
  - `neon-supervisor` tetap terpisah: dia target eskalasi.
- **Nama `evaluator-calibrator` dipertahankan:** hook (`pre_tool_guard.py:218`) mengunci akses holdout ke nama role ini. Mengganti namanya berarti mengubah hook keamanan.
- **Batas `data-scientist` dan `ml-engineer`:** batasnya `GATE_PRE_IMPL_APPROVAL`. Yang merancang dan mengaudit leakage tidak sama dengan yang membangun fitur/model, jadi maker-checker tetap terjaga.
- **XAI/fairness masuk ke `evaluator-calibrator`, bukan ke `ml-engineer`:** supaya pembangun model tidak mengaudit fairness modelnya sendiri.

## 3. Trade-off yang perlu Anda ketahui

1. **Least-privilege melonggar untuk `data-scientist`.** Dulu `problem-framer` dan `research-scientist` tidak punya Bash. Sekarang agent gabungan punya Bash karena profiling, EDA, dan leakage membutuhkannya. Prompt-nya membatasi Bash untuk analisis read-only, tetapi itu hanya instruksi, bukan kontrol teknis.
2. **`ml-engineer` mendapat Edit + Bash untuk semua fase**, termasuk `MONITORING`. Dulu `drift-monitor` tidak punya Bash.
3. **`maxTurns` dinaikkan** menjadi 40 untuk `data-scientist` dan `ml-engineer`, dan 25 untuk `evaluator-calibrator`, karena satu agent sekarang menangani banyak fase.
4. **`dlops-engineer` sebelumnya tidak pernah dipanggil orchestrator** (tidak ada di `PHASE_TO_AGENT`). Tugasnya sekarang menjadi sub-langkah `MODELING` di `ml-engineer` untuk run GPU/DL.
5. **Area Pixel Agents `XAI & GitOps Ops` kini kosong.** Doctor mewajibkan 4 area, jadi area itu tidak dihapus.
6. **Artefak per fase tidak berubah.** Nama file JSON, schema, dan gate tetap sama. Yang berubah hanya siapa yang mengerjakannya.

## 4. Daftar perubahan per file (19 file di `restructure.patch` + 3 file agent baru)

**Definisi agent**
- `.claude/agents/data-scientist.md`: **baru** (`agents/data-scientist.md`)
- `.claude/agents/ml-engineer.md`: **baru** (`agents/ml-engineer.md`)
- `.claude/agents/evaluator-calibrator.md`: **diganti**, ditambah tugas `EXPLAINABILITY_FAIRNESS`
- `.claude/agents/faang-principal-architect.md`: referensi "16 specialist" dan nama lama diganti ke 5 subagent baru
- `.claude/agents/<13 agent lama>.md` dan `.agent/agents/<13 agent lama>.md`: **dihapus**
- `.agent/agents/*.md`: dibuat ulang oleh `scripts/sync_agent_runtimes.py`

**Kode dan tes**
- `src/neon_factory/orchestrator.py`: `PHASE_TO_AGENT` (12 entri) dan default `delegated_agent_directives` (`feature-engineer`/`model-builder` diganti `ml-engineer`)
- `src/neon_factory/runtime_adapters.py`: `opus_roles` = `{faang-principal-architect, neon-supervisor, data-scientist, mrm-reviewer}`
- `scripts/neon_doctor.py`: hitungan agent/desk/roster 17 menjadi 6, dan path roster baru
- `tests/test_factory_end_to_end.py`, `tests/test_security_hardening.py`: nama role dan path roster
- `scripts/setup_agents.sh`, `scripts/setup_agents.ps1`: teks "17 agents" menjadi "6 agents"

**Pixel Agents** (desk 1–6 langsung memakai nama agent sesuai permintaan)
- `.pixel-agents/roster_neon_17_agents.json` **dihapus**, diganti `roster_neon_6_agents.json`:

  | Desk | displayName / label | Area |
  |---|---|---|
  | `desk_01` | `faang-principal-architect` | Governance & Bar-Raiser |
  | `desk_02` | `mrm-reviewer` | Governance & Bar-Raiser |
  | `desk_03` | `neon-supervisor` | Governance & Bar-Raiser |
  | `desk_04` | `data-scientist` | Data & Research Lab |
  | `desk_05` | `ml-engineer` | Build & Holdout Vault |
  | `desk_06` | `evaluator-calibrator` (fence `.neon/holdout/**`) | Build & Holdout Vault |

- `.pixel-agents/office_layout_neon_factory.json`: 6 desk, `assignedAgents` per area disesuaikan
- `.pixel-agents/directories.template.json`: `defaultCharacters` memakai `data-scientist` dan `ml-engineer`

**Dokumentasi dan konstitusi**
- `CLAUDE.md`, `AGENTS.md`, `.agent/rules/neon-constitution.md`: poin 3 konstitusi berubah dari "16 specialist agents … before `feature-engineer` or `model-builder`" menjadi "5 subagents … before `ml-engineer` executes"
- `README.md`: jumlah agent, diagram mermaid (`PROBLEM_FRAMING`), dan tabel area
- `.neon/knowledge/3_resources/explanation/01_uu_pdp_and_sr11_7_architecture.md`, `.neon/knowledge/3_resources/tutorials/01_end_to_end_psak71_walkthrough.md`, `.neon/knowledge/4_archives/README.md`: nama agent

## 5. Verifikasi (dijalankan di salinan repo `/tmp`, tanpa `.neon/holdout` dan `.neon/keys`)

| Cek | Sebelum | Sesudah |
|---|---|---|
| `python3 -m unittest discover -s tests` | 12/12 OK | 12/12 OK |
| `scripts/neon_doctor.py` → `healthy` | — | `True` (claude=6, agy=6, roster/layout OK) |
| Sisa nama agent lama di `*.md/*.py/*.json/*.sh/*.ps1` | — | 0 |

Catatan: `pytest` tidak terpasang di environment ini, jadi yang dipakai `unittest`. Jika `.venv` repo dipakai, `pytest` juga bisa.

## 6. Cara menerapkan (oleh manusia)

```bash
cd /root/AI_DS_Factory/neon-ds-factory
# opsional: backup dulu
tar czf /tmp/neon-before-6agents.tgz .claude/agents .agent src/neon_factory scripts tests .pixel-agents .neon/knowledge CLAUDE.md AGENTS.md README.md
bash .scratch/agent-restructure/apply.sh
```

`apply.sh` menjalankan langkah berikut:
1. `build_patch.py` membuat ulang `restructure.patch` dari kondisi repo saat ini. Skrip ini gagal jika teks sumber sudah berubah.
2. `patch -p1 --dry-run`, lalu `patch -p1`. `git apply` tidak dipakai karena folder ini *untracked* di repo git `/root`.
3. Menyalin 3 file agent baru dan menghapus 13 agent lama di `.claude/agents` dan `.agent/agents`.
4. Menjalankan `sync_agent_runtimes.py`, unittest, dan `neon_doctor.py`.

**Rollback:** restore dari backup tar di atas. Bisa juga `patch -p1 -R < .scratch/agent-restructure/restructure.patch`, lalu kembalikan 13 file agent lama dari backup.

## 7. Isi folder ini

| File | Fungsi |
|---|---|
| `README.md` | dokumen ini |
| `agents/*.md` | definisi 3 agent baru/diganti |
| `build_patch.py` | membuat `restructure.patch`; setiap penggantian dicek ada/tidaknya |
| `restructure.patch` | hasil generate (19 file) |
| `apply.sh` | penerapan + verifikasi |
| `make_trial_copy.py` | membuat salinan repo untuk uji coba, tanpa holdout dan keys |

## 8. Catatan Pixel Agents (ditemukan setelah apply)

- **File layout repo tidak bisa diimpor ke Pixel Agents.** `.pixel-agents/office_layout_neon_factory.json` (`schemaVersion`/`areas`/`desks[].agentRole`) adalah spesifikasi internal yang hanya dibaca `neon_doctor.py` dan tes. Format yang dipakai Pixel Agents adalah `~/.pixel-agents/layout.json` (`version`/`cols`/`rows`/`tiles`/`furniture`). Instruksi "Layout → Import JSON" di README repo keliru.
- **Pixel Agents menempelkan karakter ke sesi Claude Code, bukan ke role agent.**
- **Label di atas karakter sudah otomatis memakai nama role.** Pixel Agents 1.6.0 membaca `agentType` dari `<session>/subagents/agent-*.meta.json` sebagai `agentName`, lalu webview menampilkan `isTeamLead ? "LEAD" : agentName`. Subagent `data-scientist` akan berlabel `data-scientist`. Sesi utama berlabel `LEAD`.
- **Nama karakter di `characters.json` (Suit, Dress, …) hanya nama sprite di character picker**, bukan label. Sempat diganti ke nama role, lalu dikembalikan (2026-12-12) karena sprite dibagikan ke sesi tanpa melihat role, sehingga namanya bisa tidak cocok. Backup ada di `~/.pixel-agents/characters.json.bak-20261212`.
- **Sprite (penampilan) per role tidak bisa dikonfigurasi di 1.6.0.** Palette dipilih dari urutan `directories[].characters` di `config.json` atau acak. Mengikat sprite ke role berarti mem-patch bundle Pixel Agents yang sudah di-minify, dan itu tidak dilakukan.
- **Agar label selalu terlihat (bukan hanya saat hover):** aktifkan "Always show labels" di Settings Pixel Agents (`standalone.alwaysShowLabels`).

## 9. Temuan review pasca-apply (`faang-principal-architect` + `mrm-reviewer`, read-only)

Hasil review: 0 BLOCKER, 4 MAJOR. Status ini cukup untuk restrukturisasi, tetapi **bukan** persetujuan Gate H2 untuk run mana pun.

| ID | Temuan | Rekomendasi (belum diterapkan) |
|---|---|---|
| MAJOR-1 | Audit leakage tanpa pemeriksa independen. `data-scientist` mengaudit leakage desainnya sendiri, dan leakage tidak dicek ulang pada `feature_spec.json` final. | Jalankan ulang leakage gate pada `feature_spec.json` sebelum `MODELING`. Alternatif: pindahkan `LEAKAGE_GUARD` ke `evaluator-calibrator`. |
| MAJOR-2 | `ml-engineer` membangun, merilis, dan menetapkan ambang monitoring modelnya sendiri. | Pindahkan `MONITORING` ke `evaluator-calibrator` (cukup 1 baris di `PHASE_TO_AGENT`). Alternatif: `monitoring_spec` wajib ditandatangani bersama. |
| MAJOR-3 | Kepemilikan artefak tidak dikunci secara teknis. Agent mana pun yang punya Write bisa menulis `architect_approval.json` atau `mrm_verdict.json`. **Masalah ini sudah ada sebelum restrukturisasi**, tetapi dampaknya membesar. | Tambahkan ACL per role atas nama artefak di `pre_tool_guard.py`, dan tandatangani artefak verdict dengan Ed25519. |
| MAJOR-4 | `evaluator-calibrator` dan `mrm-reviewer` melapor ke arsitek yang juga mengarahkan pengembangan. | MRM melapor langsung ke Head of MRM (manusia, pemilik H2). |

Directive arsitek tidak bisa ditegakkan oleh kode: `gates.py:157-159` hanya memastikan `delegated_agent_directives` tidak kosong.

**Tindak lanjut:** perbaikan MAJOR-1, MAJOR-2, dan MAJOR-4 sudah di-staging di `../mrm-remediation/` (lihat README di sana). MAJOR-3 masih terbuka.

## 10. Belum dikerjakan

- **`run-kta-001`** (sedang menunggu `GATE_H1_DATA_ACCESS`) tidak disentuh. `state.json` tidak menyimpan nama agent, jadi saat dilanjutkan, run ini otomatis memakai agent baru.
- **`src/neon_ds_factory.egg-info/PKG-INFO`** masih menyebut 17 agent. File ini hasil build dan akan diperbarui saat paket di-reinstall.
- **Commit `b41becdc` "Remove leakage-guard (moved to its own repo)"** di repo `/root`: fase `LEAKAGE_GUARD` di factory ini tetap ada dan sekarang dikerjakan `data-scientist`. Jika audit leakage memang akan dipindahkan ke repo terpisah, itu keputusan terpisah.
