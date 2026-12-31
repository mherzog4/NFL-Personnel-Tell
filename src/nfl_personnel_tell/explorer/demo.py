"""Build a 32-team fixture feature table for the committed explorer demo."""

from __future__ import annotations

from typing import Any

import polars as pl

from nfl_personnel_tell.explorer.teams import NFL_TEAMS

HOLLINS_ID = "00-0033555"
HOLLINS_NAME = "Mack Hollins"
OL_IDS = ["00-0035001", "00-0035002", "00-0035003", "00-0035004", "00-0035005"]
QB_ID = "00-0032222"
RB_ID = "00-0033333"
TE_ID = "00-0034444"
WR2 = "00-0036666"
WR3 = "00-0037777"
OTHER_WR = "00-0031111"

# Distinct opponent rotation so every club has a realistic slate.
OPPONENTS = {
    team: NFL_TEAMS[(idx + 7) % len(NFL_TEAMS)]
    if NFL_TEAMS[(idx + 7) % len(NFL_TEAMS)] != team
    else NFL_TEAMS[(idx + 8) % len(NFL_TEAMS)]
    for idx, team in enumerate(NFL_TEAMS)
}


def _ids(hollins_on: bool, team: str) -> list[str]:
    wr_a = HOLLINS_ID if team == "NE" and hollins_on else OTHER_WR
    if team == "NE" and not hollins_on:
        wr_a = OTHER_WR
    return [*OL_IDS, QB_ID, RB_ID, TE_ID, wr_a, WR2, WR3]


def _positions() -> list[str]:
    return ["C", "G", "G", "T", "T", "QB", "RB", "TE", "WR", "WR", "WR"]


def _names(hollins_on: bool, team: str) -> list[str]:
    wr_a = HOLLINS_NAME if team == "NE" and hollins_on else "WR1"
    return ["OL1", "OL2", "OL3", "OL4", "OL5", "QB", "RB", "TE", wr_a, "WR2", "WR3"]


def _row(
    *,
    game_id: str,
    play_id: int,
    team: str,
    opponent: str,
    week: int,
    down: int,
    ydstogo: int,
    is_pass: int,
    personnel_group: str,
    formation: str,
    motion: bool,
    hollins_on: bool,
    yardline_100: int = 55,
    score_differential: int = 0,
    qtr: int = 2,
    clock: str = "8:14",
    screen: int | None = 0,
    play_action: int | None = 0,
    rpo: int | None = 0,
    blitz: int | None = 0,
) -> dict[str, Any]:
    early = down in (1, 2)
    desc_clock = f"({clock})"
    call = "pass" if is_pass else "run"
    return {
        "game_id": game_id,
        "play_id": play_id,
        "season": 2025,
        "week": week,
        "posteam": team,
        "defteam": opponent,
        "qtr": qtr,
        "clock": clock,
        "down": down,
        "ydstogo": ydstogo,
        "yardline_100": yardline_100,
        "score_differential": score_differential,
        "desc": f"{desc_clock} {team} {call} vs {opponent} #{play_id}",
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
        "offense_player_ids": _ids(hollins_on, team),
        "offense_positions": _positions(),
        "offense_names": _names(hollins_on, team),
        "formation": formation,
        "qb_location": "S" if formation == "SHOTGUN" else "U",
        "n_offense_backfield": 1,
        "is_empty": False,
        "is_motion": motion,
        "shotgun": 1 if formation == "SHOTGUN" else 0,
        "down_bucket": "early_down" if early else ("third_down" if down == 3 else "fourth_down"),
        "distance_bucket": "short" if ydstogo <= 3 else ("medium" if ydstogo <= 6 else "long"),
        "field_zone": "red_zone" if yardline_100 <= 20 else "open",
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
        "target_screen": screen if is_pass else None,
        "target_play_action": play_action if is_pass else None,
        "target_rpo": rpo,
        "target_blitz": blitz if is_pass else None,
        "is_designed_run": not bool(is_pass),
        "is_pass_call": bool(is_pass),
        "is_scramble": False,
    }


