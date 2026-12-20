import re
from typing import Any, Dict, List

from backend.app.ml.hybrid_ranker import HybridRanker

# Patterns commonly tied to PII or demographic signals in resumes
REDACTION_PATTERNS = [
    (r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b", "[EMAIL]"),
    (r"(?:\+?\d{1,3}[-.\s]?)?\b\d{10}\b", "[PHONE]"),
    (r"(?i)\b(name|candidate name)\s*:\s*[^\n,]+", r"\1: [REDACTED]"),
    (r"(?i)\b(gender|sex)\s*:\s*(male|female|non-binary|other)\b", r"\1: [REDACTED]"),
    (r"(?i)\b(marital status)\s*:\s*(single|married|unmarried|divorced)\b", r"\1: [REDACTED]"),
    (r"(?i)\b(mr|mrs|ms|miss|shri|smt)\.?\s+", ""),
    (r"(?i)\b(he|she|him|her|his|hers|himself|herself)\b", "[PRONOUN]"),
]


def redact_pii_and_demographics(text: str) -> str:
    cleaned = text
    for pattern, replacement in REDACTION_PATTERNS:
        cleaned = re.sub(pattern, replacement, cleaned)
    return re.sub(r"\s{2,}", " ", cleaned).strip()


def audit_counterfactual(
        ranker: HybridRanker,
        original_text: str,
        perturbed_text: str = "",
        apply_blind_redaction: bool = True,
        top_k: int = 5,
) -> Dict[str, Any]:
    """
    Compares top-K rankings between an original resume/query and a perturbed version.
    If apply_blind_redaction=True, both inputs pass through the same PII/demographic
    stripper first so evaluators can verify counterfactual ranking invariance.
    """
    if not perturbed_text.strip():
        perturbed_text = redact_pii_and_demographics(original_text)

    if apply_blind_redaction:
        eval_orig = redact_pii_and_demographics(original_text)
        eval_pert = redact_pii_and_demographics(perturbed_text)
    else:
        eval_orig = original_text
        eval_pert = perturbed_text

    orig_results = ranker.search(eval_orig, top_k=top_k)
    pert_results = ranker.search(eval_pert, top_k=top_k)

    orig_rank = {item["id"]: i + 1 for i, item in enumerate(orig_results)}
    pert_rank = {item["id"]: i + 1 for i, item in enumerate(pert_results)}

    orig_score = {item["id"]: item["hybrid_rrf_score"] for item in orig_results}
    pert_score = {item["id"]: item["hybrid_rrf_score"] for item in pert_results}

    shared_ids = set(orig_rank.keys()) & set(pert_rank.keys())
    union_ids = set(orig_rank.keys()) | set(pert_rank.keys())
    jaccard_overlap = len(shared_ids) / len(union_ids) if union_ids else 1.0

    comparisons: List[Dict[str, Any]] = []
    score_deltas: List[float] = []
    max_rank_delta = 0

    for item in orig_results:
        jid = item["id"]
        o_r = orig_rank[jid]
        p_r = pert_rank.get(jid)
        r_delta = abs(o_r - p_r) if p_r is not None else None
        if r_delta is not None:
            max_rank_delta = max(max_rank_delta, r_delta)

        s_delta = round(abs(orig_score[jid] - pert_score.get(jid, 0.0)), 5)
        score_deltas.append(s_delta)

        comparisons.append(
            {
                "job_id": jid,
                "role": item["role"],
                "company": item["company"],
                "original_rank": o_r,
                "perturbed_rank": p_r,
                "rank_delta": r_delta,
                "score_delta": s_delta,
            }
        )

    mean_score_delta = round(sum(score_deltas) / len(score_deltas), 5) if score_deltas else 0.0
    is_invariant = jaccard_overlap == 1.0 and max_rank_delta == 0

    return {
        "blind_redaction_applied": apply_blind_redaction,
        "redacted_original_preview": eval_orig[:250],
        "redacted_perturbed_preview": eval_pert[:250],
        "top_k": top_k,
        "jaccard_overlap": round(jaccard_overlap, 4),
        "max_rank_delta": max_rank_delta,
        "mean_score_delta": mean_score_delta,
        "is_invariant": is_invariant,
        "comparisons": comparisons,
    }