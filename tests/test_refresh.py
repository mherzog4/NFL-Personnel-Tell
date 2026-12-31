"""Offline weekly refresh scenarios: delay, idempotency, byes, and promotion."""

from __future__ import annotations

import json
from pathlib import Path

import polars as pl

from nfl_personnel_tell.cli import main
from nfl_personnel_tell.config import ScanConfig
from nfl_personnel_tell.refresh.coverage import dataset_coverage
from nfl_personnel_tell.refresh.pipeline import RefreshRequest, run_refresh
from tests.refresh_fixtures import SEASON, FixtureStore


def _request(tmp_path: Path, store: FixtureStore, **overrides: object) -> RefreshRequest:
    payload = {
        "season": SEASON,
        "cache_dir": tmp_path / "cache",
        "snapshot_dir": tmp_path / "snapshots",
        "repo_root": tmp_path / "repo",
        "fetchers": store.fetchers(),
        "config": ScanConfig(min_n=6, min_games=1, min_lift=0.05, q_threshold=0.2),
        "write_pdf": False,
        "offline": False,
    }
    payload.update(overrides)
    repo = Path(payload["repo_root"])
    repo.mkdir(parents=True, exist_ok=True)
    return RefreshRequest(**payload)  # type: ignore[arg-type]


def test_participation_coverage_reads_week_from_game_id() -> None:
    frame = pl.DataFrame(
        {
            "nflverse_game_id": ["2026_16_BAL_CIN", "2026_15_NE_BUF"],
            "play_id": [10, 11],
        }
    )
    coverage = dataset_coverage("participation", frame, checksum="abc")
    assert coverage.weeks == [15, 16]
    assert coverage.max_week == 16
    assert coverage.covers_week(16)


def test_complete_weekly_update_promotes_scan_briefs_and_explorer(tmp_path: Path) -> None:
    store = FixtureStore()
    result = run_refresh(_request(tmp_path, store))
    assert result.status == "promoted"
    assert result.promoted
    current = tmp_path / "snapshots" / "current"
    assert (current / "refresh_manifest.json").exists()
    assert (current / "features.parquet").exists()
    assert (current / "scan" / "tells.json").exists()
    assert (current / "explorer" / "manifest.json").exists()
    briefs = list((current / "briefs").rglob("*.md"))
    assert len(briefs) == 4
    manifest = json.loads((current / "refresh_manifest.json").read_text())
    assert manifest["partial"] is False
    assert manifest["data_through_week"] == 3
    assert manifest["upcoming_week"] == 4
    assert manifest["brief_count"] == 4
    summary = json.loads((tmp_path / "snapshots" / "run_summary.json").read_text())
    assert summary["ingestion_time_et"].endswith("ET")
    assert summary["brief_count"] == 4
    assert summary["coverage"]["ftn_charting"]["weeks"] == [1, 2, 3]
    explorer = json.loads((current / "explorer" / "manifest.json").read_text())
    assert explorer["partial"] is False
    assert len(explorer["teams"]) == 32


def test_delayed_ftn_waits_and_preserves_previous_snapshot(tmp_path: Path) -> None:
    first = FixtureStore()
    promoted = run_refresh(_request(tmp_path, first))
    assert promoted.status == "promoted"
    previous_id = promoted.snapshot_id
    delayed = FixtureStore(completed_weeks=(1, 2, 3, 4), upcoming_week=5, ftn_weeks=(1, 2, 3))
    delayed.slate = {
        **first.slate,
        5: (("BUF", "NE"), ("LV", "KC")),
    }
    result = run_refresh(_request(tmp_path, delayed))
    assert result.status == "waiting"
    assert result.promoted is False
    current = json.loads((tmp_path / "snapshots" / "current" / "refresh_manifest.json").read_text())
    assert current["snapshot_id"] == previous_id
    assert any("ftn_charting is delayed" in item for item in result.summary.warnings)


