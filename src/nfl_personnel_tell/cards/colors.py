"""Restrained NFL team accents with accessible contrast."""

from __future__ import annotations

PAPER = "#F6F1E7"
INK = "#1B1A16"
MUTED = "#5C584E"
RULE = "#D5CBB8"
PANEL = "#FFFDF8"
CI_FILL = "#D9E3EA"
RAW = "#1B1A16"
SHRUNK = "#1F3D4D"
TEAM_MARK = "#8A3B12"
LEAGUE_MARK = "#3F5C4A"
WHITE = "#FFFFFF"

# Primary club colors. Accents stay as a bar and kicker, never a full flood.
TEAM_PRIMARY: dict[str, str] = {
    "ARI": "#97233F",
    "ATL": "#A71930",
    "BAL": "#241773",
    "BUF": "#00338D",
    "CAR": "#0085CA",
    "CHI": "#0B162A",
    "CIN": "#FB4F14",
    "CLE": "#311D00",
    "DAL": "#003594",
    "DEN": "#FB4F14",
    "DET": "#0076B6",
    "GB": "#203731",
    "HOU": "#03202F",
    "IND": "#002C5F",
    "JAX": "#006778",
    "KC": "#E31837",
    "LA": "#003594",
    "LAC": "#0080C6",
    "LV": "#000000",
    "MIA": "#008E97",
    "MIN": "#4F2683",
    "NE": "#002244",
    "NO": "#D3BC8D",
    "NYG": "#0B2265",
    "NYJ": "#125740",
    "PHI": "#004C54",
    "PIT": "#FFB612",
    "SEA": "#002244",
    "SF": "#AA0000",
    "TB": "#D50A0A",
    "TEN": "#0C2340",
    "WAS": "#5A1414",
}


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


def _mix(color: str, toward: str, amount: float) -> str:
    src = _rgb(color)
    dst = _rgb(toward)
    mixed = tuple(int(round(a + (b - a) * amount)) for a, b in zip(src, dst, strict=True))
    return "#{:02X}{:02X}{:02X}".format(*mixed)


def accessible_accent(team: str) -> str:
    """Return a team accent that keeps white label text at WCAG AA contrast."""

    accent = TEAM_PRIMARY.get(team.upper(), "#1F3D4D")
    if contrast_ratio(WHITE, accent) >= 4.5:
        return accent
    darkened = accent
    for step in range(1, 12):
        darkened = _mix(accent, "#000000", step * 0.08)
        if contrast_ratio(WHITE, darkened) >= 4.5:
            return darkened
    return "#1B1A16"


def ink_on(background: str) -> str:
    return WHITE if contrast_ratio(WHITE, background) >= contrast_ratio(INK, background) else INK
