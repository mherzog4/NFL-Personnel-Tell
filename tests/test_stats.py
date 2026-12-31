"""Shrinkage, binomial tests, and Benjamini-Hochberg FDR."""

from __future__ import annotations

import math

from nfl_personnel_tell.stats.engine import evaluate_counts
from nfl_personnel_tell.stats.fdr import benjamini_hochberg
from nfl_personnel_tell.stats.shrinkage import shrink_rate
from nfl_personnel_tell.stats.tests import binomial_p_value, two_sample_p_value


def test_small_sample_six_of_seven_is_shrunk_toward_baseline() -> None:
    shrunk = shrink_rate(k=6, n=7, prior_mean=0.55, prior_strength=24.0)
    assert shrunk.raw_rate == 6 / 7
    assert shrunk.shrunk_rate < shrunk.raw_rate
    assert abs(shrunk.shrunk_rate - 0.55) < abs(shrunk.raw_rate - 0.55)
    # Posterior stays well below the raw 85.7% fluke.
    assert shrunk.shrunk_rate < 0.70


def test_six_of_seven_fails_fdr_against_balanced_baseline() -> None:
    stats = evaluate_counts(
        k=6,
        n=7,
        complement_k=55,
        complement_n=100,
        league_k=550,
        league_n=1000,
        league_strength=24.0,
        team_strength=24.0,
    )
    family = [stats["p_value"], 0.40, 0.55, 0.80, 0.22, 0.91, 0.33, 0.61]
    q_values = benjamini_hochberg(family)
    assert stats["p_value"] > 0.05
    assert q_values[0] > 0.05


def test_hollins_style_54_of_56_is_extreme() -> None:
    stats = evaluate_counts(
        k=54,
        n=56,
        complement_k=44,
        complement_n=80,
        league_k=550,
        league_n=1000,
        league_strength=24.0,
        team_strength=24.0,
    )
    assert stats["raw_rate"] == 54 / 56
    assert stats["shrunk_rate"] > 0.80
    assert stats["shrunk_rate"] > stats["team_baseline"] + 0.20
    assert stats["p_value"] < 1e-7
    q_values = benjamini_hochberg([stats["p_value"], 0.4, 0.2, 0.8, 0.5])
    assert q_values[0] < 1e-6


def test_benjamini_hochberg_matches_known_reference() -> None:
    p_values = [0.01, 0.04, 0.03, 0.005]
    # BH: sorted p = 0.005, 0.01, 0.03, 0.04
    # raw adj = 0.02, 0.02, 0.04, 0.04 then monotone from the right.
    q_values = benjamini_hochberg(p_values)
    expected = [0.02, 0.04, 0.04, 0.02]
    for got, exp in zip(q_values, expected, strict=True):
        assert math.isclose(got, exp, rel_tol=0, abs_tol=1e-12)


def test_benjamini_hochberg_ties_are_monotone() -> None:
    q_values = benjamini_hochberg([0.01, 0.01, 0.50])
    assert q_values[0] == q_values[1]
    assert q_values[0] <= q_values[2]


def test_binomial_p_value_zero_n() -> None:
    assert binomial_p_value(0, 0, 0.55) == 1.0


def test_fisher_accounts_for_complement_uncertainty() -> None:
    # 21/22 vs 37/48 is not extreme once both samples are treated as estimated.
    p_fisher = two_sample_p_value(21, 22, 37, 48)
    p_one_sample = binomial_p_value(21, 22, 37 / 48)
    assert p_fisher > 0.05
    assert p_fisher > p_one_sample
    assert two_sample_p_value(10, 10, 0, 0) == 1.0
