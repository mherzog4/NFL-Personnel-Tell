"""Print-grade HTML renderer for a one-page US Letter brief."""

from __future__ import annotations

from html import escape

from nfl_personnel_tell.brief.formatters import citation_label, pct, q_fmt
from nfl_personnel_tell.brief.models import BriefDocument, BriefTell

PRINT_CSS = """
@page {
  size: letter;
  margin: 0.38in 0.42in 0.36in 0.42in;
}
* { box-sizing: border-box; }
html, body {
  margin: 0;
  padding: 0;
  background: #fff;
  color: #14202b;
  font-family: "Liberation Sans", "Nimbus Sans", Arial, sans-serif;
  font-size: 8.4pt;
  line-height: 1.22;
}
.page {
  width: 100%;
}
header.mast {
  background: #0b1f33;
  color: #f4f7fa;
  padding: 7px 10px 6px;
  border-bottom: 3px solid #c4a35a;
}
.kicker {
  font-size: 7.2pt;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: #c4a35a;
  font-weight: 700;
}
h1 {
  margin: 1px 0 2px;
  font-size: 13.5pt;
  line-height: 1.1;
  font-weight: 700;
}
.meta {
  font-size: 7.6pt;
  color: #d5dee7;
}
.film-note {
  margin: 5px 0 4px;
  font-size: 7.3pt;
  color: #3d4c5c;
}
.warn {
  margin: 0 0 5px;
  padding: 3px 6px;
  background: #f6efe0;
  border-left: 3px solid #c4a35a;
  font-size: 7.2pt;
}
section.block { margin: 0 0 6px; }
h2 {
  margin: 0 0 3px;
  padding: 1px 0 1px 0;
  font-size: 8.6pt;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: #0b1f33;
  border-bottom: 1px solid #c5ced6;
}
.tell {
  break-inside: avoid;
  page-break-inside: avoid;
  margin: 0 0 4px;
  padding: 3px 6px 3px 7px;
  border: 1px solid #d5dee7;
  border-left: 3px solid #0b1f33;
}
.tell.opp { border-left-color: #8a1c1c; }
.tell-head {
  display: flex;
  justify-content: space-between;
  gap: 8px;
  align-items: baseline;
}
.cue {
  font-weight: 700;
  font-size: 8.5pt;
}
.tag {
  font-size: 6.8pt;
  font-weight: 700;
  letter-spacing: 0.06em;
  color: #0b1f33;
  border: 1px solid #0b1f33;
  padding: 0 4px;
}
.tag.new { color: #0b5d1e; border-color: #0b5d1e; }
.tag.strengthened { color: #8a4b08; border-color: #8a4b08; }
.metrics {
  width: 100%;
  border-collapse: collapse;
  margin: 2px 0;
  font-variant-numeric: tabular-nums;
  font-size: 7.3pt;
}
.metrics th, .metrics td {
  text-align: right;
  padding: 0 4px 0 0;
  font-weight: 500;
}
.metrics th { color: #5b6b7a; font-weight: 600; }
.metrics td.lbl, .metrics th.lbl { text-align: left; }
.prep { margin: 1px 0; }
.flag { color: #8a1c1c; font-weight: 600; }
.cites {
  margin: 1px 0 0;
  padding: 0;
  list-style: none;
  font-family: "Liberation Mono", "DejaVu Sans Mono", monospace;
  font-size: 6.7pt;
  color: #243140;
}
.cites li { margin: 0; }
.empty {
  padding: 8px 8px;
  border: 1px dashed #9aa8b5;
  color: #3d4c5c;
  font-style: italic;
}
.cleared {
  font-size: 7.2pt;
  margin: 0;
  padding-left: 14px;
}
footer.foot {
  margin-top: 4px;
  padding-top: 3px;
  border-top: 1px solid #c5ced6;
  font-size: 6.5pt;
  color: #4a5968;
  line-height: 1.25;
}
table, tr, td, th, li, .tell, header, footer, section {
  break-inside: avoid;
  page-break-inside: avoid;
}
"""


def _e(value: object) -> str:
    return escape("" if value is None else str(value), quote=True)


