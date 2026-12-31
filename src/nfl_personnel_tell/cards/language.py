"""Plain football language for headlines, alt text, and draft captions."""

from __future__ import annotations

from nfl_personnel_tell.brief.language import cue_plain, situation_plain
from nfl_personnel_tell.cards.models import CardCitation, CardTell
from nfl_personnel_tell.explorer.teams import TEAM_NAMES

TEAM_SHORT: dict[str, str] = {
    "ARI": "Arizona",
    "ATL": "Atlanta",
    "BAL": "Baltimore",
    "BUF": "Buffalo",
    "CAR": "Carolina",
    "CHI": "Chicago",
    "CIN": "Cincinnati",
    "CLE": "Cleveland",
    "DAL": "Dallas",
    "DEN": "Denver",
    "DET": "Detroit",
    "GB": "Green Bay",
    "HOU": "Houston",
    "IND": "Indianapolis",
    "JAX": "Jacksonville",
    "KC": "Kansas City",
    "LA": "the Rams",
    "LAC": "the Chargers",
    "LV": "Las Vegas",
    "MIA": "Miami",
    "MIN": "Minnesota",
    "NE": "New England",
    "NO": "New Orleans",
    "NYG": "the Giants",
    "NYJ": "the Jets",
    "PHI": "Philadelphia",
    "PIT": "Pittsburgh",
    "SEA": "Seattle",
    "SF": "San Francisco",
    "TB": "Tampa Bay",
    "TEN": "Tennessee",
    "WAS": "Washington",
}

SITUATION_HEADLINE = {
    "early_down": "early-down",
    "third_down": "third-down",
    "third_short": "third-and-short",
    "third_medium": "third-and-medium",
    "third_long": "third-and-long",
    "red_zone": "red-zone",
    "goal_to_go": "goal-to-go",
    "neutral": "neutral-situation",
    "backed_up": "backed-up",
}

CALL_VERB = {
    ("pass", "high"): "passed",
    ("pass", "low"): "ran",
    ("screen", "high"): "threw a screen",
    ("screen", "low"): "skipped the screen",
    ("play_action", "high"): "used play-action",
    ("play_action", "low"): "skipped play-action",
    ("rpo", "high"): "ran an RPO",
    ("rpo", "low"): "skipped the RPO",
    ("blitz", "high"): "blitzed",
    ("blitz", "low"): "did not blitz",
}

ATTRIBUTION_LINE = (
    "nflverse · FTN Data · NFL Next Gen Stats · Pro Football Reference · "
    "CC-BY 4.0 & CC-BY-SA 4.0 · derived tables modified"
)
FILM_NOTE = "Data-verified from nflverse. Not yet film-reviewed."
FIXTURE_NOTE = "Synthetic fixture. Play IDs are not film-verifiable."
CREDIT_LINE = "per @FantasyPtsData"


def team_short(team: str) -> str:
    return TEAM_SHORT.get(team.upper(), TEAM_NAMES.get(team.upper(), team))


def team_full(team: str) -> str:
    return TEAM_NAMES.get(team.upper(), team)


def pct(value: float | None) -> str:
    if value is None or value != value:
        return "unavailable"
    return f"{value:.1%}"


def q_fmt(value: float) -> str:
    if value < 0.001:
        return f"{value:.2e}"
    return f"{value:.3f}"


def citation_key(cite: CardCitation) -> str:
    return f"{cite.game_id} #{cite.play_id}"


def _player_clause(cue: str, cue_text: str) -> str:
    if cue.startswith("player_off:"):
        name = cue_text.split(" off the field", 1)[0]
        package = ""
        if " in " in cue_text:
            package = cue_text.split(" in ", 1)[1]
        if package:
            return f"without {name} in {package}"
        return f"without {name}"
    if cue.startswith("player_on:"):
        name = cue_text.split(" on the field", 1)[0]
        package = ""
        if " in " in cue_text:
            package = cue_text.split(" in ", 1)[1]
        if package:
            return f"with {name} on the field in {package}"
        return f"with {name} on the field"
    if cue.startswith("personnel_") or cue.startswith("opp_personnel_"):
        return f"in {cue_text}"
    if cue.startswith("formation_"):
        return f"from {cue_text}"
    if cue in {"motion_yes", "opp_motion_yes"}:
        return "after pre-snap motion"
    if cue == "motion_no":
        return "with no pre-snap motion"
    return cue_text


