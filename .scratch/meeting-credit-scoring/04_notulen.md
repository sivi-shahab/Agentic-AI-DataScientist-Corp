# Notulen Rapat: Credit Scoring PSAK 71 (`run-kta-001`)

> Status dokumen: **notulen rapat, bukan approval.** Dokumen ini tidak menggantikan `architect_approval.json` dan tidak menyetujui gate apa pun. `run-kta-001` tetap di `GATE_H1_DATA_ACCESS` dan menunggu DPO.

## (a) Peserta & tanggal

- **Tanggal:** 2026-12-12
- **Ketua / Bar-Raiser:** `faang-principal-architect`
- **Peserta (agent):** `data-scientist` (DS), `ml-engineer` (MLE), `evaluator-calibrator` (EVAL, independen, lapor ke Head of MRM), `mrm-reviewer` (MRM, independen, lapor ke Head of MRM), `neon-supervisor` (SUP)
- **Manusia (tidak hadir, pemilik keputusan di bagian d):** Product Owner KTA, DPO, Head of MRM, Risk Policy Committee (RPC), Finance/Accounting (kebijakan ECL), Compliance
- **Input:** `examples/prds/01_credit_scoring_psak71.md` (4 baris), `02_masukan_peserta.md`
- **Catatan proses:**
  1. DS melaporkan bahwa `.neon/knowledge/` gagal dibaca karena ditolak hook. Rapat ini juga belum menjalankan `neon-graph recommend --use-case credit_scoring`. Akibatnya belum ada playbook atau lineage yang dikutip, dan ini menjadi syarat sebelum PRE_IMPL (A-01).
  2. Wewenang ketua hanya bersifat teknis. Angka validasi yang diusulkan EVAL/MRM dicatat sebagai **usulan validator**. Ratifikasi finalnya oleh Head of MRM. Ketua tidak membatalkan temuan validator.

## (b) Tabel keputusan

Legenda: **S** = Setuju, **SP** = Setuju dengan perubahan, **T** = Tolak, **→H** = rekomendasi, keputusan ada di manusia.

