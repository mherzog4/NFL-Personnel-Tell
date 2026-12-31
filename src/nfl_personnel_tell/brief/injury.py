"""Flag player-dependent tells when public weekly roster status supports it."""

from __future__ import annotations

import polars as pl

from nfl_personnel_tell.models import Tell

UNAVAILABLE_STATUS = {
    "RES",
    "INA",
    "CUT",
    "RET",
    "EXE",
    "NFI",
    "PUP",
    "SUS",
    "NON",
    "RSR",
    "RSN",
}
UNAVAILABLE_ABBR = {
    "OUT",
    "IR",
    "PUP",
    "NFI",
    "SUS",
    "DNR",
    "COVID",
}


def parse_player_cue(cue: str) -> tuple[str, str] | None:
    if not (cue.startswith("player_off:") or cue.startswith("player_on:")):
        return None
    _side, rest = cue.split(":", 1)
    player_part, _, _pkg = rest.partition("|")
    player_id, _, name = player_part.partition(":")
    if not player_id:
        return None
    return player_id, (name.strip() or player_id)


def _latest_roster_row(
    rosters: pl.DataFrame,
    *,
    player_id: str,
    team: str,
    season: int,
    week: int,
) -> dict[str, object] | None:
    if rosters.is_empty() or "gsis_id" not in rosters.columns:
        return None
    frame = rosters.filter(pl.col("gsis_id") == player_id)
    if "season" in frame.columns:
        frame = frame.filter(pl.col("season") == season)
    if "team" in frame.columns:
        frame = frame.filter(pl.col("team") == team)
    if "week" in frame.columns:
        eligible = frame.filter(pl.col("week") <= week)
        frame = eligible if not eligible.is_empty() else frame
        frame = frame.sort("week", descending=True)
    if frame.is_empty():
        return None
    return frame.row(0, named=True)


def injury_flag_for_tell(
    tell: Tell,
    rosters: pl.DataFrame | None,
    *,
    season: int,
    week: int,
) -> str | None:
    """Return a public-data availability flag, or None when unsupported."""

    parsed = parse_player_cue(tell.cue)
    if parsed is None or rosters is None or rosters.is_empty():
        return None
    player_id, name = parsed
    row = _latest_roster_row(
        rosters,
        player_id=player_id,
        team=tell.team,
        season=season,
        week=week,
    )
    if row is None:
        return None
    status = str(row.get("status") or "").upper()
    abbr = str(row.get("status_description_abbr") or row.get("status_short") or "").upper()
    roster_week = row.get("week")
    unavailable = status in UNAVAILABLE_STATUS or abbr in UNAVAILABLE_ABBR
    if not unavailable:
        return None
    label = abbr or status
    week_bit = f" as of week {int(roster_week)}" if roster_week is not None else ""
    return f"{name} listed {label}{week_bit} on the public weekly roster"
