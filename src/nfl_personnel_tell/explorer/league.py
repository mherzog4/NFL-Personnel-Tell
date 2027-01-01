"""League-in-cue baselines, structural-prior flags, and surprise ranking."""

from __future__ import annotations

import math
from collections import defaultdict
from typing import Any

import polars as pl

from nfl_personnel_tell.explorer.schema import ExplorerTell
from nfl_personnel_tell.explorer.teams import TEAM_NAMES
from nfl_personnel_tell.features.builder import situation_filter
from nfl_personnel_tell.scanner.grid import TARGET_COLUMN

STRUCTURAL_LIFT_THRESHOLD = 0.12
TOP_LEAGUE_TELL_LIMIT = 25
TOP_LEAGUE_TELLS_PER_TEAM = 3
TOP_LEAGUE_TELLS_PER_CUE = 4

# Formation looks whose league-wide call rate is a football prior, not a tell.
STRUCTURAL_FORMATION_PRIORS: frozenset[tuple[str, str, str]] = frozenset(
    {
        ("formation_EMPTY", "pass", "high"),
        ("formation_SHOTGUN", "pass", "high"),
        ("formation_UNDER CENTER", "pass", "low"),
        ("formation_SHOTGUN", "play_action", "low"),
    }
)


def _target_col(target: str) -> str:
    return TARGET_COLUMN[target]


def _personnel_group(cue: str) -> str | None:
    if "personnel_" not in cue:
        return None
    group = cue.rsplit("personnel_", 1)[-1]
    return group if group.isdigit() else None


def cue_filter(frame: pl.DataFrame, cue: str) -> pl.DataFrame:
    """Return league snaps that match this cue. Player cues use the personnel package."""

    if frame.is_empty():
        return frame

    working = frame
    if cue.startswith("player_off:") or cue.startswith("player_on:"):
        group = _personnel_group(cue)
        if "valid_11" in working.columns:
            working = working.filter(pl.col("valid_11"))
        if group:
            working = working.filter(pl.col("personnel_group") == group)
        return working

    if "&" in cue:
        left, right = cue.split("&", 1)
        return cue_filter(cue_filter(working, left), right)

    if cue.startswith("formation_"):
        formation = cue.removeprefix("formation_")
        if formation == "EMPTY":
            if "is_empty" in working.columns:
                known = working.filter(pl.col("is_empty").is_not_null())
                if known.height:
                    return known.filter(pl.col("is_empty"))
            return working.filter(pl.col("formation") == "EMPTY")
        return working.filter(pl.col("formation") == formation)

    if cue in {"motion_yes", "opp_motion_yes"}:
        if "is_motion" not in working.columns:
            return working.head(0)
        known = working.filter(pl.col("is_motion").is_not_null())
        return known.filter(pl.col("is_motion"))

    if cue == "motion_no":
        if "is_motion" not in working.columns:
            return working.head(0)
        known = working.filter(pl.col("is_motion").is_not_null())
        return known.filter(~pl.col("is_motion"))

    group = _personnel_group(cue)
    if group:
        lineup = working.filter(pl.col("valid_11")) if "valid_11" in working.columns else working
        return lineup.filter(pl.col("personnel_group") == group)

    return working.head(0)


def league_cue_counts(
    features: pl.DataFrame,
    *,
    cue: str,
    situation: str,
    target: str,
    unit: str,
) -> tuple[int, int]:
    """NFL-wide k/n for this exact cue, situation, and target."""

    if features.is_empty():
        return 0, 0
    target_col = _target_col(target)
    if target_col not in features.columns:
        return 0, 0
    scoped = situation_filter(features, situation)
    if unit == "defense" and "defteam" in scoped.columns:
        scoped = scoped.filter(pl.col("defteam").is_not_null())
    elif "posteam" in scoped.columns:
        scoped = scoped.filter(pl.col("posteam").is_not_null())
    matched = cue_filter(scoped, cue).filter(pl.col(target_col).is_not_null())
    n = matched.height
    k = int(matched[target_col].sum()) if n else 0
    return k, n


def league_cue_rate(
    features: pl.DataFrame,
    *,
    cue: str,
    situation: str,
    target: str,
    unit: str,
    fallback: float,
) -> float:
    k, n = league_cue_counts(features, cue=cue, situation=situation, target=target, unit=unit)
    if n <= 0:
        return fallback
    return k / n


def is_structural_prior(tell: ExplorerTell, league_rate: float) -> bool:
    key = (tell.cue, tell.target, tell.direction)
    if key in STRUCTURAL_FORMATION_PRIORS:
        return True
    # Empty backfield is a league-wide passing picture, including the companion
    # "no play-action / no RPO" calls that ride along with that prior.
    if tell.cue == "formation_EMPTY":
        return True
    # Other formation/pass looks are structural only when the league rate itself
    # is an extreme prior, such as empty-backfield passing downs.
    if tell.dimension == "formation" and tell.target == "pass":
        return league_rate >= 0.78 or league_rate <= 0.28
    return False


