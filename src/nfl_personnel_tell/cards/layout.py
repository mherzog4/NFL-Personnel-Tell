"""Compute a zero-slop card layout with wrapping and overflow guards."""

from __future__ import annotations

from dataclasses import dataclass, field

from nfl_personnel_tell.cards.colors import (
    CI_FILL,
    INK,
    LEAGUE_MARK,
    MUTED,
    PANEL,
    PAPER,
    RAW,
    RULE,
    SHRUNK,
    TEAM_MARK,
    accessible_accent,
)
from nfl_personnel_tell.cards.fonts import load_font
from nfl_personnel_tell.cards.language import (
    ATTRIBUTION_LINE,
    CREDIT_LINE,
    citation_key,
    coverage_label,
    film_note,
    footer_stats,
    headline,
    pct,
    sample_line,
    team_full,
)
from nfl_personnel_tell.cards.models import FORMAT_SIZES, CardCitation, CardFormat, CardTell
from nfl_personnel_tell.cards.select import display_citations

MARGIN = 64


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


def _text_size(text: str, weight: str, size: int) -> tuple[float, float]:
    font = load_font(weight, size)
    bbox = font.getbbox(text)
    return float(bbox[2] - bbox[0]), float(bbox[3] - bbox[1] + 4)


def wrap_text(text: str, weight: str, size: int, max_width: float) -> list[str]:
    words = text.split()
    if not words:
        return [""]
    lines: list[str] = []
    current = words[0]
    for word in words[1:]:
        trial = f"{current} {word}"
        width, _ = _text_size(trial, weight, size)
        if width <= max_width:
            current = trial
        else:
            lines.append(current)
            current = word
    lines.append(current)
    # Break overlong tokens so a single name cannot run off the card.
    fitted: list[str] = []
    for line in lines:
        width, _ = _text_size(line, weight, size)
        if width <= max_width:
            fitted.append(line)
            continue
        chunk = ""
        for char in line:
            trial = chunk + char
            trial_w, _ = _text_size(trial, weight, size)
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
) -> float:
    width, height = _text_size(text, weight, size)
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
            },
        )
    )
    return y + height


def _fit_headline(
    text: str, max_width: float, max_lines: int, start_size: int
) -> tuple[int, list[str]]:
    size = start_size
    while size >= 32:
        lines = wrap_text(text, "bold", size, max_width)
        if len(lines) <= max_lines and all(
            _text_size(line, "bold", size)[0] <= max_width for line in lines
        ):
            return size, lines
        size -= 2
    lines = wrap_text(text, "bold", 32, max_width)[:max_lines]
    return 32, lines


def _clamp_rate(value: float | None) -> float | None:
    if value is None or value != value:
        return None
    return min(1.0, max(0.0, value))


