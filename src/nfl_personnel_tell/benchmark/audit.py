"""League-wide null, planted-tell, holdout, and sensitivity audits."""

from __future__ import annotations

import gc
from dataclasses import dataclass, field
from typing import Any

import numpy as np
import polars as pl

from nfl_personnel_tell.config import ScanConfig
from nfl_personnel_tell.models import ScanResult, Tell
from nfl_personnel_tell.scanner.scan import NFL_TEAMS, scan_features

TARGET_COLUMNS = (
    "target_pass",
    "target_screen",
    "target_play_action",
    "target_rpo",
    "target_blitz",
)


@dataclass
class TeamDiscoveryCount:
    team: str
    discoveries: int

    def as_dict(self) -> dict[str, Any]:
        return {"team": self.team, "discoveries": self.discoveries}


@dataclass
class TeamNullMean:
    team: str
    mean_discoveries: float

    def as_dict(self) -> dict[str, Any]:
        return {"team": self.team, "mean_discoveries": self.mean_discoveries}


@dataclass
class NullAudit:
    n_permutations: int
    seed: int
    observed_discoveries: int
    observed_family_size: int
    mean_null_discoveries: float
    max_null_discoveries: int
    league_null_counts: list[int]
    per_team_mean_null: list[TeamNullMean]
    per_team_observed: list[TeamDiscoveryCount]

    def as_dict(self) -> dict[str, Any]:
        return {
            "n_permutations": self.n_permutations,
            "seed": self.seed,
            "observed_discoveries": self.observed_discoveries,
            "observed_family_size": self.observed_family_size,
            "mean_null_discoveries": self.mean_null_discoveries,
            "max_null_discoveries": self.max_null_discoveries,
            "league_null_counts": self.league_null_counts,
            "per_team_mean_null": [row.as_dict() for row in self.per_team_mean_null],
            "per_team_observed": [row.as_dict() for row in self.per_team_observed],
        }


@dataclass
class PlantedAudit:
    n_simulations: int
    seed: int
    planted_keys: list[str]
    mean_discoveries: float
    mean_true_positives: float
    mean_false_positives: float
    empirical_fdr: float
    strict_empirical_fdr: float
    recovery_rate: float
    per_sim_fdr: list[float] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "n_simulations": self.n_simulations,
            "seed": self.seed,
            "planted_keys": self.planted_keys,
            "mean_discoveries": self.mean_discoveries,
            "mean_true_positives": self.mean_true_positives,
            "mean_false_positives": self.mean_false_positives,
            "empirical_fdr": self.empirical_fdr,
            "strict_empirical_fdr": self.strict_empirical_fdr,
            "recovery_rate": self.recovery_rate,
            "per_sim_fdr": self.per_sim_fdr,
        }


@dataclass
class HoldoutTell:
    team: str
    cue: str
    situation: str
    target: str
    train_n: int
    train_raw: float
    train_shrunk: float
    train_q: float
    holdout_n: int
    holdout_k: int
    holdout_raw: float | None
    direction_match: bool | None
    abs_calibration_error: float | None

    def as_dict(self) -> dict[str, Any]:
        return {
            "team": self.team,
            "cue": self.cue,
            "situation": self.situation,
            "target": self.target,
            "train_n": self.train_n,
            "train_raw": self.train_raw,
            "train_shrunk": self.train_shrunk,
            "train_q": self.train_q,
            "holdout_n": self.holdout_n,
            "holdout_k": self.holdout_k,
            "holdout_raw": self.holdout_raw,
            "direction_match": self.direction_match,
            "abs_calibration_error": self.abs_calibration_error,
        }


