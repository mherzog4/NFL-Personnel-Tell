"""Offline Hollins benchmark reconstruction and audit smoke tests."""

from __future__ import annotations

import json
from pathlib import Path

import polars as pl

from nfl_personnel_tell.benchmark.audit import permute_outcomes_within_game, run_league_audit
from nfl_personnel_tell.benchmark.hollins import reconstruct_hollins_splits, run_hollins_benchmark
from nfl_personnel_tell.benchmark.report import render_benchmark_report
from nfl_personnel_tell.cli import main
from nfl_personnel_tell.config import ScanConfig
from tests.conftest import HOLLINS_ID, build_hollins_features


def test_synthetic_54_56_reconstructs_and_surfaces() -> None:
    features = build_hollins_features()
    bench, result = run_hollins_benchmark(
        features,
        player_id=HOLLINS_ID,
        season=2023,
        config=ScanConfig(min_n=20, min_games=3, min_complement_n=20),
        league_scan=False,
    )
    assert bench.primary_off.n == 56
    assert bench.primary_off.k == 54
    assert bench.primary_on.n == 80
    assert bench.detector_off is not None
    assert bench.detector_off["n"] == 56
    assert bench.detector_off["k"] == 54
    assert bench.surfaced
    assert result.family_size > 0
    report = render_benchmark_report(bench)
    assert "54/56" in report
    assert "CC-BY-SA 4.0" in report
    assert "Film review status: not reviewed" in report
    assert HOLLINS_ID in report


def test_reconciliation_does_not_mutate_primary_counts() -> None:
    features = build_hollins_features()
    bench = reconstruct_hollins_splits(features, player_id=HOLLINS_ID, season=2023)
    assert bench.primary_off.k == 54
    assert bench.primary_off.n == 56
    assert any(row.n == 56 and row.k == 54 for row in bench.reconciliation)


def test_permutation_preserves_team_situation_counts() -> None:
    features = build_hollins_features()
    permuted = permute_outcomes_within_game(features, seed=7)
    keys = ["posteam", "game_id", "down_bucket"]
    before = (
        features.filter(pl.col("target_pass").is_not_null())
        .group_by(keys)
        .agg(pl.col("target_pass").sum().alias("k"), pl.len().alias("n"))
        .sort(keys)
    )
    after = (
        permuted.filter(pl.col("target_pass").is_not_null())
        .group_by(keys)
        .agg(pl.col("target_pass").sum().alias("k"), pl.len().alias("n"))
        .sort(keys)
    )
    assert before.equals(after)


def test_cli_benchmark_from_features_skip_audit(tmp_path: Path) -> None:
    features_path = tmp_path / "features.parquet"
    build_hollins_features().write_parquet(features_path)
    out = tmp_path / "hollins_benchmark.md"
    code = main(
        [
            "benchmark",
            "hollins",
            "--season",
            "2023",
            "--from-features",
            str(features_path),
            "--out",
            str(out),
            "--skip-audit",
        ]
    )
    assert code == 0
    text = out.read_text()
    assert "54/56" in text or "54 / 56" in text
    assert "Mack Hollins" in text


def test_json_sidecar_rejects_nan_rates(tmp_path: Path) -> None:
    features = build_hollins_features().filter(pl.col("week") <= 8)
    features_path = tmp_path / "features.parquet"
    features.write_parquet(features_path)
    out = tmp_path / "hollins_benchmark.md"
    json_out = tmp_path / "hollins.json"
    code = main(
        [
            "benchmark",
            "hollins",
            "--season",
            "2023",
            "--from-features",
            str(features_path),
            "--out",
            str(out),
            "--json-out",
            str(json_out),
            "--skip-audit",
        ]
    )
    assert code == 0
    payload = json.loads(json_out.read_text())
    post = [
        row
        for row in payload["benchmark"]["reconciliation"]
        if row["definition"] == "Games played, postseason only"
    ]
    assert post
    assert post[0]["n"] == 0
    assert post[0]["raw_rate"] is None
    json.loads(json_out.read_text())


def test_null_team_means_are_rates_not_totals() -> None:
    features = build_hollins_features()
    audit = run_league_audit(
        features,
        season=2023,
        config=ScanConfig(min_n=20, min_games=3, min_complement_n=20),
        player_id=HOLLINS_ID,
        n_permutations=2,
        n_planted=1,
        seed=3,
        train_weeks=(1, 4),
        test_weeks=(5, 8),
    )
    for row in audit.null.per_team_mean_null:
        assert 0.0 <= row.mean_discoveries <= audit.null.max_null_discoveries


def test_small_audit_runs_offline() -> None:
    features = build_hollins_features()
    audit = run_league_audit(
        features,
        season=2023,
        config=ScanConfig(min_n=20, min_games=3, min_complement_n=20),
        player_id=HOLLINS_ID,
        n_permutations=1,
        n_planted=1,
        seed=11,
        train_weeks=(1, 4),
        test_weeks=(5, 8),
    )
    assert audit.null.n_permutations == 1
    assert audit.planted.n_simulations == 1
    assert audit.holdout.train_weeks == (1, 4)
    assert audit.sensitivity
    report = render_benchmark_report(
        reconstruct_hollins_splits(features, player_id=HOLLINS_ID, season=2023),
        audit,
    )
    assert "32-team statistical audit" in report
    assert "Empirical FDR" in report