def test_delayed_participation_partial_mode_does_not_invent_personnel(tmp_path: Path) -> None:
    store = FixtureStore(participation_weeks=(1, 2))
    waiting = run_refresh(_request(tmp_path, store, allow_partial=False))
    assert waiting.status == "waiting"
    assert not (tmp_path / "snapshots" / "current").exists()

    result = run_refresh(_request(tmp_path, store, allow_partial=True))
    assert result.status == "promoted"
    assert result.summary.partial is True
    current = tmp_path / "snapshots" / "current"
    manifest = json.loads((current / "refresh_manifest.json").read_text())
    assert manifest["data_mode"] == "partial_ftn_only"
    features = pl.read_parquet(current / "features.parquet")
    week3 = features.filter(pl.col("week") == 3)
    assert week3.height > 0
    assert week3["lineup_known"].to_list() == [False] * week3.height
    assert all(len(ids) == 0 for ids in week3["offense_player_ids"].to_list())
    assert set(week3["personnel_group"].to_list()) <= {"UNK"}
    briefs = list((current / "briefs").rglob("*.md"))
    assert briefs
    text = briefs[0].read_text()
    assert "PARTIAL SNAPSHOT" in text
    assert "not imputed" in text
    explorer = json.loads((current / "explorer" / "manifest.json").read_text())
    assert explorer["partial"] is True
    assert "participation pending" in explorer["snapshots"][0]["label"]


def test_unchanged_inputs_are_idempotent(tmp_path: Path) -> None:
    store = FixtureStore()
    first = run_refresh(_request(tmp_path, store))
    versions = list((tmp_path / "snapshots" / "versions").iterdir())
    second = run_refresh(_request(tmp_path, store))
    assert first.status == "promoted"
    assert second.status == "noop"
    assert second.summary.idempotent_noop is True
    assert second.snapshot_id == first.snapshot_id
    assert list((tmp_path / "snapshots" / "versions").iterdir()) == versions
    current = json.loads((tmp_path / "snapshots" / "current" / "refresh_manifest.json").read_text())
    assert current["snapshot_id"] == first.snapshot_id


def test_upstream_correction_same_week_count_triggers_refresh(tmp_path: Path) -> None:
    store = FixtureStore()
    first = run_refresh(_request(tmp_path, store))
    store.pbp_salt = "corrected"
    second = run_refresh(_request(tmp_path, store))
    assert first.status == "promoted"
    assert second.status == "promoted"
    assert second.snapshot_id != first.snapshot_id
    versions = sorted(path.name for path in (tmp_path / "snapshots" / "versions").iterdir())
    assert first.snapshot_id in versions
    assert second.snapshot_id in versions
    manifest = json.loads(
        (tmp_path / "snapshots" / "current" / "refresh_manifest.json").read_text()
    )
    assert manifest["data_through_week"] == 3
    assert manifest["datasets"]["pbp"]["weeks"] == [1, 2, 3]


def test_bye_week_and_offseason_schedule_handling(tmp_path: Path) -> None:
    bye_store = FixtureStore(
        slate={
            1: (("NE", "BUF"), ("KC", "LV")),
            2: (("BUF", "NE"), ("LV", "KC")),
            3: (("NE", "KC"), ("BUF", "LV")),
            4: (("KC", "LV"),),
        }
    )
    bye = run_refresh(_request(tmp_path / "bye", bye_store))
    assert bye.status == "promoted"
    assert bye.summary.brief_count == 2
    assert bye.summary.upcoming_week == 4
    briefs = list((tmp_path / "bye" / "snapshots" / "current" / "briefs").rglob("*.md"))
    names = " ".join(path.name for path in briefs)
    assert "KC" in names and "LV" in names
    assert "NE_vs" not in names and "BUF_vs" not in names

    offseason_store = FixtureStore(completed_weeks=(1, 2, 3, 4), upcoming_week=None)
    offseason = run_refresh(_request(tmp_path / "off", offseason_store))
    assert offseason.status == "promoted"
    assert offseason.summary.brief_count == 0
    assert offseason.summary.upcoming_week is None
    assert any("Offseason" in note for note in offseason.summary.notes)


def test_failed_validation_blocks_promotion_and_keeps_previous_snapshot(tmp_path: Path) -> None:
    store = FixtureStore()
    first = run_refresh(_request(tmp_path, store))
    previous_id = first.snapshot_id

    def poison(staging: Path) -> None:
        (staging / "fantasy_points.csv").write_text("1READ%,TWT%\n0.4,0.2\n")

    store.pbp_salt = "broken"
    failed = run_refresh(_request(tmp_path, store, stage_hook=poison))
    assert failed.status == "failed"
    assert failed.exit_code == 1
    current = json.loads((tmp_path / "snapshots" / "current" / "refresh_manifest.json").read_text())
    assert current["snapshot_id"] == previous_id
    assert any(
        "boundary" in item.lower() or "fantasy" in item.lower() for item in failed.summary.errors
    )