def _delta_html(item: BriefTell) -> str:
    if item.delta == "NEW":
        return '<span class="tag new">NEW</span>'
    if item.delta == "STRENGTHENED":
        return '<span class="tag strengthened">STRENGTHENED</span>'
    return ""


def _tell_html(item: BriefTell, *, opponent: bool) -> str:
    tell = item.tell
    klass = "tell opp" if opponent else "tell"
    cites = "".join(f"<li>{_e(citation_label(cite))}</li>" for cite in item.display_citations)
    flag = f'<div class="flag">{_e(item.injury_flag)}</div>' if item.injury_flag else ""
    return f"""
<article class="{klass}">
  <div class="tell-head">
    <div class="cue">{_e(item.cue_plain)} → {_e(item.predicted_call)}</div>
    {_delta_html(item)}
  </div>
  <div>{_e(item.situation_plain)} · predicted {_e(item.predicted_call)}</div>
  <table class="metrics">
    <tr>
      <th class="lbl">n</th><th>raw</th><th>shrunk</th><th>team</th><th>league</th><th>q</th>
    </tr>
    <tr>
      <td class="lbl">{tell.n}</td>
      <td>{_e(pct(tell.raw_rate))}</td>
      <td>{_e(pct(tell.shrunk_rate))}</td>
      <td>{_e(pct(tell.team_baseline))}</td>
      <td>{_e(pct(tell.league_baseline))}</td>
      <td>{_e(q_fmt(tell.q_value))}</td>
    </tr>
  </table>
  <div class="prep">{_e(item.suggestion)}</div>
  {flag}
  <ul class="cites">{cites}</ul>
</article>
"""


def _section_html(title: str, items: list[BriefTell], empty_state: str, *, opponent: bool) -> str:
    if not items:
        body = f'<div class="empty">{_e(empty_state)}</div>'
    else:
        body = "".join(_tell_html(item, opponent=opponent) for item in items)
    return f'<section class="block"><h2>{_e(title)}</h2>{body}</section>'


def render_html(brief: BriefDocument, *, compact: bool = False) -> str:
    through = (
        f"Data through Week {brief.data_through_week}"
        if brief.data_through_week is not None
        else "No completed weeks in window"
    )
    warnings = ""
    if brief.coverage_warnings:
        warnings = (
            f'<div class="warn">{_e("Coverage: " + "; ".join(brief.coverage_warnings))}</div>'
        )
    cleared = ""
    if brief.cleared:
        rows = "".join(
            "<li>CLEARED · "
            f"{_e(item.team)} · {_e(item.cue_plain)} · {_e(item.situation_plain)} · "
            f"{_e(item.predicted_call)}</li>"
            for item in brief.cleared[:4]
        )
        cleared = f'<section class="block"><h2>Cleared since last week</h2><ul class="cleared">{rows}</ul></section>'
    compact_css = "body { font-size: 8pt; }" if compact else ""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8"/>
  <title>{_e(brief.team)} vs {_e(brief.opponent)} Week {brief.week} Brief</title>
  <style>
{PRINT_CSS}
{compact_css}
  </style>
</head>
<body>
  <div class="page">
    <header class="mast">
      <div class="kicker">NFL Personnel Tell · Weekly Scouting Brief</div>
      <h1>{_e(brief.team)} vs {_e(brief.opponent)}</h1>
      <div class="meta">{brief.season} · Week {brief.week} · {_e(through)} · Generated {_e(brief.generated_at_et)}</div>
    </header>
    <p class="film-note">{_e(brief.film_note)}</p>
    {warnings}
    {_section_html("Self-Scout — disguise or break these tells", brief.self_scout, brief.empty_state, opponent=False)}
    {_section_html("Opponent Tells — " + brief.opponent + " pre-snap cues", brief.opponent_tells, brief.empty_state, opponent=True)}
    {cleared}
    <footer class="foot">
      {_e(brief.attribution)}
      Testing family: {_e(brief.testing_family)} ({brief.family_size} hypotheses).
      Full film list is in the companion citations CSV.
    </footer>
  </div>
</body>
</html>
"""
