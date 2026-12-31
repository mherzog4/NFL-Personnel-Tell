"""nflreadpy-backed loader with parquet caching and week filters."""

from __future__ import annotations

import os
from collections.abc import Callable, Iterable
from pathlib import Path

import polars as pl

from nfl_personnel_tell.config import DEFAULT_CACHE_DIR
from nfl_personnel_tell.data.boundary import assert_nflverse_only
from nfl_personnel_tell.data.cache import CacheMissError, ParquetCache
from nfl_personnel_tell.data.join import JoinCoverage, join_play_tables
from nfl_personnel_tell.data.sources import DATASETS
from nfl_personnel_tell.models import CoverageReport

Fetcher = Callable[..., pl.DataFrame]


def _as_season_list(seasons: int | Iterable[int]) -> list[int]:
    if isinstance(seasons, int):
        return [seasons]
    return sorted({int(s) for s in seasons})


def _week_filter(frame: pl.DataFrame, weeks: tuple[int, int] | None) -> pl.DataFrame:
    if weeks is None or "week" not in frame.columns:
        return frame
    start, end = weeks
    return frame.filter(pl.col("week").is_between(start, end))


def _default_fetchers() -> dict[str, Fetcher]:
    import nflreadpy as nfl

    return {
        "pbp": lambda seasons: nfl.load_pbp(seasons),
        "participation": lambda seasons: nfl.load_participation(seasons),
        "ftn_charting": lambda seasons: nfl.load_ftn_charting(seasons),
        "players": lambda seasons: nfl.load_players(),
        "rosters_weekly": lambda seasons: nfl.load_rosters_weekly(seasons),
        "schedules": lambda seasons: nfl.load_schedules(seasons),
        "snap_counts": lambda seasons: nfl.load_snap_counts(seasons),
    }


class NflverseLoader:
    """Load allowlisted nflverse tables with local parquet caching."""

    def __init__(
        self,
        cache_dir: Path | str = DEFAULT_CACHE_DIR,
        *,
        offline: bool | None = None,
        refresh: bool = False,
        fetchers: dict[str, Fetcher] | None = None,
    ) -> None:
        env_offline = os.environ.get("NFL_PERSONNEL_TELL_OFFLINE", "").strip() in {
            "1",
            "true",
            "TRUE",
            "yes",
        }
        self.offline = env_offline if offline is None else offline
        self.refresh = refresh
        self.cache = ParquetCache(Path(cache_dir))
        self.fetchers = fetchers or _default_fetchers()

    def load_dataset(
        self,
        dataset: str,
        seasons: int | Iterable[int] | None = None,
        weeks: tuple[int, int] | None = None,
        *,
        refresh: bool | None = None,
        allow_missing: bool | None = None,
    ) -> pl.DataFrame:
        assert_nflverse_only(dataset)
        spec = DATASETS[dataset]
        skip_missing = (
            dataset in {"participation", "ftn_charting"} if allow_missing is None else allow_missing
        )
        use_refresh = self.refresh if refresh is None else refresh
        if dataset == "players":
            frame = self._load_one(dataset, None, seasons=None, refresh=use_refresh)
            assert_nflverse_only(dataset, frame.columns)
            return frame

        season_list = _as_season_list(seasons if seasons is not None else [])
        if not season_list:
            raise ValueError(f"{dataset} requires at least one season")

        frames: list[pl.DataFrame] = []
        for season in season_list:
            if spec.min_season is not None and season < spec.min_season:
                continue
            try:
                frames.append(self._load_one(dataset, season, seasons=season, refresh=use_refresh))
            except CacheMissError:
                if skip_missing:
                    continue
                raise
            except Exception as exc:  # delayed participation / missing release
                if skip_missing:
                    continue
                raise RuntimeError(f"Failed to load {dataset} {season}: {exc}") from exc
        if not frames:
            return pl.DataFrame()
        out = pl.concat(frames, how="diagonal_relaxed")
        assert_nflverse_only(dataset, out.columns)
        return _week_filter(out, weeks)

    def _load_one(
        self,
        dataset: str,
        season: int | None,
        *,
        seasons: int | None,
        refresh: bool | None = None,
    ) -> pl.DataFrame:
        use_refresh = self.refresh if refresh is None else refresh
        if not use_refresh and self.cache.exists(dataset, season):
            return self.cache.read(dataset, season)
        if self.offline:
            raise CacheMissError(f"Offline mode: missing cache for {dataset} season={season}")
        fetcher = self.fetchers[dataset]
        frame = fetcher(seasons) if dataset != "players" else fetcher(None)
        if not isinstance(frame, pl.DataFrame):
            frame = pl.DataFrame(frame)
        self.cache.write(dataset, season, frame, source="nflverse")
        return frame

    def load_bundle(
        self,
        seasons: int | Iterable[int],
        weeks: tuple[int, int] | None = None,
    ) -> dict[str, pl.DataFrame]:
        season_list = _as_season_list(seasons)
        bundle = {name: self.load_dataset(name, season_list, weeks=weeks) for name in DATASETS}
        return bundle


def load_season_bundle(
    seasons: int | Iterable[int],
    weeks: tuple[int, int] | None = None,
    *,
    cache_dir: Path | str = DEFAULT_CACHE_DIR,
    offline: bool | None = None,
    refresh: bool = False,
    fetchers: dict[str, Fetcher] | None = None,
) -> tuple[dict[str, pl.DataFrame], pl.DataFrame, JoinCoverage, CoverageReport]:
    loader = NflverseLoader(cache_dir, offline=offline, refresh=refresh, fetchers=fetchers)
    bundle = loader.load_bundle(seasons, weeks=weeks)
    joined, join_cov = join_play_tables(
        bundle["pbp"],
        bundle.get("participation"),
        bundle.get("ftn_charting"),
    )
    season_list = _as_season_list(seasons)
    coverage = CoverageReport(
        seasons=season_list,
        weeks=list(range(weeks[0], weeks[1] + 1)) if weeks else [],
        pbp_plays=join_cov.pbp_plays,
        joined_participation=join_cov.joined_participation,
        joined_ftn=join_cov.joined_ftn,
        missing_participation_seasons=[
            s for s in season_list if bundle["participation"].is_empty() or s < 2016
        ],
        missing_ftn_seasons=[s for s in season_list if s < 2022],
        notes=[],
    )
    if join_cov.duplicate_pbp_keys:
        coverage.notes.append(f"Dropped {join_cov.duplicate_pbp_keys} duplicate pbp keys")
    if bundle["participation"].is_empty():
        coverage.notes.append("Participation unavailable for the requested window")
        coverage.missing_participation_seasons = season_list
    if bundle["ftn_charting"].is_empty():
        coverage.notes.append("FTN charting unavailable for the requested window")
        coverage.missing_ftn_seasons = season_list
        coverage.skipped_targets = ["screen", "play_action", "rpo", "blitz"]
    return bundle, joined, join_cov, coverage
