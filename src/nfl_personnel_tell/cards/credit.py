"""Local-only mixed-source credit validation. Never loads paywalled tables."""

from __future__ import annotations

from pathlib import Path

REQUIRED_CREDIT = "per @FantasyPtsData"


class MixedSourceCreditError(ValueError):
    """Raised when a mixed-source card is missing the required public credit."""


def validate_mixed_source_credit(*texts: str) -> None:
    """Refuse mixed-source cards that omit the exact public credit line."""

    blob = "\n".join(texts)
    if REQUIRED_CREDIT not in blob:
        raise MixedSourceCreditError(
            "Mixed-source cards require the exact credit "
            f"{REQUIRED_CREDIT!r}. Private cross-validation notes stay local "
            "and cannot be rendered without that credit."
        )


def load_private_note(path: Path | str) -> str:
    note_path = Path(path)
    if not note_path.is_file():
        raise MixedSourceCreditError(f"Private note not found: {note_path}")
    text = note_path.read_text(encoding="utf-8")
    validate_mixed_source_credit(text)
    return text
