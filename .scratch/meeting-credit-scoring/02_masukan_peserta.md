# Rapat Credit Scoring PSAK 71: masukan peserta

## Masukan `data-scientist`

- **Catatan:** isi PRD sudah saya baca. Daftar playbook di `.neon/knowledge/` tidak sempat dibuka karena perintahnya ditolak hook kontrol-plane, jadi belum ada playbook yang saya kutip.

**1. Usulan konkret**
- **Definisi target:** `default_90dpd_12m` = 1 bila DPD ≥90, restrukturisasi, atau hapus buku terjadi dalam 12 bulan sejak pencairan. Akun yang belum punya 12 bulan riwayat pembayaran dikeluarkan.
- **Populasi:** KTA yang sudah cair, vintage 2021-01 s.d. 2024-12. Fraud first-payment-default dikeluarkan dan ditangani di model terpisah.
- **Split out-of-time:** train ≤2023-06, validation 2023-07–2023-12, holdout 2024 (fenced). Satu `cif_hash` hanya boleh ada di satu partisi.
- **Point-in-time:** semua fitur termasuk SLIK dihitung per `application_ts` − 1 hari.
- **Data contract:** null ≤20% per fitur, umur data SLIK ≤35 hari, skew `max_abs_diff ≤ 1e-5`. Train minimal punya 1.000 default.
- **Stabilitas:** PSI per vintage <0,10 hijau, 0,10–0,25 kuning, >0,25 blokir.
- **UU PDP:** kolom NIK, NPWP, telepon, dan email tidak dimasukkan. `cif_hash` memakai salted SHA-256.
- **EXP-0:** scorecard regresi logistik WoE.

**2. Keputusan yang saya butuhkan dari Architect**
- Apakah restrukturisasi dihitung sebagai default (perlu diselaraskan dengan stage 3 PSAK 71)?
- Apakah reject inference masuk lingkup?
- Apakah model disegmentasi antara nasabah baru (new-to-bank) dan nasabah lama?
- Apakah batas waktu split dan rentang vintage di atas disetujui?

**3. Risiko bila tidak diadopsi**
- Vintage yang belum matang atau label yang tumpang tindih membuat performa terlihat lebih baik dari aslinya, lalu LEAKAGE_GUARD memblokir.
- Data yang hanya berisi pinjaman yang disetujui membuat PD bias, sehingga ECL PSAK 71 salah saji.
- PII yang belum disepakati membuat GATE_H1 tertahan.

## Masukan `ml-engineer`

**ml-engineer — usulan untuk PRD Credit Scoring PSAK 71**

1. **USULAN KONKRET**
   - **Split temporal (out-of-time):** train = 24 bulan awal, validation = 6 bulan berikutnya, holdout OOT = 6 bulan terakhir. Tambahkan *gap* 12 bulan antara `application_ts` dan batas split, supaya label `default_90dpd_12m` sudah matang.
   - **Fitur:** point-in-time dari SLIK OJK, dengan cutoff `feature_ts <= application_ts`. WoE binning dan semua transformer di-fit hanya pada train, `seed=42`. Minimal 5% populasi per bin, monotonik, IV 0.02–0.5. Fitur dengan IV > 0.5 masuk review leakage.
   - **Paritas offline/online:** selisih ≤ 1e-5.
   - **Baseline dan model:** EXP-0 adalah logistic regression berbasis WoE (scorecard). Challenger adalah GBDT dengan monotone constraint. Format artefak: ONNX atau JSON native.
   - **Kalibrasi:** isotonik atau Platt pada validation fold. Syaratnya ECE ≤ 0.02 dan PD terkalibrasi per segmen/stage, karena dipakai untuk ECL PSAK 71.
   - **Target performa:** AUC OOT ≥ 0.70, KS ≥ 0.30, dan penurunan AUC dari validation ke OOT ≤ 0.03.
   - **Latensi:** P99 ≤ 50 ms di CPU. Biaya per juta prediksi dicatat.
   - **Privasi:** NIK/NPWP/telepon/email tidak masuk fitur. `cif_hash` hanya sebagai kunci, tidak jadi prediktor.

2. **KEPUTUSAN dari faang-principal-architect**
   - Setujui panjang window dan gap, atau tetapkan nilai lain.
   - Putuskan apakah challenger GBDT boleh dipakai, atau scorecard saja demi explainability.
   - Tetapkan ambang AUC/KS sebagai gate keras atau hanya target.
   - Tetapkan apakah angka-angka ini perlu `GATE_H3` bila diubah.

3. **RISIKO bila tidak diadopsi**
   - Label bocor atau belum matang, sehingga AUC inflated dan PD miskalibrasi, lalu ECL PSAK 71 salah.
   - Paritas offline/online gagal, sehingga skor produksi berbeda dari hasil validasi.
   - Tanpa ambang yang terukur, gate `tabular` tidak bisa menilai, dan temuan MRM baru muncul sesudah training.

## Masukan `evaluator-calibrator`

**evaluator-calibrator: usulan untuk PRD Credit Scoring PSAK 71**

