"""Enrich scan citations with opponent, formation, clock, and outcome."""

from __future__ import annotations

import re
from typing import Any

import polars as pl

from nfl_personnel_tell.explorer.schema import ExplorerCitation
from nfl_personnel_tell.models import PlayCitation, Tell

CLOCK_RE = re.compile(r"\((\d{1,2}:\d{2})\)")
GAME_ID_RE = re.compile(r"^\d{4}_\d{2}_([A-Z]{2,3})_([A-Z]{2,3})$")


def opponent_from_game_id(game_id: str, team: str) -> str | None:
    match = GAME_ID_RE.match(game_id)
    if not match:
        parts = game_id.split("_")
        if len(parts) >= 4:
            away, home = parts[-2], parts[-1]
            if team == away:
                return home
            if team == home:
                return away
        return None
    away, home = match.group(1), match.group(2)
    if team == away:
        return home
    if team == home:
        return away
    return None


def clock_from_desc(desc: str | None) -> str | None:
    if not desc:
        return None
    match = CLOCK_RE.search(desc)
    return match.group(1) if match else None


def outcome_from_row(row: dict[str, Any], *, target: str) -> str | None:
    if target == "pass":
        if row.get("is_scramble"):
            return "scramble"
        value = row.get("target_pass")
        if value is None:
            return None
        return "pass" if int(value) == 1 else "run"
    column = {
        "screen": "target_screen",
        "play_action": "target_play_action",
        "rpo": "target_rpo",
        "blitz": "target_blitz",
    }.get(target)
    if column is None:
        return None
    value = row.get(column)
    if value is None:
        return None
    positive = {
        "screen": "screen",
        "play_action": "play-action",
        "rpo": "RPO",
        "blitz": "blitz",
    }[target]
    negative = {
        "screen": "no screen",
        "play_action": "no play-action",
        "rpo": "no RPO",
        "blitz": "no blitz",
    }[target]
    return positive if int(value) == 1 else negative


def outcome_from_desc(desc: str | None, *, target: str) -> str | None:
    if not desc:
        return None
    text = desc.lower()
    if target == "pass":
        if "sacked" in text or "sack" in text:
            return "sack"
        if "scramble" in text:
            return "scramble"
        if " pass" in text or text.startswith("pass") or "incomplete" in text:
            return "pass"
        if " up the middle" in text or " left " in text or " right " in text:
            return "run"
        return None
    return None


def play_index(features: pl.DataFrame | None) -> dict[tuple[str, int], dict[str, Any]]:
    if features is None or features.is_empty():
        return {}
    index: dict[tuple[str, int], dict[str, Any]] = {}
    cols = [
        col
        for col in (
            "game_id",
            "play_id",
            "week",
            "posteam",
            "defteam",
            "qtr",
            "clock",
            "down",
            "ydstogo",
            "formation",
            "desc",
            "target_pass",
            "target_screen",
            "target_play_action",
            "target_rpo",
            "target_blitz",
            "is_scramble",
            "is_pass_call",
            "is_designed_run",
        )
        if col in features.columns
    ]
    for row in features.select(cols).iter_rows(named=True):
        key = (str(row["game_id"]), int(row["play_id"]))
        index[key] = row
    return index


def _as_int(value: object) -> int | None:
    if value is None:
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def enrich_citation(
    cite: PlayCitation,
    *,
    team: str,
    target: str,
    kind: str,
    plays: dict[tuple[str, int], dict[str, Any]],
) -> ExplorerCitation:
    row = plays.get((cite.game_id, cite.play_id), {})
    opponent = None
    posteam = row.get("posteam")
    defteam = row.get("defteam")
    if posteam and defteam:
        opponent = str(defteam) if str(posteam) == team else str(posteam)
    if not opponent:
        opponent = opponent_from_game_id(cite.game_id, team)
    clock = cite.clock or (None if row.get("clock") is None else str(row.get("clock")))
    if not clock:
        clock = clock_from_desc(cite.desc or row.get("desc"))
    formation = row.get("formation")
    outcome = outcome_from_row(row, target=target) if row else None
    if not outcome:
        outcome = outcome_from_desc(cite.desc, target=target)
    return ExplorerCitation(
        game_id=cite.game_id,
        play_id=cite.play_id,
        week=cite.week if cite.week is not None else _as_int(row.get("week")),
        opponent=None if opponent is None else str(opponent),
        qtr=cite.qtr if cite.qtr is not None else _as_int(row.get("qtr")),
        clock=clock,
        down=cite.down if cite.down is not None else _as_int(row.get("down")),
        ydstogo=cite.ydstogo if cite.ydstogo is not None else _as_int(row.get("ydstogo")),
        formation=None if formation is None else str(formation),
        outcome=outcome,
        desc=cite.desc or (None if row.get("desc") is None else str(row.get("desc"))),
        kind=kind,  # type: ignore[arg-type]
    )


def enrich_tell_citations(
    tell: Tell,
    plays: dict[tuple[str, int], dict[str, Any]],
    *,
    max_citations: int | None = None,
) -> list[ExplorerCitation]:
    counter_keys = {(cite.game_id, cite.play_id) for cite in tell.counterexamples}
    rows: list[ExplorerCitation] = []
    seen: set[tuple[str, int]] = set()
    for cite in tell.citations:
        key = (cite.game_id, cite.play_id)
        if key in seen:
            continue
        seen.add(key)
        kind = "counterexample" if key in counter_keys else "support"
        rows.append(
            enrich_citation(cite, team=tell.team, target=tell.target, kind=kind, plays=plays)
        )
        if max_citations is not None and len(rows) >= max_citations:
            break
    if max_citations is None or len(rows) < max_citations:
        for cite in tell.counterexamples:
            key = (cite.game_id, cite.play_id)
            if key in seen:
                continue
            seen.add(key)
            rows.append(
                enrich_citation(
                    cite,
                    team=tell.team,
                    target=tell.target,
                    kind="counterexample",
                    plays=plays,
                )
            )
            if max_citations is not None and len(rows) >= max_citations:
                break
    return rows
