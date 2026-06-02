"""Tests for aggregation metrics, Dawid-Skene, sampling, canary, and retry."""
from __future__ import annotations

import pytest

from app.services.aggregation.metrics import (
    aggregate_scores,
    cohens_kappa,
    compute_annotator_quality,
    detect_automation_bias,
    kl_divergence,
    krippendorffs_alpha,
    mean,
    spearman_rho,
)
from app.services.aggregation.dawid_skene import dawid_skene
from app.services.datasets.sampling import (
    apply_sampling_strategy,
    sample_edge_case,
    sample_random,
    sample_stratified,
)
from app.services.gold.canary import create_canary_variant, inject_gold_into_batch, select_gold_items
from app.providers.llm.retry import generate_with_retry
from app.providers.llm.base import LLMProvider, LLMResponse, LLMUsage


# ---------------------------------------------------------------------------
# Metrics
# ---------------------------------------------------------------------------

def test_mean_empty():
    assert mean([]) == 0.0


def test_mean_values():
    assert mean([1.0, 2.0, 3.0]) == pytest.approx(2.0)


def test_cohens_kappa_perfect_agreement():
    labels = ['a', 'b', 'a', 'b']
    assert cohens_kappa(labels, labels) == pytest.approx(1.0)


def test_cohens_kappa_no_agreement():
    a = ['a', 'a', 'a']
    b = ['b', 'b', 'b']
    kappa = cohens_kappa(a, b)
    assert kappa <= 0.0


def test_cohens_kappa_mismatched_lengths():
    assert cohens_kappa(['a'], ['a', 'b']) == 0.0


def test_krippendorffs_alpha_perfect():
    ratings = [[1.0, 1.0], [2.0, 2.0], [3.0, 3.0]]
    alpha = krippendorffs_alpha(ratings)
    assert alpha == pytest.approx(1.0, abs=0.01)


def test_krippendorffs_alpha_empty():
    assert krippendorffs_alpha([]) == 0.0


def test_spearman_rho_perfect():
    x = [1.0, 2.0, 3.0, 4.0]
    assert spearman_rho(x, x) == pytest.approx(1.0)


def test_spearman_rho_inverse():
    x = [1.0, 2.0, 3.0]
    y = [3.0, 2.0, 1.0]
    assert spearman_rho(x, y) == pytest.approx(-1.0)


def test_kl_divergence_identical():
    p = [0.5, 0.5]
    assert kl_divergence(p, p) == pytest.approx(0.0, abs=1e-6)


def test_aggregate_scores_basic():
    human = [
        {"criterion_name": "Empathy", "human_final_score": 4, "presentation_mode": "commit_first"},
        {"criterion_name": "Empathy", "human_final_score": 3, "presentation_mode": "blind"},
    ]
    llm = [
        {"criterion_name": "Empathy", "score": 4, "confidence": 0.8},
    ]
    result = aggregate_scores(human, llm)
    assert "Empathy" in result
    assert result["Empathy"]["human_count"] == 2
    assert result["Empathy"]["llm_count"] == 1


def test_detect_automation_bias_alert():
    # Pre-fill scores cluster around LLM score (4), blind scores are more varied
    prefilled = [4, 4, 4, 4, 4]
    blind = [2, 3, 4, 5, 3]
    llm = [4, 4, 4, 4, 4]
    result = detect_automation_bias(prefilled, blind, llm, kl_threshold=0.01)
    assert result["alert"] is True


def test_detect_automation_bias_no_alert():
    # Both prefill and blind match LLM equally
    scores = [3, 4, 3, 4, 3]
    result = detect_automation_bias(scores, scores, scores)
    assert result["alert"] is False


def test_compute_annotator_quality_flagged():
    annotations = [
        {"edited": False, "was_canary": True, "confirmed_mislabeled_canary": True, "presentation_mode": "pre_fill"},
        {"edited": False, "was_canary": True, "confirmed_mislabeled_canary": True, "presentation_mode": "pre_fill"},
        {"edited": False, "was_canary": False, "confirmed_mislabeled_canary": False, "presentation_mode": "pre_fill"},
        {"edited": False, "was_canary": False, "confirmed_mislabeled_canary": False, "presentation_mode": "pre_fill"},
        {"edited": False, "was_canary": False, "confirmed_mislabeled_canary": False, "presentation_mode": "pre_fill"},
    ]
    result = compute_annotator_quality(annotations, min_items_for_flag=5)
    assert result["flagged"] is True


def test_compute_annotator_quality_ok():
    annotations = [
        {"edited": True, "was_canary": False, "confirmed_mislabeled_canary": False, "presentation_mode": "pre_fill"},
        {"edited": True, "was_canary": False, "confirmed_mislabeled_canary": False, "presentation_mode": "pre_fill"},
        {"edited": False, "was_canary": False, "confirmed_mislabeled_canary": False, "presentation_mode": "blind"},
    ]
    result = compute_annotator_quality(annotations)
    assert result["flagged"] is False


# ---------------------------------------------------------------------------
# Dawid-Skene
# ---------------------------------------------------------------------------

def test_dawid_skene_unanimous():
    annotations = {
        "item1": [("ann1", "good"), ("ann2", "good"), ("ann3", "good")],
        "item2": [("ann1", "bad"), ("ann2", "bad"), ("ann3", "bad")],
    }
    result = dawid_skene(annotations)
    assert result["item1"]["label"] == "good"
    assert result["item2"]["label"] == "bad"


