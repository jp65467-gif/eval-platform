"""Dawid-Skene EM algorithm for noisy label aggregation."""
from __future__ import annotations

import math
from typing import Any


def dawid_skene(
    annotations: dict[str, list[tuple[str, Any]]],
    max_iter: int = 50,
    tol: float = 1e-4,
) -> dict[str, Any]:
    """
    Dawid-Skene EM algorithm.

    annotations: {item_id: [(annotator_id, label), ...]}
    Returns: {item_id: {"label": best_label, "probs": {label: prob}}}
    """
    # Collect all labels and annotators
    all_labels: list[str] = sorted({str(lbl) for anns in annotations.values() for _, lbl in anns})
    all_annotators: list[str] = sorted({ann for anns in annotations.values() for ann, _ in anns})
    items = list(annotations.keys())

    if not all_labels or not items:
        return {}

    K = len(all_labels)
    I = len(items)
    J = len(all_annotators)
    label_idx = {l: i for i, l in enumerate(all_labels)}
    ann_idx = {a: i for i, a in enumerate(all_annotators)}
    item_idx = {it: i for i, it in enumerate(items)}

    # Initialize T (item x class posterior) uniformly
    T = [[1.0 / K] * K for _ in range(I)]

    # Initialize class prevalence
    pi = [1.0 / K] * K

    # Initialize error matrices: pi_jkl = P(annotator j says l | true class k)
    # Shape: J x K x K — initialized as near-identity
    error = [[[0.6 if k == l else 0.4 / max(K - 1, 1) for l in range(K)] for k in range(K)] for _ in range(J)]

    prev_log_likelihood = -math.inf

    for _ in range(max_iter):
        # E-step: update T
        for i, item in enumerate(items):
            log_probs = [math.log(pi[k] + 1e-10) for k in range(K)]
            for ann, lbl in annotations[item]:
                j = ann_idx[ann]
                l = label_idx[str(lbl)]
                for k in range(K):
                    log_probs[k] += math.log(error[j][k][l] + 1e-10)
            # Softmax
            max_lp = max(log_probs)
            probs = [math.exp(lp - max_lp) for lp in log_probs]
            total = sum(probs)
            T[i] = [p / total for p in probs]

        # M-step: update pi
        pi = [sum(T[i][k] for i in range(I)) / I for k in range(K)]

        # M-step: update error matrices
        for j in range(J):
            for k in range(K):
                counts = [0.0] * K
                total_k = 0.0
                for i, item in enumerate(items):
                    for ann, lbl in annotations[item]:
                        if ann_idx[ann] == j:
                            l = label_idx[str(lbl)]
                            counts[l] += T[i][k]
                            total_k += T[i][k]
                if total_k > 0:
                    error[j][k] = [c / total_k for c in counts]

        # Check convergence
        log_likelihood = 0.0
        for i, item in enumerate(items):
            item_prob = 0.0
            for k in range(K):
                term = pi[k]
                for ann, lbl in annotations[item]:
                    j = ann_idx[ann]
                    l = label_idx[str(lbl)]
                    term *= error[j][k][l] + 1e-10
                item_prob += term
            log_likelihood += math.log(item_prob + 1e-10)

        if abs(log_likelihood - prev_log_likelihood) < tol:
            break
        prev_log_likelihood = log_likelihood

    result: dict[str, Any] = {}
    for i, item in enumerate(items):
        probs = {all_labels[k]: round(T[i][k], 4) for k in range(K)}
        best = max(probs, key=lambda k: probs[k])
        result[item] = {"label": best, "probs": probs}

    return result
