"""Stage outputs and atomically promote a successful snapshot."""

from __future__ import annotations

import os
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


def _point_current(snapshot_root: Path, version_dir: Path) -> Path:
    current = snapshot_root / "current"
    tmp = snapshot_root / "current.tmp"
    if tmp.exists() or tmp.is_symlink():
        tmp.unlink()
    tmp.symlink_to(version_dir.resolve())
    if current.exists() and not current.is_symlink():
        legacy = snapshot_root / "current.legacy"
        if legacy.exists():
            shutil.rmtree(legacy)
        current.replace(legacy)
    os.replace(tmp, current)
    return current


def promote_snapshot(
    staging: Path,
    *,
    snapshot_root: Path,
    snapshot_id: str,
) -> dict[str, Path]:
    """Publish an immutable version tree and atomically retarget current."""

    if not staging.exists():
        raise PromotionError(f"Staging directory missing: {staging}")
    versions = snapshot_root / "versions"
    version_dir = versions / snapshot_id
    versions.mkdir(parents=True, exist_ok=True)

    version_tmp = versions / f"{snapshot_id}.tmp"
    if version_tmp.exists():
        shutil.rmtree(version_tmp)
    shutil.copytree(staging, version_tmp)
    if version_dir.exists():
        shutil.rmtree(version_dir)
    version_tmp.replace(version_dir)
    current = _point_current(snapshot_root, version_dir)
    return {"current": current, "version": version_dir}


def preserve_current(snapshot_root: Path) -> Path | None:
    current = snapshot_root / "current"
    if current.exists() or current.is_symlink():
        return current
    legacy = snapshot_root / "current.legacy"
    if legacy.exists():
        return legacy
    return None