| ID | Topik (peminta) | Keputusan final | Alasan | Pemilik |
|---|---|---|---|---|
| D-01 | Restrukturisasi sebagai default (DS) | **SP →H.** Default = DPD ≥90 **atau** hapus buku **atau** restrukturisasi *distressed* dalam 12 bulan. Restrukturisasi relaksasi COVID (POJK 11/2020, berlaku s.d. Mar-2024) **tidak** dihitung default kecuali kemudian DPD ≥90. | Harus konsisten dengan definisi stage 3 / credit-impaired di kebijakan ECL bank. Vintage 2021–2023 tercemar restrukturisasi stimulus. | Rekomendasi: Architect. Keputusan: Finance/Accounting + Head of Credit Risk |
| D-02 | Titik mulai performance window (DS: pencairan; MRM: `application_ts`) | **SP.** Fitur diambil per `application_ts`. Window performa 12 bulan dihitung sejak **tanggal pencairan**. Hanya akun cair yang punya label. | Akun belum cair tidak punya eksposur. Jeda aplikasi ke pencairan dicatat; >30 hari masuk review. | Architect |
| D-03 | Reject inference (DS, EVAL, MRM) | **SP.** EXP-0 dan model utama **tanpa** reject inference (populasi cair saja). Bias seleksi didokumentasikan sebagai keterbatasan. Parceling hanya eksperimen sensitivitas, bukan model produksi, dan hanya jika data aplikasi ditolak disetujui di H1. | RI tidak bisa divalidasi tanpa ground truth. Proksi kinerja SLIK pasca-penolakan memerlukan dasar penggunaan SLIK yang sah. | Architect (teknis). Penggunaan data reject + SLIK pasca-penolakan: DPO + Compliance |
| D-04 | Segmentasi NTB vs ETB (DS) | **SP.** **Satu model** + indikator NTB/ETB. Metrik dan kalibrasi wajib dilaporkan per segmen. Model terpisah hanya jika kalibrasi per segmen gagal (rasio di luar 0,8–1,2) **dan** tiap segmen punya ≥500 bad di train. | Rules of ML: mulai sederhana. Segmentasi tanpa bukti menggandakan biaya validasi MRM. | Architect |
| D-05 | Rentang vintage & split OOT (DS / MLE / EVAL / MRM berbeda) | **SP, satu aturan final:** lihat bagian (c)-3. OOT holdout = **12** bulan vintage matang terakhir, validation = 6 bulan sebelumnya, train = semua vintage sebelumnya (maks. 30 bulan). | Holdout 12 bulan (usulan EVAL) mencakup musiman dan lebih mudah mencapai ≥500 bad. Usulan MRM 6 bulan tidak dipakai, tapi MRM boleh mengajukan ulang ke Head of MRM. | Architect. Ratifikasi periode holdout: Head of MRM |
| D-06 | Gap 12 bulan (MLE) | **SP.** Tidak ada gap fisik antar partisi. Penggantinya **aturan maturitas**: setiap label sudah teramati penuh (12 bln + 2 bln lag pelaporan) pada tanggal snapshot. Wajib juga satu **run sensitivitas "deployment-realistic"**: train ≤ (awal holdout − 12 bln), dinilai di holdout yang sama. Hasilnya hanya dilaporkan. | Gap fisik membuang 12 bulan data. Run sensitivitas menjawab risiko yang sama, yaitu label yang belum tersedia saat deploy. | Architect |
| D-07 | Cut-off fitur (DS: −1 hari; MLE: `feature_ts <= application_ts`) | **SP.** Final: **`available_ts < application_ts`**, yaitu waktu data *tersedia di sistem*, bukan tanggal kejadian. Umur snapshot SLIK ≤35 hari. | Kondisi strict `<` menghindari race condition di hari yang sama. Tanggal kejadian ≠ tanggal tersedia adalah sumber kebocoran SLIK yang paling umum. | Architect |
| D-08 | Disjoint entitas `cif_hash` (DS, EVAL) | **S** + syarat: jumlah aplikasi yang dibuang karena overlap dilaporkan. Jika >15% holdout terbuang, eskalasi ke EVAL untuk menilai representativitas. | Usulan validator dipertahankan. Biayanya bias ke NTB di holdout, sehingga harus terukur. | EVAL (metodologi), Architect (syarat) |
| D-09 | Eksklusi fraud FPD (DS) | **SP.** Hanya **fraud terkonfirmasi** (case management) yang dikeluarkan, bukan semua FPD. | Membuang semua FPD juga membuang bad kredit asli, sehingga PD under-estimate. | Architect. Definisi "terkonfirmasi": Fraud Risk |
| D-10 | Data contract null ≤20% (DS) | **SP.** Null >20% → **review**, tidak otomatis drop. Missing diperlakukan sebagai bin WoE tersendiri. | Missing pada thin-file SLIK bersifat informatif. | Architect |
| D-11 | Skew offline/online ≤1e-5 (DS, MLE) | **S** | Standar factory. | MLE |
| D-12 | Minimum bad: train ≥1.000, holdout ≥500 (DS, EVAL) | **S** sebagai **BLOCKER** data contract. | Di bawah angka ini interval kepercayaan Gini/kalibrasi terlalu lebar. Jika tidak terpenuhi, perluas window (H1 ulang), jangan turunkan ambang. | Architect. Kebijakan formal minimum bad: Head of MRM |
| D-13 | WoE binning (MLE) | **S.** Fit hanya di train, `seed=42`, ≥5% populasi per bin, monotonik. IV <0,02 drop, IV >0,5 → review leakage wajib. | Anti-leakage standar. | MLE (eksekusi), DS (review leakage) |
| D-14 | Challenger GBDT (MLE, MRM) | **SP.** EXP-0 = scorecard LR-WoE. EXP-1 = LightGBM monoton. Challenger hanya diterima jika **ΔGini ≥ +3 pp di OOT** (usulan MRM) **dan** lolos kalibrasi, fairness, reason codes, dan P99. Hipotesis falsifikasi: jika ΔGini <3 pp, catat sebagai FALSIFIED di graph dan berhenti. | Kompleksitas harus dibayar dengan lift terukur. Tanpa itu, scorecard menang karena lebih mudah diaudit. | Architect |
| D-15 | Ambang diskriminasi (MLE AUC ≥0,70; EVAL AUC ≥0,72 / Gini ≥0,45; MRM Gini ≥0,40) | **SP. Floor BLOCKER di OOT:** Gini ≥0,40 (≈AUC 0,70) **dan** KS ≥0,30. **Target (bukan blocker):** Gini ≥0,45. Degradasi validation→OOT ≤5 pp Gini (usulan EVAL, lebih ketat dari MLE 0,03 AUC ≈ 6 pp Gini). | Floor = titik temu MLE/MRM. Target EVAL dipertahankan sebagai aspirasi. | Rekomendasi: Architect. Ratifikasi sebagai kriteria validasi: Head of MRM |
| D-16 | Gate keras vs target (MLE) | **S.** Floor di D-15 = BLOCKER di gate `tabular`. Target hanya dilaporkan. | Gate deterministik butuh angka biner. | Architect |
| D-17 | Apakah perubahan ambang metrik perlu H3 (MLE) | **T** untuk H3. Ambang metrik validasi bukan cut-off keputusan. Perubahannya setelah PRE_IMPL butuh ADR + persetujuan Head of MRM. **H3 khusus untuk cut-off/ambang keputusan kredit.** | Mencampur keduanya membebani RPC dan mengaburkan SoD. | Architect (klarifikasi). Head of MRM (perubahan ambang validasi) |
| D-18 | Kalibrasi (MLE / EVAL / MRM; ECE factory ≤0,05) | **SP →H.** ECE ≤0,02 (semua sepakat). Rasio PD/aktual **portofolio 0,9–1,1** (MRM) dan **per decile/grade 0,8–1,2** (EVAL). Binomial/Jeffreys per grade p ≥0,05. Hosmer-Lemeshow **informatif saja**. Brier dilaporkan sebagai **Brier Skill Score >0** vs base rate, bukan Brier ≤0,02 absolut. | HL hampir selalu menolak pada n besar. Brier absolut bergantung base rate: pada default rate ±5%, prediktor naif sudah ±0,048, sehingga angka ≤0,02 tidak informatif sebagai gate. Ini **tanggapan** atas usulan EVAL, bukan pembatalan. | Rekomendasi: Architect. Ratifikasi: Head of MRM |
| D-19 | Metode kalibrasi (MLE) | **S.** Platt atau isotonik di-fit pada validation. Evaluasi kalibrasi **hanya** di OOT holdout oleh EVAL. PD "per stage" dihapus dari lingkup karena pada originasi semua akun stage 1. | Fold yang dipakai untuk fit tidak boleh dipakai untuk menilai. | MLE / EVAL |
| D-20 | Stabilitas PSI/CSI (DS, EVAL, MRM) | **S.** PSI skor <0,10 hijau, 0,10–0,25 amber (eskalasi), >0,25 BLOCKER. CSI per fitur <0,10 hijau, 0,10–0,25 amber, >0,25 review fitur. | Ketiga usulan konsisten. | EVAL |
| D-21 | Fairness (EVAL: 4 atribut DIR; MRM: 3 atribut AIR) | **SP →H.** AIR/DIR ≥0,80 (metrik yang sama) pada jenis kelamin, kelompok usia, provinsi. Pekerjaan: monitoring saja. Atribut sensitif bukan fitur. Wilayah tidak menjadi fitur langsung. Fitur yang diduga proksi diuji ablasi (usulan EVAL). | Daftar atribut dan dasar pemrosesannya untuk uji fairness (UU PDP) bukan wewenang Architect. | Daftar atribut: Compliance + DPO (H1). Metodologi: EVAL |
| D-22 | Reason codes (EVAL) | **SP →H.** Top-4 alasan penolakan Bahasa Indonesia per aplikasi, terpetakan ke fitur. Scorecard memakai points-below-max, GBDT memakai SHAP. **Dasar hukum perlu dikonfirmasi Compliance:** POJK 11/2022 mengatur penyelenggaraan TI bank; kandidat dasar perlindungan konsumen adalah POJK 22/2023. | Bar-raiser: rujukan regulasi yang keliru jadi temuan audit. | Compliance |
| D-23 | Latensi & artefak (MLE) | **S →H.** P99 ≤50 ms CPU, biaya per 1 juta prediksi dicatat. Format artefak ONNX/JSON native, scorecard juga dalam bentuk tabel poin. | Angka SLA produk adalah hak PO. Secara teknis realistis untuk LR/GBDT. | PO (SLA bisnis), MLE |
| D-24 | Batas biaya & retry (SUP) | **S.** Maks. $50/run, 2 retry/fase, lewat batas → `HALTED`. | Cukup untuk tabular. Mencegah over-engineering. | SUP |
| D-25 | Reset `decision_threshold: 0.5` → `null` (SUP) | **S** (koreksi kebersihan control plane, **bukan** penetapan ambang). Dieksekusi oleh SUP dengan entri `audit_log.jsonl`. Ketua tidak mengubah `state.json`. | Nilai yang tidak disetujui tidak boleh ada di state. Nilai `null` tidak menyetujui apa pun. Cut-off tetap wewenang RPC (H3). | SUP (eksekusi). RPC (nilai final) |
| D-26 | SLA approval manusia H1 5 hk / H2 10 hk (SUP) | **→H.** Rekomendasi SLA tersebut + **timeout = eskalasi, tidak pernah auto-approve**. | Tenggat gate manusia ditetapkan pemilik gate. | DPO (H1), Head of MRM (H2) |
| D-27 | Pemilik gate cadangan (SUP) | **T** sebagai keputusan Architect, **→H.** Rekomendasi: delegasi tertulis dan bernama, ditetapkan sebelum run, tercatat di `approvals{}`. | Penunjukan approver regulatori di luar wewenang agent. | Direksi / Head of Risk (sesuai kebijakan delegasi bank) |
| D-28 | Audit hash-chain + SoD + lineage ≤24 jam (SUP) | **S.** Run gagal wajib di-ingest. | Memori organisasi dan reproduksibilitas MRM. | SUP |
| D-29 | FMEA RPN ≥100 (MRM) | **S** + tambahan: mitigasi harus **direncanakan** sebelum PRE_IMPL dan **terverifikasi** sebelum H2. | Mencegah temuan muncul setelah training. | DS (FMEA), MRM (verifikasi) |
| D-30 | Kolom PII & hashing (DS, MLE) | **S →H.** NIK/NPWP/telepon/email tidak masuk dataset modeling. `cif_hash` = salted SHA-256, hanya kunci, bukan prediktor. | Minimisasi data. Pengelolaan salt di luar akses agent. | DPO (H1) |

