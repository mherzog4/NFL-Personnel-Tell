"""Coerce live nflverse column types onto the engine's expected schema."""

from __future__ import annotations

import polars as pl

# nflverse pbp ships many integer-coded fields as Float64. Polars 2+ refuses
# mixed-type `is_in` checks, so these columns must be integral before filters.
INT_COLUMNS = (
    "play_id",
    "season",
    "week",
    "down",
    "ydstogo",
    "yardline_100",
    "qtr",
    "goal_to_go",
    "n_offense",
    "n_defense",
    "shotgun",
    "no_huddle",
    "special",
    "qb_dropback",
    "qb_scramble",
    "qb_kneel",
    "qb_spike",
    "rush",
    "pass_attempt",
    "sack",
    "penalty",
    "aborted_play",
    "play_deleted",
    "two_point_attempt",
    "n_offense_backfield",
    "n_blitzers",
    "n_pass_rushers",
)

BOOL_COLUMNS = (
    "is_motion",
    "is_play_action",
    "is_screen_pass",
    "is_rpo",
    "is_no_huddle",
    "is_trick_play",
    "is_qb_sneak",
)


def _cast_int(frame: pl.DataFrame, column: str) -> pl.Expr:
    return pl.col(column).cast(pl.Int64, strict=False).alias(column)


def _cast_bool(frame: pl.DataFrame, column: str) -> pl.Expr | None:
    dtype = frame.schema[column]
    if dtype == pl.Boolean:
        return None
    if dtype in {pl.Int8, pl.Int16, pl.Int32, pl.Int64, pl.UInt8, pl.UInt16, pl.UInt32, pl.UInt64}:
        return pl.col(column).cast(pl.Int64, strict=False).eq(1).alias(column)
    if dtype in {pl.Float32, pl.Float64}:
        return (
            pl.when(pl.col(column).is_null())
            .then(None)
            .otherwise(pl.col(column).cast(pl.Int64, strict=False).eq(1))
            .alias(column)
        )
    if dtype == pl.Utf8:
        lowered = pl.col(column).str.to_lowercase()
        return (
            pl.when(pl.col(column).is_null())
            .then(None)
            .when(lowered.is_in(["true", "t", "1", "yes"]))
            .then(True)
            .when(lowered.is_in(["false", "f", "0", "no"]))
            .then(False)
            .otherwise(None)
            .alias(column)
        )
    return None


def normalize_play_frame(frame: pl.DataFrame) -> pl.DataFrame:
    """Return a copy with stable integer keys, downs, and binary flags."""

    if frame.is_empty():
        return frame
    exprs: list[pl.Expr] = []
    for column in INT_COLUMNS:
        if column in frame.columns and frame.schema[column] != pl.Int64:
            exprs.append(_cast_int(frame, column))
    for column in BOOL_COLUMNS:
        if column in frame.columns:
            expr = _cast_bool(frame, column)
            if expr is not None:
                exprs.append(expr)
    if "game_id" in frame.columns and frame.schema["game_id"] != pl.Utf8:
        exprs.append(pl.col("game_id").cast(pl.Utf8).alias("game_id"))
    if not exprs:
        return frame
    return frame.with_columns(exprs)