@dataclass
class HoldoutAudit:
    train_weeks: tuple[int, int]
    test_weeks: tuple[int, int]
    n_selected: int
    n_evaluated: int
    direction_match_rate: float | None
    mean_abs_calibration_error: float | None
    mean_train_shrunk: float | None
    mean_holdout_raw: float | None
    tells: list[HoldoutTell] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "train_weeks": list(self.train_weeks),
            "test_weeks": list(self.test_weeks),
            "n_selected": self.n_selected,
            "n_evaluated": self.n_evaluated,
            "direction_match_rate": self.direction_match_rate,
            "mean_abs_calibration_error": self.mean_abs_calibration_error,
            "mean_train_shrunk": self.mean_train_shrunk,
            "mean_holdout_raw": self.mean_holdout_raw,
            "tells": [row.as_dict() for row in self.tells],
        }


@dataclass
class SensitivityRow:
    label: str
    min_n: int
    q_threshold: float
    max_player_cues: int
    player_require_appearance: bool
    discoveries: int
    family_size: int
    hollins_surfaced: bool | None

    def as_dict(self) -> dict[str, Any]:
        return {
            "label": self.label,
            "min_n": self.min_n,
            "q_threshold": self.q_threshold,
            "max_player_cues": self.max_player_cues,
            "player_require_appearance": self.player_require_appearance,
            "discoveries": self.discoveries,
            "family_size": self.family_size,
            "hollins_surfaced": self.hollins_surfaced,
        }


@dataclass
class LeagueAudit:
    observed: ScanResult
    null: NullAudit
    planted: PlantedAudit
    holdout: HoldoutAudit
    sensitivity: list[SensitivityRow]
    top_tells: list[dict[str, Any]]

    def as_dict(self) -> dict[str, Any]:
        return {
            "observed_discoveries": len(self.observed.tells),
            "observed_family_size": self.observed.family_size,
            "null": self.null.as_dict(),
            "planted": self.planted.as_dict(),
            "holdout": self.holdout.as_dict(),
            "sensitivity": [row.as_dict() for row in self.sensitivity],
            "top_tells": self.top_tells,
        }


def tell_key(tell: Tell) -> str:
    return f"{tell.team}|{tell.cue}|{tell.situation}|{tell.target}"


def _per_team_counts(result: ScanResult) -> list[TeamDiscoveryCount]:
    counts = {team: 0 for team in NFL_TEAMS}
    for tell in result.tells:
        counts[tell.team] = counts.get(tell.team, 0) + 1
    return [TeamDiscoveryCount(team=team, discoveries=counts.get(team, 0)) for team in NFL_TEAMS]


def permute_outcomes_within_game(
    features: pl.DataFrame,
    *,
    seed: int,
    situation_col: str = "down_bucket",
) -> pl.DataFrame:
    """Shuffle binary targets within team, game, and situation.

    Situational structure and game-level grouping are preserved: each
    team-game-situation block keeps its outcome counts, but the mapping from
    pre-snap cue to outcome is broken.
    """

    rng = np.random.default_rng(seed)
    out = features
    group_cols = [c for c in ("posteam", "game_id", situation_col) if c in features.columns]
    if len(group_cols) < 3:
        raise ValueError("Permutation requires posteam, game_id, and a situation column")

    for target in TARGET_COLUMNS:
        if target not in out.columns:
            continue
        values = out[target].to_list()
        groups: dict[tuple[Any, ...], list[int]] = {}
        rows = out.select(group_cols).iter_rows()
        for idx, key in enumerate(rows):
            groups.setdefault(tuple(key), []).append(idx)
        shuffled = list(values)
        for idxs in groups.values():
            observed = [values[i] for i in idxs]
            known_pos = [j for j, val in enumerate(observed) if val is not None]
            known_vals = [observed[j] for j in known_pos]
            if len(known_vals) <= 1:
                continue
            perm = rng.permutation(len(known_vals))
            for dest, src in zip(known_pos, perm, strict=True):
                shuffled[idxs[dest]] = known_vals[int(src)]
        dtype = out.schema[target]
        out = out.with_columns(pl.Series(target, shuffled, dtype=dtype))
    return out


