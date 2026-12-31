"""Rank, deduplicate, and split surfaced tells for a matchup brief."""

from __future__ import annotations

import math

import polars as pl

from nfl_personnel_tell.brief.citations import citation_keys, select_display_citations
from nfl_personnel_tell.brief.deltas import (
    classify_delta,
    index_surfaced,
    prior_covered_teams,
    tell_key,
)
from nfl_personnel_tell.brief.injury import injury_flag_for_tell, parse_player_cue
from nfl_personnel_tell.brief.language import (
    cue_plain,
    opponent_prep_note,
    predicted_call,
    self_scout_suggestion,
    situation_plain,
)
from nfl_personnel_tell.brief.models import BriefSection, BriefTell
from nfl_personnel_tell.models import ScanResult, Tell

DEFAULT_TELLS_PER_SECTION = 3
JACCARD_OVERLAP = 0.65
NESTED_SITUATIONS = {
    "third_short": "third_down",
    "third_medium": "third_down",
    "third_long": "third_down",
    "goal_to_go": "red_zone",
}


def jaccard(left: set[tuple[str, int]], right: set[tuple[str, int]]) -> float:
    if not left or not right:
        return 0.0
    union = left | right
    if not union:
        return 0.0
    return len(left & right) / len(union)


def rank_score(tell: Tell, *, matchup_relevant: bool) -> float:
    effect = abs(tell.lift_vs_team)
    sample = math.log1p(tell.n)
    strength = -math.log10(max(tell.q_value, 1e-12))
    relevance = 1.2 if matchup_relevant else 1.0
    games = math.log1p(tell.n_games)
    return effect * sample * (1.0 + 0.12 * strength) * games * relevance


def _same_family(left: Tell, right: Tell) -> bool:
    return (
        left.team == right.team
        and left.target == right.target
        and left.direction == right.direction
    )


def _nested_situation(left: Tell, right: Tell) -> bool:
    return (
        NESTED_SITUATIONS.get(left.situation) == right.situation
        or NESTED_SITUATIONS.get(right.situation) == left.situation
    )


def is_redundant(candidate: Tell, kept: Tell) -> bool:
    if not _same_family(candidate, kept):
        return False
    overlap = jaccard(citation_keys(candidate), citation_keys(kept))
    if overlap >= JACCARD_OVERLAP:
        return True
    same_cue = candidate.cue == kept.cue
    return bool(
        same_cue and (candidate.situation == kept.situation or _nested_situation(candidate, kept))
    )


def _same_player_complement(left: Tell, right: Tell) -> bool:
    left_player = parse_player_cue(left.cue)
    right_player = parse_player_cue(right.cue)
    if not left_player or not right_player:
        return False
    return (
        left.team == right.team
        and left.target == right.target
        and left.situation == right.situation
        and left_player[0] == right_player[0]
        and left.cue.split("|")[-1] == right.cue.split("|")[-1]
        and left.cue.split(":", 1)[0] != right.cue.split(":", 1)[0]
    )


def _preference_key(tell: Tell) -> tuple[float, int, float, int]:
    player_off = 0 if tell.cue.startswith("player_off:") else 1
    return (-abs(tell.lift_vs_team), player_off, tell.q_value, -tell.n)


def deduplicate(tells: list[Tell]) -> list[Tell]:
    kept: list[Tell] = []
    for tell in tells:
        replaced = False
        skip = False
        for idx, prior in enumerate(kept):
            overlap_dup = is_redundant(tell, prior)
            complement = _same_player_complement(tell, prior)
            if not overlap_dup and not complement:
                continue
            if _preference_key(tell) < _preference_key(prior):
                kept[idx] = tell
                replaced = True
            skip = True
            break
        if skip and not replaced:
            continue
        if not skip:
            kept.append(tell)
    return kept


def _section_for(tell: Tell, *, team: str, opponent: str) -> BriefSection | None:
    if tell.team == team:
        return "self_scout"
    if tell.team == opponent:
        return "opponent"
    return None


def _to_brief_tell(
    tell: Tell,
    *,
    section: BriefSection,
    our_team: str,
    prior_index: dict[tuple[str, str, str, str, str], Tell],
    has_prior: bool,
    prior_teams: set[str] | None,
    rosters: pl.DataFrame | None,
    season: int,
    week: int,
    matchup_relevant: bool,
    max_citations: int,
) -> BriefTell:
    suggestion = (
        self_scout_suggestion(tell)
        if section == "self_scout"
        else opponent_prep_note(tell, our_team=our_team)
    )
    covered = prior_teams is None or tell.team.upper() in prior_teams
    delta = classify_delta(tell, prior_index.get(tell_key(tell))) if has_prior and covered else None
    return BriefTell(
        section=section,
        tell=tell,
        cue_plain=cue_plain(tell.cue),
        situation_plain=situation_plain(tell.situation),
        predicted_call=predicted_call(tell),
        suggestion=suggestion,
        delta=delta,
        injury_flag=injury_flag_for_tell(tell, rosters, season=season, week=week),
        display_citations=select_display_citations(tell, max_citations=max_citations),
        rank_score=rank_score(tell, matchup_relevant=matchup_relevant),
        displayed=True,
    )


def select_brief_tells(
    result: ScanResult,
    *,
    team: str,
    opponent: str,
    season: int,
    week: int,
    prior: ScanResult | None = None,
    rosters: pl.DataFrame | None = None,
    tells_per_section: int = DEFAULT_TELLS_PER_SECTION,
    max_citations: int = 5,
) -> tuple[list[BriefTell], list[BriefTell], list[BriefTell]]:
    """Return displayed self-scout tells, opponent tells, and the audit pool."""

    team = team.upper()
    opponent = opponent.upper()
    prior_index = index_surfaced(prior)
    has_prior = prior is not None
    prior_teams = prior_covered_teams(prior)

    surfaced = [tell for tell in result.tells if tell.surfaced and tell.team in {team, opponent}]
    ranked = sorted(
        surfaced,
        key=lambda tell: (
            -rank_score(tell, matchup_relevant=True),
            0 if tell.cue.startswith("player_off:") else 1,
            tell.q_value,
            -tell.n,
        ),
    )
    unique = deduplicate(ranked)
    unique.sort(
        key=lambda tell: (
            -rank_score(tell, matchup_relevant=True),
            0 if tell.cue.startswith("player_off:") else 1,
            tell.q_value,
            -tell.n,
        )
    )

    audit: list[BriefTell] = []
    self_pool: list[BriefTell] = []
    opp_pool: list[BriefTell] = []
    for tell in unique:
        section = _section_for(tell, team=team, opponent=opponent)
        if section is None:
            continue
        item = _to_brief_tell(
            tell,
            section=section,
            our_team=team,
            prior_index=prior_index,
            has_prior=has_prior,
            prior_teams=prior_teams,
            rosters=rosters,
            season=season,
            week=week,
            matchup_relevant=True,
            max_citations=max_citations,
        )
        audit.append(item)
        if section == "self_scout":
            self_pool.append(item)
        else:
            opp_pool.append(item)

    self_scout = self_pool[:tells_per_section]
    opponent_tells = opp_pool[:tells_per_section]
    displayed_ids = {id(item.tell) for item in self_scout + opponent_tells}
    for item in audit:
        item.displayed = id(item.tell) in displayed_ids
    return self_scout, opponent_tells, audit
