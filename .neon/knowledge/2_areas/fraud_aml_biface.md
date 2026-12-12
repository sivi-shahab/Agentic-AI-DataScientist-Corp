# Area Standard: Real-Time Fraud & AML (BI-FAST / QRIS / PPATK)

- **Scope:** Deteksi penipuan transaksi real-time BI-FAST, QRIS, transfer antarbank, dan pemantauan AML/PPATK STR.
- **Mandatory Controls:**
  1. Point-in-time velocity aggregations (1m, 5m, 1h, 24h, 7d) bebas *future leakage*.
  2. Batas latensi inferensi `P99 <= 50ms` menggunakan ONNX Runtime / Treelite dengan paritas skor `max_abs_diff <= 1e-5`.
  3. Pengendalian antrean investigasi manual (`max_mrm_review_queue` & alert precision ceiling).
