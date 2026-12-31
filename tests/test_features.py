"""Personnel parsing, situations, targets, and leakage checks."""

from __future__ import annotations

import polars as pl

from nfl_personnel_tell.features.builder import POST_SNAP_LEAK_COLUMNS, build_feature_table
from nfl_personnel_tell.features.personnel import parse_offense_personnel
from nfl_personnel_tell.features.situations import (
    add_situation_columns,
    distance_bucket,
    field_zone,
)


def test_parse_standard_and_nonstandard_personnel() -> None:
    eleven = parse_offense_personnel(
        offense_positions="C;G;G;T;T;QB;RB;TE;WR;WR;WR",
        n_offense=11,
    )
    assert eleven.group == "11"
    assert eleven.valid_11

    twelve = parse_offense_personnel("1 RB, 2 TE, 2 WR, 1 QB, 2 G, 1 C, 2 T", n_offense=11)
    assert twelve.group == "12"

    jumbo = parse_offense_personnel(
        offense_positions="C;G;G;T;T;T;QB;RB;TE;TE;WR",
        n_offense=11,
    )
    assert jumbo.extra_ol
    assert jumbo.detail.endswith("+OL6")

    fb = parse_offense_personnel(
        offense_positions="C;G;G;T;T;QB;RB;FB;TE;WR;WR",
        n_offense=11,
    )
    assert fb.group == "21"


def test_situation_boundaries() -> None:
    assert distance_bucket(3) == "short"
    assert distance_bucket(4) == "medium"
    assert distance_bucket(6) == "medium"
    assert distance_bucket(7) == "long"
    assert field_zone(95, 10, 0) == "backed_up"
    assert field_zone(50, 10, 0) == "midfield"
    assert field_zone(15, 10, 0) == "red_zone"
    assert field_zone(8, 8, 1) == "goal_to_go"

    frame = pl.DataFrame(
        {
            "down": [1, 3, 3, 2],
            "ydstogo": [10, 2, 8, 5],
            "yardline_100": [92, 18, 45, 50],
            "goal_to_go": [0, 0, 0, 0],
            "score_differential": [0, 3, -10, 7],
            "qtr": [1, 2, 4, 3],
            "half_seconds_remaining": [800, 90, 400, 500],
        }
    )
    out = add_situation_columns(frame)
    assert out["is_early_down"].to_list() == [True, False, False, True]
    assert out["is_third_short"].to_list()[1] is True
    assert out["is_third_long"].to_list()[2] is True
    assert out["is_backed_up"].to_list()[0] is True
    assert out["is_red_zone"].to_list()[1] is True
    assert out["is_two_minute"].to_list()[1] is True
    assert out["is_neutral"].to_list()[0] is True
    assert out["is_neutral"].to_list()[2] is False


def _joined_row(**overrides: object) -> dict[str, object]:
    row: dict[str, object] = {
        "game_id": "2023_01_NE_BUF",
        "play_id": 101,
        "season": 2023,
        "week": 1,
        "posteam": "NE",
        "defteam": "BUF",
        "qtr": 1,
        "down": 1,
        "ydstogo": 10,
        "yardline_100": 65,
        "goal_to_go": 0,
        "score_differential": 0,
        "half_seconds_remaining": 1600,
        "play_type": "pass",
        "special": 0,
        "qb_kneel": 0,
        "qb_spike": 0,
        "qb_dropback": 1,
        "qb_scramble": 0,
        "rush": 0,
        "shotgun": 1,
        "desc": "pass play",
        "n_offense": 11,
        "offense_players": "a;b;c;d;e;f;g;h;i;j;k",
        "offense_positions": "C;G;G;T;T;QB;RB;TE;WR;WR;WR",
        "offense_names": "A;B;C;D;E;F;G;H;I;J;K",
        "offense_personnel": "1 RB, 1 TE, 3 WR",
        "offense_formation": "SHOTGUN",
        "is_motion": False,
        "is_play_action": False,
        "is_screen_pass": False,
        "is_rpo": False,
        "n_blitzers": 0,
        "n_offense_backfield": 1,
        "qb_location": "S",
        "route": "GO",
        "was_pressure": True,
        "epa": 0.4,
    }
    row.update(overrides)
    return row


def test_feature_builder_hollins_filter_and_no_leakage() -> None:
    rows = [
        _joined_row(play_id=1, offense_players="ol1;ol2;ol3;ol4;ol5;qb;rb;te;wr2;wr3;wr4"),
        _joined_row(
            play_id=2,
            play_type="run",
            qb_dropback=0,
            rush=1,
            offense_players="ol1;ol2;ol3;ol4;ol5;qb;rb;te;hollins;wr3;wr4",
            desc="run with Hollins",
        ),
        _joined_row(play_id=3, play_type="kickoff", down=None, special=1),
        _joined_row(play_id=4, qb_kneel=1, play_type="qb_kneel"),
    ]
    features = build_feature_table(pl.DataFrame(rows))
    assert features.height == 2
    assert set(features["play_id"].to_list()) == {1, 2}
    leaked = POST_SNAP_LEAK_COLUMNS.intersection(features.columns)
    assert not leaked
    without_hollins = features.filter(
        ~pl.col("offense_player_ids").list.contains("hollins")
        & (pl.col("personnel_group") == "11")
        & pl.col("is_early_down")
    )
    assert without_hollins.height == 1
    assert without_hollins["play_id"][0] == 1
    assert features["target_pass"].to_list() == [1, 0]


def test_unknown_lineup_is_kept_for_charting_cues() -> None:
    rows = [
        _joined_row(
            play_id=11,
            n_offense=None,
            offense_players=None,
            offense_positions=None,
            offense_personnel=None,
            offense_formation=None,
            is_motion=True,
        )
    ]
    features = build_feature_table(pl.DataFrame(rows))
    assert features.height == 1
    assert features["lineup_known"][0] is False
    assert features["is_motion"][0] is True
    assert features["target_pass"][0] == 1


def test_rosters_fill_missing_positions_for_skill_players() -> None:
    row = _joined_row(
        offense_positions=None,
        offense_players="ol1;ol2;ol3;ol4;ol5;qb;rb;te;wr1;wr2;wr3",
        offense_names=None,
    )
    rosters = pl.DataFrame(
        {
            "season": [2023] * 11,
            "week": [1] * 11,
            "team": ["NE"] * 11,
            "gsis_id": ["ol1", "ol2", "ol3", "ol4", "ol5", "qb", "rb", "te", "wr1", "wr2", "wr3"],
            "position": ["C", "G", "G", "T", "T", "QB", "RB", "TE", "WR", "WR", "WR"],
            "full_name": ["OL1", "OL2", "OL3", "OL4", "OL5", "QB", "RB", "TE", "WR1", "WR2", "WR3"],
        }
    )
    features = build_feature_table(pl.DataFrame([row]), rosters_weekly=rosters)
    assert features["personnel_group"][0] == "11"
    assert features["offense_positions"][0][6] == "RB"
