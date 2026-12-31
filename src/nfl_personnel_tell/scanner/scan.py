"""Scan teams for personnel, player, formation, and motion tells."""

from __future__ import annotations

from pathlib import Path

import polars as pl

from nfl_personnel_tell.config import DEFAULT_CACHE_DIR, ScanConfig
from nfl_personnel_tell.data.loader import load_season_bundle
from nfl_personnel_tell.features.builder import build_feature_table, situation_filter
from nfl_personnel_tell.features.personnel import SKILL_POS
from nfl_personnel_tell.models import CoverageReport, PlayCitation, ScanResult, Tell
from nfl_personnel_tell.scanner.grid import (
    DEFENSE_TARGETS,
    FORMATIONS,
    OFFENSE_TARGETS,
    PERSONNEL_GROUPS,
    SITUATIONS,
    TARGET_COLUMN,
)
from nfl_personnel_tell.stats.engine import apply_filters, evaluate_tell
from nfl_personnel_tell.stats.fdr import benjamini_hochberg
from nfl_personnel_tell.stats.shrinkage import method_of_moments_strength

NFL_TEAMS = (
    "ARI",
    "ATL",
    "BAL",
    "BUF",
    "CAR",
    "CHI",
    "CIN",
    "CLE",
    "DAL",
    "DEN",
    "DET",
    "GB",
    "HOU",
    "IND",
    "JAX",
    "KC",
    "LA",
    "LAC",
    "LV",
    "MIA",
    "MIN",
    "NE",
    "NO",
    "NYG",
    "NYJ",
    "PHI",
    "PIT",
    "SEA",
    "SF",
    "TB",
    "TEN",
    "WAS",
)


def _as_int(value: object) -> int | None:
    if value is None:
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _citations(frame: pl.DataFrame, *, limit: int | None = None) -> list[PlayCitation]:
    rows = frame if limit is None else frame.head(limit)
    if rows.is_empty():
        return []
    game_ids = rows["game_id"].to_list()
    play_ids = rows["play_id"].to_list()
    weeks = rows["week"].to_list() if "week" in rows.columns else [None] * rows.height
    qtrs = rows["qtr"].to_list() if "qtr" in rows.columns else [None] * rows.height
    clocks = rows["clock"].to_list() if "clock" in rows.columns else [None] * rows.height
    downs = rows["down"].to_list() if "down" in rows.columns else [None] * rows.height
    ydstogo = rows["ydstogo"].to_list() if "ydstogo" in rows.columns else [None] * rows.height
    descs = rows["desc"].to_list() if "desc" in rows.columns else [None] * rows.height
    return [
        PlayCitation(
            game_id=str(game_ids[i]),
            play_id=int(play_ids[i]),
            week=_as_int(weeks[i]),
            qtr=_as_int(qtrs[i]),
            clock=None if clocks[i] is None else str(clocks[i]),
            down=_as_int(downs[i]),
            ydstogo=_as_int(ydstogo[i]),
            desc=descs[i],
        )
        for i in range(rows.height)
    ]


def _rate_counts(frame: pl.DataFrame, target_col: str) -> tuple[int, int, int]:
    eligible = frame.filter(pl.col(target_col).is_not_null())
    n = eligible.height
    k = int(eligible[target_col].sum()) if n else 0
    games = eligible["game_id"].n_unique() if n else 0
    return k, n, games


def _player_on_mask(player_id: str) -> pl.Expr:
    return pl.col("offense_player_ids").list.contains(player_id)


def _skill_player_index(team_df: pl.DataFrame) -> dict[str, dict[str, object]]:
    counts: dict[str, dict[str, object]] = {}
    for row in team_df.iter_rows(named=True):
        ids = row.get("offense_player_ids") or []
        positions = row.get("offense_positions") or []
        names = row.get("offense_names") or []
        game_id = row["game_id"]
        for idx, player_id in enumerate(ids):
            pos = positions[idx].upper() if idx < len(positions) else ""
            if not pos or pos not in SKILL_POS:
                continue
            info = counts.setdefault(
                player_id,
                {"snaps": 0, "games": set(), "name": None, "pos": pos},
            )
            info["snaps"] = int(info["snaps"]) + 1
            games = info["games"]
            assert isinstance(games, set)
            games.add(game_id)
            if idx < len(names) and names[idx]:
                info["name"] = names[idx]
            if pos:
                info["pos"] = pos
    return counts


