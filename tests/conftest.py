"""Synthetic, offline fixtures for the tell detector."""

from __future__ import annotations

from typing import Any

import polars as pl
import pytest

HOLLINS_ID = "00-0035640"
HOLLINS_NAME = "Mack Hollins"
OTHER_WR = "00-0031111"
QB_ID = "00-0032222"
RB_ID = "00-0033333"
TE_ID = "00-0034444"
OL_IDS = ["00-0035001", "00-0035002", "00-0035003", "00-0035004", "00-0035005"]
WR2 = "00-0036666"
WR3 = "00-0037777"


def _ids(hollins_on: bool) -> list[str]:
    wr_a = HOLLINS_ID if hollins_on else OTHER_WR
    return [*OL_IDS, QB_ID, RB_ID, TE_ID, wr_a, WR2, WR3]


def _positions() -> list[str]:
    return ["C", "G", "G", "T", "T", "QB", "RB", "TE", "WR", "WR", "WR"]


def _names(hollins_on: bool) -> list[str]:
    wr_a = HOLLINS_NAME if hollins_on else " practice WR"
    return [
        "OL1",
        "OL2",
        "OL3",
        "OL4",
        "OL5",
        "QB",
        "RB",
        "TE",
        wr_a,
        "WR2",
        "WR3",
    ]


def make_feature_row(
    *,
    game_id: str,
    play_id: int,
    team: str,
    opponent: str,
    week: int,
    down: int,
    ydstogo: int,
    is_pass: int,
    hollins_on: bool,
    personnel_group: str = "11",
    formation: str = "SHOTGUN",
    motion: bool | None = False,
    yardline_100: int = 55,
    score_differential: int = 0,
    qtr: int = 2,
    desc: str | None = None,
) -> dict[str, Any]:
    early = down in (1, 2)
    return {
        "game_id": game_id,
        "play_id": play_id,
        "season": 2023,
        "week": week,
        "posteam": team,
        "defteam": opponent,
        "qtr": qtr,
        "clock": "12:00",
        "down": down,
        "ydstogo": ydstogo,
        "yardline_100": yardline_100,
        "score_differential": score_differential,
        "desc": desc or f"{team} {'pass' if is_pass else 'run'} play {play_id}",
        "personnel_group": personnel_group,
        "personnel_detail": personnel_group,
        "n_rb": int(personnel_group[0]) if personnel_group[0].isdigit() else 1,
        "n_te": int(personnel_group[1])
        if len(personnel_group) > 1 and personnel_group[1].isdigit()
        else 1,
        "n_wr": 3,
        "n_ol": 5,
        "valid_11": True,
        "lineup_known": True,
        "offense_player_ids": _ids(hollins_on) if team == "NE" else _ids(False),
        "offense_positions": _positions(),
        "offense_names": _names(hollins_on) if team == "NE" else _names(False),
        "formation": formation,
        "qb_location": "S" if formation == "SHOTGUN" else "U",
        "n_offense_backfield": 1,
        "is_empty": False,
        "is_motion": motion,
        "shotgun": 1 if formation == "SHOTGUN" else 0,
        "down_bucket": "early_down" if early else ("third_down" if down == 3 else "fourth_down"),
        "distance_bucket": "short" if ydstogo <= 3 else ("medium" if ydstogo <= 6 else "long"),
        "field_zone": "open",
        "score_state": "tied"
        if score_differential == 0
        else ("leading" if score_differential > 0 else "trailing"),
        "is_early_down": early,
        "is_third_down": down == 3,
        "is_third_short": down == 3 and ydstogo <= 3,
        "is_third_medium": down == 3 and 4 <= ydstogo <= 6,
        "is_third_long": down == 3 and ydstogo >= 7,
        "is_red_zone": yardline_100 <= 20,
        "is_goal_to_go": False,
        "is_backed_up": yardline_100 >= 90,
        "is_one_score": abs(score_differential) <= 8,
        "is_two_minute": False,
        "is_neutral": qtr <= 3 and abs(score_differential) <= 8,
        "target_pass": is_pass,
        "target_screen": 0 if is_pass else None,
        "target_play_action": 0 if is_pass else None,
        "target_rpo": 0,
        "target_blitz": 0 if is_pass else None,
        "is_designed_run": not bool(is_pass),
        "is_pass_call": bool(is_pass),
        "is_scramble": False,
    }