def sentence_case(text: str) -> str:
    stripped = text.strip()
    if not stripped:
        return stripped
    return stripped[0].upper() + stripped[1:]


def call_count(tell: CardTell) -> int:
    return tell.k if tell.direction == "high" else tell.n - tell.k


def call_unit(tell: CardTell) -> str:
    if tell.target == "blitz":
        return "dropbacks"
    if tell.target == "pass":
        return "snaps"
    return "plays"


def headline(tell: CardTell) -> str:
    """Direct headline: team, cue, situation, and tendency. No statistical jargon."""

    team = team_short(tell.team)
    verb = CALL_VERB.get((tell.target, tell.direction), tell.target.replace("_", " "))
    situation = SITUATION_HEADLINE.get(tell.situation, tell.situation_plain.replace(" ", "-"))
    cue_text = tell.cue_plain or cue_plain(tell.cue)
    clause = _player_clause(tell.cue, cue_text)
    count = call_count(tell)
    if tell.target == "pass" and tell.direction == "low":
        return sentence_case(f"{team} ran on {count} of {tell.n} {situation} snaps {clause}")
    unit = call_unit(tell)
    return sentence_case(f"{team} {verb} on {count} of {tell.n} {situation} {unit} {clause}")


_NUMBER_WORDS = {
    2: "two",
    3: "three",
    4: "four",
    5: "five",
    6: "six",
    7: "seven",
    8: "eight",
    9: "nine",
    10: "ten",
}

SITUATION_TAKEAWAY = {
    "early_down": "on early downs",
    "third_down": "on third down",
    "third_short": "on third-and-short",
    "third_medium": "on third-and-medium",
    "third_long": "on third-and-long",
    "red_zone": "in the red zone",
    "goal_to_go": "at the goal line",
    "neutral": "in neutral situations",
    "backed_up": "when backed up",
}

TAKEAWAY_JARGON = (
    "shrunk",
    "q-value",
    "q =",
    "proe",
    "fdr",
    "credible",
    "posterior",
    "empirical",
    "p-value",
    "lift",
)


def _finite_rate(value: float | None) -> float | None:
    if value is None or value != value:
        return None
    return float(value)


def _team_plural(team: str) -> bool:
    return team_short(team).startswith("the ")


def _number_word(value: int) -> str:
    return _NUMBER_WORDS.get(value, str(value))


def rate_phrase(rate: float) -> str:
    if rate >= 0.92:
        return "almost every"
    if rate >= 0.85:
        return "nearly 9 out of 10"
    if rate >= 0.78:
        return "about 4 out of 5"
    if rate >= 0.70:
        return "about 7 out of 10"
    if rate >= 0.62:
        return "nearly two-thirds"
    if rate > 0.50:
        return "more than half"
    if rate >= 0.45:
        return "nearly half"
    if rate >= 0.38:
        return "about 2 out of 5"
    if rate >= 0.30:
        return "about 1 in 3"
    if rate >= 0.22:
        return "about 1 in 4"
    if rate >= 0.15:
        return "about 1 in 6"
    if rate >= 0.08:
        return "about 1 in 10"
    return "only a handful of"


def times_phrase(ratio: float) -> str:
    if ratio >= 1.0:
        if ratio < 1.2:
            return "about the same as"
        if ratio < 1.45:
            return "a bit more than"
        if ratio < 1.75:
            return "about one and a half times"
        if ratio < 2.0:
            return "nearly double"
        if ratio < 2.35:
            return "more than double"
        nearest = min(max(round(ratio), 3), 10)
        if abs(ratio - nearest) <= 0.2:
            return f"{_number_word(nearest)} times"
        if ratio < nearest:
            return f"nearly {_number_word(nearest)} times"
        floor = min(max(int(ratio), 3), 10)
        return f"more than {_number_word(floor)} times"
    if ratio > 0.85:
        return "about the same as"
    if ratio > 0.65:
        return "a bit less than"
    if ratio > 0.45:
        return "about half"
    if ratio > 0.30:
        return "about a third of"
    if ratio > 0.20:
        return "about a quarter of"
    return "a fraction of"