## (c) Draf isi PRD yang disepakati (usulan ke Product Owner)

> Isi teknis = keputusan rapat. Item bertanda **[→H]** masih rekomendasi sampai disahkan pemilik di bagian (d). PRD **tidak** diubah oleh rapat ini (A-02).

1. **Lingkup & tujuan [→H PO + Finance].** Model PD 12 bulan *aplikasi* untuk KTA ritel, dipakai sebagai skor keputusan kredit. Penggunaan PD ini untuk ECL PSAK 71 **tidak otomatis**: ECL portofolio memerlukan PD behavioral pada tanggal pelaporan, PD lifetime untuk stage 2, dan forward-looking information. Jika ECL masuk lingkup, harus ada keputusan Finance dan model/kalibrasi terpisah. *Catatan:* sejak 2024 DSAK IAI menomori ulang PSAK 71 menjadi PSAK 109. Finance perlu mengkonfirmasi rujukan di PRD.
2. **Definisi target.** `default_90dpd_12m` = 1 jika dalam 12 bulan sejak pencairan terjadi DPD ≥90, hapus buku, atau restrukturisasi distressed [→H D-01]. Restrukturisasi relaksasi COVID tidak dihitung kecuali diikuti DPD ≥90. Akun dengan riwayat <12 bulan + 2 bulan lag dikeluarkan.
3. **Populasi, window & split OOT.**
   - Populasi: aplikasi KTA yang cair. Fraud terkonfirmasi dikeluarkan. Satu baris per aplikasi.
   - Rentang default: vintage 2021-01 s.d. 2024-12. **Aturan:** jika vintage yang lebih baru sudah matang (vintage + 12 bln + 2 bln lag ≤ tanggal snapshot), seluruh window digeser maju. Per 2026-12, vintage 2025 kemungkinan sudah tersedia (DS konfirmasi, A-04).
   - Split (dengan rentang default): **train 2021-01 s.d. 2023-06 (30 bln) · validation 2023-07 s.d. 2023-12 (6 bln) · OOT holdout 2024-01 s.d. 2024-12 (12 bln, fenced, hanya EVAL).**
   - `cif_hash` disjoint antar partisi. Jumlah yang terbuang dilaporkan.
   - Run sensitivitas deployment-realistic (D-06).
   - Fitur: `available_ts < application_ts`, snapshot SLIK ≤35 hari.
   - Data contract: train ≥1.000 bad, holdout ≥500 bad (BLOCKER). Null >20% → review. Skew ≤1e-5.
