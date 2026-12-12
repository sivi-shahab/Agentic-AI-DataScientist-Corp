# Explanation: FAANG Principal AI Data Scientist Operating Principles in Banking

Peran `faang-principal-architect` menyatukan pelajaran arsitektur dari lima perusahaan teknologi skala global ke dalam tata kelola perbankan Indonesia:

1. **Google — Rules of ML & Pencegahan Data Cascades:**
   - *Rule #1:* Jangan meluncurkan sistem ML/DL yang kompleks sebelum *pipeline* fitur dan *baseline* sederhana (`EXP-0`: Logistic Regression + WoE) terbukti sehat secara deterministik.
   - Cegah *data cascades* (kesalahan definisi label atau *null handling* di hulu yang merusak seluruh model di hilir).
2. **Meta — Kalibrasi, Ranking & Higienitas Feature Store:**
   - Probabilitas bukan sekadar skor peringkat; untuk PSAK 71 PD dan keputusan kredit, kalibrasi (`ECE <= 0.05`) dan paritas fitur *offline-vs-online* (`<= 1e-5`) adalah syarat mutlak.
3. **Amazon — Working Backwards (PR/FAQ) & Bar-Raiser Rigor:**
   - Setiap proyek dimulai dari dampak bisnis & kepatuhan regulasi (`OJK POJK 11/2022`, `BI-FAST/QRIS`), dengan kalkulasi ROI komputasi/GPU dan batas latensi P99 sebelum menulis kode pelatihan.
4. **Netflix — Eksperimen Kausal & Hipotesis yang Dapat Difalsifikasi:**
   - Tidak ada eksperimen tanpa *falsification criterion* yang terukur. Hasil yang gagal dicatat ke `NeonExperimentGraph` agar tidak diulang oleh tim lain.
5. **Apple — Privacy-by-Design & Minimalisme Data:**
   - Kepatuhan `UU PDP` diterapkan sejak perancangan skema: minimasi kolom, masking PII otomatis, dan isolasi ketat `.neon/holdout/` hanya untuk `evaluator-calibrator`.
