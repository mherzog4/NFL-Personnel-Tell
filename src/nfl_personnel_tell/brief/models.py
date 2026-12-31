"""Structured models for a weekly matchup scouting brief."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from nfl_personnel_tell.models import PlayCitation, Tell

BriefSection = Literal["self_scout", "opponent"]
DeltaStatus = Literal["NEW", "STRENGTHENED", "UNCHANGED"]
CitationKind = Literal["support", "counterexample"]

EMPTY_STATE = "No statistically reliable tells passed FDR thresholds."
FILM_NOTE = "Plays are data-verified from nflverse. They are not film-reviewed until watched."
ATTRIBUTION = (
    "Play-by-play, participation, FTN charting, weekly rosters, and schedules from "
    "nflverse. Most nflverse tables are CC-BY 4.0. FTN charting and 2023+ participation "
    "© FTN Data via nflverse, licensed CC-BY-SA 4.0. Participation 2016-2022 © NFL Next "
    "Gen Stats via nflverse. Derived tables modified by NFL-Personnel-Tell."
)


class BriefCitation(BaseModel):
    """One film citation shown on the brief or written to the companion CSV."""

    game_id: str
    play_id: int
    week: int | None = None
    qtr: int | None = None
    clock: str | None = None
    down: int | None = None
    ydstogo: int | None = None
    desc: str | None = None
    kind: CitationKind = "support"

    @classmethod
    def from_play(cls, cite: PlayCitation, *, kind: CitationKind) -> BriefCitation:
        return cls(
            game_id=cite.game_id,
            play_id=cite.play_id,
            week=cite.week,
            qtr=cite.qtr,
            clock=cite.clock,
            down=cite.down,
            ydstogo=cite.ydstogo,
            desc=cite.desc,
            kind=kind,
        )


class BriefTell(BaseModel):
    """A selected tell with coach-facing language and display citations."""

    section: BriefSection
    tell: Tell
    cue_plain: str
    situation_plain: str
    predicted_call: str
    suggestion: str
    delta: DeltaStatus | None = None
    injury_flag: str | None = None
    display_citations: list[BriefCitation] = Field(default_factory=list)
    rank_score: float = 0.0
    displayed: bool = True


class ClearedTell(BaseModel):
    """A tell that surfaced last week and no longer clears FDR thresholds."""

    team: str
    cue_plain: str
    situation_plain: str
    predicted_call: str
    prior_n: int
    prior_shrunk_rate: float
    prior_q_value: float


class BriefDocument(BaseModel):
    """Complete 1-page brief payload used by every renderer."""

    team: str
    opponent: str
    season: int
    week: int
    data_through_week: int | None = None
    generated_at_et: str
    coverage_warnings: list[str] = Field(default_factory=list)
    self_scout: list[BriefTell] = Field(default_factory=list)
    opponent_tells: list[BriefTell] = Field(default_factory=list)
    cleared: list[ClearedTell] = Field(default_factory=list)
    audit_tells: list[BriefTell] = Field(default_factory=list)
    family_size: int = 0
    testing_family: str = ""
    attribution: str = ATTRIBUTION
    film_note: str = FILM_NOTE
    empty_state: str = EMPTY_STATE

    @property
    def is_empty(self) -> bool:
        return not self.self_scout and not self.opponent_tells

    @property
    def stem(self) -> str:
        return f"{self.season}_w{self.week:02d}_{self.team}_vs_{self.opponent}_brief"
