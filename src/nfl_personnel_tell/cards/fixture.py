"""Compact offline fixture with a validated Hollins-style tell."""

from __future__ import annotations

from typing import Any

import polars as pl

HOLLINS_ID = "00-0033555"
HOLLINS_NAME = "Mack Hollins"
OL_IDS = ["00-0035001", "00-0035002", "00-0035003", "00-0035004", "00-0035005"]
QB_ID = "00-0032222"
RB_ID = "00-0033333"
TE_ID = "00-0034444"
WR2 = "00-0036666"
WR3 = "00-0037777"
OTHER_WR = "00-0031111"


def _ids(hollins_on: bool) -> list[str]:
    wr_a = HOLLINS_ID if hollins_on else OTHER_WR
    return [*OL_IDS, QB_ID, RB_ID, TE_ID, wr_a, WR2, WR3]


def _names(hollins_on: bool) -> list[str]:
    wr_a = HOLLINS_NAME if hollins_on else "WR1"
    return ["OL1", "OL2", "OL3", "OL4", "OL5", "QB", "RB", "TE", wr_a, "WR2", "WR3"]


def _row(
    *,
    game_id: str,
    play_id: int,
    team: str,
    opponent: str,
    week: int,
    down: int,
    is_pass: int,
    hollins_on: bool,
    personnel_group: str = "11",
) -> dict[str, Any]:
    early = down in (1, 2)
    return {
        "game_id": game_id,
        "play_id": play_id,
        "season": 2025,
        "week": week,
        "posteam": team,
        "defteam": opponent,
        "qtr": 2,
        "clock": "8:14",
        "down": down,
        "ydstogo": 10,
        "yardline_100": 55,
        "score_differential": 0,
        "desc": f"{team} {'pass' if is_pass else 'run'} play {play_id}",
        "personnel_group": personnel_group,
        "personnel_detail": personnel_group,
        "n_rb": int(personnel_group[0]),
        "n_te": int(personnel_group[1]),
        "n_wr": 3,
        "n_ol": 5,
        "valid_11": True,
        "lineup_known": True,
        "offense_player_ids": _ids(hollins_on) if team == "NE" else _ids(False),
        "offense_positions": ["C", "G", "G", "T", "T", "QB", "RB", "TE", "WR", "WR", "WR"],
        "offense_names": _names(hollins_on) if team == "NE" else _names(False),
        "formation": "SHOTGUN",
        "qb_location": "S",
        "n_offense_backfield": 1,
        "is_empty": False,
        "is_motion": False,
        "shotgun": 1,
        "down_bucket": "early_down" if early else "third_down",
        "distance_bucket": "long",
        "field_zone": "open",
        "score_state": "tied",
        "is_early_down": early,
        "is_third_down": down == 3,
        "is_third_short": False,
        "is_third_medium": False,
        "is_third_long": down == 3,
        "is_red_zone": False,
        "is_goal_to_go": False,
        "is_backed_up": False,
        "is_one_score": True,
        "is_two_minute": False,
        "is_neutral": True,
        "target_pass": is_pass,
        "target_screen": 0 if is_pass else None,
        "target_play_action": 0 if is_pass else None,
        "target_rpo": 0,
        "target_blitz": 0 if is_pass else None,
        "is_designed_run": not bool(is_pass),
        "is_pass_call": bool(is_pass),
        "is_scramble": False,
    }


def build_offline_features() -> pl.DataFrame:
    """Plant a 54-for-56 Hollins-off tell plus league filler."""

    rows: list[dict[str, Any]] = []
    play_id = 1
    game_cycle = 0
    for count, is_pass in ((54, 1), (2, 0)):
        for _ in range(count):
            week = (game_cycle % 7) + 1
            rows.append(
                _row(
                    game_id=f"2025_{week:02d}_NE_BUF",
                    play_id=play_id,
                    team="NE",
                    opponent="BUF",
                    week=week,
                    down=1 if play_id % 2 else 2,
                    is_pass=is_pass,
                    hollins_on=False,
                )
            )
            play_id += 1
            game_cycle += 1

    for i in range(80):
        week = (i % 8) + 1
        rows.append(
            _row(
                game_id=f"2025_{week:02d}_NE_BUF",
                play_id=play_id,
                team="NE",
                opponent="BUF",
                week=week,
                down=1 if i % 2 == 0 else 2,
                is_pass=1 if i < 44 else 0,
                hollins_on=True,
            )
        )
        play_id += 1

    for i in range(40):
        week = (i % 8) + 1
        rows.append(
            _row(
                game_id=f"2025_{week:02d}_NE_BUF",
                play_id=play_id,
                team="NE",
                opponent="BUF",
                week=week,
                down=1,
                is_pass=1 if i < 18 else 0,
                hollins_on=False,
                personnel_group="12",
            )
        )
        play_id += 1

    for team, opp in (("KC", "LV"), ("BUF", "MIA")):
        for i in range(60):
            week = (i % 6) + 1
            rows.append(
                _row(
                    game_id=f"2025_{week:02d}_{team}_{opp}",
                    play_id=play_id,
                    team=team,
                    opponent=opp,
                    week=week,
                    down=1 if i % 2 == 0 else 2,
                    is_pass=1 if i < 33 else 0,
                    hollins_on=False,
                    personnel_group="11" if i < 40 else "12",
                )
            )
            play_id += 1
    return pl.DataFrame(rows)
