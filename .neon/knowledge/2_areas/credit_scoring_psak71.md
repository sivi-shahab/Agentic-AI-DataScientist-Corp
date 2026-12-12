# Area Standard: PSAK 71 & OJK POJK 11/2022 Credit Scoring

- **Scope:** Retail KTA, KUR, Kartu Kredit, dan KPR 12-Month Probability of Default (PD) serta staging kolektibilitas (Stage 1 / Stage 2 / Stage 3).
- **Mandatory Controls:**
  1. Out-of-Time (OOT) split minimal 3 bulan terakhir dengan entity-disjoint `cif_hash`.
  2. Interpretability baseline (`EXP-0`: Logistic Regression + monotonic WoE binning) wajib dibandingkan terhadap challenger (`LightGBM` monotonic constraints).
  3. Kalibrasi probabilitas (Platt / Isotonic pada validation fold) dengan `ECE <= 0.05` dan `PSI <= 0.20`.
  4. Adverse Action Reason Codes dalam Bahasa Indonesia berdasarkan kontribusi SHAP lokal.
