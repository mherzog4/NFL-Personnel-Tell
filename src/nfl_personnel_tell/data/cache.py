"""Local parquet cache with atomic writes and a provenance manifest."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import polars as pl

from nfl_personnel_tell.data.sources import dataset_license


class CacheMissError(FileNotFoundError):
    """Raised when offline mode cannot find a cached dataset."""


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


class ParquetCache:
    def __init__(self, root: Path) -> None:
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.manifest_path = self.root / "manifest.json"

    def dataset_path(self, dataset: str, season: int | None) -> Path:
        if season is None:
            return self.root / dataset / f"{dataset}.parquet"
        return self.root / dataset / f"{season}.parquet"

    def exists(self, dataset: str, season: int | None) -> bool:
        return self.dataset_path(dataset, season).exists()

    def read(self, dataset: str, season: int | None) -> pl.DataFrame:
        path = self.dataset_path(dataset, season)
        if not path.exists():
            raise CacheMissError(f"No cached parquet for {dataset} season={season}")
        return pl.read_parquet(path)

    def write(
        self,
        dataset: str,
        season: int | None,
        frame: pl.DataFrame,
        *,
        source: str = "nflverse",
    ) -> Path:
        path = self.dataset_path(dataset, season)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".parquet.tmp")
        frame.write_parquet(tmp)
        tmp.replace(path)
        self._update_manifest(dataset, season, path, frame, source=source)
        return path

    def _load_manifest(self) -> dict[str, Any]:
        if not self.manifest_path.exists():
            return {"datasets": {}}
        return json.loads(self.manifest_path.read_text())

    def _update_manifest(
        self,
        dataset: str,
        season: int | None,
        path: Path,
        frame: pl.DataFrame,
        *,
        source: str,
    ) -> None:
        manifest = self._load_manifest()
        key = dataset if season is None else f"{dataset}:{season}"
        weeks: list[int] = []
        if "week" in frame.columns:
            weeks = sorted({int(w) for w in frame["week"].drop_nulls().to_list()})
        manifest["datasets"][key] = {
            "dataset": dataset,
            "season": season,
            "source": source,
            "retrieved_at": datetime.now(UTC).isoformat(),
            "row_count": frame.height,
            "checksum_sha256": _sha256_file(path),
            "weeks": weeks,
            "license": dataset_license(dataset, season),
            "path": str(path.relative_to(self.root)),
        }
        tmp = self.manifest_path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(manifest, indent=2, sort_keys=True))
        tmp.replace(self.manifest_path)
