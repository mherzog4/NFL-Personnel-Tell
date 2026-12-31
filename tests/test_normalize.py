"""Live nflverse type coercion and eligibility edge cases."""

from __future__ import annotations

import polars as pl

from nfl_personnel_tell.data.join import join_play_tables
from nfl_personnel_tell.data.normalize import normalize_play_frame
from nfl_personnel_tell.features.builder import build_feature_table


def test_normalize_casts_float_keys_and_downs() -> None:
    frame = pl.DataFrame(
        {
            "game_id": ["2025_01_LV_NE"],
            "play_id": [40.0],
            "down": [1.0],
            "week": [1],
            "qtr": [2.0],
            "ydstogo": [10.0],
            "is_motion": [1.0],
        }
    )
    out = normalize_play_frame(frame)
    assert out["play_id"].dtype == pl.Int64
    assert out["down"].dtype == pl.Int64
    assert out["down"][0] == 1
    assert out["is_motion"][0] is True


def test_join_and_features_accept_live_float_pbp_types() -> None:
    pbp = pl.DataFrame(
        {
            "game_id": ["2025_01_LV_NE", "2025_01_LV_NE"],
            "play_id": [101.0, 102.0],
            "season": [2025, 2025],
            "week": [1, 1],
            "posteam": ["NE", "NE"],
            "defteam": ["LV", "LV"],
            "qtr": [1.0, 1.0],
            "down": [1.0, 2.0],
            "ydstogo": [10.0, 7.0],
            "yardline_100": [65.0, 55.0],
            "goal_to_go": [0.0, 0.0],
            "score_differential": [0.0, 0.0],
            "half_seconds_remaining": [1600.0, 1500.0],
            "play_type": ["pass", "run"],
            "special": [0.0, 0.0],
            "qb_kneel": [0.0, 0.0],
            "qb_spike": [0.0, 0.0],
            "qb_dropback": [1.0, 0.0],
            "qb_scramble": [0.0, 0.0],
            "rush": [0.0, 1.0],
            "aborted_play": [0.0, 1.0],
            "play_deleted": [0.0, 0.0],
            "two_point_attempt": [0.0, 0.0],
            "shotgun": [1.0, 1.0],
            "desc": ["pass", "aborted run"],
        }
    )
    part = pl.DataFrame(
        {
            "nflverse_game_id": ["2025_01_LV_NE", "2025_01_LV_NE"],
            "play_id": [101.0, 102.0],
            "n_offense": [11, 11],
            "offense_players": [
                "ol1;ol2;ol3;ol4;ol5;qb;rb;te;wr1;wr2;wr3",
                "ol1;ol2;ol3;ol4;ol5;qb;rb;te;wr1;wr2;wr3",
            ],
            "offense_positions": [
                "C;G;G;T;T;QB;RB;TE;WR;WR;WR",
                "C;G;G;T;T;QB;RB;TE;WR;WR;WR",
            ],
            "offense_names": [
                "A;B;C;D;E;F;G;H;I;J;K",
                "A;B;C;D;E;F;G;H;I;J;K",
            ],
            "offense_personnel": ["1 RB, 1 TE, 3 WR", "1 RB, 1 TE, 3 WR"],
            "offense_formation": ["SHOTGUN", "SHOTGUN"],
        }
    )
    joined, coverage = join_play_tables(pbp, part, None)
    assert coverage.joined_participation == 2
    assert joined["play_id"].dtype == pl.Int64
    assert joined["down"].dtype == pl.Int64
    features = build_feature_table(joined)
    assert features.height == 1
    assert features["play_id"][0] == 101
    assert features["target_pass"][0] == 1
