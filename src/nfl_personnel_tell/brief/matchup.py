"""Resolve a weekly opponent from nflverse schedules."""

from __future__ import annotations

import polars as pl


class MatchupError(ValueError):
    """Raised when a team/week matchup cannot be resolved."""


def _team_columns(frame: pl.DataFrame) -> tuple[str, str]:
    home = "home_team" if "home_team" in frame.columns else None
    away = "away_team" if "away_team" in frame.columns else None
    if home and away:
        return home, away
    raise MatchupError("schedules table is missing home_team/away_team")


def resolve_opponent(
    schedules: pl.DataFrame,
    *,
    team: str,
    season: int,
    week: int,
) -> str:
    """Return the opponent abbreviation for team/season/week."""

    if schedules.is_empty():
        raise MatchupError("schedules table is empty")
    team = team.upper()
    frame = schedules
    if "season" in frame.columns:
        frame = frame.filter(pl.col("season") == season)
    if "week" in frame.columns:
        frame = frame.filter(pl.col("week") == week)
    if frame.is_empty():
        raise MatchupError(f"No scheduled games for season {season} week {week}")

    home_col, away_col = _team_columns(frame)
    matches = frame.filter((pl.col(home_col) == team) | (pl.col(away_col) == team))
    if matches.is_empty():
        raise MatchupError(f"{team} has no scheduled game in {season} week {week} (bye or unknown)")
    row = matches.row(0, named=True)
    home = str(row[home_col]).upper()
    away = str(row[away_col]).upper()
    opponent = away if home == team else home
    if not opponent or opponent == team:
        raise MatchupError(f"Could not resolve opponent for {team} in {season} week {week}")
    return opponent
