"""Aggregation, IRR, drift detection, and annotator quality metrics."""
from __future__ import annotations

import math
from collections import defaultdict
from typing import Any


def mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def _to_numeric(score: Any) -> float | None:
    if score is None:
        return None
    if isinstance(score, bool):
        return 1.0 if score else 0.0
    try:
        return float(score)
    except (TypeError, ValueError):
        return None


# ---------------------------------------------------------------------------
# Inter-rater reliability
# ---------------------------------------------------------------------------

def cohens_kappa(rater_a: list[Any], rater_b: list[Any]) -> float:
    """Cohen's kappa for two raters on nominal/ordinal data."""
    if len(rater_a) != len(rater_b) or not rater_a:
        return 0.0
    categories = sorted({str(v) for v in rater_a + rater_b})
    n = len(rater_a)
    observed_agree = sum(1 for a, b in zip(rater_a, rater_b) if str(a) == str(b)) / n
    freq_a = {c: rater_a.count(c) / n for c in categories}
    freq_b = {c: rater_b.count(c) / n for c in categories}
    expected_agree = sum(freq_a.get(c, 0) * freq_b.get(c, 0) for c in categories)
    if expected_agree >= 1.0:
        return 1.0
    return (observed_agree - expected_agree) / (1.0 - expected_agree)


def krippendorffs_alpha(ratings_by_item: list[list[Any]]) -> float:
    """Krippendorff's alpha (interval metric) for multiple raters."""
    # Flatten to numeric
    numeric: list[list[float]] = []
    for item_ratings in ratings_by_item:
        row = [_to_numeric(v) for v in item_ratings]
        numeric.append([v for v in row if v is not None])

    all_values = [v for row in numeric for v in row]
    if not all_values:
        return 0.0

    n_total = len(all_values)
    grand_mean = sum(all_values) / n_total

    # Observed disagreement
    do = 0.0
    n_pairs = 0
    for row in numeric:
        m = len(row)
        if m < 2:
            continue
        for i in range(m):
            for j in range(i + 1, m):
                do += (row[i] - row[j]) ** 2
                n_pairs += 1

    # Expected disagreement
    de = sum((v - grand_mean) ** 2 for v in all_values) * 2 / n_total

    if de == 0:
        return 1.0
    if n_pairs == 0:
        return 0.0
    return 1.0 - (do / n_pairs) / (de / 2)


def spearman_rho(x: list[float], y: list[float]) -> float:
    """Spearman rank correlation."""
    n = len(x)
    if n < 2:
        return 0.0

    def rank(lst: list[float]) -> list[float]:
        sorted_lst = sorted(enumerate(lst), key=lambda t: t[1])
        ranks = [0.0] * n
        for rank_val, (orig_idx, _) in enumerate(sorted_lst, 1):
            ranks[orig_idx] = float(rank_val)
        return ranks

    rx, ry = rank(x), rank(y)
    d2 = sum((a - b) ** 2 for a, b in zip(rx, ry))
    return 1.0 - (6 * d2) / (n * (n * n - 1))


# ---------------------------------------------------------------------------
# Aggregation
# ---------------------------------------------------------------------------

def majority_vote(scores: list[Any]) -> Any:
    if not scores:
        return None
    counts: dict[str, int] = defaultdict(int)
    for s in scores:
        counts[str(s)] += 1
    return max(counts, key=lambda k: counts[k])


