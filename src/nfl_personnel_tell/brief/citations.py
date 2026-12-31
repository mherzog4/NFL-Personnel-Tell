"""Select representative film citations for the 1-page brief."""

from __future__ import annotations

from nfl_personnel_tell.brief.models import BriefCitation
from nfl_personnel_tell.models import PlayCitation, Tell


def _cite_key(cite: PlayCitation) -> tuple[str, int]:
    return cite.game_id, cite.play_id


def _spread(citations: list[PlayCitation], limit: int) -> list[PlayCitation]:
    if limit <= 0 or not citations:
        return []
    if len(citations) <= limit:
        return list(citations)

    picked: list[PlayCitation] = []
    seen_games: set[str] = set()
    seen_keys: set[tuple[str, int]] = set()
    for cite in citations:
        key = _cite_key(cite)
        if cite.game_id in seen_games or key in seen_keys:
            continue
        picked.append(cite)
        seen_games.add(cite.game_id)
        seen_keys.add(key)
        if len(picked) >= limit:
            return picked

    for cite in citations:
        key = _cite_key(cite)
        if key in seen_keys:
            continue
        picked.append(cite)
        seen_keys.add(key)
        if len(picked) >= limit:
            break
    return picked[:limit]


def supporting_citations(tell: Tell) -> list[PlayCitation]:
    """Cited snaps that match the tell direction, excluding counterexamples."""

    counter_keys = {_cite_key(cite) for cite in tell.counterexamples}
    supports = [cite for cite in tell.citations if _cite_key(cite) not in counter_keys]
    return supports or list(tell.citations)


def select_display_citations(
    tell: Tell,
    *,
    max_citations: int = 5,
    min_citations: int = 3,
) -> list[BriefCitation]:
    """Return 3-5 representative plays, including a counterexample when one exists."""

    max_citations = max(min_citations, min(max_citations, 5))
    supports = supporting_citations(tell)
    counters = list(tell.counterexamples)
    reserved = 1 if counters else 0
    support_budget = max(1, max_citations - reserved)
    if len(supports) >= min_citations:
        support_budget = max(min_citations - reserved, min(support_budget, len(supports)))
    support_budget = min(support_budget, max_citations - reserved, len(supports) or 0)

    chosen_support = _spread(supports, support_budget if supports else 0)
    display = [BriefCitation.from_play(cite, kind="support") for cite in chosen_support]
    chosen_keys = {_cite_key(cite) for cite in chosen_support}
    if counters:
        counter = next((cite for cite in counters if _cite_key(cite) not in chosen_keys), None)
        if counter is not None:
            display.append(BriefCitation.from_play(counter, kind="counterexample"))
    return display[:max_citations]


def citation_keys(tell: Tell) -> set[tuple[str, int]]:
    return {_cite_key(cite) for cite in tell.citations}
