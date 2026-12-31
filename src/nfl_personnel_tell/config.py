"""Runtime configuration for loading, scanning, and filtering tells."""

from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel, Field

DEFAULT_CACHE_DIR = Path(".cache/nfl_personnel_tell")


class ScanConfig(BaseModel):
    """Predeclared scan and decision thresholds."""

    min_n: int = Field(default=20, ge=1)
    min_games: int = Field(default=3, ge=1)
    min_complement_n: int = Field(default=20, ge=1)
    min_lift: float = Field(default=0.10, ge=0.0, le=1.0)
    q_threshold: float = Field(default=0.05, gt=0.0, le=1.0)
    prior_strength_default: float = Field(default=24.0, gt=0.0)
    prior_strength_min: float = Field(default=4.0, gt=0.0)
    prior_strength_max: float = Field(default=120.0, gt=0.0)
    max_player_cues_per_team: int = Field(default=18, ge=1)
    include_interactions: bool = True
    player_require_appearance: bool = True
    fdr_family: str = "scanned_teams"
