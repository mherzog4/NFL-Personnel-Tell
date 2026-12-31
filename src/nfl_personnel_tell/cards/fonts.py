"""Resolve publication fonts available on CI and local machines."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from PIL import ImageFont

_HOME = Path.home()
_REGULAR_CANDIDATES = (
    Path("/usr/share/fonts/truetype/macos/Inter-Regular.ttf"),
    Path("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"),
    Path("/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf"),
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    _HOME / "Library/Fonts/Inter-Regular.ttf",
    Path("/Library/Fonts/Inter-Regular.ttf"),
    Path("/Library/Fonts/Arial.ttf"),
    Path("/System/Library/Fonts/Supplemental/Arial.ttf"),
    Path("C:/Windows/Fonts/arial.ttf"),
    Path("C:/Windows/Fonts/segoeui.ttf"),
)
_MEDIUM_CANDIDATES = (
    Path("/usr/share/fonts/truetype/macos/Inter-Medium.ttf"),
    Path("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"),
    Path("/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf"),
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    _HOME / "Library/Fonts/Inter-Medium.ttf",
    Path("/Library/Fonts/Arial.ttf"),
    Path("/System/Library/Fonts/Supplemental/Arial.ttf"),
    Path("C:/Windows/Fonts/arial.ttf"),
    Path("C:/Windows/Fonts/segoeui.ttf"),
)
_BOLD_CANDIDATES = (
    Path("/usr/share/fonts/truetype/macos/Inter-Bold.ttf"),
    Path("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"),
    Path("/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf"),
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    _HOME / "Library/Fonts/Inter-Bold.ttf",
    Path("/Library/Fonts/Arial Bold.ttf"),
    Path("/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
    Path("C:/Windows/Fonts/arialbd.ttf"),
    Path("C:/Windows/Fonts/segoeuib.ttf"),
)
_MONO_CANDIDATES = (
    Path("/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Regular.ttf"),
    Path("/usr/share/fonts/truetype/macos/JetBrainsMono-Regular.ttf"),
    Path("/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf"),
    Path("/usr/share/fonts/truetype/liberation2/LiberationMono-Regular.ttf"),
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"),
    _HOME / "Library/Fonts/JetBrainsMono-Regular.ttf",
    Path("/Library/Fonts/JetBrainsMono-Regular.ttf"),
    Path("/System/Library/Fonts/Supplemental/Courier New.ttf"),
    Path("C:/Windows/Fonts/consola.ttf"),
    Path("C:/Windows/Fonts/cour.ttf"),
)


def _first_existing(paths: tuple[Path, ...]) -> Path:
    for path in paths:
        if path.is_file():
            return path
    raise FileNotFoundError(
        "No usable sans-serif font found. Install Inter, Liberation Sans, Arial, or Segoe UI."
    )


@lru_cache(maxsize=1)
def font_paths() -> dict[str, Path]:
    return {
        "regular": _first_existing(_REGULAR_CANDIDATES),
        "medium": _first_existing(_MEDIUM_CANDIDATES),
        "bold": _first_existing(_BOLD_CANDIDATES),
        "mono": _first_existing(_MONO_CANDIDATES),
    }


@lru_cache(maxsize=64)
def load_font(weight: str, size: int) -> ImageFont.FreeTypeFont:
    path = font_paths()[weight]
    return ImageFont.truetype(str(path), size=size)


def font_family_css(weight: str = "regular") -> str:
    if weight == "mono":
        mono = font_paths()["mono"].name.lower()
        if "jetbrains" in mono:
            return "JetBrains Mono, Liberation Mono, ui-monospace, monospace"
        return "Liberation Mono, JetBrains Mono, ui-monospace, monospace"
    regular = font_paths()["regular"].name.lower()
    if "inter" in regular:
        return "Inter, Liberation Sans, sans-serif"
    return "Liberation Sans, Inter, sans-serif"