def _formation_when(team: str, formation_key: str) -> str:
    plural = _team_plural(team)
    name = team_short(team)
    lineup = "line up" if plural else "lines up"
    labels = {
        "UNDER CENTER": f"{name} {lineup} under center",
        "PISTOL": f"{name} {lineup} in the pistol",
        "SHOTGUN": f"{name} {lineup} in shotgun",
        "EMPTY": f"{name} {lineup} in an empty backfield",
        "I_FORM": f"{name} {lineup} in I-formation",
        "SINGLEBACK": f"{name} {lineup} in singleback",
        "JUMBO": f"{name} {lineup} with extra offensive linemen",
    }
    return labels.get(
        formation_key, f"{name} {lineup} in {formation_key.replace('_', ' ').lower()}"
    )


def _cue_when(tell: CardTell) -> str:
    team = tell.team
    name = team_short(team)
    plural = _team_plural(team)
    cue = tell.cue
    if "&" in cue:
        left, right = cue.split("&", 1)
        left_tell = tell.model_copy(update={"cue": left, "cue_plain": cue_plain(left)})
        right_tell = tell.model_copy(update={"cue": right, "cue_plain": cue_plain(right)})
        left_when = _cue_when(left_tell)
        right_when = _cue_when(right_tell)
        right_clause = right_when.split(" ", 1)[1] if " " in right_when else right_when
        if right_clause.startswith(name + " "):
            right_clause = right_clause[len(name) + 1 :]
        return f"{left_when} and {right_clause}"
    if cue.startswith("formation_"):
        return _formation_when(team, cue.removeprefix("formation_"))
    if cue in {"motion_yes", "opp_motion_yes"}:
        send = "send" if plural else "sends"
        who = "the opponent" if cue.startswith("opp_") else name
        if cue.startswith("opp_"):
            return "the opponent sends a player in motion"
        return f"{who} {send} a player in motion"
    if cue == "motion_no":
        keep = "keep" if plural else "keeps"
        return f"{name} {keep} everyone still before the snap"
    if cue.startswith("player_off:") or cue.startswith("player_on:"):
        cue_text = tell.cue_plain or cue_plain(cue)
        clause = _player_clause(cue, cue_text)
        verb = "are" if plural else "is"
        return f"{name} {verb} {clause}"
    if cue.startswith("personnel_") or cue.startswith("opp_personnel_"):
        cue_text = tell.cue_plain or cue_plain(cue)
        verb = "are" if plural else "is"
        if cue.startswith("opp_"):
            return f"{name} face {cue_text}"
        return f"{name} {verb} in {cue_text}"
    cue_text = tell.cue_plain or cue_plain(cue)
    verb = "show" if plural else "shows"
    return f"{name} {verb} {cue_text}"


def _action_clause(tell: CardTell, *, singular: bool = False) -> str:
    high = tell.direction == "high"
    if tell.target == "play_action":
        if singular:
            return "fakes a handoff before throwing" if high else "skips the play-action fake"
        return "fake a handoff before throwing" if high else "skip the play-action fake"
    if tell.target == "rpo":
        if singular:
            return "is a run-pass option" if high else "is a straight handoff or dropback"
        return "are run-pass options" if high else "are straight handoffs or dropbacks"
    if tell.target == "pass":
        if singular:
            return "is a pass" if high else "is a run"
        return "are passes" if high else "are runs"
    if tell.target == "screen":
        if singular:
            return "is a screen" if high else "is not a screen"
        return "are screens" if high else "are not screens"
    if tell.target == "blitz":
        if singular:
            return "brings a blitz" if high else "rushes only the standard front"
        return "bring a blitz" if high else "rush only the standard front"
    return tell.target.replace("_", " ")


