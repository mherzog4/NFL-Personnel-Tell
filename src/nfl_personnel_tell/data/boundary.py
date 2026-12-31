"""Reject non-nflverse provenance and Fantasy Points Data artifacts."""

from __future__ import annotations

import subprocess
from pathlib import Path

from nfl_personnel_tell.data.sources import (
    ALLOWED_DATASETS,
    FORBIDDEN_FIELD_MARKERS,
    FORBIDDEN_PATH_MARKERS,
)

SKIP_PARTS = {
    ".git",
    ".venv",
    ".cache",
    "__pycache__",
    ".ruff_cache",
    ".pytest_cache",
    "node_modules",
    "coverage",
}
DATA_SUFFIXES = {".csv", ".tsv", ".json"}
WEB_SUFFIXES = {".html", ".js", ".ts", ".tsx", ".css"}
CARD_SUFFIXES = {".svg"}
PRIVATE_DIR_NAMES = {"private", "local-private"}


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


def _git_lines(root: Path, args: list[str]) -> set[str] | None:
    try:
        output = subprocess.check_output(
            ["git", "-C", str(root), *args],
            stderr=subprocess.DEVNULL,
        )
    except (OSError, subprocess.CalledProcessError):
        return None
    if not output:
        return set()
    text = output.decode("utf-8", "ignore")
    if "\0" in text:
        return {item for item in text.split("\0") if item}
    return {item for item in text.splitlines() if item}


def _scan_file(path: Path, root: Path, violations: list[str]) -> None:
    rel_path = path.relative_to(root)
    rel_lower = rel_path.as_posix().lower()
    if any(marker in rel_lower for marker in FORBIDDEN_PATH_MARKERS):
        violations.append(f"forbidden path: {rel_path}")
    suffix = path.suffix.lower()
    if path.is_file() and suffix in {".csv", ".tsv", ".parquet", ".json"}:
        name = path.name.lower()
        if any(marker in name for marker in FORBIDDEN_PATH_MARKERS):
            violations.append(f"forbidden data file: {rel_path}")
    scan_content = path.is_file() and (
        suffix in DATA_SUFFIXES
        or (suffix in WEB_SUFFIXES and "web" in path.parts)
        or suffix in CARD_SUFFIXES
        or path.name.endswith(".alt.txt")
        or path.name.endswith(".caption.txt")
    )
    if not scan_content:
        return
    try:
        text = path.read_text(errors="ignore").lower()
    except OSError:
        return
    for marker in (*FORBIDDEN_FIELD_MARKERS, *FORBIDDEN_PATH_MARKERS):
        if marker in text:
            violations.append(f"forbidden marker {marker!r} in {rel_path}")
            break


def scan_repo_boundary(root: Path) -> list[str]:
    """Return human-readable violations under root, ignoring .git and .venv.

    Local private work may live in gitignored directories. Tracked files and
    public build artifacts are still scanned and must stay nflverse-only.
    """

    violations: list[str] = []
    tracked = _git_lines(root, ["ls-files", "-z"])
    ignored_untracked = _git_lines(root, ["ls-files", "-o", "-i", "--exclude-standard", "-z"])

    for path in root.rglob("*"):
        if any(part in SKIP_PARTS for part in path.parts):
            continue
        rel_path = path.relative_to(root)
        if rel_path.parts and rel_path.parts[0] in {"dist", "build"}:
            continue
        rel = rel_path.as_posix()
        is_tracked = tracked is not None and rel in tracked
        in_private_dir = any(part.lower() in PRIVATE_DIR_NAMES for part in rel_path.parts)
        ignored = ignored_untracked is not None and rel in ignored_untracked
        public_asset = bool(rel_path.parts) and rel_path.parts[0] == "web"
        if not is_tracked and (in_private_dir or (ignored and not public_asset)):
            continue
        if is_tracked and in_private_dir:
            violations.append(f"tracked private path: {rel_path}")
        if path.is_file() or any(marker in rel.lower() for marker in FORBIDDEN_PATH_MARKERS):
            _scan_file(path, root, violations)

    dist = root / "web" / "dist"
    if dist.is_dir():
        for path in dist.rglob("*"):
            if path.is_file():
                _scan_file(path, root, violations)

    seen: set[str] = set()
    ordered: list[str] = []
    for item in violations:
        if item not in seen:
            seen.add(item)
            ordered.append(item)
    return ordered
