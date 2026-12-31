"""Season calendar: completed games, upcoming slate, byes, playoffs, offseason."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime

import polars as pl

from nfl_personnel_tell.refresh.clock import now_et
from nfl_personnel_tell.scanner.scan import NFL_TEAMS

PLAYOFF_GAME_TYPES = {"WC", "DIV", "CON", "SB", "POST"}


@dataclass(frozen=True)
class Matchup:
    game_id: str
    season: int
    week: int
    home_team: str
    away_team: str
    game_type: str
    completed: bool
    postponed: bool


@dataclass
class SeasonCalendar:
    season: int
    latest_completed_week: int | None
    upcoming_week: int | None
    completed_game_ids: list[str]
    upcoming_games: list[Matchup]
    bye_teams: list[str]
    postponed_game_ids: list[str]
    offseason: bool
    playoffs: bool
    notes: list[str] = field(default_factory=list)

    @property
    def data_through_week(self) -> int | None:
        return self.latest_completed_week


def current_nfl_season(today: date | datetime | None = None) -> int:
    """Return the NFL season year for a calendar date in Eastern Time."""

    stamp = now_et(today if isinstance(today, datetime) else None)
    day = today if isinstance(today, date) and not isinstance(today, datetime) else stamp.date()
    if day.month <= 2:
        return day.year - 1
    return day.year


def _as_int(value: object) -> int | None:
    if value is None:
        return None
    try:
        if isinstance(value, float) and value != value:
            return None
        return int(value)
    except (TypeError, ValueError):
        return None


def _as_str(value: object) -> str:
    return "" if value is None else str(value).strip()


def _score_present(value: object) -> bool:
    if value is None:
        return False
    return not (isinstance(value, float) and value != value)


def _is_postponed(row: dict[str, object], *, completed: bool) -> bool:
    if completed:
        return False
    status = _as_str(row.get("game_status") or row.get("status") or row.get("result")).lower()
    if "postpon" in status or status in {"ppd", "delayed"}:
        return True
    weekday = _as_str(row.get("weekday")).lower()
    return weekday in {"tbd", "postponed"}


def _game_type(row: dict[str, object]) -> str:
    raw = _as_str(row.get("game_type") or row.get("season_type") or "REG").upper()
    return raw or "REG"


def parse_matchups(schedules: pl.DataFrame, *, season: int) -> list[Matchup]:
    if schedules.is_empty():
        return []
    frame = schedules
    if "season" in frame.columns:
        frame = frame.filter(pl.col("season") == season)
    games: list[Matchup] = []
    for row in frame.iter_rows(named=True):
        week = _as_int(row.get("week"))
        home = _as_str(row.get("home_team")).upper()
        away = _as_str(row.get("away_team")).upper()
        if week is None or not home or not away:
            continue
        game_id = _as_str(row.get("game_id")) or f"{season}_{week:02d}_{away}_{home}"
        completed = _score_present(row.get("home_score")) and _score_present(row.get("away_score"))
        games.append(
            Matchup(
                game_id=game_id,
                season=season,
                week=week,
                home_team=home,
                away_team=away,
                game_type=_game_type(row),
                completed=completed,
                postponed=_is_postponed(row, completed=completed),
            )
        )
    games.sort(key=lambda item: (item.week, item.game_id))
    return games


def build_calendar(
    schedules: pl.DataFrame,
    *,
    season: int,
    upcoming_week: int | None = None,
) -> SeasonCalendar:
    games = parse_matchups(schedules, season=season)
    notes: list[str] = []
    if not games:
        return SeasonCalendar(
            season=season,
            latest_completed_week=None,
            upcoming_week=None,
            completed_game_ids=[],
            upcoming_games=[],
            bye_teams=list(NFL_TEAMS),
            postponed_game_ids=[],
            offseason=True,
            playoffs=False,
            notes=["No scheduled games found for this season."],
        )

    completed = [game for game in games if game.completed]
    remaining = [game for game in games if not game.completed]
    postponed = [game.game_id for game in remaining if game.postponed]
    latest_completed_week = max((game.week for game in completed), default=None)
    inferred_upcoming = min((game.week for game in remaining), default=None)
    slate_week = upcoming_week if upcoming_week is not None else inferred_upcoming
    if upcoming_week is not None:
        slate_games = [game for game in games if game.week == upcoming_week]
        if slate_games and all(game.completed for game in slate_games):
            # Historical slate: scan only games completed before the previewed week.
            completed = [game for game in completed if game.week < upcoming_week]
            latest_completed_week = max((game.week for game in completed), default=None)
            notes.append(
                f"Historical week {upcoming_week}: data through week "
                f"{latest_completed_week if latest_completed_week is not None else 0}."
            )
    upcoming_games = [
        game
        for game in games
        if slate_week is not None and game.week == slate_week and not game.completed
    ]
    if slate_week is not None and not upcoming_games:
        # Manual --week may point at a slate whose games are already listed.
        upcoming_games = [game for game in games if game.week == slate_week]

    playing = {game.home_team for game in upcoming_games} | {
        game.away_team for game in upcoming_games
    }
    offseason = not remaining and upcoming_week is None
    if offseason:
        slate_week = None
        upcoming_games = []
        bye_teams = list(NFL_TEAMS)
        notes.append("Offseason: no remaining unplayed games on the schedule.")
    else:
        bye_teams = [team for team in NFL_TEAMS if team not in playing]
        if slate_week is not None and not upcoming_games:
            notes.append(f"No scheduled games for week {slate_week}.")
        elif bye_teams:
            notes.append(f"Week {slate_week} byes: " + ", ".join(bye_teams))

    playoffs = any(
        game.game_type in PLAYOFF_GAME_TYPES or game.week >= 19
        for game in (upcoming_games or games)
    )
    if postponed:
        notes.append("Postponed or unplayed games remain: " + ", ".join(postponed))
    if playoffs and not offseason:
        notes.append("Playoff slate detected.")

    return SeasonCalendar(
        season=season,
        latest_completed_week=latest_completed_week,
        upcoming_week=slate_week,
        completed_game_ids=sorted(game.game_id for game in completed),
        upcoming_games=upcoming_games,
        bye_teams=bye_teams,
        postponed_game_ids=postponed,
        offseason=offseason,
        playoffs=playoffs,
        notes=notes,
    )
