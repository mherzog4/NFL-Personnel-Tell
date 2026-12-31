"""Week-over-week tell deltas against a prior scan."""

from __future__ import annotations

from nfl_personnel_tell.brief.language import cue_plain, predicted_call, situation_plain
from nfl_personnel_tell.brief.models import ClearedTell, DeltaStatus
from nfl_personnel_tell.models import ScanResult, Tell

STRENGTHEN_LIFT = 0.03
STRENGTHEN_Q_RATIO = 0.5


def tell_key(tell: Tell) -> tuple[str, str, str, str, str]:
    return (tell.team, tell.cue, tell.situation, tell.target, tell.direction)


def index_surfaced(result: ScanResult | None) -> dict[tuple[str, str, str, str, str], Tell]:
    if result is None:
        return {}
    return {tell_key(tell): tell for tell in result.tells if tell.surfaced}


def prior_covered_teams(prior: ScanResult | None) -> set[str] | None:
    """Teams the prior scan actually evaluated. None means unknown/all."""

    if prior is None:
        return None
    family = (prior.testing_family or "").strip()
    if family == "league":
        return None
    if family.startswith("teams:"):
        teams = {
            part.strip().upper() for part in family.split(":", 1)[1].split(",") if part.strip()
        }
        return teams or None
    observed = {tell.team.upper() for tell in [*prior.tells, *prior.rejected] if tell.team}
    return observed or None


def classify_delta(current: Tell, prior: Tell | None) -> DeltaStatus:
    if prior is None:
        return "NEW"
    stronger_lift = abs(current.lift_vs_team) >= abs(prior.lift_vs_team) + STRENGTHEN_LIFT
    stronger_q = current.q_value <= prior.q_value * STRENGTHEN_Q_RATIO
    larger_n = current.n >= prior.n + 8
    if stronger_lift or stronger_q or (larger_n and current.q_value <= prior.q_value):
        return "STRENGTHENED"
    return "UNCHANGED"


def cleared_tells(
    current: ScanResult,
    prior: ScanResult | None,
    *,
    teams: set[str],
) -> list[ClearedTell]:
    if prior is None:
        return []
    current_keys = {tell_key(tell) for tell in current.tells if tell.team in teams}
    cleared: list[ClearedTell] = []
    for tell in prior.tells:
        if tell.team not in teams or not tell.surfaced:
            continue
        if tell_key(tell) in current_keys:
            continue
        cleared.append(
            ClearedTell(
                team=tell.team,
                cue_plain=cue_plain(tell.cue),
                situation_plain=situation_plain(tell.situation),
                predicted_call=predicted_call(tell),
                prior_n=tell.n,
                prior_shrunk_rate=tell.shrunk_rate,
                prior_q_value=tell.q_value,
            )
        )
    cleared.sort(key=lambda item: (item.team, item.cue_plain, item.situation_plain))
    return cleared