def _rate_clause(tell: CardTell, rate: float) -> str:
    unit = "dropback" if tell.target == "blitz" else "play"
    units = f"{unit}s"
    quantity = rate_phrase(rate)
    if quantity == "almost every":
        return f"almost every {unit} {_action_clause(tell, singular=True)}"
    if quantity == "only a handful of":
        return f"only a handful of their {units} {_action_clause(tell)}"
    if quantity in {"more than half", "nearly half", "nearly two-thirds"}:
        return f"{quantity} of their {units} {_action_clause(tell)}"
    return f"{quantity} {units} {_action_clause(tell)}"


def _baseline_choice(tell: CardTell) -> tuple[float, str] | None:
    rate = _finite_rate(tell.raw_rate)
    team = _finite_rate(tell.team_baseline)
    league = _finite_rate(tell.league_baseline)
    if rate is None:
        return None
    candidates: list[tuple[float, str, float]] = []
    if team is not None and team > 0:
        candidates.append((rate / team, "their usual rate", abs((rate / team) - 1.0)))
    if league is not None and league > 0:
        candidates.append((rate / league, "the NFL average", abs((rate / league) - 1.0)))
    if not candidates:
        return None
    ratio, label, _distance = max(candidates, key=lambda item: item[2])
    return ratio, label


def takeaway(tell: CardTell) -> str:
    """One-sentence field takeaway with no statistical jargon."""

    situation = SITUATION_TAKEAWAY.get(tell.situation, tell.situation_plain.replace(" ", "-"))
    when = _cue_when(tell)
    rate = _finite_rate(tell.raw_rate) or 0.0
    lead = f"When {when} {situation}, {_rate_clause(tell, rate)}"
    chosen = _baseline_choice(tell)
    if chosen is None:
        sentence = lead + "."
    else:
        ratio, baseline_label = chosen
        comparison = times_phrase(ratio)
        sentence = f"{lead} — {comparison} {baseline_label}."
    return sentence_case(sentence)


def film_note(tell: CardTell) -> str:
    if tell.source == "fixture":
        return FIXTURE_NOTE
    return FILM_NOTE


def coverage_label(tell: CardTell) -> str:
    weeks = sorted({week for week in tell.weeks if week is not None})
    citations_complete = tell.n > 0 and len(tell.citations) >= tell.n
    if citations_complete and tell.season and weeks:
        if weeks[0] == weeks[-1]:
            return f"{tell.season} · week {weeks[0]}"
        return f"{tell.season} · weeks {weeks[0]}-{weeks[-1]}"
    if tell.season and tell.data_through_week:
        return f"{tell.season} · through week {tell.data_through_week}"
    if tell.season:
        return str(tell.season)
    if citations_complete and weeks:
        return f"weeks {weeks[0]}-{weeks[-1]}"
    return "season coverage unavailable"


def coverage_eyebrow(tell: CardTell) -> str:
    weeks = sorted({week for week in tell.weeks if week is not None})
    citations_complete = tell.n > 0 and len(tell.citations) >= tell.n
    if citations_complete and tell.season and weeks:
        if weeks[0] == weeks[-1]:
            return f"{tell.season} WEEK {weeks[0]}"
        return f"{tell.season} WEEKS {weeks[0]}\u2013{weeks[-1]}"
    if tell.season and tell.data_through_week:
        return f"{tell.season} THROUGH WEEK {tell.data_through_week}"
    if tell.season:
        return str(tell.season)
    if citations_complete and weeks:
        if weeks[0] == weeks[-1]:
            return f"WEEK {weeks[0]}"
        return f"WEEKS {weeks[0]}\u2013{weeks[-1]}"
    return "SEASON COVERAGE UNAVAILABLE"


def card_eyebrow(tell: CardTell) -> str:
    return f"{team_full(tell.team).upper()} · {coverage_eyebrow(tell)}"


