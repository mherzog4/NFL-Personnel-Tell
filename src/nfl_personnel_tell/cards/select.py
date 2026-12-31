"""Select a tell and refuse cards for unvalidated findings."""

from __future__ import annotations

from nfl_personnel_tell.cards.models import CardCitation, CardTell


class CardRefused(ValueError):
    """Raised when a tell did not pass detector thresholds."""


class CardSelectionError(ValueError):
    """Raised when team/tell selection is ambiguous or empty."""


def assert_validated(tell: CardTell, *, q_threshold: float = 0.05) -> None:
    reasons: list[str] = []
    if not tell.surfaced:
        reasons.append("tell did not surface")
    if tell.rejection_reasons:
        reasons.extend(tell.rejection_reasons)
    if tell.q_value > q_threshold:
        reasons.append(f"q>{q_threshold}")
    if not tell.citations:
        reasons.append("missing_citations")
    if tell.n <= 0:
        reasons.append("n<=0")
    # Deduplicate while preserving order.
    seen: set[str] = set()
    ordered = []
    for reason in reasons:
        if reason not in seen:
            seen.add(reason)
            ordered.append(reason)
    if ordered:
        raise CardRefused(
            "Refusing to generate a card for an unvalidated tell "
            f"({tell.id}): " + ", ".join(ordered)
        )


def filter_team(tells: list[CardTell], team: str | None) -> list[CardTell]:
    if not team:
        return tells
    wanted = team.upper()
    return [tell for tell in tells if tell.team.upper() == wanted]


def _matches(tell: CardTell, query: str) -> bool:
    needle = query.strip().lower()
    haystacks = [
        tell.id.lower(),
        tell.cue.lower(),
        tell.cue_plain.lower(),
        tell.situation.lower(),
        tell.target.lower(),
        f"{tell.cue}|{tell.situation}|{tell.target}|{tell.direction}".lower(),
    ]
    return any(needle == item or needle in item for item in haystacks)


def select_tell(
    tells: list[CardTell],
    *,
    team: str | None = None,
    query: str | None = None,
    q_threshold: float = 0.05,
) -> CardTell:
    scoped = filter_team(tells, team)
    if not scoped:
        raise CardSelectionError(
            "No tells found" + (f" for team {team.upper()}" if team else "")
        )
    if query:
        if query.isdigit():
            index = int(query)
            surfaced = [tell for tell in scoped if tell.surfaced]
            pool = surfaced or scoped
            if index < 0 or index >= len(pool):
                raise CardSelectionError(f"Tell index {index} is out of range")
            chosen = pool[index]
        else:
            matches = [tell for tell in scoped if _matches(tell, query)]
            if not matches:
                raise CardSelectionError(f"No tell matched {query!r}")
            surfaced_matches = [tell for tell in matches if tell.surfaced]
            pool = surfaced_matches or matches
            exact = [tell for tell in pool if tell.id.lower() == query.strip().lower()]
            chosen = (
                exact[0]
                if exact
                else sorted(
                    pool,
                    key=lambda tell: (
                        tell.q_value,
                        -abs(tell.lift_vs_team or 0.0),
                        -tell.n,
                    ),
                )[0]
            )
    else:
        surfaced = [tell for tell in scoped if tell.surfaced and tell.q_value <= q_threshold]
        if not surfaced:
            # Prefer a rejected candidate so the CLI can emit a refusal, not a silent miss.
            chosen = scoped[0]
        else:
            chosen = sorted(surfaced, key=lambda tell: (tell.q_value, -tell.n))[0]
    assert_validated(chosen, q_threshold=q_threshold)
    return chosen


def display_citations(tell: CardTell, *, max_support: int = 3) -> list[CardCitation]:
    """Pick representative supporting plays plus a counterexample when one exists."""

    counter_keys = {(cite.game_id, cite.play_id) for cite in tell.counterexamples}
    supports = [
        cite
        for cite in tell.citations
        if cite.kind != "counterexample" and (cite.game_id, cite.play_id) not in counter_keys
    ]
    if not supports:
        supports = [cite for cite in tell.citations if cite.kind != "counterexample"]
    counters = list(tell.counterexamples) or [
        cite for cite in tell.citations if cite.kind == "counterexample"
    ]

    picked: list[CardCitation] = []
    seen_games: set[str] = set()
    seen_keys: set[tuple[str, int]] = set()
    for cite in supports:
        key = (cite.game_id, cite.play_id)
        if cite.game_id in seen_games or key in seen_keys:
            continue
        picked.append(cite.model_copy(update={"kind": "support"}))
        seen_games.add(cite.game_id)
        seen_keys.add(key)
        if len(picked) >= max_support:
            break
    if len(picked) < max_support:
        for cite in supports:
            key = (cite.game_id, cite.play_id)
            if key in seen_keys:
                continue
            picked.append(cite.model_copy(update={"kind": "support"}))
            seen_keys.add(key)
            if len(picked) >= max_support:
                break
    if counters:
        counter = counters[0]
        key = (counter.game_id, counter.play_id)
        if key not in seen_keys:
            picked.append(counter.model_copy(update={"kind": "counterexample"}))
    return picked
