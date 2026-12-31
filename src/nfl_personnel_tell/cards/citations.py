"""Classify card citations as support or counterexample."""

from __future__ import annotations

from nfl_personnel_tell.cards.models import CardCitation, CardTell
from nfl_personnel_tell.explorer.citations import outcome_from_desc

SUCCESS_OUTCOMES = {
    "pass": {"pass", "scramble", "sack"},
    "screen": {"screen"},
    "play_action": {"play-action"},
    "rpo": {"rpo", "RPO"},
    "blitz": {"blitz"},
}


def citation_outcome(cite: CardCitation, *, target: str) -> str | None:
    if cite.outcome:
        return cite.outcome
    return outcome_from_desc(cite.desc, target=target)


def classify_citation(tell: CardTell, cite: CardCitation) -> str:
    """Return support, counterexample, or unknown."""

    outcome = citation_outcome(cite, target=tell.target)
    if outcome:
        success = outcome in SUCCESS_OUTCOMES.get(tell.target, set())
        matches = success if tell.direction == "high" else not success
        return "support" if matches else "counterexample"
    counter_keys = {(item.game_id, item.play_id) for item in tell.counterexamples}
    if (cite.game_id, cite.play_id) in counter_keys or cite.kind == "counterexample":
        return "counterexample"
    # Scan citations already mark supporting plays. Play-action and RPO
    # descriptions rarely name the call, so trust that label when the
    # counterexample list is capped and the outcome cannot be inferred.
    if cite.kind == "support":
        return "support"
    failures = tell.n - tell.k if tell.direction == "high" else tell.k
    if len(tell.counterexamples) >= 12 and failures > len(tell.counterexamples):
        return "unknown"
    return "unknown"