def kpi_meta_line(tell: CardTell) -> str:
    games = "game" if tell.n_games == 1 else "games"
    unit = call_unit(tell)
    return (
        f"{call_count(tell)} of {tell.n} {unit} · {tell.n_games} {games} · "
        f"q = {q_fmt(tell.q_value)} · 95% CI {pct(tell.ci_low)}-{pct(tell.ci_high)}"
    )


def rate_line(tell: CardTell) -> str:
    return (
        f"Raw {pct(tell.raw_rate)} · shrunk {pct(tell.shrunk_rate)} · "
        f"95% interval {pct(tell.ci_low)}-{pct(tell.ci_high)}"
    )


def baseline_line(tell: CardTell) -> str:
    team = pct(tell.team_baseline)
    league = pct(tell.league_baseline)
    team_bit = "Team baseline unavailable" if team == "unavailable" else f"Team baseline {team}"
    league_bit = (
        "League baseline unavailable" if league == "unavailable" else f"League baseline {league}"
    )
    return f"{team_bit} · {league_bit}"


def sample_line(tell: CardTell) -> str:
    games = "game" if tell.n_games == 1 else "games"
    return f"n = {tell.n} snaps · {tell.n_games} {games}"


def footer_stats(tell: CardTell) -> str:
    return (
        f"q = {q_fmt(tell.q_value)} · 95% credible interval "
        f"{pct(tell.ci_low)}-{pct(tell.ci_high)} · {coverage_label(tell)}"
    )


def alt_text(
    tell: CardTell,
    citations: list[CardCitation],
    *,
    mixed_source: bool = False,
) -> str:
    cite_bits = [citation_key(cite) for cite in citations]
    counter = next((cite for cite in citations if cite.kind == "counterexample"), None)
    support = [citation_key(cite) for cite in citations if cite.kind != "counterexample"]
    parts = [
        headline(tell) + ".",
        takeaway(tell),
        f"Raw rate {pct(tell.raw_rate)} ({tell.k} of {tell.n}).",
        f"Shrunk rate {pct(tell.shrunk_rate)}.",
        f"95% credible interval {pct(tell.ci_low)} to {pct(tell.ci_high)}.",
        (
            f"Team baseline {pct(tell.team_baseline)}."
            if tell.team_baseline is not None and tell.team_baseline == tell.team_baseline
            else "Team baseline unavailable."
        ),
        (
            f"League baseline {pct(tell.league_baseline)}."
            if tell.league_baseline is not None and tell.league_baseline == tell.league_baseline
            else "League baseline unavailable."
        ),
        f"Sample size n={tell.n} across {tell.n_games} games.",
        ("Fixture play IDs: " if tell.source == "fixture" else "Film citations: ")
        + (", ".join(support) if support else "none")
        + ".",
    ]
    if counter is not None:
        parts.append(f"Counterexample: {citation_key(counter)}.")
    elif cite_bits:
        parts.append("No counterexample play was recorded.")
    parts.append(footer_stats(tell) + ".")
    parts.append(film_note(tell))
    parts.append(ATTRIBUTION_LINE + ".")
    if mixed_source:
        parts.append(CREDIT_LINE + ".")
    return " ".join(parts)


def draft_caption(
    tell: CardTell,
    citations: list[CardCitation],
    *,
    mixed_source: bool = False,
) -> str:
    lines = [
        headline(tell) + ".",
        takeaway(tell),
        "",
        f"{tell.k} of {tell.n} · raw {pct(tell.raw_rate)} · shrunk {pct(tell.shrunk_rate)}",
        baseline_line(tell),
        sample_line(tell),
        "",
        "Fixture play IDs:" if tell.source == "fixture" else "Film:",
    ]
    for cite in citations:
        label = citation_key(cite)
        if cite.kind == "counterexample":
            label += " (counterexample)"
        lines.append(f"• {label}")
    lines.extend(
        [
            "",
            footer_stats(tell),
            film_note(tell),
            ATTRIBUTION_LINE,
        ]
    )
    if mixed_source:
        lines.append(CREDIT_LINE)
    lines.append("")
    lines.append("Draft caption only. Not published.")
    return "\n".join(lines)


def situation_label(situation: str) -> str:
    return situation_plain(situation)
