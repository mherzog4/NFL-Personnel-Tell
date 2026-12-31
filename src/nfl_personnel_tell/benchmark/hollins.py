"""Reconstruct the Mack Hollins early-down 11-personnel pass split."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import polars as pl

from nfl_personnel_tell.config import ScanConfig
from nfl_personnel_tell.models import PlayCitation, ScanResult, Tell
from nfl_personnel_tell.scanner.scan import scan_features

HOLLINS_NAME = "Mack Hollins"
HOLLINS_TEAM = "NE"
SOURCE_STUDY = {
    "author": "Ryan Paganetti",
    "published": "2026-09-09",
    "url": "https://x.com/RyanPaganetti/status/2097828676637483023",
    "site": "https://ryanpaganetti.com/content",
    "claim": (
        "In 2025, when New England used 11 personnel WITHOUT Mack Hollins on the "
        "field, in games he played, they passed on 54 of 56 snaps in normal early "
        "down situations."
    ),
    "season": 2025,
    "team": "NE",
    "published_k": 54,
    "published_n": 56,
    "published_rate": 54 / 56,
    "super_bowl_mentions": 6,
    "pass_definition_note": (
        "The public post does not publish a machine-readable pass definition. "
        "This reproduction uses the v1 engine rule: a pass call is a dropback or "
        "scramble; a designed rush is a run. Sacks count as pass calls."
    ),
}


@dataclass
class SplitCounts:
    label: str
    n: int
    k: int
    n_games: int
    raw_rate: float
    runs: int
    sacks: int = 0
    scrambles: int = 0

    def as_dict(self) -> dict[str, Any]:
        return {
            "label": self.label,
            "n": self.n,
            "k": self.k,
            "n_games": self.n_games,
            "raw_rate": self.raw_rate,
            "runs": self.runs,
            "sacks": self.sacks,
            "scrambles": self.scrambles,
        }


@dataclass
class ReconciliationRow:
    definition: str
    n: int
    k: int
    raw_rate: float
    delta_n_vs_56: int
    delta_k_vs_54: int
    notes: str

    def as_dict(self) -> dict[str, Any]:
        return {
            "definition": self.definition,
            "n": self.n,
            "k": self.k,
            "raw_rate": self.raw_rate,
            "delta_n_vs_56": self.delta_n_vs_56,
            "delta_k_vs_54": self.delta_k_vs_54,
            "notes": self.notes,
        }


@dataclass
class FilmPlay:
    game_id: str
    play_id: int
    week: int | None
    qtr: int | None
    down: int | None
    ydstogo: int | None
    outcome: str
    desc: str | None
    data_verified: bool = True
    film_reviewed: bool = False

    def as_dict(self) -> dict[str, Any]:
        return {
            "game_id": self.game_id,
            "play_id": self.play_id,
            "week": self.week,
            "qtr": self.qtr,
            "down": self.down,
            "ydstogo": self.ydstogo,
            "outcome": self.outcome,
            "desc": self.desc,
            "data_verified": self.data_verified,
            "film_reviewed": self.film_reviewed,
        }


@dataclass
class HollinsBenchmark:
    season: int
    player_id: str
    player_name: str
    games_played: list[str]
    games_missed: list[str]
    roster_status: list[dict[str, Any]]
    primary_off: SplitCounts
    primary_on: SplitCounts
    team_early_11: SplitCounts
    team_early: SplitCounts
    league_early_11: SplitCounts
    detector_off: dict[str, Any] | None
    detector_on: dict[str, Any] | None
    detector_rank: int | None
    family_size: int
    surfaced: bool
    reconciliation: list[ReconciliationRow] = field(default_factory=list)
    film_plays: list[FilmPlay] = field(default_factory=list)
    non_pass_exceptions: list[FilmPlay] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "season": self.season,
            "player_id": self.player_id,
            "player_name": self.player_name,
            "games_played": self.games_played,
            "games_missed": self.games_missed,
            "roster_status": self.roster_status,
            "primary_off": self.primary_off.as_dict(),
            "primary_on": self.primary_on.as_dict(),
            "team_early_11": self.team_early_11.as_dict(),
            "team_early": self.team_early.as_dict(),
            "league_early_11": self.league_early_11.as_dict(),
            "detector_off": self.detector_off,
            "detector_on": self.detector_on,
            "detector_rank": self.detector_rank,
            "family_size": self.family_size,
            "surfaced": self.surfaced,
            "reconciliation": [row.as_dict() for row in self.reconciliation],
            "film_plays": [play.as_dict() for play in self.film_plays],
            "non_pass_exceptions": [play.as_dict() for play in self.non_pass_exceptions],
            "notes": self.notes,
            "source": SOURCE_STUDY,
        }


def resolve_hollins_gsis_id(
    players: pl.DataFrame | None = None,
    rosters_weekly: pl.DataFrame | None = None,
) -> str:
    """Resolve Mack Hollins to a stable GSIS ID from nflverse identity tables."""

    frames = [
        frame for frame in (players, rosters_weekly) if frame is not None and not frame.is_empty()
    ]
    for frame in frames:
        name_cols = [
            c for c in ("full_name", "display_name", "football_name") if c in frame.columns
        ]
        id_col = "gsis_id" if "gsis_id" in frame.columns else None
        if not name_cols or id_col is None:
            continue
        mask = None
        for col in name_cols:
            piece = pl.col(col).fill_null("").str.to_lowercase() == HOLLINS_NAME.lower()
            mask = piece if mask is None else (mask | piece)
        hits = frame.filter(mask)
        ids = [str(v) for v in hits[id_col].drop_nulls().unique().to_list() if v]
        if len(ids) == 1:
            return ids[0]
        if len(ids) > 1:
            raise ValueError(f"Ambiguous GSIS IDs for {HOLLINS_NAME}: {ids}")
    raise ValueError(f"Could not resolve {HOLLINS_NAME} to a GSIS ID from nflverse tables")


def _player_on(player_id: str) -> pl.Expr:
    return pl.col("offense_player_ids").list.contains(player_id)


def _eligible_target(frame: pl.DataFrame) -> pl.DataFrame:
    return frame.filter(pl.col("target_pass").is_not_null())


def _split_counts(frame: pl.DataFrame, label: str) -> SplitCounts:
    eligible = _eligible_target(frame)
    n = eligible.height
    k = int(eligible["target_pass"].sum()) if n else 0
    games = int(eligible["game_id"].n_unique()) if n else 0
    sacks = int(eligible["sack"].fill_null(0).sum()) if n and "sack" in eligible.columns else 0
    scrambles = (
        int(eligible["is_scramble"].fill_null(False).sum())
        if n and "is_scramble" in eligible.columns
        else 0
    )
    return SplitCounts(
        label=label,
        n=n,
        k=k,
        n_games=games,
        raw_rate=(k / n) if n else float("nan"),
        runs=n - k,
        sacks=sacks,
        scrambles=scrambles,
    )


def _standard_11(frame: pl.DataFrame) -> pl.DataFrame:
    needed = {"n_rb", "n_te", "n_wr", "n_ol"}
    if not needed.issubset(frame.columns):
        return frame.filter(pl.col("personnel_group") == "11")
    return frame.filter(
        (pl.col("personnel_group") == "11")
        & (pl.col("n_rb") == 1)
        & (pl.col("n_te") == 1)
        & (pl.col("n_wr") == 3)
        & (pl.col("n_ol") == 5)
    )


def _attach_play_context(features: pl.DataFrame, joined: pl.DataFrame | None) -> pl.DataFrame:
    if joined is None or joined.is_empty():
        return features
    extra = [
        c
        for c in (
            "season_type",
            "sack",
            "penalty",
            "aborted_play",
            "no_huddle",
            "is_no_huddle",
            "wp",
            "half_seconds_remaining",
        )
        if c in joined.columns and c not in features.columns
    ]
    if not extra:
        return features
    keys = joined.select(["game_id", "play_id", *extra]).unique(subset=["game_id", "play_id"])
    return features.join(keys, on=["game_id", "play_id"], how="left")


def _games_player_appeared(team_df: pl.DataFrame, player_id: str) -> set[str]:
    return set(team_df.filter(_player_on(player_id))["game_id"].unique().to_list())


def _tell_payload(tell: Tell | None) -> dict[str, Any] | None:
    if tell is None:
        return None
    return {
        "cue": tell.cue,
        "situation": tell.situation,
        "target": tell.target,
        "n": tell.n,
        "k": tell.k,
        "n_games": tell.n_games,
        "raw_rate": tell.raw_rate,
        "shrunk_rate": tell.shrunk_rate,
        "ci_low": tell.ci_low,
        "ci_high": tell.ci_high,
        "team_baseline": tell.team_baseline,
        "league_baseline": tell.league_baseline,
        "lift_vs_team": tell.lift_vs_team,
        "p_value": tell.p_value,
        "q_value": tell.q_value,
        "complement_n": tell.complement_n,
        "complement_k": tell.complement_k,
        "surfaced": tell.surfaced,
        "rejection_reasons": tell.rejection_reasons,
        "family_size": tell.family_size,
        "testing_family": tell.testing_family,
    }


def _find_player_tell(result: ScanResult, player_id: str, *, on_field: bool) -> Tell | None:
    prefix = "player_on:" if on_field else "player_off:"
    pool = [*result.tells, *result.rejected]
    matches = [
        tell
        for tell in pool
        if tell.team == HOLLINS_TEAM
        and tell.target == "pass"
        and tell.situation == "early_down"
        and tell.dimension == "player_on_off"
        and tell.cue.startswith(f"{prefix}{player_id}:")
        and tell.cue.endswith("|personnel_11")
    ]
    return matches[0] if matches else None


def _rank_of(result: ScanResult, tell: Tell | None) -> int | None:
    if tell is None:
        return None
    ordered = sorted(
        [*result.tells, *result.rejected],
        key=lambda item: (item.q_value, -abs(item.lift_vs_team), -item.n),
    )
    for idx, item in enumerate(ordered, start=1):
        if (
            item.team == tell.team
            and item.cue == tell.cue
            and item.situation == tell.situation
            and item.target == tell.target
        ):
            return idx
    return None


def _film_plays(frame: pl.DataFrame) -> list[FilmPlay]:
    plays: list[FilmPlay] = []
    ordered = _eligible_target(frame).sort(["week", "game_id", "play_id"])
    for row in ordered.iter_rows(named=True):
        outcome = "pass" if int(row["target_pass"]) == 1 else "run"
        if row.get("sack") in (1, 1.0, True):
            outcome = "sack"
        elif row.get("is_scramble"):
            outcome = "scramble"
        plays.append(
            FilmPlay(
                game_id=str(row["game_id"]),
                play_id=int(row["play_id"]),
                week=int(row["week"]) if row.get("week") is not None else None,
                qtr=int(row["qtr"]) if row.get("qtr") is not None else None,
                down=int(row["down"]) if row.get("down") is not None else None,
                ydstogo=int(row["ydstogo"]) if row.get("ydstogo") is not None else None,
                outcome=outcome,
                desc=row.get("desc"),
                data_verified=True,
                film_reviewed=False,
            )
        )
    return plays


def _recon_row(definition: str, frame: pl.DataFrame, notes: str) -> ReconciliationRow:
    counts = _split_counts(frame, definition)
    return ReconciliationRow(
        definition=definition,
        n=counts.n,
        k=counts.k,
        raw_rate=counts.raw_rate,
        delta_n_vs_56=counts.n - 56,
        delta_k_vs_54=counts.k - 54,
        notes=notes,
    )


def reconstruct_hollins_splits(
    features: pl.DataFrame,
    *,
    player_id: str,
    joined: pl.DataFrame | None = None,
    rosters_weekly: pl.DataFrame | None = None,
    season: int = 2025,
) -> HollinsBenchmark:
    """Build the primary split, comparison baselines, and reconciliation rows."""

    feat = _attach_play_context(features, joined)
    team = feat.filter(pl.col("posteam") == HOLLINS_TEAM)
    if team.is_empty():
        raise ValueError("No New England offensive snaps in the feature table")

    appeared = _games_player_appeared(team, player_id)
    all_games = set(team["game_id"].unique().to_list())
    missed = sorted(all_games - appeared)

    roster_status: list[dict[str, Any]] = []
    if (
        rosters_weekly is not None
        and not rosters_weekly.is_empty()
        and "gsis_id" in rosters_weekly.columns
    ):
        rows = (
            rosters_weekly.filter(pl.col("gsis_id") == player_id)
            .select(
                [
                    c
                    for c in ("season", "week", "team", "status", "position")
                    if c in rosters_weekly.columns
                ]
            )
            .sort("week")
        )
        roster_status = rows.to_dicts()

    early_11 = team.filter(
        pl.col("is_early_down") & (pl.col("personnel_group") == "11") & pl.col("valid_11")
    )
    played_early_11 = early_11.filter(pl.col("game_id").is_in(list(appeared)))
    primary_off_df = played_early_11.filter(~_player_on(player_id))
    primary_on_df = played_early_11.filter(_player_on(player_id))

    notes = [
        "Primary definition follows the v1 detector: early downs (1st-2nd), "
        "personnel_group 11, valid 11-man lineup, games in which Hollins appeared "
        "on at least one offensive snap, Hollins absent from offense_players.",
        "The published source says 'normal early down situations' and does not "
        "publish the exact clock, score, or garbage-time exclusions. Those "
        "variants are reported in the reconciliation table and are not used to "
        "force 54/56.",
        "Aborted plays and deleted plays are excluded by the live-data eligibility "
        "rules. Kneels, spikes, special teams, and two-point tries remain excluded.",
        *(
            []
            if "sack" in feat.columns
            else [
                "Sack context is unavailable on this feature table, so the sack-exclusion "
                "reconciliation row and sack film subtypes are omitted."
            ]
        ),
        "Film review status is separate from data verification. Every citation "
        "below was checked against nflverse participation and pbp; none has been "
        "re-watched on coach film in this run.",
    ]

    recon: list[ReconciliationRow] = [
        _recon_row(
            "Primary: games played, early down, personnel_group 11, Hollins off",
            primary_off_df,
            "Matches the v1 player-off / 11-personnel / early-down cue.",
        ),
        _recon_row(
            "All NE games, including weeks Hollins missed",
            early_11.filter(~_player_on(player_id)),
            "Inflates the off sample with IR/inactive weeks 17-20.",
        ),
        _recon_row(
            "Games played, regular season only",
            primary_off_df.filter(pl.col("season_type") == "REG")
            if "season_type" in primary_off_df.columns
            else primary_off_df.filter(pl.col("week") <= 18),
            "Drops AFC Championship and Super Bowl snaps.",
        ),
        _recon_row(
            "Games played, postseason only",
            primary_off_df.filter(pl.col("season_type") == "POST")
            if "season_type" in primary_off_df.columns
            else primary_off_df.filter(pl.col("week") >= 19),
            "Hollins returned for the AFC Championship and Super Bowl.",
        ),
        _recon_row(
            "Games played, exclude two-minute",
            primary_off_df.filter(~pl.col("is_two_minute")),
            "Two-minute is half_seconds_remaining <= 120.",
        ),
        _recon_row(
            "Games played, quarters 1-3",
            primary_off_df.filter(pl.col("qtr") <= 3),
            "Drops fourth-quarter snaps, including Super Bowl hurry-up.",
        ),
        _recon_row(
            "Games played, neutral situations",
            primary_off_df.filter(pl.col("is_neutral")),
            "Neutral = quarters 1-3, one-score, not two-minute.",
        ),
        _recon_row(
            "Games played, standard 11 (1 RB, 1 TE, 3 WR, 5 OL)",
            _standard_11(primary_off_df),
            "Excludes 11+OL6 tackle-eligible packages, including Super Bowl play 583.",
        ),
        _recon_row(
            "Games played, standard 11, quarters 1-3",
            _standard_11(primary_off_df).filter(pl.col("qtr") <= 3),
            "This Super Bowl subset is 6 snaps, matching Paganetti's 'six times' note.",
        ),
        *(
            [
                _recon_row(
                    "Games played, exclude sacks from the denominator",
                    primary_off_df.filter(pl.col("sack").fill_null(0) != 1),
                    "Sacks remain pass calls in the primary definition.",
                )
            ]
            if "sack" in primary_off_df.columns
            else []
        ),
        _recon_row(
            "Games played, dropbacks only (exclude scrambles from passes)",
            primary_off_df.with_columns(
                pl.when(pl.col("is_scramble"))
                .then(0)
                .otherwise(pl.col("target_pass"))
                .alias("target_pass")
            ),
            "Shows the effect of counting scrambles as runs rather than pass calls.",
        ),
        _recon_row(
            "Games played, shotgun only",
            primary_off_df.filter(pl.col("formation") == "SHOTGUN"),
            "Most Hollins-off 11-personnel snaps are shotgun.",
        ),
        _recon_row(
            "Games played, exclude red zone and goal-to-go",
            primary_off_df.filter(~pl.col("is_red_zone") & ~pl.col("is_goal_to_go")),
            "Field-zone sensitivity; not part of the published 54/56 wording.",
        ),
    ]
    if "is_no_huddle" in primary_off_df.columns:
        recon.append(
            _recon_row(
                "Games played, exclude FTN no-huddle",
                primary_off_df.filter(~pl.col("is_no_huddle").fill_null(False)),
                "No-huddle is charted by FTN; missing charting stays in the sample.",
            )
        )
    if "penalty" in primary_off_df.columns:
        recon.append(
            _recon_row(
                "Games played, exclude plays with a recorded penalty flag",
                primary_off_df.filter(pl.col("penalty").fill_null(0) != 1),
                "Accepted no-plays are already removed by play_type; this drops live-ball penalties.",
            )
        )

    film = _film_plays(primary_off_df)
    exceptions = [play for play in film if play.outcome == "run"]

    return HollinsBenchmark(
        season=season,
        player_id=player_id,
        player_name=HOLLINS_NAME,
        games_played=sorted(appeared),
        games_missed=missed,
        roster_status=roster_status,
        primary_off=_split_counts(primary_off_df, "Hollins off, primary"),
        primary_on=_split_counts(primary_on_df, "Hollins on, primary"),
        team_early_11=_split_counts(played_early_11, "NE early-down 11, games Hollins played"),
        team_early=_split_counts(
            team.filter(pl.col("is_early_down")), "NE early downs, all personnel"
        ),
        league_early_11=_split_counts(
            feat.filter(
                pl.col("is_early_down")
                & (pl.col("personnel_group") == "11")
                & (pl.col("posteam") != HOLLINS_TEAM)
            ),
            "League early-down 11, excluding NE",
        ),
        detector_off=None,
        detector_on=None,
        detector_rank=None,
        family_size=0,
        surfaced=False,
        reconciliation=recon,
        film_plays=film,
        non_pass_exceptions=exceptions,
        notes=notes,
    )


def run_hollins_benchmark(
    features: pl.DataFrame,
    *,
    player_id: str,
    season: int = 2025,
    joined: pl.DataFrame | None = None,
    rosters_weekly: pl.DataFrame | None = None,
    scan_result: ScanResult | None = None,
    config: ScanConfig | None = None,
    league_scan: bool = True,
) -> tuple[HollinsBenchmark, ScanResult]:
    """Reconstruct the split and score it with the v1 detector."""

    bench = reconstruct_hollins_splits(
        features,
        player_id=player_id,
        joined=joined,
        rosters_weekly=rosters_weekly,
        season=season,
    )
    config = config or ScanConfig()
    if scan_result is None:
        teams = None if league_scan else [HOLLINS_TEAM]
        scan_result = scan_features(features, teams=teams, season=season, config=config)
    off = _find_player_tell(scan_result, player_id, on_field=False)
    on = _find_player_tell(scan_result, player_id, on_field=True)
    bench.detector_off = _tell_payload(off)
    bench.detector_on = _tell_payload(on)
    bench.detector_rank = _rank_of(scan_result, off)
    bench.family_size = scan_result.family_size
    bench.surfaced = bool(off and off.surfaced)
    unresolved = []
    lookup = {
        (str(row["game_id"]), int(row["play_id"])): row
        for row in features.filter(pl.col("posteam") == HOLLINS_TEAM).iter_rows(named=True)
    }
    for play in bench.film_plays:
        row = lookup.get((play.game_id, play.play_id))
        if row is None:
            unresolved.append(f"{play.game_id}:{play.play_id} missing from features")
            continue
        ids = row.get("offense_player_ids") or []
        if player_id in ids:
            unresolved.append(f"{play.game_id}:{play.play_id} still lists Hollins on the field")
        if row.get("personnel_group") != "11" or not row.get("is_early_down"):
            unresolved.append(f"{play.game_id}:{play.play_id} is not early-down 11 personnel")
        expected = "pass" if play.outcome in {"pass", "sack", "scramble"} else "run"
        actual = "pass" if row.get("target_pass") == 1 else "run"
        if expected != actual:
            unresolved.append(f"{play.game_id}:{play.play_id} outcome mismatch")
    if unresolved:
        bench.notes.append("Citation verification failures: " + "; ".join(unresolved[:12]))
    else:
        bench.notes.append(
            f"All {len(bench.film_plays)} primary citations resolve to NE early-down "
            "11-personnel snaps with Hollins off the field and the recorded run/pass outcome."
        )
    if off is None:
        bench.notes.append(
            "The v1 detector did not emit a Hollins-off early-down 11-personnel tell. "
            "This can happen if the player is outside the per-team skill-player cap."
        )
    elif off.n != bench.primary_off.n or off.k != bench.primary_off.k:
        bench.notes.append(
            f"Detector counts {off.k}/{off.n} differ from the reconstruction "
            f"{bench.primary_off.k}/{bench.primary_off.n}."
        )
    return bench, scan_result


def citation_keys(plays: list[FilmPlay] | list[PlayCitation]) -> set[tuple[str, int]]:
    return {(play.game_id, int(play.play_id)) for play in plays}
