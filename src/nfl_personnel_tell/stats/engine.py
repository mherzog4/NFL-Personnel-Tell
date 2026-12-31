"""Evaluate a candidate tell and apply decision filters."""

from __future__ import annotations

from nfl_personnel_tell.config import ScanConfig
from nfl_personnel_tell.models import PlayCitation, Tell, TellDimension, TellDirection, TellTarget
from nfl_personnel_tell.stats.shrinkage import hierarchical_shrink
from nfl_personnel_tell.stats.tests import two_sample_p_value


def evaluate_counts(
    *,
    k: int,
    n: int,
    complement_k: int,
    complement_n: int,
    league_k: int,
    league_n: int,
    league_strength: float,
    team_strength: float,
    compute_ci: bool = True,
) -> dict[str, float]:
    league_baseline, team_baseline, cue = hierarchical_shrink(
        cue_k=k,
        cue_n=n,
        team_k=complement_k,
        team_n=complement_n,
        league_k=league_k,
        league_n=league_n,
        league_strength=league_strength,
        team_strength=team_strength,
        compute_ci=compute_ci,
    )
    # Two-sample exact test: both the cue rate and the complement rate are estimated.
    null_rate = (complement_k / complement_n) if complement_n else team_baseline
    p_value = two_sample_p_value(k, n, complement_k, complement_n)
    raw_rate = (k / n) if n else float("nan")
    return {
        "raw_rate": raw_rate,
        "shrunk_rate": cue.shrunk_rate,
        "ci_low": cue.ci_low,
        "ci_high": cue.ci_high,
        "team_baseline": team_baseline,
        "league_baseline": league_baseline,
        "lift_vs_team": cue.shrunk_rate - team_baseline,
        "p_value": p_value,
        "null_rate": null_rate,
        "prior_strength": cue.prior_strength,
    }


def decide_direction(raw_rate: float, baseline: float) -> TellDirection:
    return "high" if raw_rate >= baseline else "low"


def apply_filters(
    tell: Tell,
    config: ScanConfig,
) -> Tell:
    reasons: list[str] = []
    if tell.n < config.min_n:
        reasons.append(f"n<{config.min_n}")
    if tell.n_games < config.min_games:
        reasons.append(f"games<{config.min_games}")
    if tell.complement_n < config.min_complement_n:
        reasons.append(f"complement_n<{config.min_complement_n}")
    if abs(tell.lift_vs_team) < config.min_lift:
        reasons.append(f"lift<{config.min_lift}")
    if tell.q_value > config.q_threshold:
        reasons.append(f"q>{config.q_threshold}")
    if tell.ci_low <= tell.team_baseline <= tell.ci_high:
        reasons.append("ci_includes_team_baseline")
    if not tell.citations:
        reasons.append("missing_citations")
    tell.rejection_reasons = reasons
    tell.surfaced = not reasons
    return tell


def evaluate_tell(
    *,
    team: str,
    season: int | None,
    target: TellTarget,
    dimension: TellDimension,
    cue: str,
    situation: str,
    k: int,
    n: int,
    n_games: int,
    complement_k: int,
    complement_n: int,
    league_k: int,
    league_n: int,
    league_strength: float,
    team_strength: float,
    citations: list[PlayCitation],
    counterexamples: list[PlayCitation],
    testing_family: str,
    family_size: int,
    q_value: float = 1.0,
    compute_ci: bool = True,
) -> Tell:
    stats = evaluate_counts(
        k=k,
        n=n,
        complement_k=complement_k,
        complement_n=complement_n,
        league_k=league_k,
        league_n=league_n,
        league_strength=league_strength,
        team_strength=team_strength,
        compute_ci=compute_ci,
    )
    return Tell(
        team=team,
        season=season,
        target=target,
        dimension=dimension,
        cue=cue,
        situation=situation,
        direction=decide_direction(stats["raw_rate"], stats["null_rate"]),
        n=n,
        k=k,
        n_games=n_games,
        raw_rate=stats["raw_rate"],
        shrunk_rate=stats["shrunk_rate"],
        ci_low=stats["ci_low"],
        ci_high=stats["ci_high"],
        team_baseline=stats["team_baseline"],
        league_baseline=stats["league_baseline"],
        lift_vs_team=stats["lift_vs_team"],
        p_value=stats["p_value"],
        q_value=q_value,
        complement_n=complement_n,
        complement_k=complement_k,
        prior_strength=stats["prior_strength"],
        testing_family=testing_family,
        family_size=family_size,
        citations=citations,
        counterexamples=counterexamples,
    )