def build_demo_features() -> pl.DataFrame:
    """Plant a Hollins-style NE tell plus representative tells for all 32 teams."""

    rows: list[dict[str, Any]] = []
    play_id = 1

    def add(count: int, **kwargs: Any) -> None:
        nonlocal play_id
        week_mod = int(kwargs.pop("week_mod", 8))
        for i in range(count):
            week = (i % week_mod) + 1
            team = kwargs["team"]
            opponent = kwargs["opponent"]
            game_id = f"2025_{week:02d}_{team}_{opponent}"
            payload = dict(kwargs)
            payload.update(game_id=game_id, play_id=play_id, week=week)
            rows.append(_row(**payload))
            play_id += 1

    for team in NFL_TEAMS:
        opponent = OPPONENTS[team]
        # Shotgun early-down pass lean.
        add(
            48,
            team=team,
            opponent=opponent,
            down=1,
            ydstogo=10,
            is_pass=1,
            personnel_group="11",
            formation="SHOTGUN",
            motion=True,
            hollins_on=True,
            play_action=0,
            screen=0,
            blitz=1 if team in {"BAL", "PIT", "MIN"} else 0,
        )
        add(
            12,
            team=team,
            opponent=opponent,
            down=2,
            ydstogo=8,
            is_pass=0,
            personnel_group="11",
            formation="SHOTGUN",
            motion=False,
            hollins_on=True,
            play_action=None,
            screen=None,
            blitz=None,
        )
        # Under-center run / play-action split.
        add(
            18,
            team=team,
            opponent=opponent,
            down=1,
            ydstogo=10,
            is_pass=0,
            personnel_group="12",
            formation="UNDER CENTER",
            motion=False,
            hollins_on=False,
            play_action=None,
            screen=None,
            blitz=None,
        )
        add(
            22,
            team=team,
            opponent=opponent,
            down=2,
            ydstogo=7,
            is_pass=1,
            personnel_group="12",
            formation="UNDER CENTER",
            motion=False,
            hollins_on=False,
            play_action=1,
            screen=0,
            rpo=0,
            blitz=0,
        )
        # 12-personnel complement so package cues have a baseline.
        add(
            20,
            team=team,
            opponent=opponent,
            down=1,
            ydstogo=10,
            is_pass=1 if team < "M" else 0,
            personnel_group="21",
            formation="SINGLEBACK",
            motion=False,
            hollins_on=False,
        )
        # Third-and-long pass lean.
        add(
            28,
            team=team,
            opponent=opponent,
            down=3,
            ydstogo=9,
            is_pass=1,
            personnel_group="11",
            formation="SHOTGUN",
            motion=True,
            hollins_on=True,
            yardline_100=48,
        )
        add(
            22,
            team=team,
            opponent=opponent,
            down=3,
            ydstogo=2,
            is_pass=0,
            personnel_group="21",
            formation="UNDER CENTER",
            motion=False,
            hollins_on=False,
        )
        add(
            20,
            team=team,
            opponent=opponent,
            down=3,
            ydstogo=5,
            is_pass=1,
            personnel_group="11",
            formation="SHOTGUN",
            motion=True,
            hollins_on=True,
        )
        # Red-zone 12 personnel run lean.
        add(
            24,
            team=team,
            opponent=opponent,
            down=1,
            ydstogo=6,
            is_pass=0,
            personnel_group="12",
            formation="UNDER CENTER",
            motion=False,
            hollins_on=False,
            yardline_100=12,
            qtr=3,
        )
        add(
            22,
            team=team,
            opponent=opponent,
            down=2,
            ydstogo=3,
            is_pass=1,
            personnel_group="11",
            formation="SHOTGUN",
            motion=True,
            hollins_on=True,
            yardline_100=8,
            qtr=3,
        )
        add(
            24,
            team=team,
            opponent=opponent,
            down=1,
            ydstogo=2,
            is_pass=0,
            personnel_group="13",
            formation="JUMBO",
            motion=False,
            hollins_on=False,
            yardline_100=4,
            qtr=4,
        )
        # Screen lean from 11 personnel / shotgun.
        add(
            22,
            team=team,
            opponent=opponent,
            down=2,
            ydstogo=8,
            is_pass=1,
            personnel_group="11",
            formation="SHOTGUN",
            motion=True,
            hollins_on=True,
            screen=1,
            play_action=0,
            rpo=0,
        )
        add(
            18,
            team=team,
            opponent=opponent,
            down=1,
            ydstogo=10,
            is_pass=1,
            personnel_group="12",
            formation="UNDER CENTER",
            motion=False,
            hollins_on=False,
            screen=0,
            play_action=1,
            rpo=0,
        )
        # RPO lean from pistol / 11 personnel.
        add(
            20,
            team=team,
            opponent=opponent,
            down=1,
            ydstogo=10,
            is_pass=0,
            personnel_group="11",
            formation="PISTOL",
            motion=False,
            hollins_on=True,
            rpo=1,
            screen=None,
            play_action=None,
        )
        add(
            16,
            team=team,
            opponent=opponent,
            down=2,
            ydstogo=6,
            is_pass=1,
            personnel_group="12",
            formation="UNDER CENTER",
            motion=False,
            hollins_on=False,
            rpo=0,
            screen=0,
            play_action=1,
        )
        # Defense: opponent dropbacks against this club, with a shotgun blitz lean.
        add(
            28,
            team=opponent,
            opponent=team,
            down=2,
            ydstogo=8,
            is_pass=1,
            personnel_group="11",
            formation="SHOTGUN",
            motion=True,
            hollins_on=False,
            blitz=1,
            screen=0,
            play_action=0,
        )
        add(
            22,
            team=opponent,
            opponent=team,
            down=1,
            ydstogo=10,
            is_pass=1,
            personnel_group="12",
            formation="UNDER CENTER",
            motion=False,
            hollins_on=False,
            blitz=0,
            screen=0,
            play_action=1,
        )

    # Mack Hollins OFF: 54/56 early-down 11-personnel passes for New England.
    opponent = "BUF"
    for i in range(56):
        week = (i % 7) + 1
        is_pass = 1 if i < 54 else 0
        rows.append(
            _row(
                game_id=f"2025_{week:02d}_NE_{opponent}",
                play_id=play_id,
                team="NE",
                opponent=opponent,
                week=week,
                down=1 if i % 2 == 0 else 2,
                ydstogo=10,
                is_pass=is_pass,
                personnel_group="11",
                formation="SHOTGUN",
                motion=False,
                hollins_on=False,
                clock="11:02" if i % 2 == 0 else "6:41",
            )
        )
        play_id += 1

    # Hollins ON complement at a more typical pass rate.
    for i in range(80):
        week = (i % 8) + 1
        rows.append(
            _row(
                game_id=f"2025_{week:02d}_NE_{opponent}",
                play_id=play_id,
                team="NE",
                opponent=opponent,
                week=week,
                down=1 if i % 2 == 0 else 2,
                ydstogo=8,
                is_pass=1 if i < 44 else 0,
                personnel_group="11",
                formation="SHOTGUN",
                motion=True,
                hollins_on=True,
            )
        )
        play_id += 1

    return pl.DataFrame(rows)
