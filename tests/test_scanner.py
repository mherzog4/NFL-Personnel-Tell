"""End-to-end scanner behavior on planted tells."""

from __future__ import annotations

import polars as pl

from nfl_personnel_tell.config import ScanConfig
from nfl_personnel_tell.scanner.scan import scan_features
from tests.conftest import HOLLINS_ID, build_hollins_features


def _hollins_off_tell(result) -> object:
    matches = [
        tell
        for tell in result.tells
        if tell.team == "NE"
        and tell.target == "pass"
        and tell.situation == "early_down"
        and tell.dimension == "player_on_off"
        and tell.cue.startswith(f"player_off:{HOLLINS_ID}")
        and "personnel_11" in tell.cue
    ]
    assert matches, f"Hollins-off tell missing. Surfaced: {[t.cue for t in result.tells[:12]]}"
    return matches[0]


def test_hollins_tell_surfaces_and_fluke_does_not(hollins_features: pl.DataFrame) -> None:
    result = scan_features(
        hollins_features,
        teams=["NE"],
        season=2023,
        config=ScanConfig(min_n=20, min_games=3, min_complement_n=20),
    )
    tell = _hollins_off_tell(result)
    assert tell.n == 56
    assert tell.k == 54
    assert tell.raw_rate == 54 / 56
    assert tell.shrunk_rate > 0.85
    assert tell.q_value < 0.01
    assert tell.p_value < 1e-6
    assert tell.citations
    assert result.tells[0].q_value <= tell.q_value

    flukes = [
        tell
        for tell in result.tells
        if "JUMBO" in tell.cue or tell.n == 7 or tell.cue.endswith("personnel_22")
    ]
    assert flukes == []

    rejected_fluke = [
        tell
        for tell in result.rejected
        if tell.n == 7 or "JUMBO" in tell.cue or tell.cue == "personnel_22"
    ]
    assert rejected_fluke
    assert all(not tell.surfaced for tell in rejected_fluke)
    sampled = next(tell for tell in rejected_fluke if tell.n == 7)
    assert sampled.citations
    assert "missing_citations" not in sampled.rejection_reasons
    assert sampled.ci_high < 1.0 or sampled.ci_low > 0.0


def test_citations_match_filtered_snaps_one_for_one(hollins_features: pl.DataFrame) -> None:
    result = scan_features(hollins_features, teams=["NE"], season=2023)
    tell = _hollins_off_tell(result)
    expected = hollins_features.filter(
        (pl.col("posteam") == "NE")
        & pl.col("is_early_down")
        & (pl.col("personnel_group") == "11")
        & ~pl.col("offense_player_ids").list.contains(HOLLINS_ID)
        & pl.col("target_pass").is_not_null()
    )
    expected_keys = {
        (row["game_id"], int(row["play_id"])) for row in expected.iter_rows(named=True)
    }
    cited = {(c.game_id, c.play_id) for c in tell.citations}
    assert cited == expected_keys
    assert len(tell.citations) == expected.height == 56


def test_empty_backfield_uses_charted_flag(hollins_features: pl.DataFrame) -> None:
    extra = hollins_features.head(24).with_columns(
        pl.lit("SHOTGUN").alias("formation"),
        pl.lit(True).alias("is_empty"),
        pl.lit(0).alias("n_offense_backfield"),
        pl.col("play_id") + 10_000,
    )
    features = pl.concat([hollins_features, extra], how="diagonal_relaxed")
    result = scan_features(
        features,
        teams=["NE"],
        season=2023,
        config=ScanConfig(min_n=10, min_games=1, min_complement_n=10, min_lift=0.0),
    )
    empty_cues = [
        tell
        for tell in result.tells + result.rejected
        if tell.cue == "formation_EMPTY" and tell.team == "NE"
    ]
    assert empty_cues
    assert max(tell.n for tell in empty_cues) >= 10


def test_low_rate_counterexamples_are_positive_outcomes(hollins_features: pl.DataFrame) -> None:
    result = scan_features(hollins_features, teams=["NE"], season=2023)
    low = [
        tell
        for tell in result.tells + result.rejected
        if tell.direction == "low" and tell.counterexamples
    ]
    assert low
    sample = low[0]
    cited = {(c.game_id, c.play_id) for c in sample.counterexamples}
    target_col = {
        "pass": "target_pass",
        "screen": "target_screen",
        "play_action": "target_play_action",
        "rpo": "target_rpo",
        "blitz": "target_blitz",
    }[sample.target]
    values = [
        row[target_col]
        for row in hollins_features.iter_rows(named=True)
        if (row["game_id"], int(row["play_id"])) in cited
    ]
    assert values
    assert all(v == 1 for v in values)


def test_scanner_is_deterministic(hollins_features: pl.DataFrame) -> None:
    a = scan_features(hollins_features, teams=["NE"], season=2023)
    b = scan_features(build_hollins_features(), teams=["NE"], season=2023)
    assert [t.cue for t in a.tells] == [t.cue for t in b.tells]
    assert [t.q_value for t in a.tells] == [t.q_value for t in b.tells]