def test_dawid_skene_majority():
    annotations = {
        "item1": [("ann1", "good"), ("ann2", "good"), ("ann3", "bad")],
    }
    result = dawid_skene(annotations)
    assert result["item1"]["label"] == "good"


def test_dawid_skene_empty():
    assert dawid_skene({}) == {}


# ---------------------------------------------------------------------------
# Sampling
# ---------------------------------------------------------------------------

ITEMS = [{"id": f"item-{i}", "metadata": {"intent": ["a", "b", "c"][i % 3]}} for i in range(30)]


def test_sample_random_count():
    result = sample_random(ITEMS, 10)
    assert len(result) == 10


def test_sample_random_reproducible():
    a = sample_random(ITEMS, 10, seed=1)
    b = sample_random(ITEMS, 10, seed=1)
    assert [x["id"] for x in a] == [x["id"] for x in b]


def test_sample_stratified_covers_strata():
    result = sample_stratified(ITEMS, 9, stratify_key="intent")
    intents = {(item["metadata"] or {}).get("intent") for item in result}
    assert len(intents) >= 2


def test_sample_edge_case_no_scores():
    result = sample_edge_case(ITEMS, 5)
    assert len(result) == 5


def test_sample_edge_case_with_scores():
    scores = [{"item_id": f"item-{i}", "overall_confidence": 0.5 + i * 0.01} for i in range(30)]
    result = sample_edge_case(ITEMS, 5, llm_scores=scores)
    # Should prefer lowest confidence items
    assert result[0]["id"] == "item-0"


def test_apply_sampling_strategy_random():
    result = apply_sampling_strategy(ITEMS, "random", 5)
    assert len(result) == 5


def test_apply_sampling_strategy_stratified():
    result = apply_sampling_strategy(ITEMS, "stratified", 9, config={"stratify_key": "intent"})
    assert len(result) <= 9


# ---------------------------------------------------------------------------
# Canary
# ---------------------------------------------------------------------------

CRITERIA = [
    {"name": "Policy compliance", "objective": True, "scale": "binary"},
    {"name": "Empathy", "objective": False, "scale": "ordinal_1_5"},
]


def test_create_canary_variant_flips_label():
    gold = {"Policy compliance": True, "Empathy": 4}
    canary = create_canary_variant(gold, CRITERIA)
    assert canary["Policy compliance"] != gold["Policy compliance"] or canary["Empathy"] != gold["Empathy"]
    assert "__canary_flipped_criterion" in canary


def test_create_canary_variant_prefers_objective():
    gold = {"Policy compliance": True, "Empathy": 4}
    canary = create_canary_variant(gold, CRITERIA)
    # Should flip Policy compliance (objective) first
    assert canary["__canary_flipped_criterion"] == "Policy compliance"


def test_select_gold_items():
    items = [{"id": f"item-{i}"} for i in range(20)]
    gold, canary = select_gold_items(items, gold_rate=0.1, canary_rate=0.05)
    assert len(gold) >= 1
    assert len(canary) >= 1
    assert all(g["is_gold"] for g in gold)
    assert all(c["is_canary"] for c in canary)


def test_inject_gold_into_batch():
    items = [{"id": f"item-{i}"} for i in range(10)]
    gold = [{"item": {"id": "gold-1"}, "is_gold": True, "is_canary": False}]
    canary = [{"item": {"id": "canary-1"}, "is_gold": True, "is_canary": True, "canary_labels": {"x": False}}]
    batch = inject_gold_into_batch(items, gold, canary)
    assert len(batch) == 12
    assert any(b["is_gold"] for b in batch)
    assert any(b["is_canary"] for b in batch)


# ---------------------------------------------------------------------------
# Retry
# ---------------------------------------------------------------------------

class _FailTwiceThenSucceed:
    provider_name = "test"
    _calls = 0

    def generate_structured(self, **kwargs):
        self._calls += 1
        if self._calls < 3:
            raise RuntimeError("transient error")
        return LLMResponse(
            provider="test", model="test", prompt_name="p", prompt_version="v1",
            content={"ok": True}, raw_response={},
            usage=LLMUsage(), latency_ms=0,
        )


def test_retry_succeeds_after_failures():
    provider = _FailTwiceThenSucceed()
    result = generate_with_retry(
        provider,
        prompt_name="p", prompt_version="v1", schema={},
        system_prompt="", user_payload={}, model="m",
        max_retries=3, base_delay=0.0,
    )
    assert result.content == {"ok": True}
    assert provider._calls == 3


def test_retry_raises_after_max():
    class _AlwaysFail:
        provider_name = "test"
        def generate_structured(self, **kwargs):
            raise RuntimeError("always fails")

    with pytest.raises(RuntimeError, match="failed after"):
        generate_with_retry(
            _AlwaysFail(),
            prompt_name="p", prompt_version="v1", schema={},
            system_prompt="", user_payload={}, model="m",
            max_retries=2, base_delay=0.0,
        )


def test_retry_does_not_retry_auth_error():
    class _AuthFail:
        provider_name = "test"
        _calls = 0
        def generate_structured(self, **kwargs):
            self._calls += 1
            raise ValueError("invalid_api_key")

    provider = _AuthFail()
    with pytest.raises(ValueError):
        generate_with_retry(
            provider,
            prompt_name="p", prompt_version="v1", schema={},
            system_prompt="", user_payload={}, model="m",
            max_retries=3, base_delay=0.0,
        )
    assert provider._calls == 1
