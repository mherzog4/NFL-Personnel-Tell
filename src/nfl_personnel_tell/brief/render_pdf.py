"""Render the brief HTML to a one-page US Letter PDF with WeasyPrint."""

from __future__ import annotations

from pathlib import Path

from nfl_personnel_tell.brief.models import BriefDocument
from nfl_personnel_tell.brief.render_html import render_html

LETTER_WIDTH_PT = 612.0
LETTER_HEIGHT_PT = 792.0


class PdfLayoutError(RuntimeError):
    """Raised when the brief cannot be fit onto one US Letter page."""


def _weasy_html():
    try:
        from weasyprint import HTML
    except Exception as exc:  # missing package or native pango/cairo libs
        raise PdfLayoutError(
            "PDF export requires WeasyPrint and its native libraries "
            "(pango, cairo, harfbuzz). Install the package extras and system libs, "
            "then retry `nfl-tell brief`."
        ) from exc
    return HTML


def render_pdf_document(brief: BriefDocument, *, compact: bool = False):
    html = render_html(brief, compact=compact)
    return _weasy_html()(string=html).render()


def page_count(document) -> int:
    return len(document.pages)


def render_pdf_bytes(brief: BriefDocument, *, compact: bool = False) -> bytes:
    document = render_pdf_document(brief, compact=compact)
    pdf = document.write_pdf()
    if pdf is None:
        raise PdfLayoutError("WeasyPrint returned no PDF bytes")
    return pdf


def write_pdf(brief: BriefDocument, path: Path | str) -> Path:
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(render_pdf_bytes(brief))
    return out
