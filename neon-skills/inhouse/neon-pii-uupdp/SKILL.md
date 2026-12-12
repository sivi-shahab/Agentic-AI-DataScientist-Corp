---
name: neon-pii-uupdp
description: In-house UU PDP 27/2022 PII playbook for Indonesian banking data - NIK/NPWP/+62/email detection, masking and keyed pseudonymization, masked-view spec for GATE_H1, and the PII section of data_profile.json. Use for data-scientist PROBLEM_FRAMING and DATA_PROFILING, and for any agent that logs or reports data.
---

# Neon PII & UU PDP (masked data only)

Replaces open-source PII skills that kept raw matches, used unsalted hashes, recognized only US/UK formats, or
called AWS Macie / Google DLP. The detectors already live in `src/neon_factory/security.py`; reuse them, never fork.

## 1. Detectors (single source: `security.py`)
| Type | Pattern name in `PII_TEXT_PATTERNS` | Note |
|---|---|---|
| NIK (16 digits, valid province prefix) | `indonesian_nik_16` | |
| NPWP `99.999.999.9-999.999` | `indonesian_npwp` | Also scan the 15/16-digit unformatted form when a column is numeric |
| Phone `+62` / `62` / `08…` | `indonesian_phone` | |
| Email | `email_address` | |
| Card PAN | `find_luhn_pans()` | Luhn-validated |
Call `scan_text_for_pii(text)` for free text and `scan_text_for_secrets(text)` before anything is written to an
artifact, log, trace, or reason code. Columns: scan a sample of values per column plus the column name
(`nik`, `ktp`, `npwp`, `hp`, `phone`, `email`, `nama_ibu`, `alamat`, `tgl_lahir`).

## 2. What a finding may contain
- Report **counts and column names only**: `{"column": "...", "pii_type": "indonesian_nik_16", "match_rate": 0.97}`.
- Never store, print, or log the matched value, a prefix of it, or an unsalted hash of it. A 16-digit NIK space is
  small enough that a plain SHA-256 is reversible by brute force.

## 3. Masking rules for the masked-view spec (input to `GATE_H1_DATA_ACCESS`)
| Data | Rule in the masked view |
|---|---|
| NIK, CIF | Keyed pseudonym `cif_hash = HMAC-SHA256(key_from_vault, value)`; key held by the data platform team, never by agents |
| NPWP, phone, email, name, mother's maiden name, full address | Dropped |
| Date of birth | Age in years at `application_ts` |
| Address | Province / regency code only |
| KTP / selfie images | Never in the masked view; only derived liveness/OCR-quality scores |
| Free text (notes, complaints) | Scrubbed with `sanitize_untrusted_prompt_text` and the PII scan; drop the row if the scan still hits |
Put the spec in `problem_framing.json` (`data_access_spec`): source table, join key, column allow-list, masking rule
per PII column, `available_ts` column. The human data platform team builds the view; the DPO signs H1.

## 4. `data_profile.json` PII section
`pii_scan: {"columns_scanned": N, "findings": [...counts only...], "passed": true|false}`. Any hit on a column that the
spec says is masked or dropped fails the phase: the masked view is wrong, escalate to the DPO. Do not mask it yourself.

## 5. Special-category data (UU PDP Art. 4(2))
Health, biometric, genetic, criminal records, children's data, and personal financial data are specific personal data.
They need an explicit DPO decision in H1; fairness attributes (gender, age band, region) are used only by
`evaluator-calibrator` for fairness testing, never as model features unless Risk Policy approves.
