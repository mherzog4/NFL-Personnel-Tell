"""Rasterize and serialize a card scene to PNG and SVG."""

from __future__ import annotations

from xml.sax.saxutils import escape

from PIL import Image, ImageDraw

from nfl_personnel_tell.cards.colors import CANVAS
from nfl_personnel_tell.cards.fonts import font_family_css, load_font
from nfl_personnel_tell.cards.layout import CardScene


def _draw_text(
    draw: ImageDraw.ImageDraw,
    *,
    text: str,
    x: float,
    y: float,
    font,
    fill: str,
    tracking: float,
) -> None:
    if not tracking:
        draw.text((x, y), text, font=font, fill=fill)
        return
    cursor = x
    for index, char in enumerate(text):
        draw.text((cursor, y), char, font=font, fill=fill)
        cursor += float(font.getlength(char))
        if index < len(text) - 1:
            cursor += tracking


def render_png(scene: CardScene) -> Image.Image:
    image = Image.new("RGB", (scene.width, scene.height), CANVAS)
    draw = ImageDraw.Draw(image)
    for op in scene.ops:
        payload = op.payload
        if op.kind == "rect":
            x = float(payload["x"])
            y = float(payload["y"])
            draw.rectangle(
                [x, y, x + float(payload["w"]), y + float(payload["h"])],
                fill=str(payload["fill"]),
            )
        elif op.kind == "roundrect":
            x = float(payload["x"])
            y = float(payload["y"])
            draw.rounded_rectangle(
                [x, y, x + float(payload["w"]), y + float(payload["h"])],
                radius=float(payload["radius"]),
                fill=str(payload["fill"]),
            )
        elif op.kind == "line":
            draw.line(
                [
                    float(payload["x1"]),
                    float(payload["y1"]),
                    float(payload["x2"]),
                    float(payload["y2"]),
                ],
                fill=str(payload["fill"]),
                width=int(payload["width"]),
            )
        elif op.kind == "circle":
            cx = float(payload["cx"])
            cy = float(payload["cy"])
            r = float(payload["r"])
            draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=str(payload["fill"]))
        elif op.kind == "polygon":
            draw.polygon(list(payload["points"]), fill=str(payload["fill"]))
        elif op.kind == "text":
            font = load_font(str(payload["weight"]), int(payload["size"]))
            _draw_text(
                draw,
                text=str(payload["text"]),
                x=float(payload["x"]),
                y=float(payload["y"]),
                font=font,
                fill=str(payload["fill"]),
                tracking=float(payload.get("tracking") or 0.0),
            )
    return image


def render_svg(scene: CardScene) -> str:
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{scene.width}" height="{scene.height}" '
        f'viewBox="0 0 {scene.width} {scene.height}" role="img">',
        f"<title>{escape(scene.headline)}</title>",
        f'<rect x="0" y="0" width="{scene.width}" height="{scene.height}" fill="{CANVAS}"/>',
    ]
    for op in scene.ops:
        payload = op.payload
        if op.kind == "rect":
            parts.append(
                f'<rect x="{payload["x"]}" y="{payload["y"]}" width="{payload["w"]}" '
                f'height="{payload["h"]}" fill="{payload["fill"]}"/>'
            )
        elif op.kind == "roundrect":
            parts.append(
                f'<rect x="{payload["x"]}" y="{payload["y"]}" width="{payload["w"]}" '
                f'height="{payload["h"]}" rx="{payload["radius"]}" fill="{payload["fill"]}"/>'
            )
        elif op.kind == "line":
            parts.append(
                f'<line x1="{payload["x1"]}" y1="{payload["y1"]}" x2="{payload["x2"]}" '
                f'y2="{payload["y2"]}" stroke="{payload["fill"]}" stroke-width="{payload["width"]}"/>'
            )
        elif op.kind == "circle":
            parts.append(
                f'<circle cx="{payload["cx"]}" cy="{payload["cy"]}" r="{payload["r"]}" '
                f'fill="{payload["fill"]}"/>'
            )
        elif op.kind == "polygon":
            points = " ".join(f"{x},{y}" for x, y in payload["points"])
            parts.append(f'<polygon points="{points}" fill="{payload["fill"]}"/>')
        elif op.kind == "text":
            font = load_font(str(payload["weight"]), int(payload["size"]))
            ascent, _descent = font.getmetrics()
            baseline = float(payload["y"]) + ascent
            weight_name = str(payload["weight"])
            if weight_name == "bold":
                weight = "700"
            elif weight_name in {"medium", "mono"}:
                weight = "500" if weight_name == "medium" else "400"
            else:
                weight = "400"
            tracking = float(payload.get("tracking") or 0.0)
            spacing = f' letter-spacing="{tracking}"' if tracking else ""
            family = font_family_css(weight_name)
            parts.append(
                f'<text x="{payload["x"]}" y="{baseline}" fill="{payload["fill"]}" '
                f'font-family="{escape(family)}" font-size="{payload["size"]}" '
                f'font-weight="{weight}"{spacing}>{escape(str(payload["text"]))}</text>'
            )
    parts.append("</svg>")
    return "\n".join(parts) + "\n"
