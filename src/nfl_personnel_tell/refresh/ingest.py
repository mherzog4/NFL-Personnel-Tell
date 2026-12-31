"""Incremental nflverse ingest: refresh the current season, reuse history."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import polars as pl

from nfl_personnel_tell.data.cache import CacheMissError
from nfl_personnel_tell.data.loader import Fetcher, NflverseLoader
from nfl_personnel_tell.data.sources import DATASETS
from nfl_personnel_tell.refresh.checksum import frame_checksum
from nfl_personnel_tell.refresh.coverage import (
    CORE_DATASETS,
    DatasetCoverage,
    dataset_coverage,
)

OPTIONAL_DATASETS = {"participation", "ftn_charting"}


@dataclass
class IngestResult:
    bundle: dict[str, pl.DataFrame]
    coverage: dict[str, DatasetCoverage]
    refreshed_seasons: list[int]
    reused_seasons: list[int]
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


def _concat(frames: list[pl.DataFrame]) -> pl.DataFrame:
    present = [frame for frame in frames if frame is not None and not frame.is_empty()]
    if not present:
        return pl.DataFrame()
    return pl.concat(present, how="diagonal_relaxed")


def ingest_seasons(
    *,
    season: int,
    history_seasons: list[int] | None,
    cache_dir: Path | str,
    offline: bool,
    fetchers: dict[str, Fetcher] | None = None,
) -> IngestResult:
    """Refresh current-season tables and reuse cached historical seasons."""

    loader = NflverseLoader(cache_dir, offline=offline, refresh=False, fetchers=fetchers)
    history = sorted({item for item in (history_seasons or []) if item != season})
    warnings: list[str] = []
    errors: list[str] = []
    refreshed: list[int] = [season]
    reused: list[int] = []
    bundle: dict[str, pl.DataFrame] = {}
    coverage: dict[str, DatasetCoverage] = {}

    for dataset in CORE_DATASETS:
        spec = DATASETS[dataset]
        frames: list[pl.DataFrame] = []
        error: str | None = None
        try:
            if dataset == "players":
                frames.append(loader.load_dataset("players", refresh=not offline))
            else:
                for hist in history:
                    if spec.min_season is not None and hist < spec.min_season:
                        continue
                    try:
                        frames.append(
                            loader.load_dataset(
                                dataset,
                                hist,
                                refresh=False,
                                allow_missing=dataset in OPTIONAL_DATASETS,
                            )
                        )
                        if hist not in reused:
                            reused.append(hist)
                    except (CacheMissError, RuntimeError, ValueError) as exc:
                        if offline:
                            warnings.append(f"Historical {dataset} {hist} unavailable: {exc}")
                        else:
                            frames.append(
                                loader.load_dataset(
                                    dataset,
                                    hist,
                                    refresh=True,
                                    allow_missing=dataset in OPTIONAL_DATASETS,
                                )
                            )
                            if hist not in refreshed:
                                refreshed.append(hist)
                if spec.min_season is None or season >= spec.min_season:
                    frames.append(
                        loader.load_dataset(
                            dataset,
                            season,
                            refresh=not offline,
                            allow_missing=False,
                        )
                    )
        except (CacheMissError, RuntimeError, ValueError) as exc:
            error = str(exc)
            if dataset in OPTIONAL_DATASETS:
                warnings.append(f"{dataset} unavailable for {season}: {exc}")
            else:
                errors.append(f"Failed to load {dataset}: {exc}")
        except Exception as exc:  # delayed nflverse release
            error = str(exc)
            if dataset in OPTIONAL_DATASETS:
                warnings.append(f"{dataset} delayed or missing for {season}: {exc}")
            else:
                errors.append(f"Failed to load {dataset}: {exc}")

        frame = _concat(frames)
        if dataset != "players" and not frame.is_empty() and "season" in frame.columns:
            current = frame.filter(pl.col("season") == season)
        elif dataset != "players" and not frame.is_empty():
            game_col = (
                "game_id"
                if "game_id" in frame.columns
                else ("nflverse_game_id" if "nflverse_game_id" in frame.columns else None)
            )
            if game_col is not None:
                current = frame.filter(
                    pl.col(game_col)
                    .cast(pl.Utf8)
                    .str.split("_")
                    .list.get(0)
                    .cast(pl.Int64, strict=False)
                    == season
                )
            else:
                current = frame
        else:
            current = frame
        checksum = frame_checksum(current if dataset != "players" else frame)
        bundle[dataset] = frame
        coverage[dataset] = dataset_coverage(dataset, current, checksum=checksum, error=error)
        if dataset in OPTIONAL_DATASETS and frame.is_empty() and error is None:
            coverage[dataset].available = False
            warnings.append(f"{dataset} returned no rows for season {season}.")

    return IngestResult(
        bundle=bundle,
        coverage=coverage,
        refreshed_seasons=sorted(set(refreshed)),
        reused_seasons=sorted(set(reused)),
        warnings=warnings,
        errors=errors,
    )