def build_scene(
    tell: CardTell,
    fmt: CardFormat,
    *,
    mixed_source: bool = False,
) -> CardScene:
    width, height = FORMAT_SIZES[fmt]
    scene = CardScene(width=width, height=height, format=fmt)
    accent = accessible_accent(tell.team)
    content_w = width - 2 * MARGIN
    portrait = fmt == "portrait"
    citations = display_citations(tell, max_support=4 if portrait else 3)
    scene.citations = citations
    scene.headline = headline(tell)

    scene.ops.append(DrawOp("rect", {"x": 0, "y": 0, "w": width, "h": height, "fill": PAPER}))
    scene.ops.append(DrawOp("rect", {"x": 0, "y": 0, "w": width, "h": 18, "fill": accent}))
    scene.ops.append(
        DrawOp("rect", {"x": MARGIN, "y": 48, "w": content_w, "h": height - 96, "fill": PANEL})
    )

    y = 72.0
    y = _add_text(
        scene,
        "PERSONNEL TELL",
        MARGIN + 28,
        y,
        size=20,
        fill=accent,
        weight="bold",
        role="kicker",
    )
    y += 10
    y = _add_text(
        scene,
        team_full(tell.team).upper(),
        MARGIN + 28,
        y,
        size=26,
        fill=INK,
        weight="bold",
        role="team",
    )
    y += 8
    y = _add_text(
        scene,
        coverage_label(tell),
        MARGIN + 28,
        y,
        size=22,
        fill=MUTED,
        weight="medium",
        role="coverage",
    )
    y += 24

    head_size, head_lines = _fit_headline(
        scene.headline,
        content_w - 56,
        max_lines=5 if portrait else 4,
        start_size=50 if portrait else 46,
    )
    for line in head_lines:
        y = _add_text(
            scene,
            line,
            MARGIN + 28,
            y,
            size=head_size,
            fill=INK,
            weight="bold",
            role="headline",
            max_width=content_w - 56,
        )
        y += 8
    y += 18

    # Comparison chart
    chart_left = MARGIN + 48
    chart_right = width - MARGIN - 48
    chart_w = chart_right - chart_left
    axis_y = y + (78 if portrait else 64)
    scene.ops.append(
        DrawOp(
            "roundrect",
            {
                "x": chart_left,
                "y": axis_y - 10,
                "w": chart_w,
                "h": 20,
                "fill": "#E7E0D2",
                "radius": 10,
            },
        )
    )

    def x_at(rate: float) -> float:
        return chart_left + rate * chart_w

    ci_low = _clamp_rate(tell.ci_low)
    ci_high = _clamp_rate(tell.ci_high)
    if ci_low is not None and ci_high is not None:
        left = x_at(min(ci_low, ci_high))
        right = x_at(max(ci_low, ci_high))
        scene.ops.append(
            DrawOp(
                "roundrect",
                {
                    "x": left,
                    "y": axis_y - 16,
                    "w": max(8.0, right - left),
                    "h": 32,
                    "fill": CI_FILL,
                    "radius": 8,
                },
            )
        )
        scene.ops.append(
            DrawOp(
                "line",
                {
                    "x1": left,
                    "y1": axis_y - 22,
                    "x2": left,
                    "y2": axis_y + 22,
                    "fill": SHRUNK,
                    "width": 3,
                },
            )
        )
        scene.ops.append(
            DrawOp(
                "line",
                {
                    "x1": right,
                    "y1": axis_y - 22,
                    "x2": right,
                    "y2": axis_y + 22,
                    "fill": SHRUNK,
                    "width": 3,
                },
            )
        )

    raw = _clamp_rate(tell.raw_rate)
    shrunk = _clamp_rate(tell.shrunk_rate)
    team_base = _clamp_rate(tell.team_baseline)
    league_base = _clamp_rate(tell.league_baseline)
    if team_base is not None:
        tx = x_at(team_base)
        scene.ops.append(
            DrawOp(
                "line",
                {
                    "x1": tx,
                    "y1": axis_y - 34,
                    "x2": tx,
                    "y2": axis_y + 34,
                    "fill": TEAM_MARK,
                    "width": 4,
                },
            )
        )
    if league_base is not None:
        lx = x_at(league_base)
        scene.ops.append(
            DrawOp(
                "rect",
                {"x": lx - 8, "y": axis_y - 40, "w": 16, "h": 16, "fill": LEAGUE_MARK},
            )
        )
    if raw is not None:
        rx = x_at(raw)
        scene.ops.append(DrawOp("circle", {"cx": rx, "cy": axis_y - 16, "r": 11, "fill": RAW}))
    if shrunk is not None:
        sx = x_at(shrunk)
        scene.ops.append(
            DrawOp(
                "polygon",
                {
                    "points": [
                        (sx, axis_y + 4),
                        (sx + 12, axis_y + 18),
                        (sx, axis_y + 32),
                        (sx - 12, axis_y + 18),
                    ],
                    "fill": SHRUNK,
                },
            )
        )

    for tick in (0.0, 0.25, 0.5, 0.75, 1.0):
        tx = x_at(tick)
        label = f"{int(tick * 100)}"
        lw, _ = _text_size(label, "medium", 18)
        _add_text(
            scene,
            label,
            tx - lw / 2,
            axis_y + 50,
            size=18,
            fill=MUTED,
            weight="medium",
            role="tick",
        )

    y = axis_y + 92
    legend = [
        ("circle", f"Raw {pct(tell.raw_rate)}", RAW),
        ("diamond", f"Shrunk {pct(tell.shrunk_rate)}", SHRUNK),
        ("ci", f"95% CI {pct(tell.ci_low)}-{pct(tell.ci_high)}", SHRUNK),
        (
            "tick",
            "Team baseline unavailable"
            if team_base is None
            else f"Team baseline {pct(tell.team_baseline)}",
            TEAM_MARK,
        ),
        (
            "square",
            "League baseline unavailable"
            if league_base is None
            else f"League baseline {pct(tell.league_baseline)}",
            LEAGUE_MARK,
        ),
    ]
    legend_x = MARGIN + 28
    legend_y = y
    for kind, item, color in legend:
        item_w, item_h = _text_size(item, "medium", 22)
        needed = item_w + 28
        if legend_x + needed > width - MARGIN - 28:
            legend_x = MARGIN + 28
            legend_y += item_h + 12
        mark_y = legend_y + 8
        if kind == "circle":
            scene.ops.append(
                DrawOp("circle", {"cx": legend_x + 8, "cy": mark_y, "r": 7, "fill": color})
            )
        elif kind == "diamond":
            scene.ops.append(
                DrawOp(
                    "polygon",
                    {
                        "points": [
                            (legend_x + 8, mark_y - 8),
                            (legend_x + 16, mark_y),
                            (legend_x + 8, mark_y + 8),
                            (legend_x, mark_y),
                        ],
                        "fill": color,
                    },
                )
            )
        elif kind == "ci":
            scene.ops.append(
                DrawOp(
                    "roundrect",
                    {
                        "x": legend_x,
                        "y": mark_y - 5,
                        "w": 18,
                        "h": 10,
                        "fill": CI_FILL,
                        "radius": 4,
                    },
                )
            )
        elif kind == "tick":
            scene.ops.append(
                DrawOp(
                    "line",
                    {
                        "x1": legend_x + 8,
                        "y1": mark_y - 9,
                        "x2": legend_x + 8,
                        "y2": mark_y + 9,
                        "fill": color,
                        "width": 3,
                    },
                )
            )
        else:
            scene.ops.append(
                DrawOp(
                    "rect", {"x": legend_x + 1, "y": mark_y - 7, "w": 14, "h": 14, "fill": color}
                )
            )
        _add_text(
            scene,
            item,
            legend_x + 24,
            legend_y,
            size=22,
            fill=INK,
            weight="medium",
            role="legend",
        )
        legend_x += needed + 18
    y = legend_y + 48

    scene.ops.append(
        DrawOp(
            "line",
            {
                "x1": MARGIN + 28,
                "y1": y,
                "x2": width - MARGIN - 28,
                "y2": y,
                "fill": RULE,
                "width": 2,
            },
        )
    )
    y += 24
    y = _add_text(
        scene,
        sample_line(tell),
        MARGIN + 28,
        y,
        size=26,
        fill=INK,
        weight="bold",
        role="sample",
    )
    y += 18
    y = _add_text(
        scene,
        "FIXTURE PLAY IDS" if tell.source == "fixture" else "FILM CITATIONS",
        MARGIN + 28,
        y,
        size=18,
        fill=accent,
        weight="bold",
        role="cite-kicker",
    )
    y += 12
    cite_size = 24 if portrait else 22
    if not citations:
        y = _add_text(
            scene,
            "No film citations available",
            MARGIN + 28,
            y,
            size=cite_size,
            fill=MUTED,
            weight="medium",
            role="citation",
        )
    for cite in citations:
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
        lines = wrap_text(label, "medium", cite_size, content_w - 56)
        for line in lines:
            y = _add_text(
                scene,
                line,
                MARGIN + 28,
                y,
                size=cite_size,
                fill=INK,
                weight="medium",
                role="citation",
                max_width=content_w - 56,
            )
            y += 6
        y += 4

    footer_top = height - (168 if portrait else 150)
    if y > footer_top - 16:
        # Keep footer clear even if citations ran long.
        footer_top = min(height - 132, y + 20)
    scene.ops.append(
        DrawOp(
            "line",
            {
                "x1": MARGIN + 28,
                "y1": footer_top,
                "x2": width - MARGIN - 28,
                "y2": footer_top,
                "fill": RULE,
                "width": 2,
            },
        )
    )
    fy = footer_top + 16
    footer_lines = [
        footer_stats(tell),
        film_note(tell),
        ATTRIBUTION_LINE,
    ]
    if mixed_source:
        footer_lines.append(CREDIT_LINE)
    for line in footer_lines:
        wrapped = wrap_text(line, "regular", 18, content_w - 56)
        for piece in wrapped:
            fy = _add_text(
                scene,
                piece,
                MARGIN + 28,
                fy,
                size=18,
                fill=MUTED,
                weight="regular",
                role="footer",
                max_width=content_w - 56,
            )
            fy += 4

    # Header accent chip so team color is present without flooding the card.
    scene.ops.append(DrawOp("rect", {"x": 0, "y": 0, "w": width, "h": 18, "fill": accent}))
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
