"""Markdown renderer for the weekly scouting brief."""

from __future__ import annotations

from nfl_personnel_tell.brief.formatters import citation_label, metrics_line, pct, q_fmt
from nfl_personnel_tell.brief.models import BriefDocument, BriefTell


def _delta_tag(item: BriefTell) -> str:
    if item.delta in {"NEW", "STRENGTHENED"}:
        return f" [{item.delta}]"
    return ""


def _render_tell(item: BriefTell, index: int) -> list[str]:
    tell = item.tell
    lines = [
        f"### {index}. {item.cue_plain} → {item.predicted_call}{_delta_tag(item)}",
        "",
        f"- Situation: {item.situation_plain}",
        f"- Predicted call: **{item.predicted_call}**",
        f"- {metrics_line(item)}",
        f"- 95% CI: {pct(tell.ci_low)}-{pct(tell.ci_high)} · games={tell.n_games}",
        f"- Prep: {item.suggestion}",
    ]
    if item.injury_flag:
        lines.append(f"- Availability: {item.injury_flag}")
    lines.append("- Film:")
    for cite in item.display_citations:
        lines.append(f"  - `{citation_label(cite)}`")
    lines.append("")
    return lines


def render_markdown(brief: BriefDocument) -> str:
    through = (
        f"Week {brief.data_through_week}"
        if brief.data_through_week is not None
        else "no completed weeks"
    )
    lines = [
        f"# {brief.team} vs {brief.opponent} — Week {brief.week} Scouting Brief",
        "",
        f"{brief.season} · Data through {through} · Generated {brief.generated_at_et}",
        "",
        brief.film_note,
        "",
    ]
    if brief.coverage_warnings:
        lines.append("Coverage: " + "; ".join(brief.coverage_warnings))
        lines.append("")

    lines.extend(["## Self-Scout", ""])
    if brief.self_scout:
        for idx, item in enumerate(brief.self_scout, start=1):
            lines.extend(_render_tell(item, idx))
    else:
        lines.extend([brief.empty_state, ""])

    lines.extend(["## Opponent Tells", ""])
    if brief.opponent_tells:
        for idx, item in enumerate(brief.opponent_tells, start=1):
            lines.extend(_render_tell(item, idx))
    else:
        lines.extend([brief.empty_state, ""])

    if brief.cleared:
        lines.extend(["## Cleared since last week", ""])
        for item in brief.cleared:
            lines.append(
                f"- CLEARED · {item.team} · {item.cue_plain} · {item.situation_plain} · "
                f"{item.predicted_call} (prior n={item.prior_n}, "
                f"shrunk {pct(item.prior_shrunk_rate)}, q={q_fmt(item.prior_q_value)})"
            )
        lines.append("")

    lines.extend(
        [
            "---",
            "",
            brief.attribution,
            "",
            f"Testing family: `{brief.testing_family}` ({brief.family_size} hypotheses).",
            "Full film list: companion `*_citations.csv`.",
            "",
        ]
    )
    return "\n".join(lines)