4. **Metrik & ambang (OOT holdout).**
   - BLOCKER: Gini ≥0,40, KS ≥0,30, degradasi val→OOT ≤5 pp Gini, PSI skor ≤0,25.
   - Target: Gini ≥0,45.
   - Challenger: ΔGini ≥ +3 pp vs EXP-0.
   - Pelaporan per segmen NTB/ETB.
   - Ratifikasi Head of MRM (D-15).
5. **Kalibrasi.** Fit Platt/isotonik di validation, evaluasi di OOT. ECE ≤0,02. Rasio PD/aktual portofolio 0,9–1,1, per grade 0,8–1,2. Binomial/Jeffreys per grade p ≥0,05. BSS >0. HL informatif [→H Head of MRM].
6. **Fairness & reason codes.** AIR ≥0,80 pada gender, kelompok usia, provinsi. Pekerjaan untuk monitoring. Atribut sensitif bukan fitur. Ablasi proksi [→H Compliance/DPO]. Top-4 reason codes Bahasa Indonesia per penolakan, terpetakan ke fitur, dasar hukum dikonfirmasi Compliance.
7. **Serving SLA.** P99 ≤50 ms CPU [→H PO], skew ≤1e-5, artefak ONNX/JSON + tabel poin scorecard, biaya per 1 juta prediksi dicatat. Rollout: shadow ≥30 hari setelah H2 tanpa keputusan. Decisioning live hanya setelah cut-off disahkan RPC (H3).
8. **Monitoring.**
   - Bulanan: PSI skor dan CSI fitur (ambang D-20), approval rate, override rate.
   - Harian: skew dan P99.
   - Early-read DPD30+ pada bulan 3 dan 6 sebagai indikator dini.
   - Kuartalan: backtest kalibrasi (setelah vintage matang) dan AIR fairness.
   - Pemicu: PSI >0,25 atau rasio PD/aktual di luar 0,8–1,2 selama 2 kuartal berturut-turut → eskalasi MRM dan permintaan rekalibrasi. Perubahan cut-off akibat rekalibrasi → H3.
