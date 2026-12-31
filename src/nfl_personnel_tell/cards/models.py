"""Normalized tell payload used by the card renderer."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

CardFormat = Literal["square", "portrait"]

FORMAT_SIZES: dict[CardFormat, tuple[int, int]] = {
    "square": (1200, 1200),
    "portrait": (1200, 1500),
}


class CardCitation(BaseModel):
    """Film-verifiable play identifier shown on the card."""

    game_id: str
    play_id: int
    week: int | None = None
    qtr: int | None = None
    clock: str | None = None
    down: int | None = None
    ydstogo: int | None = None
    outcome: str | None = None
    desc: str | None = None
    kind: Literal["support", "counterexample", "unknown"] = "support"


class CardTell(BaseModel):
    """One tell prepared for a public visual card."""

    id: str
    team: str
    season: int | None = None
    target: str
    dimension: str
    cue: str
    cue_plain: str
    situation: str
    situation_plain: str
    direction: str
    n: int
    k: int
    n_games: int
    raw_rate: float
    shrunk_rate: float
    ci_low: float
    ci_high: float
    team_baseline: float | None = None
    league_baseline: float | None = None
    lift_vs_team: float | None = None
    p_value: float | None = None
    q_value: float
    citations: list[CardCitation] = Field(default_factory=list)
    counterexamples: list[CardCitation] = Field(default_factory=list)
    surfaced: bool = False
    rejection_reasons: list[str] = Field(default_factory=list)
    weeks: list[int] = Field(default_factory=list)
    data_through_week: int | None = None
    source: str = "nflverse"
