# Explanation: Why Fenced Holdout, SR 11-7 Separation & Ed25519 Receipts Matter

- **Three Lines of Defense (SR 11-7):** Agen pengembang (`ml-engineer`) dipisahkan secara struktural dari evaluator (`evaluator-calibrator`) dan validator independen (`mrm-reviewer`) guna mencegah *overfitting* adaptif terhadap data uji.
- **Perlindungan Data Pribadi (UU PDP):** Hook `pre_tool_guard.py` memblokir akses lintas-peran ke `.neon/holdout/` sebelum alat dijalankan, sementara pemindai regex dan skema mencegah eksfiltrasi PII pada data tabular maupun teks generatif.
- **Non-Repudiation (Ed25519):** Setiap rilis produksi disegel dengan tanda tangan kriptografi Ed25519 yang mengikat hash SHA-256 seluruh artefak dan catatan persetujuan manusia (`H1`, `H2`, `H3`).
