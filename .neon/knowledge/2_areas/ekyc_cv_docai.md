# Area Standard: Computer Vision OCR & ISO/IEC 30107-3 e-KYC Liveness

- **Scope:** Ekstraksi OCR e-KTP/NPWP dan deteksi *passive liveness* selfie onboarding nasabah.
- **Mandatory Controls:**
  1. Deduplikasi citra menggunakan perceptual hash (`pHash`) dan pemisahan identitas `cif_hash` antara train dan holdout.
  2. OCR: `CER <= 0.03` dan `WER <= 0.08`.
  3. Passive Liveness (ISO/IEC 30107-3): `APCER <= 0.01` dan `BPCER <= 0.03` di seluruh subgrup pencahayaan dan perangkat.
