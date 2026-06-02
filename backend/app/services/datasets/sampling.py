"""Dataset sampling strategies: random, stratified, edge-case."""
from __future__ import annotations

import random
from typing import Any


def sample_random(items: list[dict[str, Any]], n: int, seed: int = 42) -> list[dict[str, Any]]:
    rng = random.Random(seed)
    return rng.sample(items, min(n, len(items)))


def sample_stratified(
    items: list[dict[str, Any]],
    n: int,
    stratify_key: str,
    seed: int = 42,
) -> list[dict[str, Any]]:
    """
    Sample proportionally across strata defined by metadata[stratify_key].
    Falls back to random if key not found.
    """
    rng = random.Random(seed)
    buckets: dict[str, list[dict[str, Any]]] = {}
    for item in items:
        val = str((item.get("metadata") or {}).get(stratify_key, "__missing__"))
        buckets.setdefault(val, []).append(item)

    if len(buckets) <= 1:
        return sample_random(items, n, seed)

    per_bucket = max(1, n // len(buckets))
    result: list[dict[str, Any]] = []
    for bucket_items in buckets.values():
        rng.shuffle(bucket_items)
        result.extend(bucket_items[:per_bucket])

    # Top up to n if needed
    remaining = [it for it in items if it not in result]
    rng.shuffle(remaining)
    result.extend(remaining[: max(0, n - len(result))])
    return result[:n]


def sample_edge_case(
    items: list[dict[str, Any]],
    n: int,
    llm_scores: list[dict[str, Any]] | None = None,
    seed: int = 42,
) -> list[dict[str, Any]]:
    """
    Edge-case sampling: prefer items where LLM confidence is lowest,
    or items with failed criteria. Falls back to random if no scores provided.
    """
    rng = random.Random(seed)
    if not llm_scores:
        return sample_random(items, n, seed)

    score_map: dict[str, float] = {}
    for score in llm_scores:
        item_id = str(score.get("item_id", ""))
        confidence = float(score.get("overall_confidence", 1.0))
        failed = bool(score.get("any_failed", False))
        # Lower score = higher priority for edge-case sampling
        score_map[item_id] = confidence - (0.3 if failed else 0.0)

    sorted_items = sorted(
        items,
        key=lambda it: score_map.get(str(it.get("id", "")), 1.0),
    )
    return sorted_items[:n]


def apply_sampling_strategy(
    items: list[dict[str, Any]],
    strategy: str,
    n: int,
    config: dict[str, Any] | None = None,
    llm_scores: list[dict[str, Any]] | None = None,
    seed: int = 42,
) -> list[dict[str, Any]]:
    cfg = config or {}
    if strategy == "random":
        return sample_random(items, n, seed)
    if strategy == "stratified":
        return sample_stratified(items, n, cfg.get("stratify_key", "intent"), seed)
    if strategy == "edge_case":
        return sample_edge_case(items, n, llm_scores, seed)
    return sample_random(items, n, seed)