9. **Kontrol operasional.** $50/run, 2 retry/fase, `HALTED` jika terlampaui. `decision_threshold = null` sampai H3. Audit hash-chain, SoD (initiator ≠ approver). Lineage ≤24 jam termasuk run gagal. FMEA RPN ≥100 dimitigasi sebelum H2.

## (d) Keputusan yang menunggu manusia

| ID | Keputusan | Rekomendasi rapat | Pemilik | Gate |
|---|---|---|---|---|
| H-01 | Akses data terhadap view yang dimasking: kolom, `cif_hash` salted, eksklusi PII | D-30, kolom NIK/NPWP/telepon/email tidak ada | DPO | **GATE_H1_DATA_ACCESS** |
| H-02 | Pemrosesan atribut sensitif (gender, usia, provinsi, pekerjaan) **khusus untuk uji fairness** | Boleh untuk uji, dilarang sebagai fitur | DPO + Compliance | GATE_H1 |
| H-03 | Akses data aplikasi ditolak + SLIK pasca-penolakan (sensitivitas RI) | Opsional. Tanpa ini, D-03 tetap jalan tanpa RI | DPO + Compliance | GATE_H1 |
| H-04 | Definisi default termasuk restrukturisasi distressed vs COVID | D-01 | Finance/Accounting + Head of Credit Risk | (pra-PRE_IMPL) |
| H-05 | Lingkup: skor aplikasi saja vs dipakai juga untuk ECL. Rujukan PSAK 71 vs PSAK 109 | Skor aplikasi saja. ECL proyek terpisah | Product Owner + Finance | (pra-PRE_IMPL) |
| H-06 | Ratifikasi ambang validasi (D-15, D-18, D-20), periode holdout (D-05), minimum bad (D-12) | Sesuai tabel (b) | Head of MRM | dikunci sebelum PRE_IMPL, diuji di **GATE_H2_PROMOTION** |
| H-07 | Promosi model ke shadow/produksi | Setelah semua gate deterministik + FMEA terverifikasi | Head of MRM | **GATE_H2_PROMOTION** |
| H-08 | Cut-off / ambang keputusan kredit (pengganti `0.5`) | Ditetapkan dari kurva approval-rate vs bad-rate hasil OOT + shadow | Risk Policy Committee | **GATE_H3_THRESHOLD_CHANGE** |
| H-09 | SLA approval H1/H2. Timeout = eskalasi, tidak auto-approve | 5 hk / 10 hk | DPO, Head of MRM | H1 / H2 |
| H-10 | Pemilik gate cadangan (delegasi tertulis) | Ditunjuk bernama sebelum run | Direksi / Head of Risk | H1 / H2 / H3 |
| H-11 | Dasar hukum reason codes (POJK 11/2022 vs POJK 22/2023) dan daftar atribut fairness | Konfirmasi tertulis | Compliance | (pra-PRE_IMPL) |
| H-12 | SLA bisnis P99 ≤50 ms. Champion yang ada (skor bureau / scorecard berjalan) sebagai pembanding | Gunakan champion jika ada | Product Owner | (PRD) |

