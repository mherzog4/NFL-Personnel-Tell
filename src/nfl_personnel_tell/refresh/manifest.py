"""Refresh manifests used for idempotency and snapshot metadata."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from nfl_personnel_tell.refresh.checksum import combined_checksum
from nfl_personnel_tell.refresh.coverage import DatasetCoverage


class DatasetManifest(BaseModel):
    dataset: str
    rows: int = 0
    weeks: list[int] = Field(default_factory=list)
    max_week: int | None = None
    game_count: int = 0
    checksum: str = ""
    available: bool = False
    error: str | None = None


class RefreshManifest(BaseModel):
    schema_version: int = 1
    snapshot_id: str
    season: int
    data_through_week: int | None = None
    upcoming_week: int | None = None
    completed_game_ids: list[str] = Field(default_factory=list)
    completed_game_count: int = 0
    input_checksum: str
    datasets: dict[str, DatasetManifest] = Field(default_factory=dict)
    data_mode: str = "complete"
    partial: bool = False
    brief_count: int = 0
    generated_at_et: str = ""
    source: str = "nflverse"
    license: str = "CC-BY-SA-4.0"
    notes: list[str] = Field(default_factory=list)
    scan_config: dict[str, Any] = Field(default_factory=dict)
    write_pdf: bool = True

    def fingerprint(self) -> dict[str, Any]:
        return {
            "season": self.season,
            "data_through_week": self.data_through_week,
            "upcoming_week": self.upcoming_week,
            "completed_game_ids": self.completed_game_ids,
            "input_checksum": self.input_checksum,
            "data_mode": self.data_mode,
            "scan_config": self.scan_config,
            "write_pdf": self.write_pdf,
            "datasets": {
                name: {
                    "checksum": item.checksum,
                    "weeks": item.weeks,
                    "rows": item.rows,
                }
                for name, item in sorted(self.datasets.items())
            },
        }


def dataset_manifest(coverage: DatasetCoverage) -> DatasetManifest:
    return DatasetManifest(
        dataset=coverage.dataset,
        rows=coverage.rows,
        weeks=coverage.weeks,
        max_week=coverage.max_week,
        game_count=len(coverage.game_ids),
        checksum=coverage.checksum,
        available=coverage.available,
        error=coverage.error,
    )


def input_checksum(datasets: dict[str, DatasetCoverage]) -> str:
    return combined_checksum({name: item.checksum for name, item in datasets.items()})


def snapshot_id_for(
    *,
    season: int,
    data_through_week: int | None,
    checksum: str,
    data_mode: str,
    upcoming_week: int | None = None,
    options_checksum: str = "",
) -> str:
    through = f"w{data_through_week}" if data_through_week is not None else "w0"
    slate = f"s{upcoming_week}" if upcoming_week is not None else "s0"
    mode = "partial" if data_mode == "partial_ftn_only" else "complete"
    suffix = f"-{options_checksum[:8]}" if options_checksum else ""
    return f"{season}-{through}-{slate}-{mode}-{checksum[:12]}{suffix}"


def load_manifest(path: Path) -> RefreshManifest | None:
    if not path.exists():
        return None
    return RefreshManifest.model_validate(json.loads(path.read_text()))


def write_manifest(path: Path, manifest: RefreshManifest) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(manifest.model_dump(), indent=2, sort_keys=True))
    tmp.replace(path)


def manifests_match(previous: RefreshManifest | None, current: RefreshManifest) -> bool:
    if previous is None:
        return False
    return previous.fingerprint() == current.fingerprint()
