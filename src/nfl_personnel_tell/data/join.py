"""Normalize join keys and attach participation / FTN charting to pbp."""

from __future__ import annotations

from dataclasses import dataclass

import polars as pl

from nfl_personnel_tell.data.normalize import normalize_play_frame

PLAY_KEY = ["game_id", "play_id"]


@dataclass
class JoinCoverage:
    pbp_plays: int
    joined_participation: int
    joined_ftn: int
    duplicate_pbp_keys: int
    duplicate_participation_keys: int
    duplicate_ftn_keys: int


def _cast_play_id(frame: pl.DataFrame) -> pl.DataFrame:
    if "play_id" not in frame.columns:
        return frame
    return frame.with_columns(pl.col("play_id").cast(pl.Int64, strict=False))


def normalize_keys(frame: pl.DataFrame, *, source: str) -> pl.DataFrame:
    """Map source-specific identifiers onto canonical game_id + play_id."""

    out = frame
    rename: dict[str, str] = {}
    if "game_id" not in out.columns and "nflverse_game_id" in out.columns:
        rename["nflverse_game_id"] = "game_id"
    if source == "ftn_charting":
        if "play_id" not in out.columns and "nflverse_play_id" in out.columns:
            rename["nflverse_play_id"] = "play_id"
        elif "nflverse_play_id" in out.columns and "play_id" in out.columns:
            out = out.drop("play_id")
            rename["nflverse_play_id"] = "play_id"
    if rename:
        out = out.rename(rename)
    if "game_id" not in out.columns or "play_id" not in out.columns:
        raise ValueError(f"{source} is missing game_id/play_id after key normalization")
    return normalize_play_frame(_cast_play_id(out))


def _duplicate_count(frame: pl.DataFrame) -> int:
    if frame.is_empty():
        return 0
    return int(frame.height - frame.unique(subset=PLAY_KEY).height)


def _dedupe(frame: pl.DataFrame) -> pl.DataFrame:
    return frame.unique(subset=PLAY_KEY, keep="first")


def join_play_tables(
    pbp: pl.DataFrame,
    participation: pl.DataFrame | None = None,
    ftn_charting: pl.DataFrame | None = None,
) -> tuple[pl.DataFrame, JoinCoverage]:
    """Left-join participation and FTN onto pbp with validated play keys."""

    pbp_n = normalize_keys(pbp, source="pbp")
    dup_pbp = _duplicate_count(pbp_n)
    pbp_n = _dedupe(pbp_n)

    joined = pbp_n
    dup_part = 0
    joined_part = 0
    if participation is not None and not participation.is_empty():
        part = _dedupe(normalize_keys(participation, source="participation"))
        dup_part = _duplicate_count(normalize_keys(participation, source="participation"))
        part_cols = [c for c in part.columns if c not in joined.columns or c in PLAY_KEY]
        joined = joined.join(part.select(part_cols), on=PLAY_KEY, how="left")
        marker = "offense_players" if "offense_players" in joined.columns else "n_offense"
        if marker in joined.columns:
            joined_part = int(joined[marker].is_not_null().sum())

    dup_ftn = 0
    joined_ftn = 0
    if ftn_charting is not None and not ftn_charting.is_empty():
        ftn_raw = normalize_keys(ftn_charting, source="ftn_charting")
        dup_ftn = _duplicate_count(ftn_raw)
        ftn = _dedupe(ftn_raw)
        ftn_cols = [c for c in ftn.columns if c not in joined.columns or c in PLAY_KEY]
        joined = joined.join(ftn.select(ftn_cols), on=PLAY_KEY, how="left")
        marker = "is_play_action" if "is_play_action" in joined.columns else "is_motion"
        if marker in joined.columns:
            joined_ftn = int(joined[marker].is_not_null().sum())

    coverage = JoinCoverage(
        pbp_plays=pbp_n.height,
        joined_participation=joined_part,
        joined_ftn=joined_ftn,
        duplicate_pbp_keys=dup_pbp,
        duplicate_participation_keys=dup_part,
        duplicate_ftn_keys=dup_ftn,
    )
    return normalize_play_frame(joined), coverage