def _games_player_appeared(team_df: pl.DataFrame, player_id: str) -> set[str]:
    mask = _player_on_mask(player_id)
    return set(team_df.filter(mask)["game_id"].unique().to_list())


def _candidate_frames(
    unit_df: pl.DataFrame,
    *,
    team: str,
    unit: str,
    config: ScanConfig,
) -> list[tuple[str, str, str, pl.DataFrame, pl.DataFrame]]:
    """Return (dimension, cue, situation, cue_df, complement_df) candidates."""

    candidates: list[tuple[str, str, str, pl.DataFrame, pl.DataFrame]] = []
    player_index = _skill_player_index(unit_df) if unit == "offense" else {}
    top_players = sorted(
        player_index.items(),
        key=lambda item: int(item[1]["snaps"]),
        reverse=True,
    )[: config.max_player_cues_per_team]

    for situation in SITUATIONS:
        sit = situation_filter(unit_df, situation)
        if sit.is_empty():
            continue

        if unit == "offense":
            lineup = sit.filter(pl.col("valid_11")) if "valid_11" in sit.columns else sit
            for group in PERSONNEL_GROUPS:
                cue_df = lineup.filter(pl.col("personnel_group") == group)
                comp_df = lineup.filter(pl.col("personnel_group") != group)
                if cue_df.height:
                    candidates.append(
                        ("personnel", f"personnel_{group}", situation, cue_df, comp_df)
                    )

            for formation in FORMATIONS:
                if formation == "EMPTY":
                    known_empty = (
                        sit.filter(pl.col("is_empty").is_not_null())
                        if "is_empty" in sit.columns
                        else sit.head(0)
                    )
                    cue_df = (
                        known_empty.filter(pl.col("is_empty"))
                        if known_empty.height
                        else sit.filter(pl.col("formation") == "EMPTY")
                    )
                    if cue_df.is_empty():
                        cue_df = sit.filter(pl.col("formation") == "EMPTY")
                    comp_df = (
                        known_empty.filter(~pl.col("is_empty"))
                        if known_empty.height
                        else sit.filter(
                            pl.col("formation").is_not_null() & (pl.col("formation") != "EMPTY")
                        )
                    )
                else:
                    cue_df = sit.filter(pl.col("formation") == formation)
                    comp_df = sit.filter(
                        pl.col("formation").is_not_null() & (pl.col("formation") != formation)
                    )
                if cue_df.height:
                    candidates.append(
                        ("formation", f"formation_{formation}", situation, cue_df, comp_df)
                    )

            if "is_motion" in sit.columns:
                motion_known = sit.filter(pl.col("is_motion").is_not_null())
                if motion_known.height:
                    yes = motion_known.filter(pl.col("is_motion"))
                    no = motion_known.filter(~pl.col("is_motion"))
                    if yes.height:
                        candidates.append(("motion", "motion_yes", situation, yes, no))
                    if no.height:
                        candidates.append(("motion", "motion_no", situation, no, yes))

            if config.include_interactions:
                for group in ("11", "12", "21"):
                    pkg = sit.filter(pl.col("personnel_group") == group)
                    if pkg.is_empty() or "is_motion" not in pkg.columns:
                        continue
                    known = pkg.filter(pl.col("is_motion").is_not_null())
                    yes = known.filter(pl.col("is_motion"))
                    no = known.filter(~pl.col("is_motion"))
                    if yes.height:
                        candidates.append(
                            (
                                "interaction",
                                f"personnel_{group}&motion_yes",
                                situation,
                                yes,
                                no,
                            )
                        )

            for player_id, info in top_players:
                appeared = _games_player_appeared(unit_df, player_id)
                if config.player_require_appearance and not appeared:
                    continue
                if config.player_require_appearance:
                    eligible_games = sit.filter(pl.col("game_id").is_in(list(appeared)))
                else:
                    eligible_games = sit
                if "valid_11" in eligible_games.columns:
                    eligible_games = eligible_games.filter(pl.col("valid_11"))
                label = info.get("name") or player_id
                for group in PERSONNEL_GROUPS:
                    pkg = eligible_games.filter(pl.col("personnel_group") == group)
                    if pkg.is_empty():
                        continue
                    on_df = pkg.filter(_player_on_mask(player_id))
                    off_df = pkg.filter(~_player_on_mask(player_id))
                    if off_df.height:
                        candidates.append(
                            (
                                "player_on_off",
                                f"player_off:{player_id}:{label}|personnel_{group}",
                                situation,
                                off_df,
                                on_df,
                            )
                        )
                    if on_df.height:
                        candidates.append(
                            (
                                "player_on_off",
                                f"player_on:{player_id}:{label}|personnel_{group}",
                                situation,
                                on_df,
                                off_df,
                            )
                        )
        else:
            # Defensive blitz tells: unit_df is already filtered to defteam == team.
            lineup = sit.filter(pl.col("valid_11")) if "valid_11" in sit.columns else sit
            for group in PERSONNEL_GROUPS:
                cue_df = lineup.filter(pl.col("personnel_group") == group)
                comp_df = lineup.filter(pl.col("personnel_group") != group)
                if cue_df.height:
                    candidates.append(
                        (
                            "personnel",
                            f"opp_personnel_{group}",
                            situation,
                            cue_df,
                            comp_df,
                        )
                    )
            if "is_motion" in sit.columns:
                known = sit.filter(pl.col("is_motion").is_not_null())
                yes = known.filter(pl.col("is_motion"))
                no = known.filter(~pl.col("is_motion"))
                if yes.height:
                    candidates.append(("motion", "opp_motion_yes", situation, yes, no))

    return candidates


