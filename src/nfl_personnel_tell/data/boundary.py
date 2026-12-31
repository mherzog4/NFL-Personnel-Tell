"""Reject non-nflverse provenance and Fantasy Points Data artifacts."""

from __future__ import annotations

from pathlib import Path

from nfl_personnel_tell.data.sources import (
    ALLOWED_DATASETS,
    FORBIDDEN_FIELD_MARKERS,
    FORBIDDEN_PATH_MARKERS,
)


class DataBoundaryError(ValueError):
    """Raised when a non-allowlisted source or forbidden field is detected."""


def assert_nflverse_only(dataset: str, columns: list[str] | None = None) -> None:
    if dataset not in ALLOWED_DATASETS:
        raise DataBoundaryError(
            f"{dataset!r} is not an allowlisted nflverse dataset. "
            "This project loads only public nflverse tables."
        )
    if columns:
        lowered = [c.lower() for c in columns]
        for marker in FORBIDDEN_FIELD_MARKERS:
            if any(marker in col for col in lowered):
                raise DataBoundaryError(
                    f"Forbidden paywalled field marker {marker!r} found in columns"
                )


def scan_repo_boundary(root: Path) -> list[str]:
    """Return human-readable violations under root, ignoring .git and .venv."""

    violations: list[str] = []
    skip_parts = {
        ".git",
        ".venv",
        ".cache",
        "__pycache__",
        ".ruff_cache",
        ".pytest_cache",
        "node_modules",
        "dist",
        "coverage",
    }
    data_suffixes = {".csv", ".tsv", ".json"}
    web_suffixes = {".html", ".js", ".ts", ".tsx", ".css"}
    for path in root.rglob("*"):
        if any(part in skip_parts for part in path.parts):
            continue
        rel = path.relative_to(root).as_posix().lower()
        if any(marker in rel for marker in FORBIDDEN_PATH_MARKERS):
            violations.append(f"forbidden path: {path.relative_to(root)}")
        suffix = path.suffix.lower()
        if path.is_file() and suffix in {".csv", ".tsv", ".parquet", ".json"}:
            name = path.name.lower()
            if any(marker in name for marker in FORBIDDEN_PATH_MARKERS):
                violations.append(f"forbidden data file: {path.relative_to(root)}")
        scan_content = path.is_file() and (
            suffix in data_suffixes or (suffix in web_suffixes and "web" in path.parts)
        )
        if scan_content:
            try:
                text = path.read_text(errors="ignore").lower()
            except OSError:
                continue
            for marker in (*FORBIDDEN_FIELD_MARKERS, *FORBIDDEN_PATH_MARKERS):
                if marker in text:
                    violations.append(f"forbidden marker {marker!r} in {path.relative_to(root)}")
                    break
    return violations
