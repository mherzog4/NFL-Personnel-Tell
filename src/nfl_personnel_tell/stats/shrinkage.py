"""Empirical-Bayes Beta-Binomial hierarchical shrinkage."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.stats import beta as beta_dist


@dataclass(frozen=True)
class ShrunkRate:
    raw_rate: float
    shrunk_rate: float
    ci_low: float
    ci_high: float
    prior_mean: float
    prior_strength: float
    alpha_post: float
    beta_post: float


def method_of_moments_strength(
    successes: list[int] | np.ndarray,
    trials: list[int] | np.ndarray,
    *,
    default: float = 24.0,
    min_strength: float = 4.0,
    max_strength: float = 120.0,
) -> float:
    """Estimate Beta prior concentration from a set of sibling groups."""

    k = np.asarray(successes, dtype=float)
    n = np.asarray(trials, dtype=float)
    mask = n > 0
    k, n = k[mask], n[mask]
    if k.size < 3:
        return float(np.clip(default, min_strength, max_strength))
    rates = k / n
    mu = float(np.average(rates, weights=n))
    mu = min(max(mu, 1e-6), 1 - 1e-6)
    var = float(np.average((rates - mu) ** 2, weights=n))
    sampling = float(np.average(mu * (1 - mu) / n, weights=n))
    extra = var - sampling
    if extra <= 1e-9:
        return float(max_strength)
    strength = mu * (1 - mu) / extra - 1.0
    if not np.isfinite(strength) or strength <= 0:
        return float(np.clip(default, min_strength, max_strength))
    return float(np.clip(strength, min_strength, max_strength))


def shrink_rate(
    k: int,
    n: int,
    prior_mean: float,
    prior_strength: float,
    *,
    ci: float | None = 0.95,
) -> ShrunkRate:
    if n < 0 or k < 0 or k > n:
        raise ValueError("Require 0 <= k <= n")
    mu = min(max(float(prior_mean), 1e-6), 1 - 1e-6)
    strength = max(float(prior_strength), 1e-6)
    alpha0 = mu * strength
    beta0 = (1.0 - mu) * strength
    alpha_post = alpha0 + k
    beta_post = beta0 + (n - k)
    shrunk = alpha_post / (alpha_post + beta_post)
    if ci is None:
        # Candidates below min_n are rejected before the CI gate; skip ppf.
        ci_low = 0.0
        ci_high = 1.0
    else:
        tail = (1.0 - ci) / 2.0
        ci_low = float(beta_dist.ppf(tail, alpha_post, beta_post))
        ci_high = float(beta_dist.ppf(1.0 - tail, alpha_post, beta_post))
    raw = (k / n) if n else float("nan")
    return ShrunkRate(
        raw_rate=raw,
        shrunk_rate=float(shrunk),
        ci_low=ci_low,
        ci_high=ci_high,
        prior_mean=mu,
        prior_strength=strength,
        alpha_post=float(alpha_post),
        beta_post=float(beta_post),
    )


def hierarchical_shrink(
    *,
    cue_k: int,
    cue_n: int,
    team_k: int,
    team_n: int,
    league_k: int,
    league_n: int,
    league_strength: float,
    team_strength: float,
    compute_ci: bool = True,
) -> tuple[float, float, ShrunkRate]:
    """Pool league → team complement → cue. Returns league, team, cue posterior."""

    league_rate = (league_k / league_n) if league_n else 0.5
    ci = 0.95 if compute_ci else None
    team_post = shrink_rate(team_k, team_n, league_rate, league_strength, ci=ci)
    cue_post = shrink_rate(cue_k, cue_n, team_post.shrunk_rate, team_strength, ci=ci)
    return float(league_rate), float(team_post.shrunk_rate), cue_post
