"""Exact binomial tests for binary tell targets."""

from __future__ import annotations

from scipy.stats import binomtest


def binomial_p_value(k: int, n: int, baseline: float) -> float:
    """Two-sided exact binomial p-value against a complementary baseline."""

    if n <= 0:
        return 1.0
    p = min(max(float(baseline), 1e-12), 1 - 1e-12)
    result = binomtest(k, n, p, alternative="two-sided")
    return float(result.pvalue)
