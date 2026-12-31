"""Write Markdown, HTML, PDF, and the companion citations CSV."""

from __future__ import annotations

import csv
from pathlib import Path

from nfl_personnel_tell.brief.models import BriefDocument, BriefTell
from nfl_personnel_tell.brief.render_html import render_html
from nfl_personnel_tell.brief.render_md import render_markdown
from nfl_personnel_tell.brief.render_pdf import (
    PdfLayoutError,
    page_count,
    render_pdf_document,
)
from nfl_personnel_tell.brief.select import select_display_citations
from nfl_personnel_tell.models import PlayCitation

CITATION_FIELDS = [
    "section",
    "displayed_on_brief",
    "team",
    "season",
    "target",
    "dimension",
    "cue",
    "cue_plain",
    "situation",
    "situation_plain",
    "direction",
    "predicted_call",
    "n",
    "k",
    "raw_rate",
    "shrunk_rate",
    "team_baseline",
    "league_baseline",
    "q_value",
    "kind",
    "game_id",
    "play_id",
    "week",
    "qtr",
    "clock",
    "down",
    "ydstogo",
    "desc",
]


def _citation_rows(brief: BriefDocument) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    pool: list[BriefTell] = brief.audit_tells or (brief.self_scout + brief.opponent_tells)
    for item in pool:
        tell = item.tell
        counter_keys = {(cite.game_id, cite.play_id) for cite in tell.counterexamples}
        plays: list[tuple[str, PlayCitation]] = []
        seen: set[tuple[str, int]] = set()
        for cite in tell.citations:
            key = (cite.game_id, cite.play_id)
            if key in seen:
                continue
            seen.add(key)
            kind = "counterexample" if key in counter_keys else "support"
            plays.append((kind, cite))
        for cite in tell.counterexamples:
            key = (cite.game_id, cite.play_id)
            if key in seen:
                continue
            seen.add(key)
            plays.append(("counterexample", cite))
        if not plays:
            plays = [("support", cite) for cite in item.display_citations]
        for kind, cite in plays:
            rows.append(
                {
                    "section": item.section,
                    "displayed_on_brief": item.displayed,
                    "team": tell.team,
                    "season": tell.season if tell.season is not None else brief.season,
                    "target": tell.target,
                    "dimension": tell.dimension,
                    "cue": tell.cue,
                    "cue_plain": item.cue_plain,
                    "situation": tell.situation,
                    "situation_plain": item.situation_plain,
                    "direction": tell.direction,
                    "predicted_call": item.predicted_call,
                    "n": tell.n,
                    "k": tell.k,
                    "raw_rate": round(tell.raw_rate, 6),
                    "shrunk_rate": round(tell.shrunk_rate, 6),
                    "team_baseline": round(tell.team_baseline, 6),
                    "league_baseline": round(tell.league_baseline, 6),
                    "q_value": tell.q_value,
                    "kind": kind,
                    "game_id": cite.game_id,
                    "play_id": cite.play_id,
                    "week": cite.week,
                    "qtr": cite.qtr,
                    "clock": cite.clock,
                    "down": cite.down,
                    "ydstogo": cite.ydstogo,
                    "desc": cite.desc,
                }
            )
    return rows


def _pdf_bytes(brief: BriefDocument, *, compact: bool) -> tuple[bytes, int]:
    document = render_pdf_document(brief, compact=compact)
    pdf = document.write_pdf()
    if pdf is None:
        raise PdfLayoutError("WeasyPrint returned no PDF bytes")
    return pdf, page_count(document)


def _fit_pdf(brief: BriefDocument) -> bytes:
    pdf, pages = _pdf_bytes(brief, compact=False)
    if pages == 1:
        return pdf
    pdf, pages = _pdf_bytes(brief, compact=True)
    if pages == 1:
        return pdf
    # Last resort: drop to two tells per section and three citations.
    trimmed = brief.model_copy(deep=True)
    trimmed.self_scout = trimmed.self_scout[:2]
    trimmed.opponent_tells = trimmed.opponent_tells[:2]
    for item in trimmed.self_scout + trimmed.opponent_tells:
        item.display_citations = select_display_citations(
            item.tell, max_citations=3, min_citations=3
        )
    pdf, pages = _pdf_bytes(trimmed, compact=True)
    if pages != 1:
        raise PdfLayoutError(f"Brief PDF rendered {pages} pages; expected exactly 1 US Letter page")
    return pdf


def export_brief(brief: BriefDocument, out_dir: Path | str) -> dict[str, Path]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    stem = brief.stem
    written: dict[str, Path] = {}

    md_path = out / f"{stem}.md"
    md_path.write_text(render_markdown(brief), encoding="utf-8")
    written["md"] = md_path

    html_path = out / f"{stem}.html"
    html_path.write_text(render_html(brief), encoding="utf-8")
    written["html"] = html_path

    pdf_path = out / f"{stem}.pdf"
    pdf_path.write_bytes(_fit_pdf(brief))
    written["pdf"] = pdf_path

    csv_path = out / f"{stem}_citations.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=CITATION_FIELDS)
        writer.writeheader()
        for row in _citation_rows(brief):
            writer.writerow(row)
    written["citations"] = csv_path
    return written