def _scan(
    features: pl.DataFrame,
    *,
    season: int | None,
    config: ScanConfig,
) -> ScanResult:
    return scan_features(features, teams=list(NFL_TEAMS), season=season, config=config)


def run_null_audit(
    features: pl.DataFrame,
    observed: ScanResult,
    *,
    season: int | None,
    config: ScanConfig,
    n_permutations: int,
    seed: int,
) -> NullAudit:
    league_counts: list[int] = []
    team_totals = {team: 0 for team in NFL_TEAMS}
    for i in range(n_permutations):
        print(f"null permutation {i + 1}/{n_permutations}", flush=True)
        permuted = permute_outcomes_within_game(features, seed=seed + i + 1)
        result = _scan(permuted, season=season, config=config)
        league_counts.append(len(result.tells))
        for row in _per_team_counts(result):
            team_totals[row.team] += row.discoveries
        del permuted, result
        gc.collect()
    mean_null = float(np.mean(league_counts)) if league_counts else 0.0
    per_team_mean = [
        TeamNullMean(
            team=team,
            mean_discoveries=(team_totals[team] / n_permutations) if n_permutations else 0.0,
        )
        for team in NFL_TEAMS
    ]
    return NullAudit(
        n_permutations=n_permutations,
        seed=seed,
        observed_discoveries=len(observed.tells),
        observed_family_size=observed.family_size,
        mean_null_discoveries=mean_null,
        max_null_discoveries=max(league_counts) if league_counts else 0,
        league_null_counts=league_counts,
        per_team_mean_null=per_team_mean,
        per_team_observed=_per_team_counts(observed),
    )


def _player_appeared_games(team_df: pl.DataFrame, player_id: str) -> list[str]:
    return (
        team_df.filter(pl.col("offense_player_ids").list.contains(player_id))["game_id"]
        .unique()
        .to_list()
    )


def _plant_mask(
    features: pl.DataFrame,
    *,
    team: str,
    player_id: str,
    config: ScanConfig,
) -> pl.Expr:
    mask = (
        (pl.col("posteam") == team)
        & pl.col("is_early_down")
        & (pl.col("personnel_group") == "11")
        & ~pl.col("offense_player_ids").list.contains(player_id)
        & pl.col("target_pass").is_not_null()
    )
    if "valid_11" in features.columns:
        mask = mask & pl.col("valid_11")
    if config.player_require_appearance:
        appeared = _player_appeared_games(features.filter(pl.col("posteam") == team), player_id)
        mask = mask & pl.col("game_id").is_in(appeared)
    return mask


def _plant_tell(
    features: pl.DataFrame,
    *,
    team: str,
    player_id: str,
    rng: np.random.Generator,
    config: ScanConfig,
    pass_rate: float = 0.96,
) -> tuple[pl.DataFrame, bool]:
    flags = features.select(
        _plant_mask(features, team=team, player_id=player_id, config=config).alias("_plant")
    )["_plant"].to_list()
    idx = [i for i, flag in enumerate(flags) if flag]
    if len(idx) < config.min_n:
        return features, False
    values = features["target_pass"].to_list()
    # Guarantee a strong majority so the planted cue is a real tell, not a coin flip.
    n_pass = max(round(pass_rate * len(idx)), len(idx) - 2)
    planted = [1] * n_pass + [0] * (len(idx) - n_pass)
    rng.shuffle(planted)
    for dest, val in zip(idx, planted, strict=True):
        values[dest] = val
    planted_frame = features.with_columns(
        pl.Series("target_pass", values, dtype=features.schema["target_pass"])
    )
    return planted_frame, True


def _top_skill_player(team_df: pl.DataFrame) -> str | None:
    counts: dict[str, int] = {}
    for row in team_df.iter_rows(named=True):
        ids = row.get("offense_player_ids") or []
        positions = row.get("offense_positions") or []
        for idx, player_id in enumerate(ids):
            pos = positions[idx].upper() if idx < len(positions) else ""
            if pos in {"WR", "TE", "RB", "FB", "HB"}:
                counts[player_id] = counts.get(player_id, 0) + 1
    if not counts:
        return None
    return max(counts.items(), key=lambda item: item[1])[0]


