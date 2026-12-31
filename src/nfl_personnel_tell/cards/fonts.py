"""Resolve publication fonts available on CI and local machines."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from PIL import ImageFont

_REGULAR_CANDIDATES = (
    Path("/usr/share/fonts/truetype/macos/Inter-Regular.ttf"),
    Path("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"),
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    Path("/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf"),
)
_MEDIUM_CANDIDATES = (
    Path("/usr/share/fonts/truetype/macos/Inter-Medium.ttf"),
    Path("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"),
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
)
_BOLD_CANDIDATES = (
    Path("/usr/share/fonts/truetype/macos/Inter-Bold.ttf"),
    Path("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"),
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    Path("/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf"),
)


def _first_existing(paths: tuple[Path, ...]) -> Path:
    for path in paths:
        if path.is_file():
            return path
    raise FileNotFoundError(
        "No usable sans-serif font found. Install fonts-liberation or Inter."
    )


@lru_cache(maxsize=1)
def font_paths() -> dict[str, Path]:
    return {
        "regular": _first_existing(_REGULAR_CANDIDATES),
        "medium": _first_existing(_MEDIUM_CANDIDATES),
        "bold": _first_existing(_BOLD_CANDIDATES),
    }


@lru_cache(maxsize=64)
def load_font(weight: str, size: int) -> ImageFont.FreeTypeFont:
    path = font_paths()[weight]
    return ImageFont.truetype(str(path), size=size)


def font_family_css() -> str:
    regular = font_paths()["regular"].name.lower()
    if "inter" in regular:
        return "Inter, Liberation Sans, sans-serif"
    return "Liberation Sans, Inter, sans-serif"
