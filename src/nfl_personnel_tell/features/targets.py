"""Tell targets and documented denominators."""

from __future__ import annotations

import polars as pl


def _flag(frame: pl.DataFrame, name: str) -> pl.Expr:
    if name not in frame.columns:
        return pl.lit(None)
    return pl.col(name)


def add_target_columns(frame: pl.DataFrame) -> pl.DataFrame:
    """Attach binary targets. Missing charting stays null."""

    qb_dropback = _flag(frame, "qb_dropback").fill_null(0)
    rush = _flag(frame, "rush").fill_null(0)
    qb_scramble = _flag(frame, "qb_scramble").fill_null(0)
    qb_kneel = _flag(frame, "qb_kneel").fill_null(0)
    qb_spike = _flag(frame, "qb_spike").fill_null(0)

    designed_run = (rush == 1) & (qb_scramble != 1) & (qb_kneel != 1)
    pass_call = (qb_dropback == 1) | (qb_scramble == 1)
    eligible_rp = pass_call | designed_run

    target_pass = (
        pl.when(~eligible_rp).then(None).when(pass_call).then(1).otherwise(0).cast(pl.Int8)
    )

    has_ftn = "is_screen_pass" in frame.columns
    if has_ftn:
        screen = (
            pl.when(pl.col("is_screen_pass").is_null() | ~pass_call)
            .then(None)
            .when(pl.col("is_screen_pass"))
            .then(1)
            .otherwise(0)
            .cast(pl.Int8)
        )
        play_action = (
            pl.when(pl.col("is_play_action").is_null() | ~pass_call)
            .then(None)
            .when(pl.col("is_play_action"))
            .then(1)
            .otherwise(0)
            .cast(pl.Int8)
        )
        rpo = (
            pl.when(pl.col("is_rpo").is_null() | ~eligible_rp)
            .then(None)
            .when(pl.col("is_rpo"))
            .then(1)
            .otherwise(0)
            .cast(pl.Int8)
        )
        blitz = (
            pl.when(pl.col("n_blitzers").is_null() | ~pass_call)
            .then(None)
            .when(pl.col("n_blitzers") >= 1)
            .then(1)
            .otherwise(0)
            .cast(pl.Int8)
        )
    else:
        screen = pl.lit(None).cast(pl.Int8)
        play_action = pl.lit(None).cast(pl.Int8)
        rpo = pl.lit(None).cast(pl.Int8)
        blitz = pl.lit(None).cast(pl.Int8)

    return frame.with_columns(
        designed_run.alias("is_designed_run"),
        pass_call.alias("is_pass_call"),
        (qb_scramble == 1).alias("is_scramble"),
        ((qb_kneel == 1) | (qb_spike == 1)).alias("is_kneel_or_spike"),
        target_pass.alias("target_pass"),
        screen.alias("target_screen"),
        play_action.alias("target_play_action"),
        rpo.alias("target_rpo"),
        blitz.alias("target_blitz"),
    )


TARGET_DENOMINATORS = {
    "pass": "Eligible run/pass snaps. Pass = dropback or scramble; run = designed rush.",
    "screen": "Dropbacks with FTN screen charting present.",
    "play_action": "Dropbacks with FTN play-action charting present.",
    "rpo": "Eligible run/pass snaps with FTN RPO charting present.",
    "blitz": "Opponent dropbacks with FTN n_blitzers present; unit is the defensive team.",
}
