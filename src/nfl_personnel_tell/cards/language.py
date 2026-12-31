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


def headline(tell: CardTell) -> str:
    """Direct headline: team, cue, situation, and tendency. No statistical jargon."""

    team = team_short(tell.team)
    verb = CALL_VERB.get((tell.target, tell.direction), tell.target.replace("_", " "))
    situation = SITUATION_HEADLINE.get(tell.situation, tell.situation_plain.replace(" ", "-"))
    cue_text = tell.cue_plain or cue_plain(tell.cue)
    clause = _player_clause(tell.cue, cue_text)
    count = tell.k if tell.direction == "high" else tell.n - tell.k
    if tell.target == "pass" and tell.direction == "low":
        return f"{team} ran on {count} of {tell.n} {situation} snaps {clause}"
    if tell.target == "blitz":
        unit = "dropbacks"
    elif tell.target == "pass":
        unit = "snaps"
    else:
        unit = "plays"
    return f"{team} {verb} on {count} of {tell.n} {situation} {unit} {clause}"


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
