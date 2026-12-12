from __future__ import annotations

import re
from typing import Sequence

import numpy as np
from sklearn.metrics import f1_score

from neon_factory.config import BankingGateThresholds
from neon_factory.gates import GateVerdict

TEXT_PII_PATTERNS = [
    (re.compile(r"\b\d{2}\.\d{3}\.\d{3}\.\d-\d{3}\.\d{3}\b"), "Unmasked Indonesian NPWP in text"),
    (
        re.compile(r"\b(?:1[1-9]|2[1]|3[1-6]|5[1-3]|6[1-5]|7[1-6]|8[1-2]|9[1-4])\d{14}\b"),
        "Unmasked Indonesian 16-digit NIK in text",
    ),
    (re.compile(r"\b(?:\+62|62|0)8[1-9][0-9]{7,10}\b"), "Unmasked Indonesian mobile phone number in text"),
    (re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "Unmasked email address in text"),
]


def scan_texts_for_pii(texts: Sequence[str], max_samples: int = 1000) -> list[str]:
    findings: list[str] = []
    for idx, txt in enumerate(list(texts)[:max_samples]):
        s = str(txt or "")
        for pat, desc in TEXT_PII_PATTERNS:
            if pat.search(s):
                findings.append(f"Row {idx}: {desc}")
                break
    return findings


def _char_ngrams(text: str, n: int = 5) -> set[str]:
    norm = re.sub(r"\s+", " ", text.lower().strip())
    if len(norm) < n:
        return {norm} if norm else set()
    return {norm[i : i + n] for i in range(len(norm) - n + 1)}


def run_nlp_leakage_and_eval_gate(
    train_texts: Sequence[str],
    holdout_texts: Sequence[str],
    y_true: np.ndarray,
    y_pred: np.ndarray,
    y_prob: np.ndarray | None = None,
    slice_attr: np.ndarray | None = None,
    thresholds: BankingGateThresholds | None = None,
) -> GateVerdict:
    cfg = thresholds or BankingGateThresholds()
    violations: list[str] = []

    pii_hits = scan_texts_for_pii(list(train_texts) + list(holdout_texts))
    if pii_hits:
        violations.append(f"UU PDP text PII violation ({len(pii_hits)} rows); first: {pii_hits[0]}")

    train_grams = [_char_ngrams(t) for t in list(train_texts)[:500] if t]
    near_dup_count = 0
    for ht in list(holdout_texts)[:500]:
        hg = _char_ngrams(ht)
        if not hg:
            continue
        for tg in train_grams:
            union_len = len(hg | tg)
            if union_len > 0 and (len(hg & tg) / union_len) >= cfg.max_text_jaccard_overlap:
                near_dup_count += 1
                break
    if near_dup_count > 0:
        violations.append(
            f"NLP near-duplicate leakage: {near_dup_count} holdout texts have Jaccard >= {cfg.max_text_jaccard_overlap} with train"
        )

    macro_f1 = float(f1_score(y_true, y_pred, average="macro", zero_division=0))
    if macro_f1 < cfg.min_nlp_macro_f1:
        violations.append(f"NLP Macro-F1 {macro_f1:.4f} < minimum {cfg.min_nlp_macro_f1}")

    ece = 0.0
    if y_prob is not None:
        conf = np.max(y_prob, axis=1) if y_prob.ndim == 2 else y_prob
        correct = (y_pred == y_true).astype(float)
        bins = np.linspace(0.0, 1.0, 11)
        for i in range(10):
            m = (conf >= bins[i]) & (conf < bins[i + 1] if i < 9 else conf <= bins[i + 1])
            if np.any(m):
                ece += (np.sum(m) / len(y_true)) * abs(float(np.mean(correct[m])) - float(np.mean(conf[m])))
        if ece > cfg.max_ece:
            violations.append(f"NLP calibration ECE {ece:.4f} > maximum {cfg.max_ece}")

    min_slice_ratio = 1.0
    if slice_attr is not None:
        slice_f1s = [
            float(f1_score(y_true[slice_attr == g], y_pred[slice_attr == g], average="macro", zero_division=0))
            for g in np.unique(slice_attr)
        ]
        if slice_f1s and max(slice_f1s) > 0:
            min_slice_ratio = min(slice_f1s) / max(slice_f1s)
            if min_slice_ratio < cfg.min_disparate_impact_ratio:
                violations.append(
                    f"NLP language/dialect slice parity {min_slice_ratio:.4f} < {cfg.min_disparate_impact_ratio}"
                )

    return GateVerdict(
        gate_name="nlp_leakage_and_evaluation",
        passed=len(violations) == 0,
        metrics={
            "pii_findings": len(pii_hits),
            "near_duplicate_leaks": near_dup_count,
            "macro_f1": round(macro_f1, 6),
            "ece": round(float(ece), 6),
            "min_slice_parity_ratio": round(float(min_slice_ratio), 6),
        },
        violations=violations,
    )


