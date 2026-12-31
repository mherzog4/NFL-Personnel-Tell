"""Deterministic offline nflverse fixtures for weekly refresh tests."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

import polars as pl

SEASON = 2024
TEAMS = ("NE", "BUF", "KC", "LV")
PLAYERS = "ol1;ol2;ol3;ol4;ol5;qb;rb;te;wr1;wr2;wr3"
POSITIONS = "C;G;G;T;T;QB;RB;TE;WR;WR;WR"
NAMES = "OL1;OL2;OL3;OL4;OL5;QB;RB;TE;WR1;WR2;WR3"


def _game_id(week: int, away: str, home: str) -> str:
    return f"{SEASON}_{week:02d}_{away}_{home}"


DEFAULT_WEEKS = {
    1: (("NE", "BUF"), ("KC", "LV")),
    2: (("BUF", "NE"), ("LV", "KC")),
    3: (("NE", "KC"), ("BUF", "LV")),
    4: (("NE", "BUF"), ("KC", "LV")),
}


class FixtureStore:
    """Mutable in-memory nflverse tables used by injected fetchers."""

    def __init__(
        self,
        *,
        completed_weeks: tuple[int, ...] = (1, 2, 3),
        upcoming_week: int | None = 4,
        participation_weeks: tuple[int, ...] | None = None,
        ftn_weeks: tuple[int, ...] | None = None,
        slate: dict[int, tuple[tuple[str, str], ...]] | None = None,
        postponed: set[str] | None = None,
        pbp_salt: str = "v1",
    ) -> None:
        self.completed_weeks = completed_weeks
        self.upcoming_week = upcoming_week
        self.participation_weeks = (
            completed_weeks if participation_weeks is None else participation_weeks
        )
        self.ftn_weeks = completed_weeks if ftn_weeks is None else ftn_weeks
        self.slate = slate or DEFAULT_WEEKS
        self.postponed = postponed or set()
        self.pbp_salt = pbp_salt
        self.fetch_counts: dict[str, int] = {}

    def fetchers(self) -> dict[str, Any]:
        return {
            "pbp": self._fetch("pbp", self.pbp),
            "participation": self._fetch("participation", self.participation),
            "ftn_charting": self._fetch("ftn_charting", self.ftn_charting),
            "players": self._fetch("players", self.players),
            "rosters_weekly": self._fetch("rosters_weekly", self.rosters_weekly),
            "schedules": self._fetch("schedules", self.schedules),
            "snap_counts": self._fetch("snap_counts", self.snap_counts),
        }

    def _fetch(self, name: str, builder):
        def _inner(_seasons: object) -> pl.DataFrame:
            self.fetch_counts[name] = self.fetch_counts.get(name, 0) + 1
            return builder()

        return _inner

    def schedules(self) -> pl.DataFrame:
        rows: list[dict[str, object]] = []
        weeks = set(self.slate)
        for week in sorted(weeks):
            for away, home in self.slate[week]:
                game_id = _game_id(week, away, home)
                completed = week in self.completed_weeks and game_id not in self.postponed
                rows.append(
                    {
                        "game_id": game_id,
                        "season": SEASON,
                        "week": week,
                        "game_type": "REG",
                        "home_team": home,
                        "away_team": away,
                        "home_score": 24 if completed else None,
                        "away_score": 17 if completed else None,
                        "gameday": f"{SEASON}-09-{week + 7:02d}",
                        "weekday": "Postponed" if game_id in self.postponed else "Sunday",
                        "game_status": "postponed"
                        if game_id in self.postponed
                        else "final"
                        if completed
                        else "scheduled",
                    }
                )
        return pl.DataFrame(rows)

    def _completed_games(self) -> list[tuple[int, str, str, str]]:
        games: list[tuple[int, str, str, str]] = []
        for week in self.completed_weeks:
            for away, home in self.slate.get(week, ()):
                game_id = _game_id(week, away, home)
                if game_id in self.postponed:
                    continue
                games.append((week, game_id, away, home))
        return games

    def pbp(self) -> pl.DataFrame:
        rows: list[dict[str, object]] = []
        play_id = 1
        for week, game_id, away, home in self._completed_games():
            for offense, defense in ((away, home), (home, away)):
                for snap in range(12):
                    is_pass = snap < 8 if offense in {"NE", "KC"} else snap < 5
                    rows.append(
                        {
                            "game_id": game_id,
                            "play_id": play_id,
                            "season": SEASON,
                            "week": week,
                            "posteam": offense,
                            "defteam": defense,
                            "qtr": 1 if snap < 6 else 2,
                            "down": 1 if snap % 2 == 0 else 2,
                            "ydstogo": 10,
                            "yardline_100": 60,
                            "goal_to_go": 0,
                            "score_differential": 0,
                            "half_seconds_remaining": 1500,
                            "play_type": "pass" if is_pass else "run",
                            "special": 0,
                            "qb_kneel": 0,
                            "qb_spike": 0,
                            "qb_dropback": 1 if is_pass else 0,
                            "qb_scramble": 0,
                            "rush": 0 if is_pass else 1,
                            "shotgun": 1,
                            "desc": f"{offense} {self.pbp_salt} play {play_id}",
                            "two_point_attempt": 0,
                            "aborted_play": 0,
                            "play_deleted": 0,
                        }
                    )
                    play_id += 1
        return pl.DataFrame(rows)

    def participation(self) -> pl.DataFrame:
        rows: list[dict[str, object]] = []
        pbp = self.pbp()
        allowed = set(self.participation_weeks)
        for row in pbp.iter_rows(named=True):
            if int(row["week"]) not in allowed:
                continue
            rows.append(
                {
                    "nflverse_game_id": row["game_id"],
                    "play_id": row["play_id"],
                    "season": SEASON,
                    "week": row["week"],
                    "n_offense": 11,
                    "offense_players": PLAYERS,
                    "offense_positions": POSITIONS,
                    "offense_names": NAMES,
                    "offense_personnel": "1 RB, 1 TE, 3 WR",
                    "offense_formation": "SHOTGUN",
                    "n_offense_backfield": 1,
                    "qb_location": "S",
                }
            )
        return pl.DataFrame(rows) if rows else pl.DataFrame()

    def ftn_charting(self) -> pl.DataFrame:
        rows: list[dict[str, object]] = []
        pbp = self.pbp()
        allowed = set(self.ftn_weeks)
        for row in pbp.iter_rows(named=True):
            if int(row["week"]) not in allowed:
                continue
            rows.append(
                {
                    "nflverse_game_id": row["game_id"],
                    "nflverse_play_id": row["play_id"],
                    "season": SEASON,
                    "week": row["week"],
                    "is_motion": bool(row["play_id"] % 2 == 0),
                    "is_play_action": False,
                    "is_screen_pass": False,
                    "is_rpo": False,
                    "n_blitzers": 0,
                }
            )
        return pl.DataFrame(rows) if rows else pl.DataFrame()

    def players(self) -> pl.DataFrame:
        return pl.DataFrame(
            {
                "gsis_id": ["wr1"],
                "full_name": ["WR1"],
                "position": ["WR"],
            }
        )

    def rosters_weekly(self) -> pl.DataFrame:
        rows: list[dict[str, object]] = []
        ids = PLAYERS.split(";")
        positions = POSITIONS.split(";")
        names = NAMES.split(";")
        for week in self.completed_weeks:
            for team in TEAMS:
                for player_id, position, name in zip(ids, positions, names, strict=True):
                    rows.append(
                        {
                            "season": SEASON,
                            "week": week,
                            "team": team,
                            "gsis_id": f"{team}-{player_id}",
                            "position": position,
                            "full_name": name,
                        }
                    )
        return pl.DataFrame(rows)

    def snap_counts(self) -> pl.DataFrame:
        return pl.DataFrame(
            {
                "game_id": [_game_id(1, "NE", "BUF")],
                "season": [SEASON],
                "week": [1],
                "player": ["WR1"],
            }
        )

    def clone(self) -> FixtureStore:
        return deepcopy(self)
