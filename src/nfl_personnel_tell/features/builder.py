"""Build a deterministic one-row-per-snap feature table."""

from __future__ import annotations

import polars as pl

from nfl_personnel_tell.data.normalize import normalize_play_frame
from nfl_personnel_tell.features.personnel import parse_offense_personnel, parse_player_lists
from nfl_personnel_tell.features.situations import add_situation_columns
from nfl_personnel_tell.features.targets import add_target_columns

FEATURE_COLUMNS = [
    "game_id",
    "play_id",
    "season",
    "week",
    "posteam",
    "defteam",
    "qtr",
    "clock",
    "down",
    "ydstogo",
    "yardline_100",
    "score_differential",
    "desc",
    "personnel_group",
    "personnel_detail",
    "n_rb",
    "n_te",
    "n_wr",
    "n_ol",
    "valid_11",
    "lineup_known",
    "offense_player_ids",
    "offense_positions",
    "offense_names",
    "formation",
    "qb_location",
    "n_offense_backfield",
    "is_empty",
    "is_motion",
    "shotgun",
    "down_bucket",
    "distance_bucket",
    "field_zone",
    "score_state",
    "is_early_down",
    "is_third_down",
    "is_third_short",
    "is_third_medium",
    "is_third_long",
    "is_red_zone",
    "is_goal_to_go",
    "is_backed_up",
    "is_one_score",
    "is_two_minute",
    "is_neutral",
    "target_pass",
    "target_screen",
    "target_play_action",
    "target_rpo",
    "target_blitz",
    "is_designed_run",
    "is_pass_call",
    "is_scramble",
]

POST_SNAP_LEAK_COLUMNS = {
    "route",
    "defense_coverage_type",
    "defense_man_zone_type",
    "was_pressure",
    "time_to_throw",
    "epa",
    "yards_gained",
    "success",
    "air_yards",
    "is_interception_worthy",
    "is_catchable_ball",
    "is_contested_ball",
    "is_created_reception",
    "is_drop",
    "read_thrown",
}


def _eligible_mask(frame: pl.DataFrame) -> pl.Expr:
    play_type = pl.col("play_type") if "play_type" in frame.columns else pl.lit("pass")
    special = pl.col("special").fill_null(0) if "special" in frame.columns else pl.lit(0)
    kneel = pl.col("qb_kneel").fill_null(0) if "qb_kneel" in frame.columns else pl.lit(0)
    spike = pl.col("qb_spike").fill_null(0) if "qb_spike" in frame.columns else pl.lit(0)
    two_pt = (
        pl.col("two_point_attempt").fill_null(0)
        if "two_point_attempt" in frame.columns
        else pl.lit(0)
    )
    aborted = pl.col("aborted_play").fill_null(0) if "aborted_play" in frame.columns else pl.lit(0)
    deleted = pl.col("play_deleted").fill_null(0) if "play_deleted" in frame.columns else pl.lit(0)
    down = pl.col("down")
    return (
        down.is_in([1, 2, 3, 4])
        & play_type.is_in(["pass", "run", "qb_scramble"])
        & (special != 1)
        & (kneel != 1)
        & (spike != 1)
        & (two_pt != 1)
        & (aborted != 1)
        & (deleted != 1)
        & pl.col("posteam").is_not_null()
    )


def _formation_expr(frame: pl.DataFrame) -> pl.Expr:
    if "offense_formation" in frame.columns:
        base = pl.col("offense_formation")
    elif "qb_location" in frame.columns:
        base = (
            pl.when(pl.col("qb_location") == "S")
            .then(pl.lit("SHOTGUN"))
            .when(pl.col("qb_location") == "P")
            .then(pl.lit("PISTOL"))
            .when(pl.col("qb_location") == "U")
            .then(pl.lit("UNDER CENTER"))
            .otherwise(None)
        )
    elif "shotgun" in frame.columns:
        base = (
            pl.when(pl.col("shotgun") == 1)
            .then(pl.lit("SHOTGUN"))
            .otherwise(pl.lit("UNDER CENTER"))
        )
    else:
        base = pl.lit(None)
    return base.alias("formation")


def _roster_lookup(
    rosters: pl.DataFrame | None,
) -> dict[tuple[int, int, str, str], tuple[str, str]]:
    lookup: dict[tuple[int, int, str, str], tuple[str, str]] = {}
    if rosters is None or rosters.is_empty():
        return lookup
    id_col = "gsis_id" if "gsis_id" in rosters.columns else None
    if id_col is None:
        return lookup
    pos_col = "position" if "position" in rosters.columns else None
    name_col = "full_name" if "full_name" in rosters.columns else None
    for row in rosters.iter_rows(named=True):
        player_id = row.get(id_col)
        season = row.get("season")
        week = row.get("week")
        team = row.get("team")
        if not player_id or season is None or week is None or not team:
            continue
        pos = str(row.get(pos_col) or "") if pos_col else ""
        name = str(row.get(name_col) or "") if name_col else ""
        lookup[(int(season), int(week), str(team), str(player_id))] = (pos, name)
    return lookup


