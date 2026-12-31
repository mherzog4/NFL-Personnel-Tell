"""Write PNG/SVG cards plus alt text and a draft caption. Never publishes."""

from __future__ import annotations

import re
from pathlib import Path

from nfl_personnel_tell.cards.credit import validate_mixed_source_credit
from nfl_personnel_tell.cards.language import alt_text, draft_caption
from nfl_personnel_tell.cards.layout import boxes_overflow, boxes_overlap, build_scene
from nfl_personnel_tell.cards.models import CardFormat, CardTell
from nfl_personnel_tell.cards.render import render_png, render_svg
from nfl_personnel_tell.cards.select import assert_validated, display_citations
from nfl_personnel_tell.data.boundary import DataBoundaryError
from nfl_personnel_tell.data.sources import FORBIDDEN_FIELD_MARKERS, FORBIDDEN_PATH_MARKERS
from nfl_personnel_tell.explorer.teams import NFL_TEAMS


def _slug(value: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "-", value).strip("-").lower()
    return cleaned[:80] or "tell"


def _assert_public_card_boundary(*texts: str) -> None:
    blob = "\n".join(texts).lower()
    for marker in (*FORBIDDEN_FIELD_MARKERS, *FORBIDDEN_PATH_MARKERS):
        if marker in blob:
            raise DataBoundaryError(
                f"Public card output contains forbidden marker {marker!r}. "
                "Default cards use nflverse only."
            )


def generate_cards(
    tell: CardTell,
    out_dir: Path | str,
    *,
    formats: list[CardFormat] | None = None,
    svg: bool = False,
    q_threshold: float = 0.05,
    mixed_source: bool = False,
    private_note: str | None = None,
) -> dict[str, Path]:
    """Render validated cards. Does not publish to X or any network."""

    assert_validated(tell, q_threshold=q_threshold)
    if private_note is not None:
        mixed_source = True
        validate_mixed_source_credit(private_note)
    formats = formats or ["square", "portrait"]
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    citations = display_citations(tell, max_support=4)
    alt = alt_text(tell, citations, mixed_source=mixed_source)
    caption = draft_caption(tell, citations, mixed_source=mixed_source)
    if mixed_source:
        validate_mixed_source_credit(alt, caption)
    else:
        _assert_public_card_boundary(alt, caption)

    written: dict[str, Path] = {}
    team = tell.team.upper()
    if team not in NFL_TEAMS:
        raise DataBoundaryError(f"Refusing to write a card for unknown team {tell.team!r}")
    season = tell.season if tell.season is not None else "na"
    stem_base = (
        f"{team.lower()}-{season}-{_slug(tell.source)}-"
        f"{_slug(tell.cue_plain)}-{tell.situation}-{tell.target}-{tell.direction}"
    )
    out_root = out.resolve()
    for fmt in formats:
        scene = build_scene(
            tell,
            fmt,
            mixed_source=mixed_source,
        )
        overflow = boxes_overflow(scene)
        overlap = boxes_overlap(scene)
        if overflow or overlap:
            raise RuntimeError(
                "Card layout failed overflow/overlap checks: " + "; ".join(overflow + overlap)
            )
        if mixed_source:
            validate_mixed_source_credit(scene.rendered_text, alt, caption)
        else:
            _assert_public_card_boundary(scene.rendered_text, alt, caption)

        stem = f"{stem_base}-{fmt}"
        png_path = (out / f"{stem}.png").resolve()
        svg_path = (out / f"{stem}.svg").resolve()
        alt_path = (out / f"{stem}.alt.txt").resolve()
        caption_path = (out / f"{stem}.caption.txt").resolve()
        for path in (png_path, svg_path, alt_path, caption_path):
            if out_root not in path.parents and path.parent != out_root:
                raise DataBoundaryError(f"Card output escaped {out_root}: {path}")
        render_png(scene).save(png_path, format="PNG", optimize=True)
        written[f"{fmt}_png"] = png_path
        if svg:
            svg_text = render_svg(scene)
            svg_path.write_text(svg_text, encoding="utf-8")
            written[f"{fmt}_svg"] = svg_path
        elif svg_path.exists():
            svg_path.unlink()
        # Per-format citations can differ (portrait shows one extra support).
        format_citations = scene.citations
        alt_path.write_text(
            alt_text(tell, format_citations, mixed_source=mixed_source) + "\n",
            encoding="utf-8",
        )
        caption_path.write_text(
            draft_caption(tell, format_citations, mixed_source=mixed_source) + "\n",
            encoding="utf-8",
        )
        written[f"{fmt}_alt"] = alt_path
        written[f"{fmt}_caption"] = caption_path
    return written