def build_hollins_features() -> pl.DataFrame:
    """Plant a 54-for-56 Hollins-off tell and a 6-for-7 fluke."""

    rows: list[dict[str, Any]] = []
    play_id = 1

    # Hollins OFF: 56 early-down 11-personnel snaps, 54 passes, 7 games.
    off_plan = [(54, 1), (2, 0)]
    game_cycle = 0
    for count, is_pass in off_plan:
        for _ in range(count):
            week = (game_cycle % 7) + 1
            game_id = f"2023_{week:02d}_NE_BUF"
            rows.append(
                make_feature_row(
                    game_id=game_id,
                    play_id=play_id,
                    team="NE",
                    opponent="BUF",
                    week=week,
                    down=1 if play_id % 2 else 2,
                    ydstogo=10,
                    is_pass=is_pass,
                    hollins_on=False,
                    desc=f"NE early-down 11 without Hollins #{play_id}",
                )
            )
            play_id += 1
            game_cycle += 1

    # Hollins ON: 80 early-down 11-personnel snaps at a 55% pass rate.
    for i in range(80):
        week = (i % 8) + 1
        game_id = f"2023_{week:02d}_NE_BUF"
        rows.append(
            make_feature_row(
                game_id=game_id,
                play_id=play_id,
                team="NE",
                opponent="BUF",
                week=week,
                down=1 if i % 2 == 0 else 2,
                ydstogo=8,
                is_pass=1 if i < 44 else 0,
                hollins_on=True,
                desc=f"NE early-down 11 with Hollins #{play_id}",
            )
        )
        play_id += 1

    # NE 12 personnel filler so personnel cues have complements.
    for i in range(40):
        week = (i % 8) + 1
        rows.append(
            make_feature_row(
                game_id=f"2023_{week:02d}_NE_BUF",
                play_id=play_id,
                team="NE",
                opponent="BUF",
                week=week,
                down=1,
                ydstogo=10,
                is_pass=1 if i < 18 else 0,
                hollins_on=False,
                personnel_group="12",
                formation="UNDER CENTER",
            )
        )
        play_id += 1

    # Small-sample fluke: 6-for-7 JUMBO early-down passes.
    for i in range(7):
        rows.append(
            make_feature_row(
                game_id="2023_01_NE_BUF",
                play_id=play_id,
                team="NE",
                opponent="BUF",
                week=1,
                down=1,
                ydstogo=10,
                is_pass=1 if i < 6 else 0,
                hollins_on=False,
                personnel_group="22",
                formation="JUMBO",
                desc=f"NE jumbo fluke #{play_id}",
            )
        )
        play_id += 1

    # League filler: two other teams around a 55% early-down pass rate.
    for team, opp in (("KC", "LV"), ("BUF", "MIA")):
        for i in range(60):
            week = (i % 6) + 1
            rows.append(
                make_feature_row(
                    game_id=f"2023_{week:02d}_{team}_{opp}",
                    play_id=play_id,
                    team=team,
                    opponent=opp,
                    week=week,
                    down=1 if i % 2 == 0 else 2,
                    ydstogo=10,
                    is_pass=1 if i < 33 else 0,
                    hollins_on=False,
                    personnel_group="11" if i < 40 else "12",
                )
            )
            play_id += 1

    return pl.DataFrame(rows)


@pytest.fixture
def hollins_features() -> pl.DataFrame:
    return build_hollins_features()
