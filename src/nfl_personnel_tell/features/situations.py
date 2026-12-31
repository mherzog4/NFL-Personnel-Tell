"""Normalize down, distance, field zone, and score state."""

from __future__ import annotations

import polars as pl


def distance_bucket(ydstogo: int | None) -> str | None:
    if ydstogo is None:
        return None
    if ydstogo <= 3:
        return "short"
    if ydstogo <= 6:
        return "medium"
    return "long"


def field_zone(
    yardline_100: float | None,
    ydstogo: float | None,
    goal_to_go: int | float | None,
) -> str | None:
    if yardline_100 is None:
        return None
    gtg = bool(goal_to_go) or (
        ydstogo is not None and yardline_100 is not None and ydstogo >= yardline_100
    )
    if gtg:
        return "goal_to_go"
    if yardline_100 <= 20:
        return "red_zone"
    if yardline_100 >= 90:
        return "backed_up"
    if yardline_100 > 50:
        return "own_territory"
    if yardline_100 < 50:
        return "opponent_territory"
    return "midfield"


def score_state(diff: float | None) -> str | None:
    if diff is None:
        return None
    if diff > 0:
        return "leading"
    if diff < 0:
        return "trailing"
    return "tied"


def add_situation_columns(frame: pl.DataFrame) -> pl.DataFrame:
    """Add deterministic situational buckets used by the scanner."""

    cols = frame.columns
    down = pl.col("down").cast(pl.Int64, strict=False) if "down" in cols else pl.lit(None)
    ydstogo = pl.col("ydstogo").cast(pl.Int64, strict=False) if "ydstogo" in cols else pl.lit(None)
    yardline = (
        pl.col("yardline_100").cast(pl.Float64, strict=False)
        if "yardline_100" in cols
        else pl.lit(None)
    )
    diff = (
        pl.col("score_differential").cast(pl.Float64, strict=False)
        if "score_differential" in cols
        else pl.lit(None)
    )
    qtr = pl.col("qtr").cast(pl.Int64, strict=False) if "qtr" in cols else pl.lit(None)
    half_sec = (
        pl.col("half_seconds_remaining") if "half_seconds_remaining" in cols else pl.lit(None)
    )
    gtg_col = pl.col("goal_to_go") if "goal_to_go" in cols else pl.lit(0)

    distance = (
        pl.when(ydstogo.is_null())
        .then(None)
        .when(ydstogo <= 3)
        .then(pl.lit("short"))
        .when(ydstogo <= 6)
        .then(pl.lit("medium"))
        .otherwise(pl.lit("long"))
    )
    goal_to_go = (gtg_col.fill_null(0) == 1) | (
        ydstogo.is_not_null() & yardline.is_not_null() & (ydstogo >= yardline)
    )
    zone = (
        pl.when(yardline.is_null())
        .then(None)
        .when(goal_to_go)
        .then(pl.lit("goal_to_go"))
        .when(yardline <= 20)
        .then(pl.lit("red_zone"))
        .when(yardline >= 90)
        .then(pl.lit("backed_up"))
        .when(yardline > 50)
        .then(pl.lit("own_territory"))
        .when(yardline < 50)
        .then(pl.lit("opponent_territory"))
        .otherwise(pl.lit("midfield"))
    )
    state = (
        pl.when(diff.is_null())
        .then(None)
        .when(diff > 0)
        .then(pl.lit("leading"))
        .when(diff < 0)
        .then(pl.lit("trailing"))
        .otherwise(pl.lit("tied"))
    )
    two_minute = half_sec.is_not_null() & (half_sec <= 120)
    one_score = diff.is_not_null() & (diff.abs() <= 8)
    neutral = qtr.is_not_null() & (qtr <= 3) & one_score & ~two_minute.fill_null(False)

    return frame.with_columns(
        pl.when(down.is_in([1, 2]))
        .then(pl.lit("early_down"))
        .when(down == 3)
        .then(pl.lit("third_down"))
        .when(down == 4)
        .then(pl.lit("fourth_down"))
        .otherwise(None)
        .alias("down_bucket"),
        distance.alias("distance_bucket"),
        zone.alias("field_zone"),
        state.alias("score_state"),
        (down.is_in([1, 2])).alias("is_early_down"),
        (down == 3).alias("is_third_down"),
        ((down == 3) & (ydstogo <= 3)).alias("is_third_short"),
        ((down == 3) & ydstogo.is_between(4, 6)).alias("is_third_medium"),
        ((down == 3) & (ydstogo >= 7)).alias("is_third_long"),
        (yardline <= 20).alias("is_red_zone"),
        goal_to_go.alias("is_goal_to_go"),
        (yardline >= 90).alias("is_backed_up"),
        one_score.alias("is_one_score"),
        two_minute.alias("is_two_minute"),
        neutral.alias("is_neutral"),
    )