## (e) Action items

| ID | Pemilik | Output | Prasyarat / tenggat |
|---|---|---|---|
| A-01 | `data-scientist` (+ `neon-supervisor` memperbaiki izin hook) | Hasil `neon-graph recommend --use-case credit_scoring` + daftar playbook `.neon/knowledge/` yang dikutip | Sebelum `research_plan.json` |
| A-02 | Product Owner (manusia) | Revisi `examples/prds/01_credit_scoring_psak71.md` berdasarkan bagian (c) | Setelah H-04, H-05, H-12 |
| A-03 | `neon-supervisor` | Verifikasi dan reset `decision_threshold` → `null` di `state.json` + entri `audit_log.jsonl` | Segera (D-25) |
| A-04 | `data-scientist` | Konfirmasi vintage matang terbaru per snapshot, hitung bad per partisi (≥1.000 / ≥500), aplikasikan aturan geser window | Setelah H1 |
| A-05 | `data-scientist` | `problem_framing.json`, `data_profile.json`, `leakage_audit.json` (cek `available_ts`, IV >0,5, maturitas label, overlap `cif_hash`) | Setelah H1 |
| A-06 | `data-scientist` | `research_plan.json` dengan FMEA (RPN ≥100 + rencana mitigasi), checklist CRISP-ML(Q), hipotesis EXP-0/EXP-1 + kriteria falsifikasi | Sebelum PRE_IMPL |
| A-07 | `evaluator-calibrator` | Spesifikasi evaluasi OOT: metrik D-15/D-18/D-20/D-21, protokol ablasi proksi, laporan overlap entitas. Diajukan ke Head of MRM | Sebelum PRE_IMPL |
| A-08 | `mrm-reviewer` | Checklist validasi berisi ambang yang diratifikasi Head of MRM (H-06) + review FMEA | Sebelum PRE_IMPL |
| A-09 | `ml-engineer` | Desain teknis (bukan eksekusi): pipeline WoE, EXP-0/EXP-1, rencana pengukuran P99 dan biaya, artefak ONNX/JSON. **Eksekusi menunggu `architect_approval.json`** | Sebelum PRE_IMPL |
| A-10 | `faang-principal-architect` | Review GATE_PRE_IMPL_APPROVAL setelah A-01 dan A-04 s.d. A-09 lengkap. `architect_approval.json` **tidak** diterbitkan dalam rapat ini | Setelah H1 + H-04/H-05/H-06 |
| A-11 | `neon-supervisor` | Konfigurasi budget $50 / 2 retry, aturan timeout → eskalasi, ingest lineage ≤24 jam | Sebelum run berikutnya |
| A-12 | Compliance (manusia) | Jawaban tertulis untuk H-02, H-03, H-11 | Sebelum PRE_IMPL |
| A-13 | `neon-supervisor` (usulan perbaikan; perubahan config butuh persetujuan pemilik repo) | Path hook di `.claude/settings.json` diubah ke `"$CLAUDE_PROJECT_DIR"/.claude/hooks/...` supaya guard tetap jalan walau working directory berubah | Sebelum rapat/run berikutnya |
