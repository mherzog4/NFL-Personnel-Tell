"""Clean editorial palette for publication cards."""

from __future__ import annotations

CANVAS = "#FFFFFF"
INK = "#09090B"
SECONDARY = "#52525B"
MUTED = "#71717A"
PANEL = "#F4F4F5"
HAIRLINE = "#E4E4E7"
ACCENT = "#2563EB"
ACCENT_SOFT = "#DBEAFE"
TEAM_BAR = "#94A3B8"
LEAGUE_BAR = "#CBD5E1"
WHITE = "#FFFFFF"

# Back-compat aliases used by older call sites and tests.
PAPER = CANVAS
RULE = HAIRLINE
CI_FILL = ACCENT_SOFT
RAW = INK
SHRUNK = ACCENT
TEAM_MARK = TEAM_BAR
LEAGUE_MARK = LEAGUE_BAR


def _rgb(value: str) -> tuple[int, int, int]:
    raw = value.removeprefix("#")
    return int(raw[0:2], 16), int(raw[2:4], 16), int(raw[4:6], 16)


def _channel(value: int) -> float:
    scaled = value / 255.0
    if scaled <= 0.04045:
        return scaled / 12.92
    return ((scaled + 0.055) / 1.055) ** 2.4


def relative_luminance(color: str) -> float:
    red, green, blue = _rgb(color)
    return 0.2126 * _channel(red) + 0.7152 * _channel(green) + 0.0722 * _channel(blue)


def contrast_ratio(foreground: str, background: str) -> float:
    lighter = max(relative_luminance(foreground), relative_luminance(background))
    darker = min(relative_luminance(foreground), relative_luminance(background))
    return (lighter + 0.05) / (darker + 0.05)


def ink_on(background: str) -> str:
    return WHITE if contrast_ratio(WHITE, background) >= contrast_ratio(INK, background) else INK
