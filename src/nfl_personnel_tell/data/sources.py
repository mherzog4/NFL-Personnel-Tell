"""Allowlisted nflverse sources, availability windows, and licenses."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

LicenseId = Literal["CC-BY-4.0", "CC-BY-SA-4.0"]


@dataclass(frozen=True)
class DatasetSpec:
    name: str
    min_season: int | None
    license: LicenseId
    season_partitioned: bool
    attribution: str


DATASETS: dict[str, DatasetSpec] = {
    "pbp": DatasetSpec("pbp", 1999, "CC-BY-4.0", True, "nflverse / nflfastR"),
    "participation": DatasetSpec(
        "participation",
        2016,
        "CC-BY-SA-4.0",
        True,
        "NFL Next Gen Stats via nflverse (2016-2022); FTN Data via nflverse (2023+)",
    ),
    "ftn_charting": DatasetSpec(
        "ftn_charting", 2022, "CC-BY-SA-4.0", True, "FTN Data via nflverse"
    ),
    "players": DatasetSpec("players", None, "CC-BY-4.0", False, "nflverse"),
    "rosters_weekly": DatasetSpec("rosters_weekly", 2002, "CC-BY-4.0", True, "nflverse"),
    "schedules": DatasetSpec("schedules", 1999, "CC-BY-4.0", True, "nflverse"),
    "snap_counts": DatasetSpec(
        "snap_counts", 2012, "CC-BY-4.0", True, "Pro Football Reference via nflverse"
    ),
}

ALLOWED_DATASETS = frozenset(DATASETS)
FORBIDDEN_FIELD_MARKERS = (
    "1read%",
    "1read_pct",
    "twt%",
    "twt_pct",
    "ryoe/att",
    "ryoe_per_att",
    "fantasy points",
    "fantasypoints",
    "fantasy_points",
)
FORBIDDEN_PATH_MARKERS = (
    "fantasy_points",
    "fantasypoints",
    "fantasy-points",
    "fpds",
)


def participation_license(season: int) -> LicenseId:
    return "CC-BY-SA-4.0" if season >= 2023 else "CC-BY-4.0"


def dataset_license(name: str, season: int | None = None) -> LicenseId:
    if name not in DATASETS:
        raise ValueError(f"Dataset {name!r} is not on the nflverse allowlist")
    if name == "participation" and season is not None:
        return participation_license(season)
    return DATASETS[name].license
