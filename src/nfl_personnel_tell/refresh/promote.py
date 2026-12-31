"""Stage outputs and atomically promote a successful snapshot."""

from __future__ import annotations

import shutil
from pathlib import Path


class PromotionError(RuntimeError):
    """Raised when a staged snapshot cannot be promoted."""


def prepare_staging(staging_root: Path, run_id: str) -> Path:
    staging = staging_root / run_id
    if staging.exists():
        shutil.rmtree(staging)
    staging.mkdir(parents=True, exist_ok=True)
    return staging


def _replace_dir(source: Path, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".tmp")
    backup = dest.with_name(dest.name + ".bak")
    if tmp.exists():
        shutil.rmtree(tmp)
    if backup.exists():
        shutil.rmtree(backup)
    shutil.copytree(source, tmp)
    if dest.exists():
        dest.replace(backup)
    tmp.replace(dest)
    if backup.exists():
        shutil.rmtree(backup)


def promote_snapshot(
    staging: Path,
    *,
    snapshot_root: Path,
    snapshot_id: str,
) -> dict[str, Path]:
    """Copy a validated staging tree into versions/ and current/ atomically."""

    if not staging.exists():
        raise PromotionError(f"Staging directory missing: {staging}")
    versions = snapshot_root / "versions"
    current = snapshot_root / "current"
    version_dir = versions / snapshot_id
    versions.mkdir(parents=True, exist_ok=True)

    version_tmp = versions / f"{snapshot_id}.tmp"
    if version_tmp.exists():
        shutil.rmtree(version_tmp)
    shutil.copytree(staging, version_tmp)
    if version_dir.exists():
        shutil.rmtree(version_dir)
    version_tmp.replace(version_dir)
    _replace_dir(version_dir, current)
    return {"current": current, "version": version_dir}


def preserve_current(snapshot_root: Path) -> Path | None:
    current = snapshot_root / "current"
    return current if current.exists() else None
