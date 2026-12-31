"""Structured tell, citation, and scan-result models."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

TellTarget = Literal["pass", "screen", "play_action", "rpo", "blitz"]
TellDimension = Literal["personnel", "player_on_off", "formation", "motion", "interaction"]
TellDirection = Literal["high", "low"]


class PlayCitation(BaseModel):
    """Film-verifiable play identifier."""

    game_id: str
    play_id: int
    week: int | None = None
    qtr: int | None = None
    clock: str | None = None
    down: int | None = None
    ydstogo: int | None = None
    desc: str | None = None


class Tell(BaseModel):
    """One statistically evaluated personnel / formation / motion tell."""

    team: str
    season: int | None = None
    target: TellTarget
    dimension: TellDimension
    cue: str
    situation: str
    direction: TellDirection
    n: int
    k: int
    n_games: int
    raw_rate: float
    shrunk_rate: float
    ci_low: float
    ci_high: float
    team_baseline: float
    league_baseline: float
    lift_vs_team: float
    p_value: float
    q_value: float
    complement_n: int
    complement_k: int
    prior_strength: float
    testing_family: str
    family_size: int
    citations: list[PlayCitation] = Field(default_factory=list)
    counterexamples: list[PlayCitation] = Field(default_factory=list)
    surfaced: bool = False
    rejection_reasons: list[str] = Field(default_factory=list)


class CoverageReport(BaseModel):
    """Join and charting availability for a scan window."""

    seasons: list[int] = Field(default_factory=list)
    weeks: list[int] = Field(default_factory=list)
    pbp_plays: int = 0
    joined_participation: int = 0
    joined_ftn: int = 0
    eligible_snaps: int = 0
    missing_participation_seasons: list[int] = Field(default_factory=list)
    missing_ftn_seasons: list[int] = Field(default_factory=list)
    skipped_targets: list[str] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)


class ScanResult(BaseModel):
    """Scanner output, including rejected candidates for audit."""

    tells: list[Tell]
    rejected: list[Tell] = Field(default_factory=list)
    coverage: CoverageReport = Field(default_factory=CoverageReport)
    family_size: int = 0
    testing_family: str = "scanned_teams"
    config: dict[str, Any] = Field(default_factory=dict)
    attribution: str = (
        "Play-by-play, participation, and FTN charting from nflverse. "
        "FTN charting and 2023+ participation © FTN Data via nflverse, "
        "licensed CC-BY-SA 4.0. Derived tell tables modified by NFL-Personnel-Tell."
    )
