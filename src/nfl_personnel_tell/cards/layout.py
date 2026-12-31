"""Compute a zero-slop card layout with wrapping and overflow guards."""

from __future__ import annotations

from dataclasses import dataclass, field

from nfl_personnel_tell.cards.colors import (
    ACCENT,
    ACCENT_SOFT,
    CANVAS,
    HAIRLINE,
    INK,
    LEAGUE_BAR,
    MUTED,
    PANEL,
    SECONDARY,
    TEAM_BAR,
)
from nfl_personnel_tell.cards.fonts import load_font
from nfl_personnel_tell.cards.language import (
    ATTRIBUTION_LINE,
    CREDIT_LINE,
    card_eyebrow,
    citation_key,
    film_note,
    headline,
    kpi_meta_line,
    pct,
    takeaway,
)
from nfl_personnel_tell.cards.models import FORMAT_SIZES, CardCitation, CardFormat, CardTell
from nfl_personnel_tell.cards.select import display_citations

MARGIN = 68
HEADLINE_TRACKING = -0.6


@dataclass
class TextBox:
    text: str
    x: float
    y: float
    w: float
    h: float
    size: int
    fill: str
    weight: str
    role: str


@dataclass
class DrawOp:
    kind: str
    payload: dict[str, object]


@dataclass
class CardScene:
    width: int
    height: int
    format: CardFormat
    ops: list[DrawOp] = field(default_factory=list)
    texts: list[TextBox] = field(default_factory=list)
    headline: str = ""
    citations: list[CardCitation] = field(default_factory=list)

    @property
    def rendered_text(self) -> str:
        return "\n".join(box.text for box in self.texts)


def _text_size(text: str, weight: str, size: int, tracking: float = 0.0) -> tuple[float, float]:
    font = load_font(weight, size)
    sample = text or " "
    width = float(font.getlength(sample))
    if tracking and text:
        width += tracking * max(0, len(text) - 1)
    ascent, descent = font.getmetrics()
    height = float(ascent + descent)
    return max(width, 0.0), height


def wrap_text(
    text: str, weight: str, size: int, max_width: float, tracking: float = 0.0
) -> list[str]:
    words = text.split()
    if not words:
        return [""]
    lines: list[str] = []
    current = words[0]
    for word in words[1:]:
        trial = f"{current} {word}"
        width, _ = _text_size(trial, weight, size, tracking)
        if width <= max_width:
            current = trial
        else:
            lines.append(current)
            current = word
    lines.append(current)
    fitted: list[str] = []
    for line in lines:
        width, _ = _text_size(line, weight, size, tracking)
        if width <= max_width:
            fitted.append(line)
            continue
        chunk = ""
        for char in line:
            trial = chunk + char
            trial_w, _ = _text_size(trial, weight, size, tracking)
            if chunk and trial_w > max_width:
                fitted.append(chunk)
                chunk = char
            else:
                chunk = trial
        if chunk:
            fitted.append(chunk)
    return fitted


def _add_text(
    scene: CardScene,
    text: str,
    x: float,
    y: float,
    *,
    size: int,
    fill: str,
    weight: str,
    role: str,
    max_width: float | None = None,
    tracking: float = 0.0,
) -> float:
    width, height = _text_size(text, weight, size, tracking)
    if max_width is not None:
        width = min(width, max_width)
    scene.texts.append(
        TextBox(
            text=text, x=x, y=y, w=width, h=height, size=size, fill=fill, weight=weight, role=role
        )
    )
    scene.ops.append(
        DrawOp(
            "text",
            {
                "text": text,
                "x": x,
                "y": y,
                "size": size,
                "fill": fill,
                "weight": weight,
                "tracking": tracking,
            },
        )
    )
    return y + height


def _fit_headline(
    text: str, max_width: float, max_lines: int, start_size: int
) -> tuple[int, list[str]]:
    size = start_size
    while size >= 28:
        lines = wrap_text(text, "bold", size, max_width, HEADLINE_TRACKING)
        if len(lines) <= max_lines and all(
            _text_size(line, "bold", size, HEADLINE_TRACKING)[0] <= max_width for line in lines
        ):
            return size, lines
        size -= 2
    lines = wrap_text(text, "bold", 28, max_width, HEADLINE_TRACKING)
    if len(lines) > max_lines + 1:
        lines = lines[: max_lines + 1]
    return 28, lines


def _clamp_rate(value: float | None) -> float | None:
    if value is None or value != value:
        return None
    return min(1.0, max(0.0, value))


def _citation_label(cite: CardCitation) -> str:
    label = citation_key(cite)
    extras: list[str] = []
    if cite.week is not None:
        extras.append(f"W{cite.week}")
    if cite.qtr is not None:
        extras.append(f"Q{cite.qtr}")
    if cite.down is not None and cite.ydstogo is not None:
        extras.append(f"{cite.down}&{cite.ydstogo}")
    if cite.kind == "counterexample":
        extras.append("counterexample")
    if extras:
        label = f"{label}  ·  {' · '.join(extras)}"
    return label