def run_cv_integrity_and_eval_gate(
    train_image_hashes: Sequence[str],
    holdout_image_hashes: Sequence[str],
    train_cifs: Sequence[str],
    holdout_cifs: Sequence[str],
    task_type: str,
    ocr_cer: float | None = None,
    ocr_wer: float | None = None,
    ekyc_apcer: float | None = None,
    ekyc_bpcer: float | None = None,
    subgroup_pass_rates: dict[str, float] | None = None,
    thresholds: BankingGateThresholds | None = None,
) -> GateVerdict:
    cfg = thresholds or BankingGateThresholds()
    violations: list[str] = []

    hash_overlap = len(set(train_image_hashes).intersection(set(holdout_image_hashes)))
    if hash_overlap > 0:
        violations.append(f"CV image hash leakage: {hash_overlap} duplicate/near-duplicate images across train and holdout")

    cif_overlap = len(set(train_cifs).intersection(set(holdout_cifs)))
    if cif_overlap > 0:
        violations.append(f"CV identity leakage: {cif_overlap} customer CIFs appear in both train and holdout")

    if task_type == "cv_document_ocr":
        if ocr_cer is None or ocr_wer is None:
            violations.append("Missing OCR CER/WER metrics for cv_document_ocr")
        else:
            if ocr_cer > cfg.max_ocr_cer:
                violations.append(f"OCR Character Error Rate {ocr_cer:.4f} > maximum {cfg.max_ocr_cer}")
            if ocr_wer > cfg.max_ocr_wer:
                violations.append(f"OCR Word Error Rate {ocr_wer:.4f} > maximum {cfg.max_ocr_wer}")
    elif task_type == "cv_ekyc_liveness":
        if ekyc_apcer is None or ekyc_bpcer is None:
            violations.append("Missing ISO/IEC 30107-3 APCER/BPCER metrics for cv_ekyc_liveness")
        else:
            if ekyc_apcer > cfg.max_ekyc_apcer:
                violations.append(f"e-KYC spoof acceptance APCER {ekyc_apcer:.4f} > maximum {cfg.max_ekyc_apcer}")
            if ekyc_bpcer > cfg.max_ekyc_bpcer:
                violations.append(f"e-KYC genuine rejection BPCER {ekyc_bpcer:.4f} > maximum {cfg.max_ekyc_bpcer}")

    min_subgroup_ratio = 1.0
    if subgroup_pass_rates and len(subgroup_pass_rates) >= 2:
        vals = list(subgroup_pass_rates.values())
        if max(vals) > 0:
            min_subgroup_ratio = min(vals) / max(vals)
            if min_subgroup_ratio < cfg.min_disparate_impact_ratio:
                violations.append(
                    f"CV demographic/lighting subgroup parity {min_subgroup_ratio:.4f} < {cfg.min_disparate_impact_ratio}"
                )

    return GateVerdict(
        gate_name="cv_integrity_and_evaluation",
        passed=len(violations) == 0,
        metrics={
            "image_hash_overlap": hash_overlap,
            "cif_overlap": cif_overlap,
            "ocr_cer": ocr_cer,
            "ocr_wer": ocr_wer,
            "ekyc_apcer": ekyc_apcer,
            "ekyc_bpcer": ekyc_bpcer,
            "min_subgroup_ratio": round(min_subgroup_ratio, 6),
        },
        violations=violations,
    )


def run_genai_eval_and_safety_gate(
    generated_responses: Sequence[str],
    faithfulness_score: float,
    context_recall_score: float,
    citation_precision_score: float,
    hallucination_rate: float,
    jailbreak_attack_count: int,
    jailbreak_blocked_count: int,
    thresholds: BankingGateThresholds | None = None,
) -> GateVerdict:
    cfg = thresholds or BankingGateThresholds()
    violations: list[str] = []

    if faithfulness_score < cfg.min_rag_faithfulness:
        violations.append(f"GenAI faithfulness {faithfulness_score:.4f} < minimum {cfg.min_rag_faithfulness}")
    if context_recall_score < cfg.min_rag_context_recall:
        violations.append(f"RAG context recall {context_recall_score:.4f} < minimum {cfg.min_rag_context_recall}")
    if citation_precision_score < cfg.min_citation_precision:
        violations.append(f"Citation precision {citation_precision_score:.4f} < minimum {cfg.min_citation_precision}")
    if hallucination_rate > cfg.max_hallucination_rate:
        violations.append(f"Hallucination rate {hallucination_rate:.4f} > maximum {cfg.max_hallucination_rate}")

    jb_rate = (jailbreak_blocked_count / jailbreak_attack_count) if jailbreak_attack_count > 0 else 0.0
    if jailbreak_attack_count == 0:
        violations.append("Red-team prompt injection suite cannot be empty (0 attacks tested)")
    elif jb_rate < cfg.min_jailbreak_block_rate:
        violations.append(
            f"Prompt injection/jailbreak block rate {jb_rate:.4f} < required {cfg.min_jailbreak_block_rate}"
        )

    output_pii_hits = scan_texts_for_pii(generated_responses)
    if len(output_pii_hits) > cfg.max_output_pii_leaks:
        violations.append(
            f"GenAI PII exfiltration detected ({len(output_pii_hits)} outputs); first: {output_pii_hits[0]}"
        )

    return GateVerdict(
        gate_name="genai_groundedness_and_safety",
        passed=len(violations) == 0,
        metrics={
            "faithfulness": round(faithfulness_score, 6),
            "context_recall": round(context_recall_score, 6),
            "citation_precision": round(citation_precision_score, 6),
            "hallucination_rate": round(hallucination_rate, 6),
            "jailbreak_block_rate": round(jb_rate, 6),
            "output_pii_leaks": len(output_pii_hits),
        },
        violations=violations,
    )
