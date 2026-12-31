"""Join keys, cache behavior, and the nflverse data boundary."""

from __future__ import annotations

from pathlib import Path

import polars as pl
import pytest

from nfl_personnel_tell.data.boundary import (
    DataBoundaryError,
    assert_nflverse_only,
    scan_repo_boundary,
)
from nfl_personnel_tell.data.cache import CacheMissError, ParquetCache
from nfl_personnel_tell.data.join import join_play_tables, normalize_keys
from nfl_personnel_tell.data.loader import NflverseLoader


def test_normalize_participation_and_ftn_keys() -> None:
    part = pl.DataFrame(
        {"nflverse_game_id": ["2023_01_NE_BUF"], "play_id": [101.0], "offense_players": ["a;b"]}
    )
    ftn = pl.DataFrame(
        {
            "nflverse_game_id": ["2023_01_NE_BUF"],
            "nflverse_play_id": [101],
            "is_motion": [True],
        }
    )
    part_n = normalize_keys(part, source="participation")
    ftn_n = normalize_keys(ftn, source="ftn_charting")
    assert part_n["game_id"][0] == "2023_01_NE_BUF"
    assert part_n["play_id"][0] == 101
    assert ftn_n["play_id"][0] == 101


def test_join_detects_duplicates_and_covers_plays() -> None:
    pbp = pl.DataFrame(
        {
            "game_id": ["2023_01_NE_BUF", "2023_01_NE_BUF", "2023_01_NE_BUF"],
            "play_id": [1, 1, 2],
            "posteam": ["NE", "NE", "NE"],
        }
    )
    part = pl.DataFrame(
        {
            "nflverse_game_id": ["2023_01_NE_BUF"],
            "play_id": [1],
            "offense_players": ["a;b;c"],
        }
    )
    ftn = pl.DataFrame(
        {
            "nflverse_game_id": ["2023_01_NE_BUF"],
            "nflverse_play_id": [1],
            "is_play_action": [False],
        }
    )
    joined, coverage = join_play_tables(pbp, part, ftn)
    assert coverage.duplicate_pbp_keys == 1
    assert joined.height == 2
    assert coverage.joined_participation == 1
    assert coverage.joined_ftn == 1


def test_cache_roundtrip_and_offline_miss(tmp_path: Path) -> None:
    cache = ParquetCache(tmp_path)
    frame = pl.DataFrame({"game_id": ["g"], "play_id": [1], "week": [1]})
    cache.write("pbp", 2023, frame)
    loaded = cache.read("pbp", 2023)
    assert loaded.height == 1
    manifest = (tmp_path / "manifest.json").read_text()
    assert "CC-BY-4.0" in manifest
    assert "checksum_sha256" in manifest

    def boom(_seasons: object) -> pl.DataFrame:
        raise AssertionError("network fetch should not run")

    loader = NflverseLoader(
        tmp_path,
        offline=True,
        fetchers={"pbp": boom, "players": boom},
    )
    assert loader.load_dataset("pbp", 2023).height == 1
    with pytest.raises(CacheMissError):
        loader.load_dataset("pbp", 2022)


def test_offline_optional_participation_miss_does_not_abort(tmp_path: Path) -> None:
    cache = ParquetCache(tmp_path)
    cache.write("pbp", 2025, pl.DataFrame({"game_id": ["g"], "play_id": [1], "week": [1]}))
    cache.write(
        "participation",
        2025,
        pl.DataFrame({"nflverse_game_id": ["g"], "play_id": [1], "offense_players": ["a"]}),
    )

    def boom(_seasons: object) -> pl.DataFrame:
        raise AssertionError("network fetch should not run")

    loader = NflverseLoader(
        tmp_path,
        offline=True,
        fetchers={"pbp": boom, "participation": boom, "players": boom},
    )
    part = loader.load_dataset("participation", [2025, 2026])
    assert part.height == 1


def test_interrupted_cache_write_does_not_clobber(tmp_path: Path) -> None:
    cache = ParquetCache(tmp_path)
    original = pl.DataFrame({"x": [1]})
    cache.write("players", None, original)
    path = cache.dataset_path("players", None)
    tmp = path.with_suffix(".parquet.tmp")
    tmp.write_bytes(b"not-a-parquet")
    # Original remains readable until a successful replace.
    assert cache.read("players", None)["x"][0] == 1
    tmp.unlink()


def test_boundary_rejects_non_nflverse_and_paywalled_fields(tmp_path: Path) -> None:
    with pytest.raises(DataBoundaryError):
        assert_nflverse_only("fantasy_points_pbp")
    with pytest.raises(DataBoundaryError):
        assert_nflverse_only("pbp", ["game_id", "1READ%"])
    bad = tmp_path / "fantasy_points_week1.csv"
    bad.write_text("1READ%\n0.4\n")
    violations = scan_repo_boundary(tmp_path)
    assert violations