def _league_counts(
    features: pl.DataFrame,
    *,
    situation: str,
    target_col: str,
    exclude_team: str,
    unit: str,
) -> tuple[int, int]:
    team_col = "defteam" if unit == "defense" else "posteam"
    league = situation_filter(features, situation).filter(pl.col(team_col) != exclude_team)
    k, n, _ = _rate_counts(league, target_col)
    return k, n


def scan_features(
    features: pl.DataFrame,
    *,
    teams: list[str] | None = None,
    season: int | None = None,
    config: ScanConfig | None = None,
    coverage: CoverageReport | None = None,
) -> ScanResult:
    config = config or ScanConfig()
    coverage = coverage or CoverageReport(eligible_snaps=features.height)
    if features.is_empty():
        return ScanResult(tells=[], coverage=coverage, config=config.model_dump())

    present_teams = sorted({t for t in features["posteam"].drop_nulls().unique().to_list() if t})
    scan_teams = teams or present_teams
    family = (
        "league"
        if teams is None or set(scan_teams) >= set(present_teams)
        else f"teams:{','.join(scan_teams)}"
    )

    league_strength = method_of_moments_strength(
        *_team_situation_rates(features, "target_pass", "early_down", "posteam"),
        default=config.prior_strength_default,
        min_strength=config.prior_strength_min,
        max_strength=config.prior_strength_max,
    )

    pending: list[tuple[Tell, pl.DataFrame, str]] = []
    skipped_targets: set[str] = set(coverage.skipped_targets)
    league_cache: dict[tuple[str, str, str, str], tuple[int, int]] = {}

    for team in scan_teams:
        offense = features.filter(pl.col("posteam") == team)
        defense = features.filter(pl.col("defteam") == team)
        units = [("offense", offense, OFFENSE_TARGETS), ("defense", defense, DEFENSE_TARGETS)]
        for unit, unit_df, targets in units:
            if unit_df.is_empty():
                continue
            candidates = _candidate_frames(unit_df, team=team, unit=unit, config=config)
            team_strength = method_of_moments_strength(
                *_cue_rates_for_strength(candidates, "target_pass"),
                default=config.prior_strength_default,
                min_strength=config.prior_strength_min,
                max_strength=config.prior_strength_max,
            )
            for target in targets:
                target_col = TARGET_COLUMN[target]
                if (
                    target_col not in features.columns
                    or features[target_col].drop_nulls().is_empty()
                ):
                    skipped_targets.add(target)
                    continue
                for dimension, cue, situation, cue_df, comp_df in candidates:
                    k, n, n_games = _rate_counts(cue_df, target_col)
                    ck, cn, _ = _rate_counts(comp_df, target_col)
                    if n == 0:
                        continue
                    cite_df = (
                        cue_df.filter(pl.col(target_col).is_not_null()).head(1)
                        if n > 0
                        else cue_df.head(0)
                    )
                    cache_key = (situation, target_col, team, unit)
                    if cache_key not in league_cache:
                        league_cache[cache_key] = _league_counts(
                            features,
                            situation=situation,
                            target_col=target_col,
                            exclude_team=team,
                            unit=unit,
                        )
                    lk, ln = league_cache[cache_key]
                    tell = evaluate_tell(
                        team=team,
                        season=season,
                        target=target,  # type: ignore[arg-type]
                        dimension=dimension,  # type: ignore[arg-type]
                        cue=cue,
                        situation=situation,
                        k=k,
                        n=n,
                        n_games=n_games,
                        complement_k=ck,
                        complement_n=cn,
                        league_k=lk,
                        league_n=ln,
                        league_strength=league_strength,
                        team_strength=team_strength,
                        citations=_citations(cite_df),
                        counterexamples=[],
                        testing_family=family,
                        family_size=0,
                    )
                    pending.append((tell, cue_df, target_col))

    q_values = benjamini_hochberg([item[0].p_value for item in pending]) if pending else []
    evaluated: list[Tell] = []
    for (tell, cue_df, target_col), q_value in zip(pending, q_values, strict=True):
        tell.q_value = q_value
        tell.family_size = len(pending)
        fail_value = 0 if tell.direction == "high" else 1
        checked = apply_filters(tell, config)
        if checked.n > 0:
            eligible = cue_df.filter(pl.col(target_col).is_not_null())
            # Keep every film citation on surfaced tells. Cap rejected rows so a
            # 32-team league scan does not materialize 100k full play lists.
            cite_limit = None if checked.surfaced else 12
            checked.citations = _citations(eligible, limit=cite_limit)
            checked.counterexamples = _citations(
                cue_df.filter(pl.col(target_col) == fail_value), limit=12
            )
        else:
            checked.citations = []
            checked.counterexamples = []
        evaluated.append(checked)

    surfaced = [t for t in evaluated if t.surfaced]
    rejected = [t for t in evaluated if not t.surfaced]
    family_size = len(pending)
    pending.clear()
    surfaced.sort(key=lambda t: (t.q_value, -abs(t.lift_vs_team), -t.n))
    rejected.sort(key=lambda t: (t.q_value, -t.n))
    coverage.eligible_snaps = features.height
    coverage.skipped_targets = sorted(skipped_targets)
    return ScanResult(
        tells=surfaced,
        rejected=rejected,
        coverage=coverage,
        family_size=family_size,
        testing_family=family,
        config=config.model_dump(),
    )