def _plantable_player(features: pl.DataFrame, team: str, config: ScanConfig) -> str | None:
    team_df = features.filter(pl.col("posteam") == team)
    counts: dict[str, int] = {}
    for row in team_df.iter_rows(named=True):
        ids = row.get("offense_player_ids") or []
        positions = row.get("offense_positions") or []
        for idx, player_id in enumerate(ids):
            pos = positions[idx].upper() if idx < len(positions) else ""
            if pos in {"WR", "TE", "RB", "FB", "HB"}:
                counts[player_id] = counts.get(player_id, 0) + 1
    for player_id, _ in sorted(counts.items(), key=lambda item: item[1], reverse=True):
        n_off = features.filter(
            _plant_mask(features, team=team, player_id=player_id, config=config)
        ).height
        if n_off >= config.min_n:
            return player_id
    return None


def run_planted_audit(
    features: pl.DataFrame,
    *,
    season: int | None,
    config: ScanConfig,
    n_simulations: int,
    seed: int,
    plant_teams: tuple[str, ...] = ("NE", "KC", "BUF", "SF"),
) -> PlantedAudit:
    planted_meta: list[tuple[str, str]] = []
    for team in plant_teams:
        player_id = _plantable_player(features, team, config)
        if player_id:
            planted_meta.append((team, player_id))
    planted_keys = [
        f"{team}|player_off:{player_id}|early_down|pass" for team, player_id in planted_meta
    ]

    fdrs: list[float] = []
    strict_fdrs: list[float] = []
    discoveries: list[int] = []
    true_pos: list[int] = []
    false_pos: list[int] = []
    recovered = 0
    planted_slots = 0

    for i in range(n_simulations):
        print(f"planted simulation {i + 1}/{n_simulations}", flush=True)
        sim_rng = np.random.default_rng(seed + 1000 + i)
        frame = permute_outcomes_within_game(features, seed=seed + 2000 + i)
        planted_this_sim: list[tuple[str, str]] = []
        for team, player_id in planted_meta:
            frame, planted_ok = _plant_tell(
                frame, team=team, player_id=player_id, rng=sim_rng, config=config
            )
            if planted_ok:
                planted_this_sim.append((team, player_id))
        result = _scan(frame, season=season, config=config)
        hits = 0
        planted_teams_this_sim = {team for team, _ in planted_this_sim}
        for team, player_id in planted_this_sim:
            planted_slots += 1
            matched = any(
                tell.team == team
                and tell.target == "pass"
                and tell.situation == "early_down"
                and tell.cue.startswith(f"player_off:{player_id}:")
                and tell.cue.endswith("|personnel_11")
                for tell in result.tells
            )
            if matched:
                hits += 1
                recovered += 1
        related = 0
        for tell in result.tells:
            planted_hit = any(
                tell.team == team
                and tell.target == "pass"
                and tell.situation == "early_down"
                and tell.cue.startswith(f"player_off:{player_id}:")
                and tell.cue.endswith("|personnel_11")
                for team, player_id in planted_this_sim
            )
            related_hit = (
                tell.team in planted_teams_this_sim
                and tell.target == "pass"
                and tell.dimension in {"player_on_off", "personnel"}
                and ("personnel_11" in tell.cue or tell.cue == "personnel_11")
            )
            if related_hit and not planted_hit:
                related += 1
        fp = max(len(result.tells) - hits - related, 0)
        strict_fp = max(len(result.tells) - hits, 0)
        discoveries.append(len(result.tells))
        true_pos.append(hits)
        false_pos.append(fp)
        fdrs.append((fp / len(result.tells)) if result.tells else 0.0)
        strict_fdrs.append((strict_fp / len(result.tells)) if result.tells else 0.0)
        del frame, result
        gc.collect()

    return PlantedAudit(
        n_simulations=n_simulations,
        seed=seed,
        planted_keys=planted_keys,
        mean_discoveries=float(np.mean(discoveries)) if discoveries else 0.0,
        mean_true_positives=float(np.mean(true_pos)) if true_pos else 0.0,
        mean_false_positives=float(np.mean(false_pos)) if false_pos else 0.0,
        empirical_fdr=float(np.mean(fdrs)) if fdrs else 0.0,
        strict_empirical_fdr=float(np.mean(strict_fdrs)) if strict_fdrs else 0.0,
        recovery_rate=(recovered / planted_slots) if planted_slots else 0.0,
        per_sim_fdr=fdrs,
    )


