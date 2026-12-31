"""Build a weekly matchup brief from scan results and optional context."""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

import polars as pl

from nfl_personnel_tell.brief.deltas import cleared_tells
from nfl_personnel_tell.brief.models import ATTRIBUTION, BriefDocument
from nfl_personnel_tell.brief.select import DEFAULT_TELLS_PER_SECTION, select_brief_tells
from nfl_personnel_tell.models import CoverageReport, ScanResult

ET = ZoneInfo("America/New_York")


def generated_at_et(now: datetime | None = None) -> str:
    stamp = now or datetime.now(ET)
    stamp = stamp.replace(tzinfo=ET) if stamp.tzinfo is None else stamp.astimezone(ET)
    return stamp.strftime("%Y-%m-%d %H:%M ET")


def coverage_warnings(coverage: CoverageReport, *, data_through_week: int | None) -> list[str]:
    notes = list(coverage.notes)
    if coverage.skipped_targets:
        notes.append(
            "Skipped targets (charting unavailable): " + ", ".join(coverage.skipped_targets)
        )
    if coverage.missing_ftn_seasons:
        notes.append(
            "FTN charting missing for seasons "
            + ", ".join(str(s) for s in coverage.missing_ftn_seasons)
        )
    if coverage.missing_participation_seasons:
        notes.append(
            "Participation missing for seasons "
            + ", ".join(str(s) for s in coverage.missing_participation_seasons)
        )
    if data_through_week is None or data_through_week < 1:
        notes.append("No completed regular-season weeks before this matchup.")
    # Deduplicate while preserving order.
    seen: set[str] = set()
    ordered: list[str] = []
    for note in notes:
        if note and note not in seen:
            seen.add(note)
            ordered.append(note)
    return ordered


def generate_brief(
    result: ScanResult,
    *,
    team: str,
    opponent: str,
    season: int,
    week: int,
    data_through_week: int | None,
    prior: ScanResult | None = None,
    rosters: pl.DataFrame | None = None,
    tells_per_section: int = DEFAULT_TELLS_PER_SECTION,
    max_citations: int = 5,
    generated_at: datetime | None = None,
) -> BriefDocument:
    team = team.upper()
    opponent = opponent.upper()
    self_scout, opponent_tells, audit = select_brief_tells(
        result,
        team=team,
        opponent=opponent,
        season=season,
        week=week,
        prior=prior,
        rosters=rosters,
        tells_per_section=tells_per_section,
        max_citations=max_citations,
    )
    return BriefDocument(
        team=team,
        opponent=opponent,
        season=season,
        week=week,
        data_through_week=data_through_week,
        generated_at_et=generated_at_et(generated_at),
        coverage_warnings=coverage_warnings(result.coverage, data_through_week=data_through_week),
        self_scout=self_scout,
        opponent_tells=opponent_tells,
        cleared=cleared_tells(result, prior, teams={team, opponent}),
        audit_tells=audit,
        family_size=result.family_size,
        testing_family=result.testing_family,
        attribution=ATTRIBUTION,
    )