def surprise_score(tell: ExplorerTell) -> float:
    """Rank by league-in-cue surprise, then statistical confidence and sample."""

    lift = tell.abs_league_cue_lift
    q_value = max(float(tell.q_value), 1e-12)
    confidence = min(1.0, math.log10(1.0 / q_value) / 8.0)
    sample = min(1.0, tell.n / 40.0)
    return lift * (0.55 + 0.45 * confidence) * (0.70 + 0.30 * sample)


def annotate_tell(tell: ExplorerTell, features: pl.DataFrame | None) -> ExplorerTell:
    fallback = tell.league_baseline
    if features is None or features.is_empty():
        rate = fallback
    else:
        rate = league_cue_rate(
            features,
            cue=tell.cue,
            situation=tell.situation,
            target=tell.target,
            unit=tell.unit,
            fallback=fallback,
        )
    lift = tell.shrunk_rate - rate
    structural = is_structural_prior(tell, rate)
    abs_lift = abs(lift)
    visible = (not structural) or abs_lift >= STRUCTURAL_LIFT_THRESHOLD
    annotated = tell.model_copy(
        update={
            "league_cue_rate": rate,
            "league_cue_lift": lift,
            "abs_league_cue_lift": abs_lift,
            "structural_prior": structural,
            "default_visible": visible,
        }
    )
    return annotated.model_copy(update={"surprise_score": surprise_score(annotated)})


def annotate_tells(tells: list[ExplorerTell], features: pl.DataFrame | None) -> list[ExplorerTell]:
    cache: dict[tuple[str, str, str, str], float] = {}
    annotated: list[ExplorerTell] = []
    for tell in tells:
        key = (tell.cue, tell.situation, tell.target, tell.unit)
        if features is None or features.is_empty():
            rate = tell.league_baseline
        elif key in cache:
            rate = cache[key]
        else:
            rate = league_cue_rate(
                features,
                cue=tell.cue,
                situation=tell.situation,
                target=tell.target,
                unit=tell.unit,
                fallback=tell.league_baseline,
            )
            cache[key] = rate
        lift = tell.shrunk_rate - rate
        structural = is_structural_prior(tell, rate)
        abs_lift = abs(lift)
        visible = (not structural) or abs_lift >= STRUCTURAL_LIFT_THRESHOLD
        row = tell.model_copy(
            update={
                "league_cue_rate": rate,
                "league_cue_lift": lift,
                "abs_league_cue_lift": abs_lift,
                "structural_prior": structural,
                "default_visible": visible,
            }
        )
        annotated.append(row.model_copy(update={"surprise_score": surprise_score(row)}))
    annotated.sort(key=lambda item: (-item.surprise_score, item.q_value, -item.n))
    return annotated


def _complement_cue(cue: str) -> str | None:
    pairs = {
        "motion_yes": "motion_no",
        "motion_no": "motion_yes",
        "formation_SHOTGUN": "formation_UNDER CENTER",
        "formation_UNDER CENTER": "formation_SHOTGUN",
    }
    if cue in pairs:
        return pairs[cue]
    if cue.startswith("player_off:"):
        return "player_on:" + cue.removeprefix("player_off:")
    if cue.startswith("player_on:"):
        return "player_off:" + cue.removeprefix("player_on:")
    return None


def select_top_league_tells(
    tells: list[ExplorerTell],
    *,
    limit: int = TOP_LEAGUE_TELL_LIMIT,
    per_team: int = TOP_LEAGUE_TELLS_PER_TEAM,
) -> list[ExplorerTell]:
    """Sharpest non-obvious tells across the league, with per-team variety."""

    ranked = sorted(
        (tell for tell in tells if tell.default_visible),
        key=lambda item: (-item.surprise_score, item.q_value, -item.n),
    )
    picked: list[ExplorerTell] = []
    team_counts: dict[str, int] = defaultdict(int)
    cue_counts: dict[tuple[str, str, str], int] = defaultdict(int)
    seen_keys: set[tuple[str, str, str, str]] = set()
    for tell in ranked:
        if team_counts[tell.team] >= per_team:
            continue
        cue_key = (tell.cue, tell.situation, tell.target)
        if cue_counts[cue_key] >= TOP_LEAGUE_TELLS_PER_CUE:
            continue
        family_key = (tell.team, tell.situation, tell.target, tell.cue)
        complement = _complement_cue(tell.cue)
        complement_key = (
            (tell.team, tell.situation, tell.target, complement) if complement else None
        )
        if family_key in seen_keys or (complement_key and complement_key in seen_keys):
            continue
        slim = tell.model_copy(update={"citations": [], "citation_count": tell.citation_count})
        picked.append(slim)
        team_counts[tell.team] += 1
        cue_counts[cue_key] += 1
        seen_keys.add(family_key)
        if len(picked) >= limit:
            break
    return picked


def league_tell_payload(tell: ExplorerTell) -> dict[str, Any]:
    payload = tell.model_dump()
    payload["team_name"] = TEAM_NAMES.get(tell.team, tell.team)
    payload["citations"] = []
    return payload