def _situation_frame(frame: pl.DataFrame, situation: str) -> pl.DataFrame:
    mapping = {
        "early_down": "is_early_down",
        "third_down": "is_third_down",
        "third_short": "is_third_short",
        "third_medium": "is_third_medium",
        "third_long": "is_third_long",
        "red_zone": "is_red_zone",
        "goal_to_go": "is_goal_to_go",
        "neutral": "is_neutral",
    }
    column = mapping.get(situation)
    if column and column in frame.columns:
        return frame.filter(pl.col(column))
    return frame


def _target_col(tell: Tell) -> str:
    return {
        "pass": "target_pass",
        "screen": "target_screen",
        "play_action": "target_play_action",
        "rpo": "target_rpo",
        "blitz": "target_blitz",
    }[tell.target]


def _cue_and_complement(
    features: pl.DataFrame,
    tell: Tell,
    config: ScanConfig,
) -> tuple[pl.DataFrame, pl.DataFrame]:
    team_col = "defteam" if tell.target == "blitz" else "posteam"
    team_df = features.filter(pl.col(team_col) == tell.team)
    frame = _situation_frame(team_df, tell.situation)
    target_col = _target_col(tell)

    if tell.dimension == "personnel":
        group = tell.cue.split("_")[-1]
        lineup = frame.filter(pl.col("valid_11")) if "valid_11" in frame.columns else frame
        cue = lineup.filter(pl.col("personnel_group") == group)
        complement = lineup.filter(pl.col("personnel_group") != group)
    elif tell.dimension == "player_on_off":
        player_id = tell.cue.split(":", 2)[1]
        group = tell.cue.rsplit("personnel_", 1)[-1]
        eligible = team_df
        if config.player_require_appearance:
            appeared = _player_appeared_games(team_df, player_id)
            eligible = eligible.filter(pl.col("game_id").is_in(appeared))
        eligible = _situation_frame(eligible, tell.situation)
        if "valid_11" in eligible.columns:
            eligible = eligible.filter(pl.col("valid_11"))
        pkg = eligible.filter(pl.col("personnel_group") == group)
        on_df = pkg.filter(pl.col("offense_player_ids").list.contains(player_id))
        off_df = pkg.filter(~pl.col("offense_player_ids").list.contains(player_id))
        if tell.cue.startswith("player_off:"):
            cue, complement = off_df, on_df
        else:
            cue, complement = on_df, off_df
    elif tell.dimension == "formation":
        formation = tell.cue.removeprefix("formation_")
        if formation == "EMPTY" and "is_empty" in frame.columns:
            known = frame.filter(pl.col("is_empty").is_not_null())
            cue = known.filter(pl.col("is_empty"))
            complement = known.filter(~pl.col("is_empty"))
        else:
            cue = frame.filter(pl.col("formation") == formation)
            complement = frame.filter(
                pl.col("formation").is_not_null() & (pl.col("formation") != formation)
            )
    elif tell.dimension == "motion":
        known = frame.filter(pl.col("is_motion").is_not_null())
        if tell.cue.endswith("motion_yes"):
            cue, complement = known.filter(pl.col("is_motion")), known.filter(~pl.col("is_motion"))
        else:
            cue, complement = known.filter(~pl.col("is_motion")), known.filter(pl.col("is_motion"))
    elif tell.dimension == "interaction":
        group = "11"
        if "personnel_" in tell.cue:
            group = tell.cue.split("personnel_", 1)[1].split("&", 1)[0]
        pkg = frame.filter(pl.col("personnel_group") == group)
        known = pkg.filter(pl.col("is_motion").is_not_null())
        cue = known.filter(pl.col("is_motion"))
        complement = known.filter(~pl.col("is_motion"))
    else:
        cue, complement = frame, frame.head(0)

    return (
        cue.filter(pl.col(target_col).is_not_null()),
        complement.filter(pl.col(target_col).is_not_null()),
    )