def aggregate_scores(
    human_annotations: list[dict[str, Any]],
    llm_judgements: list[dict[str, Any]],
) -> dict[str, dict[str, Any]]:
    """
    Returns per-criterion aggregated stats.
    human_annotations: list of {criterion_name, human_final_score, presentation_mode, edited, time_ms}
    llm_judgements: list of {criterion_name, score, confidence}
    """
    by_criterion: dict[str, dict[str, list[Any]]] = defaultdict(lambda: {"human": [], "llm": [], "modes": []})

    for ann in human_annotations:
        name = ann.get("criterion_name", "")
        score = ann.get("human_final_score")
        if score is not None:
            by_criterion[name]["human"].append(score)
        by_criterion[name]["modes"].append(ann.get("presentation_mode", "blind"))

    for j in llm_judgements:
        name = j.get("criterion_name", "")
        score = j.get("score")
        if score is not None:
            by_criterion[name]["llm"].append(score)

    result: dict[str, dict[str, Any]] = {}
    for criterion, data in by_criterion.items():
        human_scores = data["human"]
        llm_scores = data["llm"]
        human_numeric = [v for v in (_to_numeric(s) for s in human_scores) if v is not None]
        llm_numeric = [v for v in (_to_numeric(s) for s in llm_scores) if v is not None]

        human_mean = mean(human_numeric)
        llm_mean = mean(llm_numeric)

        agreement = 0.0
        if len(human_scores) >= 2:
            agreement = cohens_kappa(human_scores[:len(human_scores)//2], human_scores[len(human_scores)//2:])

        human_llm_agreement = 0.0
        if human_numeric and llm_numeric:
            min_len = min(len(human_numeric), len(llm_numeric))
            if min_len >= 2:
                human_llm_agreement = spearman_rho(human_numeric[:min_len], llm_numeric[:min_len])

        result[criterion] = {
            "human_mean": round(human_mean, 4),
            "llm_mean": round(llm_mean, 4),
            "human_count": len(human_scores),
            "llm_count": len(llm_scores),
            "majority_vote": majority_vote(human_scores),
            "cohens_kappa": round(agreement, 4),
            "human_llm_spearman": round(human_llm_agreement, 4),
        }
    return result


# ---------------------------------------------------------------------------
# KL divergence for drift detection
# ---------------------------------------------------------------------------

def _distribution(scores: list[Any], bins: list[str]) -> list[float]:
    counts = {b: 0 for b in bins}
    for s in scores:
        key = str(s)
        if key in counts:
            counts[key] += 1
    total = sum(counts.values()) or 1
    return [counts[b] / total for b in bins]


def kl_divergence(p: list[float], q: list[float], eps: float = 1e-9) -> float:
    """KL(P || Q)"""
    return sum(
        pi * math.log((pi + eps) / (qi + eps))
        for pi, qi in zip(p, q)
    )


def detect_automation_bias(
    prefilled_scores: list[Any],
    blind_scores: list[Any],
    llm_scores: list[Any],
    kl_threshold: float = 0.05,
) -> dict[str, Any]:
    """
    Compare prefilled vs blind label distributions against LLM distribution.
    Returns alert flag and KL values.
    """
    all_scores = prefilled_scores + blind_scores + llm_scores
    bins = sorted({str(s) for s in all_scores if s is not None})
    if not bins or not prefilled_scores or not blind_scores:
        return {"alert": False, "kl_prefill_vs_llm": 0.0, "kl_blind_vs_llm": 0.0}

    p_prefill = _distribution(prefilled_scores, bins)
    p_blind = _distribution(blind_scores, bins)
    p_llm = _distribution(llm_scores, bins)

    kl_prefill = kl_divergence(p_prefill, p_llm)
    kl_blind = kl_divergence(p_blind, p_llm)

    # Alert if prefill is significantly closer to LLM than blind is
    alert = (kl_blind - kl_prefill) > kl_threshold

    return {
        "alert": alert,
        "kl_prefill_vs_llm": round(kl_prefill, 6),
        "kl_blind_vs_llm": round(kl_blind, 6),
        "kl_delta": round(kl_blind - kl_prefill, 6),
        "threshold": kl_threshold,
    }


# ---------------------------------------------------------------------------
# Annotator quality
# ---------------------------------------------------------------------------

def compute_annotator_quality(
    annotations: list[dict[str, Any]],
    min_items_for_flag: int = 5,
    edit_rate_floor: float = 0.05,
    canary_fail_ceiling: float = 0.5,
) -> dict[str, Any]:
    """
    annotations: list of {edited, was_canary, confirmed_mislabeled_canary, presentation_mode}
    Returns quality metrics and flag decision.
    """
    total = len(annotations)
    if total == 0:
        return {"edit_rate": 0.0, "canary_failure_rate": 0.0, "flagged": False, "reason": "no_data"}

    prefill_items = [a for a in annotations if a.get("presentation_mode") == "pre_fill"]
    edited = sum(1 for a in prefill_items if a.get("edited", False))
    edit_rate = edited / len(prefill_items) if prefill_items else 1.0

    canary_items = [a for a in annotations if a.get("was_canary", False)]
    canary_fails = sum(1 for a in canary_items if a.get("confirmed_mislabeled_canary", False))
    canary_failure_rate = canary_fails / len(canary_items) if canary_items else 0.0

    flagged = False
    reason = "ok"
    if total >= min_items_for_flag:
        if edit_rate < edit_rate_floor and canary_failure_rate > canary_fail_ceiling:
            flagged = True
            reason = "low_edit_rate_and_high_canary_failure"
        elif canary_failure_rate > canary_fail_ceiling:
            flagged = True
            reason = "high_canary_failure"

    return {
        "edit_rate": round(edit_rate, 4),
        "canary_failure_rate": round(canary_failure_rate, 4),
        "flagged": flagged,
        "reason": reason,
        "prefill_item_count": len(prefill_items),
        "canary_item_count": len(canary_items),
    }
