"""Gold-standard item management and adversarial canary injection."""
from __future__ import annotations

import random
from typing import Any


def create_canary_variant(gold_labels: dict[str, Any], criteria: list[dict[str, Any]]) -> dict[str, Any]:
    """
    Flip one criterion's gold label to create an adversarial mislabeled variant.
    The flipped criterion is chosen randomly from objective criteria first, then any.
    """
    objective_criteria = [c for c in criteria if c.get("objective", False)]
    target_criteria = objective_criteria if objective_criteria else criteria
    if not target_criteria:
        return {}

    target = random.choice(target_criteria)
    name = target["name"]
    scale = target.get("scale", "binary")
    original = gold_labels.get(name)

    if scale == "binary":
        flipped = not bool(original)
    elif scale.startswith("ordinal"):
        # Parse max from "ordinal_1_5"
        parts = scale.split("_")
        try:
            lo, hi = int(parts[1]), int(parts[2])
        except (IndexError, ValueError):
            lo, hi = 1, 5
        try:
            val = int(original or lo)
        except (TypeError, ValueError):
            val = lo
        # Flip to opposite end
        flipped = hi if val <= (lo + hi) // 2 else lo
    else:
        flipped = original  # fallback: no flip

    return {**gold_labels, name: flipped, "__canary_flipped_criterion": name}


def select_gold_items(
    items: list[dict[str, Any]],
    gold_rate: float = 0.1,
    canary_rate: float = 0.05,
    seed: int | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """
    Split items into gold items and canary items.
    Returns (gold_items, canary_items) — each item gets an `is_gold` / `is_canary` flag.
    """
    rng = random.Random(seed)
    shuffled = list(items)
    rng.shuffle(shuffled)

    n_gold = max(1, int(len(shuffled) * gold_rate))
    n_canary = max(1, int(len(shuffled) * canary_rate))

    gold = [{"item": it, "is_gold": True, "is_canary": False} for it in shuffled[:n_gold]]
    canary = [{"item": it, "is_gold": True, "is_canary": True} for it in shuffled[n_gold: n_gold + n_canary]]
    return gold, canary


def inject_gold_into_batch(
    regular_items: list[dict[str, Any]],
    gold_items: list[dict[str, Any]],
    canary_items: list[dict[str, Any]],
    seed: int | None = None,
) -> list[dict[str, Any]]:
    """
    Interleave gold and canary items into a regular batch at random positions.
    Each item dict gets: is_gold, is_canary, canary_labels (if canary).
    """
    rng = random.Random(seed)
    batch = [{"item": it, "is_gold": False, "is_canary": False, "canary_labels": None} for it in regular_items]
    specials = [
        {**g, "canary_labels": None}
        for g in gold_items
    ] + [
        {**c, "canary_labels": c.get("canary_labels")}
        for c in canary_items
    ]
    for special in specials:
        pos = rng.randint(0, len(batch))
        batch.insert(pos, special)
    return batch