def _rate(frame: pl.DataFrame, target_col: str) -> tuple[int, int]:
    n = frame.height
    k = int(frame[target_col].sum()) if n else 0
    return k, n


def _cue_holdout_rate(
    features: pl.DataFrame, tell: Tell, config: ScanConfig
) -> tuple[int, int, int, int]:
    cue, complement = _cue_and_complement(features, tell, config)
    target_col = _target_col(tell)
    k, n = _rate(cue, target_col)
    ck, cn = _rate(complement, target_col)
    return k, n, ck, cn


def run_temporal_holdout(
    features: pl.DataFrame,
    *,
    season: int | None,
    config: ScanConfig,
    train_weeks: tuple[int, int] = (1, 9),
    test_weeks: tuple[int, int] = (10, 22),
) -> HoldoutAudit:
    train = features.filter(pl.col("week").is_between(train_weeks[0], train_weeks[1]))
    test = features.filter(pl.col("week").is_between(test_weeks[0], test_weeks[1]))
    print(f"temporal holdout: scanning weeks {train_weeks[0]}-{train_weeks[1]}", flush=True)
    selected = _scan(train, season=season, config=config)
    rows: list[HoldoutTell] = []
    for tell in selected.tells:
        k, n, ck, cn = _cue_holdout_rate(test, tell, config)
        holdout_raw = (k / n) if n else None
        complement_raw = (ck / cn) if cn else None
        direction_match = None
        calib = None
        if holdout_raw is not None and complement_raw is not None:
            if tell.direction == "high":
                direction_match = holdout_raw >= complement_raw
            else:
                direction_match = holdout_raw <= complement_raw
            calib = abs(holdout_raw - tell.shrunk_rate)
        rows.append(
            HoldoutTell(
                team=tell.team,
                cue=tell.cue,
                situation=tell.situation,
                target=tell.target,
                train_n=tell.n,
                train_raw=tell.raw_rate,
                train_shrunk=tell.shrunk_rate,
                train_q=tell.q_value,
                holdout_n=n,
                holdout_k=k,
                holdout_raw=holdout_raw,
                direction_match=direction_match,
                abs_calibration_error=calib,
            )
        )
    evaluated = [row for row in rows if row.holdout_n > 0 and row.direction_match is not None]
    match_rate = (
        float(np.mean([1.0 if row.direction_match else 0.0 for row in evaluated]))
        if evaluated
        else None
    )
    calibs = [
        row.abs_calibration_error for row in evaluated if row.abs_calibration_error is not None
    ]
    return HoldoutAudit(
        train_weeks=train_weeks,
        test_weeks=test_weeks,
        n_selected=len(selected.tells),
        n_evaluated=len(evaluated),
        direction_match_rate=match_rate,
        mean_abs_calibration_error=float(np.mean(calibs)) if calibs else None,
        mean_train_shrunk=float(np.mean([row.train_shrunk for row in evaluated]))
        if evaluated
        else None,
        mean_holdout_raw=float(
            np.mean([row.holdout_raw for row in evaluated if row.holdout_raw is not None])
        )
        if evaluated
        else None,
        tells=rows,
    )


