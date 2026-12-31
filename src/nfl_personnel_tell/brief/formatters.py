"""Shared numeric and citation formatting for brief renderers."""

from __future__ import annotations

from nfl_personnel_tell.brief.models import BriefCitation, BriefTell


def pct(value: float) -> str:
    return f"{value:.1%}"


def q_fmt(value: float) -> str:
    if value < 0.001:
        return f"{value:.2e}"
    return f"{value:.3f}"


def citation_label(cite: BriefCitation) -> str:
    bits = [f"{cite.game_id} #{cite.play_id}"]
    clock_bits: list[str] = []
    if cite.qtr is not None:
        clock_bits.append(f"Q{cite.qtr}")
    if cite.clock:
        clock_bits.append(str(cite.clock))
    if clock_bits:
        bits.append(" ".join(clock_bits))
    if cite.down is not None and cite.ydstogo is not None:
        bits.append(f"{cite.down}&{cite.ydstogo}")
    if cite.kind == "counterexample":
        bits.append("counterexample")
    return " · ".join(bits)


def metrics_line(item: BriefTell) -> str:
    tell = item.tell
    return (
        f"n={tell.n}  raw {pct(tell.raw_rate)}  shrunk {pct(tell.shrunk_rate)}  "
        f"team {pct(tell.team_baseline)}  league {pct(tell.league_baseline)}  "
        f"q={q_fmt(tell.q_value)}"
    )
