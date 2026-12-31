"""Schema, coverage, citation, licensing, and boundary checks before promotion."""

from __future__ import annotations

import json
from pathlib import Path

import polars as pl

from nfl_personnel_tell.data.boundary import scan_repo_boundary
from nfl_personnel_tell.data.sources import FORBIDDEN_FIELD_MARKERS, FORBIDDEN_PATH_MARKERS
from nfl_personnel_tell.explorer.schema import SCHEMA_VERSION, ExplorerManifest, TeamChunk
from nfl_personnel_tell.explorer.teams import NFL_TEAMS
from nfl_personnel_tell.models import ScanResult
from nfl_personnel_tell.refresh.manifest import RefreshManifest


class ValidationError(ValueError):
    """Raised when a staged snapshot fails a publication check."""


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text())


def validate_citations(result: ScanResult) -> list[str]:
    errors: list[str] = []
    for tell in result.tells:
        if not tell.surfaced:
            continue
        if not tell.citations:
            errors.append(f"Surfaced tell {tell.team} {tell.cue} is missing film citations")
            continue
        for cite in tell.citations:
            if not cite.game_id or cite.play_id is None:
                errors.append(
                    f"Tell {tell.team} {tell.cue} has a citation without game_id + play_id"
                )
    return errors


def validate_licensing(staging: Path) -> list[str]:
    errors: list[str] = []
    manifest_path = staging / "explorer" / "manifest.json"
    if not manifest_path.exists():
        return ["Explorer manifest missing for licensing check"]
    payload = _load_json(manifest_path)
    blob = json.dumps(payload)
    if "nflverse" not in blob.lower():
        errors.append("Explorer manifest is missing nflverse attribution")
    if "CC-BY-SA 4.0" not in blob and "CC-BY-SA-4.0" not in blob:
        errors.append("Explorer manifest is missing CC-BY-SA 4.0 licensing")
    scan_path = staging / "scan" / "tells.json"
    if scan_path.exists():
        scan_blob = scan_path.read_text()
        if "nflverse" not in scan_blob.lower():
            errors.append("Scan export is missing nflverse attribution")
    return errors


def validate_explorer_schema(staging: Path) -> list[str]:
    errors: list[str] = []
    explorer = staging / "explorer"
    manifest_path = explorer / "manifest.json"
    if not manifest_path.exists():
        return ["explorer/manifest.json is missing"]
    try:
        manifest = ExplorerManifest.model_validate(_load_json(manifest_path))
    except Exception as exc:
        return [f"Explorer manifest schema invalid: {exc}"]
    if manifest.schema_version != SCHEMA_VERSION:
        errors.append(f"Unexpected explorer schema_version {manifest.schema_version}")
    if len(manifest.teams) != 32:
        errors.append(f"Explorer manifest lists {len(manifest.teams)} teams; expected 32")
    for team in NFL_TEAMS:
        chunk_path = explorer / "teams" / f"{team}.json"
        if not chunk_path.exists():
            errors.append(f"Missing explorer chunk for {team}")
            continue
        try:
            chunk = TeamChunk.model_validate(_load_json(chunk_path))
        except Exception as exc:
            errors.append(f"Explorer chunk {team} schema invalid: {exc}")
            continue
        if chunk.team != team:
            errors.append(f"Explorer chunk {team} has team={chunk.team}")
        if chunk.snapshot_id != manifest.snapshot_id:
            errors.append(f"Explorer chunk {team} snapshot_id mismatch")
    return errors


def validate_coverage(
    staging: Path,
    manifest: RefreshManifest,
    *,
    partial: bool,
) -> list[str]:
    errors: list[str] = []
    features_path = staging / "features.parquet"
    if manifest.data_through_week and not features_path.exists():
        errors.append("features.parquet missing from staged snapshot")
        return errors
    if not features_path.exists():
        return errors
    features = pl.read_parquet(features_path)
    if manifest.data_through_week and features.is_empty():
        errors.append("Feature table is empty despite completed games")
    pbp = manifest.datasets.get("pbp")
    if manifest.data_through_week and pbp and manifest.data_through_week not in pbp.weeks:
        errors.append("pbp coverage does not include the latest completed week")
    if not partial:
        participation = manifest.datasets.get("participation")
        ftn = manifest.datasets.get("ftn_charting")
        if manifest.data_through_week:
            if not participation or manifest.data_through_week not in participation.weeks:
                errors.append("Complete snapshot is missing participation coverage")
            if not ftn or manifest.data_through_week not in ftn.weeks:
                errors.append("Complete snapshot is missing FTN charting coverage")
    return errors


