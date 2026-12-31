"""Pydantic schema for the static explorer snapshot."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

SCHEMA_VERSION = 1

CueType = Literal["personnel_package", "player_on_off", "formation", "motion", "interaction"]
Unit = Literal["offense", "defense"]


class ExplorerCitation(BaseModel):
    """Film-verifiable play row shown in the explorer citation table."""

    game_id: str
    play_id: int
    week: int | None = None
    opponent: str | None = None
    qtr: int | None = None
    clock: str | None = None
    down: int | None = None
    ydstogo: int | None = None
    formation: str | None = None
    outcome: str | None = None
    desc: str | None = None
    kind: Literal["support", "counterexample"] = "support"


class SituationFacets(BaseModel):
    """Filter facets derived from the scanner situation label. Not a rescan."""

    down: str | None = None
    distance: str | None = None
    field_zone: str | None = None
    score_state: str | None = None


class ExplorerTell(BaseModel):
    """One surfaced tell with original scan statistics and citations."""

    id: str
    team: str
    season: int | None = None
    unit: Unit
    target: str
    dimension: str
    cue_type: CueType
    cue: str
    cue_plain: str
    situation: str
    situation_plain: str
    facets: SituationFacets
    direction: str
    predicted_call: str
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
    league_cue_rate: float = 0.0
    league_cue_lift: float = 0.0
    abs_league_cue_lift: float = 0.0
    structural_prior: bool = False
    default_visible: bool = True
    surprise_score: float = 0.0
    p_value: float
    q_value: float
    complement_n: int
    complement_k: int
    family_size: int
    testing_family: str
    citation_count: int
    citations: list[ExplorerCitation] = Field(default_factory=list)


class TeamSummary(BaseModel):
    abbr: str
    name: str
    tell_count: int
    offense_tells: int
    defense_tells: int
    chunk: str
    bytes: int = 0


class SnapshotInfo(BaseModel):
    id: str
    season: int | None = None
    label: str
    data_through_week: int | None = None
    generated_at_et: str
    family_size: int = 0
    testing_family: str = ""
    tell_count: int = 0
    source: str = "nflverse"
    partial: bool = False
    data_mode: str = "complete"
    path: str = ""


class AttributionBlock(BaseModel):
    statement: str
    modifications: str
    sources: list[str]
    licenses: list[dict[str, str]]
    repo_url: str
    derived_data_license: str
    software_license: str
    data_boundary: str


class ExplorerManifest(BaseModel):
    schema_version: int = SCHEMA_VERSION
    snapshot_id: str
    seasons: list[int] = Field(default_factory=list)
    snapshots: list[SnapshotInfo] = Field(default_factory=list)
    default_snapshot: str
    data_through_week: int | None = None
    generated_at_et: str
    family_size: int = 0
    testing_family: str = ""
    fdr_note: str
    teams: list[TeamSummary]
    attribution: AttributionBlock
    coverage: dict[str, Any] = Field(default_factory=dict)
    config: dict[str, Any] = Field(default_factory=dict)
    demo: bool = False
    demo_note: str | None = None
    partial: bool = False
    data_mode: str = "complete"
    top_league_tells: list[ExplorerTell] = Field(default_factory=list)


class TeamChunk(BaseModel):
    schema_version: int = SCHEMA_VERSION
    snapshot_id: str
    team: str
    name: str
    tells: list[ExplorerTell]
    attribution: str
