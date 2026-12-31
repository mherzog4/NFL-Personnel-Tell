"""Exact tests for binary tell targets."""

from __future__ import annotations

from scipy.stats import binomtest, fisher_exact


def binomial_p_value(k: int, n: int, baseline: float) -> float:
    """Two-sided exact binomial p-value against a known baseline rate."""

    if n <= 0:
        return 1.0
    p = min(max(float(baseline), 1e-12), 1 - 1e-12)
    result = binomtest(k, n, p, alternative="two-sided")
    return float(result.pvalue)


def two_sample_p_value(k: int, n: int, complement_k: int, complement_n: int) -> float:
    """Two-sided Fisher exact test of cue counts versus complementary plays."""

    if n <= 0 or complement_n <= 0:
        return 1.0
    table = [[k, n - k], [complement_k, complement_n - complement_k]]
    _, p_value = fisher_exact(table, alternative="two-sided")
    return float(p_value)