def validate_no_invented_personnel(staging: Path, *, partial: bool) -> list[str]:
    if not partial:
        return []
    features_path = staging / "features.parquet"
    if not features_path.exists():
        return ["Partial snapshot is missing features.parquet"]
    features = pl.read_parquet(features_path)
    errors: list[str] = []
    if "lineup_known" in features.columns:
        unknown = features.filter(~pl.col("lineup_known"))
        if unknown.height and "offense_player_ids" in unknown.columns:
            invented = unknown.filter(pl.col("offense_player_ids").list.len() > 0)
            if invented.height:
                errors.append("Partial snapshot invented personnel player ids")
        if unknown.height and "personnel_group" in unknown.columns:
            invented_groups = unknown.filter(
                pl.col("personnel_group").is_not_null() & (pl.col("personnel_group") != "UNK")
            )
            if invented_groups.height:
                errors.append("Partial snapshot invented personnel groupings")
    refresh_manifest = staging / "refresh_manifest.json"
    if refresh_manifest.exists():
        payload = _load_json(refresh_manifest)
        if not payload.get("partial"):
            errors.append("Partial snapshot is not labeled partial in refresh_manifest.json")
        if payload.get("data_mode") != "partial_ftn_only":
            errors.append("Partial snapshot data_mode is not partial_ftn_only")
    briefs = staging / "briefs"
    if briefs.exists():
        labeled = False
        for path in briefs.rglob("*.md"):
            text = path.read_text().lower()
            if "partial" in text and "not imputed" in text:
                labeled = True
                break
        if list(briefs.rglob("*.md")) and not labeled:
            errors.append("Partial briefs are missing the partial-mode label")
    return errors


def scan_staging_boundary(staging: Path) -> list[str]:
    """Scan staged outputs even when the snapshot directory is gitignored."""

    violations: list[str] = []
    if not staging.exists():
        return ["staging directory is missing"]
    for path in staging.rglob("*"):
        rel = path.relative_to(staging).as_posix()
        rel_lower = rel.lower()
        if any(marker in rel_lower for marker in FORBIDDEN_PATH_MARKERS):
            violations.append(f"forbidden path: {rel}")
        if not path.is_file():
            continue
        if path.suffix.lower() not in {".csv", ".tsv", ".json", ".md", ".html", ".txt"}:
            continue
        try:
            text = path.read_text(errors="ignore").lower()
        except OSError:
            continue
        for marker in (*FORBIDDEN_FIELD_MARKERS, *FORBIDDEN_PATH_MARKERS):
            if marker in text:
                violations.append(f"forbidden marker {marker!r} in {rel}")
                break
    return violations


def validate_boundary(staging: Path, repo_root: Path) -> list[str]:
    errors = [f"staging: {item}" for item in scan_staging_boundary(staging)]
    errors.extend(f"repo: {item}" for item in scan_repo_boundary(repo_root))
    return errors


def validate_staging(
    staging: Path,
    *,
    manifest: RefreshManifest,
    scan: ScanResult,
    repo_root: Path,
    partial: bool,
) -> None:
    errors: list[str] = []
    errors.extend(validate_explorer_schema(staging))
    errors.extend(validate_coverage(staging, manifest, partial=partial))
    errors.extend(validate_citations(scan))
    errors.extend(validate_licensing(staging))
    errors.extend(validate_no_invented_personnel(staging, partial=partial))
    errors.extend(validate_boundary(staging, repo_root))
    scan_path = staging / "scan" / "tells.json"
    if not scan_path.exists():
        errors.append("scan/tells.json missing from staged snapshot")
    refresh_path = staging / "refresh_manifest.json"
    if not refresh_path.exists():
        errors.append("refresh_manifest.json missing from staged snapshot")
    if errors:
        raise ValidationError("; ".join(errors))