def _team_situation_rates(
    features: pl.DataFrame, target_col: str, situation: str, team_col: str
) -> tuple[list[int], list[int]]:
    sit = situation_filter(features, situation).filter(pl.col(target_col).is_not_null())
    ks: list[int] = []
    ns: list[int] = []
    if sit.is_empty():
        return ks, ns
    grouped = sit.group_by(team_col).agg(
        pl.col(target_col).sum().alias("k"),
        pl.len().alias("n"),
    )
    for row in grouped.iter_rows(named=True):
        ks.append(int(row["k"]))
        ns.append(int(row["n"]))
    return ks, ns


def _cue_rates_for_strength(
    candidates: list[tuple[str, str, str, pl.DataFrame, pl.DataFrame]],
    target_col: str,
) -> tuple[list[int], list[int]]:
    ks: list[int] = []
    ns: list[int] = []
    for _, _, _, cue_df, _ in candidates:
        k, n, _ = _rate_counts(cue_df, target_col)
        if n:
            ks.append(k)
            ns.append(n)
    return ks, ns


def scan_season(
    *,
    seasons: int | list[int],
    weeks: tuple[int, int] | None = None,
    teams: list[str] | None = None,
    cache_dir: Path | str = DEFAULT_CACHE_DIR,
    offline: bool | None = None,
    refresh: bool = False,
    config: ScanConfig | None = None,
) -> tuple[ScanResult, pl.DataFrame]:
    bundle, joined, _, coverage = load_season_bundle(
        seasons,
        weeks=weeks,
        cache_dir=cache_dir,
        offline=offline,
        refresh=refresh,
    )
    features = build_feature_table(joined, rosters_weekly=bundle.get("rosters_weekly"))
    if isinstance(seasons, int):
        season = seasons
    elif len(set(seasons)) == 1:
        season = seasons[0]
    else:
        season = None
    result = scan_features(features, teams=teams, season=season, config=config, coverage=coverage)
    return result, features
