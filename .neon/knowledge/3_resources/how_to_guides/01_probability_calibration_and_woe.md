# How-To Guide: Monotonic WoE Binning & Probability Calibration

1. **Fit Transformer Hanya pada Train:** Hitung *Weight of Evidence* (WoE) dan *Information Value* (IV) hanya pada partisi `train` dengan batas minimum 5% populasi per bin.
2. **Kalibrasi pada Validation Fold:** Gunakan `CalibratedClassifierCV(method="isotonic", cv="prefit")` atau Platt scaling pada partisi validasi sebelum evaluasi holdout.
3. **Verifikasi ECE & PSI:** Pastikan `compute_ece(y_val, p_cal) <= 0.05` dan `compute_psi(p_train, p_val) <= 0.20` sebelum melangkah ke `EVALUATION_HOLDOUT`.
