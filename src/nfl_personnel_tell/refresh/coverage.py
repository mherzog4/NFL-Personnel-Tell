"""Per-dataset week and game coverage for delayed-source decisions."""

from __future__ import annotations

from dataclasses import dataclass, field

import polars as pl

DELAYED_DATASETS = ("participation", "ftn_charting")
CORE_DATASETS = (
    "pbp",
    "participation",
    "ftn_charting",
    "players",
    "rosters_weekly",
    "schedules",
    "snap_counts",
)


@dataclass
class DatasetCoverage:
    dataset: str
    rows: int
    weeks: list[int]
    game_ids: list[str]
    max_week: int | None
    checksum: str
    available: bool
    error: str | None = None

    def covers_week(self, week: int | None) -> bool:
        if week is None:
            return True
        return self.available and week in self.weeks

    def covers_games(self, game_ids: list[str]) -> bool:
        if not game_ids:
            return True
        if not self.available:
            return False
        have = set(self.game_ids)
        return all(game_id in have for game_id in game_ids)


@dataclass
class CoverageDecision:
    latest_completed_week: int | None
    completed_game_ids: list[str]
    datasets: dict[str, DatasetCoverage]
    pbp_ready: bool
    participation_ready: bool
    ftn_ready: bool
    complete: bool
    partial_ftn_only: bool
    waiting: bool
    wait_reasons: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def data_mode(self) -> str:
        if self.waiting:
            return "waiting"
        if self.partial_ftn_only:
            return "partial_ftn_only"
        return "complete"


def week_from_game_id(game_id: str) -> int | None:
    parts = str(game_id).split("_")
    if len(parts) < 2:
        return None
    try:
        return int(parts[1])
    except ValueError:
        return None


def season_from_game_id(game_id: str) -> int | None:
    parts = str(game_id).split("_")
    if not parts:
        return None
    try:
        return int(parts[0])
    except ValueError:
        return None


def _weeks(frame: pl.DataFrame) -> list[int]:
    if frame.is_empty():
        return []
    if "week" in frame.columns:
        return sorted({int(week) for week in frame["week"].drop_nulls().to_list()})
    weeks: set[int] = set()
    for game_id in _game_ids(frame):
        week = week_from_game_id(game_id)
        if week is not None:
            weeks.add(week)
    return sorted(weeks)


def _game_ids(frame: pl.DataFrame) -> list[str]:
    for column in ("game_id", "nflverse_game_id"):
        if column in frame.columns:
            return sorted({str(value) for value in frame[column].drop_nulls().to_list()})
    return []


def dataset_coverage(
    dataset: str,
    frame: pl.DataFrame | None,
    *,
    checksum: str,
    error: str | None = None,
) -> DatasetCoverage:
    table = frame if frame is not None else pl.DataFrame()
    weeks = _weeks(table)
    return DatasetCoverage(
        dataset=dataset,
        rows=table.height,
        weeks=weeks,
        game_ids=_game_ids(table),
        max_week=max(weeks) if weeks else None,
        checksum=checksum,
        available=error is None and not table.is_empty(),
        error=error,
    )


def completed_games_for_week(game_ids: list[str], week: int | None) -> list[str]:
    if week is None:
        return list(game_ids)
    token = f"_{week:02d}_"
    matched = [game_id for game_id in game_ids if token in game_id]
    return matched or list(game_ids)


def decide_coverage(
    datasets: dict[str, DatasetCoverage],
    *,
    latest_completed_week: int | None,
    completed_game_ids: list[str],
    allow_partial: bool,
) -> CoverageDecision:
    week_games = completed_games_for_week(completed_game_ids, latest_completed_week)
    pbp = datasets.get("pbp")
    participation = datasets.get("participation")
    ftn = datasets.get("ftn_charting")

    pbp_ready = bool(
        pbp and pbp.covers_week(latest_completed_week) and pbp.covers_games(week_games)
    )
    participation_ready = bool(
        participation
        and participation.covers_week(latest_completed_week)
        and participation.covers_games(week_games)
    )
    ftn_ready = bool(
        ftn and ftn.covers_week(latest_completed_week) and ftn.covers_games(week_games)
    )

    wait_reasons: list[str] = []
    warnings: list[str] = []
    if latest_completed_week is None:
        return CoverageDecision(
            latest_completed_week=None,
            completed_game_ids=completed_game_ids,
            datasets=datasets,
            pbp_ready=bool(pbp and pbp.available),
            participation_ready=bool(participation and participation.available),
            ftn_ready=bool(ftn and ftn.available),
            complete=False,
            partial_ftn_only=False,
            waiting=False,
            warnings=["No completed games yet; scan window is empty."],
        )

    if not pbp_ready:
        wait_reasons.append(f"pbp does not yet cover completed week {latest_completed_week} games.")
    if not ftn_ready:
        wait_reasons.append(f"ftn_charting is delayed for completed week {latest_completed_week}.")
    if not participation_ready:
        warnings.append(f"participation is delayed for completed week {latest_completed_week}.")

    waiting = False
    partial = False
    if wait_reasons:
        waiting = True
    elif not participation_ready:
        if allow_partial and ftn_ready and pbp_ready:
            partial = True
            warnings.append(
                "Partial fallback: FTN-only features. Personnel and participation "
                "values were not imputed."
            )
        else:
            waiting = True
            wait_reasons.append(
                "Waiting for participation to cover the latest completed week. "
                "Re-run with --allow-partial to publish an FTN-only snapshot."
            )

    complete = pbp_ready and participation_ready and ftn_ready and not waiting and not partial
    return CoverageDecision(
        latest_completed_week=latest_completed_week,
        completed_game_ids=completed_game_ids,
        datasets=datasets,
        pbp_ready=pbp_ready,
        participation_ready=participation_ready,
        ftn_ready=ftn_ready,
        complete=complete,
        partial_ftn_only=partial,
        waiting=waiting,
        wait_reasons=wait_reasons,
        warnings=warnings,
    )