def _fill_from_rosters(
    ids: list[str],
    positions: list[str],
    names: list[str],
    lookup: dict[tuple[int, int, str, str], tuple[str, str]],
    *,
    season: int | None,
    week: int | None,
    team: str | None,
) -> tuple[list[str], list[str]]:
    if not ids or season is None or week is None or not team or not lookup:
        return positions, names
    filled_pos = list(positions)
    filled_names = list(names)
    if len(filled_pos) < len(ids):
        filled_pos.extend([""] * (len(ids) - len(filled_pos)))
    if len(filled_names) < len(ids):
        filled_names.extend([""] * (len(ids) - len(filled_names)))
    for idx, player_id in enumerate(ids):
        info = lookup.get((int(season), int(week), str(team), player_id))
        if not info:
            continue
        pos, name = info
        if not filled_pos[idx] and pos:
            filled_pos[idx] = pos
        if not filled_names[idx] and name:
            filled_names[idx] = name
    return filled_pos, filled_names


def build_feature_table(
    joined: pl.DataFrame,
    *,
    require_11: bool = True,
    rosters_weekly: pl.DataFrame | None = None,
) -> pl.DataFrame:
    """Return one eligible snap per game_id + play_id with pre-snap features."""

    if joined.is_empty():
        return pl.DataFrame(schema={col: pl.Utf8 for col in FEATURE_COLUMNS})

    joined = normalize_play_frame(joined)
    frame = joined.filter(_eligible_mask(joined))
    if frame.is_empty():
        return frame

    roster_lookup = _roster_lookup(rosters_weekly)
    personnel_rows = []
    player_id_rows: list[list[str]] = []
    position_rows: list[list[str]] = []
    name_rows: list[list[str]] = []
    for row in frame.iter_rows(named=True):
        ids, positions, names = parse_player_lists(
            row.get("offense_players"),
            row.get("offense_positions"),
            row.get("offense_names"),
        )
        positions, names = _fill_from_rosters(
            ids,
            positions,
            names,
            roster_lookup,
            season=row.get("season"),
            week=row.get("week"),
            team=row.get("posteam"),
        )
        pkg = parse_offense_personnel(
            row.get("offense_personnel"),
            ";".join(positions) if positions else row.get("offense_positions"),
            row.get("n_offense"),
        )
        personnel_rows.append(pkg)
        player_id_rows.append(ids)
        position_rows.append(positions)
        name_rows.append(names)

    frame = frame.with_columns(
        pl.Series("personnel_group", [p.group for p in personnel_rows]),
        pl.Series("personnel_detail", [p.detail for p in personnel_rows]),
        pl.Series("n_rb", [p.n_rb for p in personnel_rows]),
        pl.Series("n_te", [p.n_te for p in personnel_rows]),
        pl.Series("n_wr", [p.n_wr for p in personnel_rows]),
        pl.Series("n_ol", [p.n_ol for p in personnel_rows]),
        pl.Series("valid_11", [p.valid_11 for p in personnel_rows]),
        pl.Series("lineup_known", [p.lineup_known for p in personnel_rows]),
        pl.Series("offense_player_ids", player_id_rows),
        pl.Series("offense_positions_list", position_rows),
        pl.Series("offense_names_list", name_rows),
    )
    if require_11:
        # Drop known non-11 personnel. Keep unknown lineups so FTN/pbp cues still scan.
        frame = frame.filter(~pl.col("lineup_known") | pl.col("valid_11"))

    motion = pl.col("is_motion") if "is_motion" in frame.columns else pl.lit(None).cast(pl.Boolean)
    backfield = (
        pl.col("n_offense_backfield") if "n_offense_backfield" in frame.columns else pl.lit(None)
    )
    qb_location = pl.col("qb_location") if "qb_location" in frame.columns else pl.lit(None)
    shotgun = pl.col("shotgun") if "shotgun" in frame.columns else pl.lit(None)

    frame = frame.with_columns(
        _formation_expr(frame),
        qb_location.alias("qb_location"),
        backfield.alias("n_offense_backfield"),
        (backfield == 0).alias("is_empty"),
        motion.alias("is_motion"),
        shotgun.alias("shotgun"),
        pl.col("offense_positions_list").alias("offense_positions"),
        pl.col("offense_names_list").alias("offense_names"),
    )
    frame = add_situation_columns(frame)
    frame = add_target_columns(frame)
    if "clock" not in frame.columns:
        if "time" in frame.columns:
            frame = frame.with_columns(pl.col("time").cast(pl.Utf8, strict=False).alias("clock"))
        elif "game_clock" in frame.columns:
            frame = frame.with_columns(
                pl.col("game_clock").cast(pl.Utf8, strict=False).alias("clock")
            )

    keep = [c for c in FEATURE_COLUMNS if c in frame.columns]
    out = frame.select(keep).unique(subset=["game_id", "play_id"], keep="first")
    leaked = POST_SNAP_LEAK_COLUMNS.intersection(out.columns)
    if leaked:
        raise RuntimeError(f"Post-snap leakage columns present in features: {sorted(leaked)}")
    return out.sort(["game_id", "play_id"])


def situation_filter(frame: pl.DataFrame, situation: str) -> pl.DataFrame:
    mapping = {
        "early_down": pl.col("is_early_down"),
        "third_down": pl.col("is_third_down"),
        "third_short": pl.col("is_third_short"),
        "third_medium": pl.col("is_third_medium"),
        "third_long": pl.col("is_third_long"),
        "red_zone": pl.col("is_red_zone"),
        "goal_to_go": pl.col("is_goal_to_go"),
        "neutral": pl.col("is_neutral"),
        "backed_up": pl.col("is_backed_up"),
        "all": pl.lit(True),
    }
    if situation not in mapping:
        raise ValueError(f"Unknown situation {situation!r}")
    return frame.filter(mapping[situation].fill_null(False))