def test_postponed_game_keeps_week_open_and_briefs_remaining_slate(tmp_path: Path) -> None:
    store = FixtureStore(
        completed_weeks=(1, 2, 3),
        upcoming_week=None,
        postponed={"2024_03_BUF_LV"},
    )
    result = run_refresh(_request(tmp_path, store))
    assert result.status == "promoted"
    assert result.summary.upcoming_week == 3
    assert result.summary.brief_count == 2
    assert any("Postponed" in note for note in result.summary.notes)
    manifest = json.loads(
        (tmp_path / "snapshots" / "current" / "refresh_manifest.json").read_text()
    )
    assert "2024_03_BUF_LV" not in manifest["completed_game_ids"]
    assert manifest["data_through_week"] == 3


def test_historical_week_scans_only_prior_completed_games(tmp_path: Path) -> None:
    store = FixtureStore(completed_weeks=(1, 2, 3, 4), upcoming_week=None)
    result = run_refresh(_request(tmp_path, store, week=3))
    assert result.status == "promoted"
    assert result.summary.upcoming_week == 3
    manifest = json.loads(
        (tmp_path / "snapshots" / "current" / "refresh_manifest.json").read_text()
    )
    assert manifest["data_through_week"] == 2
    features = pl.read_parquet(tmp_path / "snapshots" / "current" / "features.parquet")
    assert int(features["week"].max()) == 2
    assert any("Historical week 3" in note for note in result.summary.notes)


def test_changed_pdf_setting_republishes_same_inputs(tmp_path: Path) -> None:
    store = FixtureStore()
    first = run_refresh(_request(tmp_path, store, write_pdf=False))
    second = run_refresh(_request(tmp_path, store, write_pdf=True))
    assert first.status == "promoted"
    assert second.status == "promoted"
    assert second.snapshot_id != first.snapshot_id
    current = tmp_path / "snapshots" / "current"
    assert current.is_symlink()
    assert list(current.joinpath("briefs").rglob("*.pdf"))


def test_same_slate_republication_keeps_previous_week_baseline(tmp_path: Path) -> None:
    first_store = FixtureStore(completed_weeks=(1, 2), upcoming_week=3)
    first = run_refresh(_request(tmp_path, first_store))
    assert first.status == "promoted"
    second_store = FixtureStore(completed_weeks=(1, 2, 3), upcoming_week=4)
    second = run_refresh(_request(tmp_path, second_store))
    assert second.status == "promoted"
    second_store.pbp_salt = "corrected"
    republished = run_refresh(_request(tmp_path, second_store))
    assert republished.status == "promoted"
    versions = list((tmp_path / "snapshots" / "versions").iterdir())
    week3 = [
        path
        for path in versions
        if json.loads((path / "refresh_manifest.json").read_text())["upcoming_week"] == 3
    ]
    week4 = [
        path
        for path in versions
        if json.loads((path / "refresh_manifest.json").read_text())["upcoming_week"] == 4
    ]
    assert week3
    assert len(week4) == 2


def test_cli_refresh_dry_run(tmp_path: Path, monkeypatch) -> None:
    store = FixtureStore()
    monkeypatch.setattr(
        "nfl_personnel_tell.refresh.pipeline.ingest_seasons",
        lambda **kwargs: __import__(
            "nfl_personnel_tell.refresh.ingest", fromlist=["ingest_seasons"]
        ).ingest_seasons(**{**kwargs, "fetchers": store.fetchers()}),
    )
    code = main(
        [
            "refresh",
            "--season",
            str(SEASON),
            "--dry-run",
            "--skip-pdf",
            "--cache-dir",
            str(tmp_path / "cache"),
            "--snapshot-dir",
            str(tmp_path / "snapshots"),
            "--root",
            str(tmp_path),
            "--min-n",
            "6",
            "--min-games",
            "1",
        ]
    )
    assert code == 0
    assert not (tmp_path / "snapshots" / "current").exists()
    assert (tmp_path / "snapshots" / "run_summary.json").exists()
    summary = json.loads((tmp_path / "snapshots" / "run_summary.json").read_text())
    assert summary["status"] == "dry_run"
    assert summary["dry_run"] is True