def _hollins_surfaced(result: ScanResult, player_id: str | None) -> bool | None:
    if not player_id:
        return None
    return any(
        tell.team == "NE"
        and tell.target == "pass"
        and tell.situation == "early_down"
        and tell.cue.startswith(f"player_off:{player_id}:")
        and tell.cue.endswith("|personnel_11")
        for tell in result.tells
    )


def run_sensitivity(
    features: pl.DataFrame,
    *,
    season: int | None,
    base: ScanConfig,
    player_id: str | None,
) -> list[SensitivityRow]:
    variants: list[tuple[str, ScanConfig]] = [
        ("baseline", base),
        ("min_n=10", base.model_copy(update={"min_n": 10, "min_complement_n": 10})),
        ("min_n=30", base.model_copy(update={"min_n": 30, "min_complement_n": 30})),
        ("alpha/q=0.01", base.model_copy(update={"q_threshold": 0.01})),
        ("alpha/q=0.10", base.model_copy(update={"q_threshold": 0.10})),
        ("player_cues=8", base.model_copy(update={"max_player_cues_per_team": 8})),
        ("player_cues=30", base.model_copy(update={"max_player_cues_per_team": 30})),
        (
            "include_missed_games",
            base.model_copy(update={"player_require_appearance": False}),
        ),
    ]
    rows: list[SensitivityRow] = []
    for label, config in variants:
        print(f"sensitivity {label}", flush=True)
        result = _scan(features, season=season, config=config)
        surfaced = _hollins_surfaced(result, player_id)
        discoveries = len(result.tells)
        family_size = result.family_size
        del result
        gc.collect()
        rows.append(
            SensitivityRow(
                label=label,
                min_n=config.min_n,
                q_threshold=config.q_threshold,
                max_player_cues=config.max_player_cues_per_team,
                player_require_appearance=config.player_require_appearance,
                discoveries=discoveries,
                family_size=family_size,
                hollins_surfaced=surfaced,
            )
        )
    return rows


def _top_tell_payload(tell: Tell) -> dict[str, Any]:
    cites = [f"{c.game_id}:{c.play_id}" for c in tell.citations[:6]]
    return {
        "team": tell.team,
        "cue": tell.cue,
        "situation": tell.situation,
        "target": tell.target,
        "direction": tell.direction,
        "n": tell.n,
        "k": tell.k,
        "raw_rate": tell.raw_rate,
        "shrunk_rate": tell.shrunk_rate,
        "ci_low": tell.ci_low,
        "ci_high": tell.ci_high,
        "team_baseline": tell.team_baseline,
        "league_baseline": tell.league_baseline,
        "p_value": tell.p_value,
        "q_value": tell.q_value,
        "citations": cites,
    }


def run_league_audit(
    features: pl.DataFrame,
    *,
    season: int | None,
    config: ScanConfig | None = None,
    observed: ScanResult | None = None,
    player_id: str | None = None,
    n_permutations: int = 8,
    n_planted: int = 4,
    seed: int = 20251231,
    train_weeks: tuple[int, int] = (1, 9),
    test_weeks: tuple[int, int] = (10, 22),
) -> LeagueAudit:
    config = config or ScanConfig()
    observed = observed or _scan(features, season=season, config=config)
    null = run_null_audit(
        features,
        observed,
        season=season,
        config=config,
        n_permutations=n_permutations,
        seed=seed,
    )
    planted = run_planted_audit(
        features,
        season=season,
        config=config,
        n_simulations=n_planted,
        seed=seed,
    )
    holdout = run_temporal_holdout(
        features,
        season=season,
        config=config,
        train_weeks=train_weeks,
        test_weeks=test_weeks,
    )
    sensitivity = run_sensitivity(features, season=season, base=config, player_id=player_id)
    top = [_top_tell_payload(tell) for tell in observed.tells[:12]]
    return LeagueAudit(
        observed=observed,
        null=null,
        planted=planted,
        holdout=holdout,
        sensitivity=sensitivity,
        top_tells=top,
    )
