"""Parse 11-man offensive personnel packages and player lists."""

from __future__ import annotations

import re
from dataclasses import dataclass

RB_POS = {"RB", "FB", "HB"}
TE_POS = {"TE"}
WR_POS = {"WR"}
OL_POS = {"C", "G", "T", "OL", "OG", "OT"}
QB_POS = {"QB"}
SKILL_POS = RB_POS | TE_POS | WR_POS
NONSTANDARD_OFFENSE_POS = {
    "LB",
    "ILB",
    "OLB",
    "MLB",
    "CB",
    "S",
    "FS",
    "SS",
    "DB",
    "DL",
    "DE",
    "DT",
    "NT",
}

_TOKEN = re.compile(r"(\d+)\s*([A-Z]+)")


@dataclass(frozen=True)
class PersonnelPackage:
    group: str
    detail: str
    n_rb: int
    n_te: int
    n_wr: int
    n_ol: int
    n_qb: int
    n_skill: int
    extra_ol: bool
    nonstandard: bool
    valid_11: bool
    lineup_known: bool


def _split_ids(value: str | None) -> list[str]:
    if not value:
        return []
    return [part.strip() for part in str(value).split(";") if part.strip()]


def parse_player_lists(
    offense_players: str | None,
    offense_positions: str | None,
    offense_names: str | None = None,
) -> tuple[list[str], list[str], list[str]]:
    ids = _split_ids(offense_players)
    positions = _split_ids(offense_positions)
    names = _split_ids(offense_names)
    return ids, positions, names


def _counts_from_positions(positions: list[str]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for pos in positions:
        key = pos.upper()
        counts[key] = counts.get(key, 0) + 1
    return counts


def _counts_from_personnel_string(personnel: str | None) -> dict[str, int]:
    counts: dict[str, int] = {}
    if not personnel:
        return counts
    for num, pos in _TOKEN.findall(personnel.upper()):
        counts[pos] = counts.get(pos, 0) + int(num)
    return counts


def package_from_counts(counts: dict[str, int], n_offense: int | None) -> PersonnelPackage:
    n_rb = sum(counts.get(pos, 0) for pos in RB_POS)
    n_te = sum(counts.get(pos, 0) for pos in TE_POS)
    n_wr = sum(counts.get(pos, 0) for pos in WR_POS)
    n_ol = sum(counts.get(pos, 0) for pos in OL_POS)
    n_qb = sum(counts.get(pos, 0) for pos in QB_POS)
    n_skill = n_rb + n_te + n_wr
    extra_ol = n_ol > 5
    nonstandard = any(counts.get(pos, 0) for pos in NONSTANDARD_OFFENSE_POS) or extra_ol
    group = "UNK" if n_skill == 0 and n_rb == 0 and n_te == 0 else f"{n_rb}{n_te}"
    detail = group
    if extra_ol:
        detail = f"{group}+OL{n_ol}"
    elif nonstandard:
        detail = f"{group}+NONSTD"
    counted = n_qb + n_ol + n_skill
    lineup_known = n_offense is not None or counted > 0
    if n_offense is not None:
        valid_11 = n_offense == 11
    elif counted > 0:
        valid_11 = counted == 11
    else:
        valid_11 = False
    return PersonnelPackage(
        group=group,
        detail=detail,
        n_rb=n_rb,
        n_te=n_te,
        n_wr=n_wr,
        n_ol=n_ol,
        n_qb=n_qb,
        n_skill=n_skill,
        extra_ol=extra_ol,
        nonstandard=nonstandard,
        valid_11=bool(valid_11),
        lineup_known=bool(lineup_known),
    )


def parse_offense_personnel(
    offense_personnel: str | None = None,
    offense_positions: str | None = None,
    n_offense: int | None = None,
) -> PersonnelPackage:
    positions = _split_ids(offense_positions)
    counts = (
        _counts_from_positions(positions)
        if positions
        else _counts_from_personnel_string(offense_personnel)
    )
    return package_from_counts(counts, n_offense)


def skill_players(
    player_ids: list[str],
    positions: list[str],
    names: list[str] | None = None,
) -> list[tuple[str, str, str | None]]:
    out: list[tuple[str, str, str | None]] = []
    for idx, player_id in enumerate(player_ids):
        pos = positions[idx].upper() if idx < len(positions) else ""
        name = names[idx] if names and idx < len(names) else None
        if pos in SKILL_POS or pos == "":
            out.append((player_id, pos, name))
    return out
