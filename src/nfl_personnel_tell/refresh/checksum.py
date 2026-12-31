"""Stable content checksums for nflverse tables."""

from __future__ import annotations

import hashlib

import polars as pl


def frame_checksum(frame: pl.DataFrame | None) -> str:
    """Hash table contents independently of parquet metadata."""

    digest = hashlib.sha256()
    if frame is None or frame.is_empty():
        digest.update(b"empty")
        return digest.hexdigest()

    columns = sorted(frame.columns)
    ordered = frame.select(columns)
    sort_cols = [col for col in ("season", "week", "game_id", "play_id") if col in ordered.columns]
    if sort_cols:
        ordered = ordered.sort(sort_cols)
    digest.update(",".join(columns).encode())
    digest.update(str(ordered.height).encode())
    hashed = ordered.hash_rows(seed=0)
    digest.update(hashed.to_numpy().tobytes())
    return digest.hexdigest()


def combined_checksum(parts: dict[str, str]) -> str:
    digest = hashlib.sha256()
    for key in sorted(parts):
        digest.update(key.encode())
        digest.update(b":")
        digest.update(parts[key].encode())
        digest.update(b"\n")
    return digest.hexdigest()