**1. USULAN KONKRET**
- **Split OOT:** train sampai T-18 bulan, validasi T-18 sampai T-12, holdout OOT 12 bulan terakhir dengan masa observasi 12 bulan penuh. Holdout dipagari dan hanya saya yang membacanya. Split berbasis `application_ts` dengan GroupKFold per `cif_hash`, tanpa overlap entitas.
- **Diskriminasi:** KS ≥ 0.30, Gini ≥ 0.45 dan AUC ≥ 0.72 pada OOT. Penurunan dari validasi ke OOT harus ≤ 5 poin Gini.
- **Stabilitas:** PSI skor ≤ 0.10 (hijau), 0.10–0.25 (kuning, perlu eskalasi), > 0.25 (merah, blokir).
- **Kalibrasi:** Brier dan ECE ≤ 0.02. Rasio PD prediksi terhadap aktual per decile harus 0.8–1.2. Binomial test per grade harus lolos untuk kebutuhan PD ECL PSAK 71.
- **Fairness:** DIR ≥ 0.80 pada jenis kelamin, kelompok usia, wilayah/provinsi dan jenis pekerjaan. Atribut sensitif tidak dipakai sebagai fitur. Proksi seperti wilayah diuji lewat ablasi.
- **Explainability:** SHAP global dan lokal. Top-4 Adverse Action Reason Codes dalam Bahasa Indonesia per penolakan (POJK 11/2022), dengan kode terpetakan ke fitur.
- **Ukuran sampel:** minimal 500 bad di holdout.

**2. KEPUTUSAN YANG DIBUTUHKAN**
- Ambang cut-off dan pihak pemilik `GATE_H3`.
- Daftar atribut sensitif yang berlaku.
- Definisi ground truth untuk reject inference.
- Apakah ada kebijakan batas minimal bad.

**3. RISIKO BILA TIDAK DIADOPSI**
- Kebocoran holdout atau temporal.
- ECL salah kalibrasi sehingga cadangan under/overprovisioned.
- Pelanggaran POJK karena tanpa alasan penolakan.
- Bias proksi yang tidak terdeteksi.

## Masukan `mrm-reviewer`

**mrm-reviewer — usulan untuk PRD (read-only)**

**1. Usulan konkret** (angka di bawah usulan saya sendiri; checklist MRM tidak menetapkan angka)
- **Baseline EXP-0:** regresi logistik WoE/scorecard. Model challenger hanya diterima jika ΔGini ≥ +3pp di holdout.
- **Ambang kinerja (out-of-time holdout):** Gini ≥ 0,40; KS ≥ 0,30.
- **Kalibrasi PD 12m (PSAK 71):** uji Hosmer-Lemeshow / binomial per grade, p ≥ 0,05. ECE ≤ 2%. Rasio PD prediksi vs default aktual 0,9–1,1.
- **Stabilitas:** PSI skor < 0,10 = hijau, 0,10–0,25 = amber, > 0,25 = BLOCKER. CSI per fitur < 0,25.
- **Fairness:** AIR ≥ 0,80 untuk proksi gender, usia, dan wilayah. Atribut sensitif tidak boleh menjadi fitur.
- **Definisi target:** 90 DPD dalam 12 bulan sejak `application_ts`, dengan *performance window* tertutup. Fitur SLIK yang dipakai hanya yang tersedia pada atau sebelum `application_ts`.
- **FMEA:** kegagalan dengan RPN ≥ 100 wajib punya mitigasi yang sudah terverifikasi sebelum H2.

**2. Keputusan yang saya butuhkan dari architect**
- Mengesahkan atau merevisi angka ambang di atas sebagai kriteria BLOCKER.
- Menetapkan periode out-of-time holdout. Usulan saya: 6 bulan vintage terakhir yang matang.
- Memilih kebijakan *reject inference*: tidak dipakai, atau dipakai dengan parceling.

**3. Risiko bila tidak diadopsi**
- Tanpa ambang tertulis, H2 tidak bisa diaudit dan semua temuan menjadi subjektif.
- PD yang miskalibrasi membuat ECL PSAK 71 salah saji.
- Bias seleksi dan kebocoran data waktu SLIK bisa menggelembungkan Gini.

## Masukan `neon-supervisor`

**neon-supervisor: usulan untuk PRD (`run-kta-001` berada di `GATE_H1_DATA_ACCESS` dan menunggu persetujuan manusia; belum ada approval, spend $0)**

**1. Usulan konkret (control plane)**
- **Batas biaya dan percobaan ulang:** maksimal $50 per run dan 2 percobaan ulang per fase. Kalau batas terlampaui, status otomatis menjadi `HALTED`.
- **Ambang keputusan:** `state.json` sudah berisi `decision_threshold: 0.5`, padahal belum ada persetujuan. Usul nilai ini diubah ke `null` sampai Gate H3 disetujui Risk Policy Committee. Nilai 0.5 tidak boleh dipakai sebagai default diam-diam.
- **Persetujuan manusia (SLA):** H1 oleh DPO paling lama 5 hari kerja, H2 oleh Head of MRM 10 hari kerja. Setiap persetujuan dicatat di `approvals{}` dengan siapa yang menyetujui, waktu UTC, dan hash artefak.
- **Audit:** setiap perpindahan fase menulis satu baris `audit_log.jsonl` yang berantai hash. `initiator` tidak boleh menyetujui gate miliknya sendiri, demi pemisahan tugas (SoD).
- **Lineage:** run, termasuk yang gagal, dicatat ke `experiment_graph.json` paling lambat 24 jam setelah evaluasi.

**2. Keputusan yang saya butuhkan dari architect**
- Angka batas biaya dan percobaan ulang di atas.
- Persetujuan untuk mereset ambang 0.5 menjadi `null`.
- Siapa pemilik gate cadangan bila DPO atau Head of MRM sedang tidak ada.

**3. Risiko bila tidak diadopsi**
- Ambang 0.5 dapat masuk produksi tanpa sign-off H3. Ini temuan audit OJK.
- Run bisa macet tanpa batas di `AWAITING_HUMAN`, atau biayanya membengkak tanpa terkendali.
- Lineage tidak lengkap, sehingga validasi MRM dan rekonsiliasi ECL PSAK 71 tidak bisa direproduksi.