def _footer_pieces(tell: CardTell, *, mixed_source: bool, max_width: float) -> list[str]:
    pieces = wrap_text(ATTRIBUTION_LINE, "regular", 16, max_width)
    if mixed_source:
        pieces.extend(wrap_text(CREDIT_LINE, "medium", 16, max_width))
    return pieces


def _measure_citations(
    citations: list[CardCitation], cite_size: int, max_width: float
) -> tuple[list[list[str]], float]:
    wrapped: list[list[str]] = []
    line_h = _text_size("Ag", "mono", cite_size)[1]
    if not citations:
        wrapped.append(["No film citations available"])
        return wrapped, 28 + 20 + line_h + 24
    body = 0.0
    for cite in citations:
        lines = wrap_text(_citation_label(cite), "mono", cite_size, max_width)
        wrapped.append(lines)
        body += len(lines) * (line_h + 8)
    panel_h = 22 + 18 + body + 18
    return wrapped, panel_h


def build_scene(
    tell: CardTell,
    fmt: CardFormat,
    *,
    mixed_source: bool = False,
) -> CardScene:
    width, height = FORMAT_SIZES[fmt]
    scene = CardScene(width=width, height=height, format=fmt)
    content_w = width - 2 * MARGIN
    portrait = fmt == "portrait"
    citations = display_citations(tell, max_support=4 if portrait else 3)
    scene.citations = citations
    scene.headline = headline(tell)
    scene_takeaway = takeaway(tell)

    scene.ops.append(DrawOp("rect", {"x": 0, "y": 0, "w": width, "h": height, "fill": CANVAS}))

    cite_size = 22 if portrait else 20
    cite_inner_w = content_w - 40
    wrapped_cites, cite_block_h = _measure_citations(citations, cite_size, cite_inner_w)
    footer_lines = _footer_pieces(tell, mixed_source=mixed_source, max_width=content_w)
    footer_line_h = _text_size("Ag", "regular", 16)[1]
    footer_h = 20 + len(footer_lines) * (footer_line_h + 6)
    footer_top = height - MARGIN - footer_h

    head_size, head_lines = _fit_headline(
        scene.headline,
        content_w,
        max_lines=2,
        start_size=52 if portrait else 48,
    )
    head_line_h = _text_size("Ag", "bold", head_size, HEADLINE_TRACKING)[1]
    headline_h = len(head_lines) * head_line_h + max(0, len(head_lines) - 1) * 6
    takeaway_size = 22
    takeaway_lines = wrap_text(scene_takeaway, "regular", takeaway_size, content_w)
    if len(takeaway_lines) > 2:
        takeaway_size = 20
        takeaway_lines = wrap_text(scene_takeaway, "regular", takeaway_size, content_w)
    takeaway_line_h = _text_size("Ag", "regular", takeaway_size)[1]
    takeaway_h = len(takeaway_lines) * takeaway_line_h + max(0, len(takeaway_lines) - 1) * 6

    eyebrow_h = _text_size("Ag", "medium", 18)[1]
    kpi_h = (108 if portrait else 96) + 18 + _text_size("Ag", "medium", 22)[1] + 28
    bar_row_h = 58 if portrait else 52
    bars_h = 28 + 3 * bar_row_h
    film_h = _text_size("Ag", "regular", 16)[1]

    fixed = eyebrow_h + headline_h + 14 + takeaway_h + kpi_h + bars_h + cite_block_h + 16 + film_h
    available = footer_top - 28 - MARGIN
    leftover = max(0.0, available - fixed)
    gap = leftover / 5.0
    gap_eyebrow = 24 + gap * 0.6
    gap_headline = 14
    gap_takeaway = 28 + gap * 0.9
    gap_kpi = 28 + gap * 1.0
    gap_bars = 24 + gap * 1.0
    gap_cites = 20 + gap * 0.8

    y = float(MARGIN)
    eyebrow = card_eyebrow(tell)
    _add_text(
        scene,
        eyebrow,
        MARGIN,
        y,
        size=18,
        fill=SECONDARY,
        weight="medium",
        role="eyebrow",
        max_width=content_w - 220,
        tracking=0.8,
    )
    tag = "PERSONNEL TELL"
    tag_w, _ = _text_size(tag, "medium", 16, 1.2)
    _add_text(
        scene,
        tag,
        width - MARGIN - tag_w,
        y + 1,
        size=16,
        fill=MUTED,
        weight="medium",
        role="kicker",
        tracking=1.2,
    )
    y += eyebrow_h + gap_eyebrow

    for index, line in enumerate(head_lines):
        y = _add_text(
            scene,
            line,
            MARGIN,
            y,
            size=head_size,
            fill=INK,
            weight="bold",
            role="headline",
            max_width=content_w,
            tracking=HEADLINE_TRACKING,
        )
        if index < len(head_lines) - 1:
            y += 6
    y += gap_headline
    for index, line in enumerate(takeaway_lines):
        y = _add_text(
            scene,
            line,
            MARGIN,
            y,
            size=takeaway_size,
            fill=SECONDARY,
            weight="regular",
            role="takeaway",
            max_width=content_w,
        )
        if index < len(takeaway_lines) - 1:
            y += 6
    y += gap_takeaway

    # Hero KPI strip
    raw_label = pct(tell.raw_rate)
    shrunk_label = pct(tell.shrunk_rate)
    hero_size = 92 if portrait else 84
    _add_text(
        scene,
        raw_label,
        MARGIN,
        y,
        size=hero_size,
        fill=INK,
        weight="bold",
        role="kpi-raw",
        tracking=-1.4,
    )
    raw_w, raw_h = _text_size(raw_label, "bold", hero_size, -1.4)
    shrunk_size = 40 if portrait else 36
    _shrunk_w, shrunk_h = _text_size(shrunk_label, "bold", shrunk_size, -0.6)
    shrunk_x = MARGIN + raw_w + 36
    shrunk_y = y + raw_h - shrunk_h
    _add_text(
        scene,
        shrunk_label,
        shrunk_x,
        shrunk_y,
        size=shrunk_size,
        fill=ACCENT,
        weight="bold",
        role="kpi-shrunk",
        tracking=-0.6,
    )
    _add_text(
        scene,
        "RAW",
        MARGIN,
        y + raw_h + 4,
        size=15,
        fill=MUTED,
        weight="medium",
        role="kpi-label",
        tracking=1.1,
    )
    _add_text(
        scene,
        "SHRUNK",
        shrunk_x,
        y + raw_h + 4,
        size=15,
        fill=MUTED,
        weight="medium",
        role="kpi-label",
        tracking=1.1,
    )
    meta = kpi_meta_line(tell)
    meta_y = y + raw_h + 28
    for line in wrap_text(meta, "medium", 22, content_w):
        meta_y = _add_text(
            scene,
            line,
            MARGIN,
            meta_y,
            size=22,
            fill=SECONDARY,
            weight="medium",
            role="kpi-meta",
            max_width=content_w,
        )
        meta_y += 4
    y = meta_y + gap_kpi

    scene.ops.append(
        DrawOp(
            "line",
            {
                "x1": MARGIN,
                "y1": y,
                "x2": width - MARGIN,
                "y2": y,
                "fill": HAIRLINE,
                "width": 1,
            },
        )
    )
    y += 24

    raw = _clamp_rate(tell.raw_rate)
    shrunk = _clamp_rate(tell.shrunk_rate)
    team_base = _clamp_rate(tell.team_baseline)
    league_base = _clamp_rate(tell.league_baseline)
    ci_low = _clamp_rate(tell.ci_low)
    ci_high = _clamp_rate(tell.ci_high)

    def _bar_row(
        label: str,
        value_text: str,
        rate: float | None,
        fill: str,
        *,
        show_ci: bool = False,
        raw_rate: float | None = None,
    ) -> None:
        nonlocal y
        _add_text(
            scene,
            label,
            MARGIN,
            y,
            size=20,
            fill=INK,
            weight="medium",
            role="bar-label",
        )
        value_w, _ = _text_size(value_text, "medium", 20)
        _add_text(
            scene,
            value_text,
            width - MARGIN - value_w,
            y,
            size=20,
            fill=SECONDARY,
            weight="medium",
            role="bar-value",
        )
        y += 28
        track_h = 14.0
        scene.ops.append(
            DrawOp(
                "roundrect",
                {
                    "x": MARGIN,
                    "y": y,
                    "w": content_w,
                    "h": track_h,
                    "fill": PANEL,
                    "radius": 7,
                },
            )
        )
        if show_ci and ci_low is not None and ci_high is not None:
            left = MARGIN + min(ci_low, ci_high) * content_w
            right = MARGIN + max(ci_low, ci_high) * content_w
            scene.ops.append(
                DrawOp(
                    "roundrect",
                    {
                        "x": left,
                        "y": y - 3,
                        "w": max(6.0, right - left),
                        "h": track_h + 6,
                        "fill": ACCENT_SOFT,
                        "radius": 6,
                    },
                )
            )
            for tick_x in (left, right):
                scene.ops.append(
                    DrawOp(
                        "line",
                        {
                            "x1": tick_x,
                            "y1": y - 6,
                            "x2": tick_x,
                            "y2": y + track_h + 6,
                            "fill": ACCENT,
                            "width": 2,
                        },
                    )
                )
        if rate is not None:
            bar_w = max(8.0, rate * content_w)
            scene.ops.append(
                DrawOp(
                    "roundrect",
                    {
                        "x": MARGIN,
                        "y": y,
                        "w": min(content_w, bar_w),
                        "h": track_h,
                        "fill": fill,
                        "radius": 7,
                    },
                )
            )
        if raw_rate is not None:
            rx = MARGIN + raw_rate * content_w
            scene.ops.append(
                DrawOp(
                    "line",
                    {
                        "x1": rx,
                        "y1": y - 5,
                        "x2": rx,
                        "y2": y + track_h + 5,
                        "fill": INK,
                        "width": 2,
                    },
                )
            )
        y += bar_row_h - 28

    focal_label = f"Shrunk {pct(tell.shrunk_rate)}"
    focal_value = f"Raw {pct(tell.raw_rate)}"
    _bar_row(focal_label, focal_value, shrunk, ACCENT, show_ci=True, raw_rate=raw)
    team_label = (
        "Team baseline unavailable"
        if team_base is None
        else f"Team baseline {pct(tell.team_baseline)}"
    )
    _bar_row(
        team_label, pct(tell.team_baseline) if team_base is not None else "—", team_base, TEAM_BAR
    )
    league_label = (
        "League baseline unavailable"
        if league_base is None
        else f"League baseline {pct(tell.league_baseline)}"
    )
    _bar_row(
        league_label,
        pct(tell.league_baseline) if league_base is not None else "—",
        league_base,
        LEAGUE_BAR,
    )
    y += gap_bars - 8

    cite_kicker = "FIXTURE PLAY IDS" if tell.source == "fixture" else "FILM CITATIONS"
    _add_text(
        scene,
        cite_kicker,
        MARGIN,
        y,
        size=15,
        fill=MUTED,
        weight="medium",
        role="cite-kicker",
        tracking=1.2,
    )
    y += 26
    panel_top = y
    panel_h = cite_block_h - 26
    scene.ops.append(
        DrawOp(
            "roundrect",
            {
                "x": MARGIN,
                "y": panel_top,
                "w": content_w,
                "h": panel_h,
                "fill": PANEL,
                "radius": 8,
            },
        )
    )
    cy = panel_top + 18
    if not citations:
        _add_text(
            scene,
            "No film citations available",
            MARGIN + 20,
            cy,
            size=cite_size,
            fill=MUTED,
            weight="mono",
            role="citation",
        )
        cy += _text_size("Ag", "mono", cite_size)[1] + 8
    for lines in wrapped_cites if citations else []:
        for line in lines:
            cy = _add_text(
                scene,
                line,
                MARGIN + 20,
                cy,
                size=cite_size,
                fill=INK,
                weight="mono",
                role="citation",
                max_width=cite_inner_w,
            )
            cy += 8
    y = panel_top + panel_h + gap_cites
    film_y = min(y, footer_top - 18 - film_h)
    _add_text(
        scene,
        film_note(tell),
        MARGIN,
        film_y,
        size=16,
        fill=MUTED,
        weight="regular",
        role="film-note",
        max_width=content_w,
    )

    scene.ops.append(
        DrawOp(
            "line",
            {
                "x1": MARGIN,
                "y1": footer_top,
                "x2": width - MARGIN,
                "y2": footer_top,
                "fill": HAIRLINE,
                "width": 1,
            },
        )
    )
    fy = footer_top + 16
    for line in footer_lines:
        weight = "medium" if mixed_source and line == CREDIT_LINE else "regular"
        fy = _add_text(
            scene,
            line,
            MARGIN,
            fy,
            size=16,
            fill=MUTED,
            weight=weight,
            role="footer",
            max_width=content_w,
        )
        fy += 6
    return scene


def boxes_overflow(scene: CardScene, *, pad: float = 8.0) -> list[str]:
    problems: list[str] = []
    for box in scene.texts:
        if box.x < pad or box.y < pad:
            problems.append(f"{box.role} starts outside the card: {box.text!r}")
        if box.x + box.w > scene.width - pad or box.y + box.h > scene.height - pad:
            problems.append(f"{box.role} overflows the card: {box.text!r}")
    return problems


def boxes_overlap(scene: CardScene, *, tolerance: float = 2.0) -> list[str]:
    problems: list[str] = []
    boxes = scene.texts
    for i, left in enumerate(boxes):
        for right in boxes[i + 1 :]:
            if left.role == "tick" and right.role == "tick":
                continue
            overlap_w = min(left.x + left.w, right.x + right.w) - max(left.x, right.x)
            overlap_h = min(left.y + left.h, right.y + right.h) - max(left.y, right.y)
            if overlap_w > tolerance and overlap_h > tolerance:
                problems.append(
                    f"{left.role} overlaps {right.role}: {left.text!r} / {right.text!r}"
                )
    return problems
