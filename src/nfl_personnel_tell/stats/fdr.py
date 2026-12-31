"""Benjamini-Hochberg FDR correction."""

from __future__ import annotations

import numpy as np


def benjamini_hochberg(p_values: list[float] | np.ndarray) -> list[float]:
    """Return BH-adjusted q-values in the original order.

    Matches the standard monotone step-up procedure, including ties.
    """

    p = np.asarray(p_values, dtype=float)
    n = p.size
    if n == 0:
        return []
    if np.any(~np.isfinite(p)):
        raise ValueError("p-values must be finite")
    p = np.clip(p, 0.0, 1.0)
    order = np.argsort(p, kind="mergesort")
    ranked = p[order]
    q_ranked = np.empty(n, dtype=float)
    prev = 1.0
    for i in range(n, 0, -1):
        val = min(prev, ranked[i - 1] * n / i)
        q_ranked[i - 1] = val
        prev = val
    q = np.empty(n, dtype=float)
    q[order] = np.clip(q_ranked, 0.0, 1.0)
    return q.tolist()
