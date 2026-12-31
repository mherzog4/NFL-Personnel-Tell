"""Load card tells from scan JSON, explorer snapshots, features, or the offline fixture."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import polars as pl

from nfl_personnel_tell.brief.language import cue_plain, situation_plain
from nfl_personnel_tell.cards.fixture import build_offline_features
from nfl_personnel_tell.cards.models import CardCitation, CardTell
from nfl_personnel_tell.config import ScanConfig
from nfl_personnel_tell.explorer.citations import outcome_from_desc
from nfl_personnel_tell.explorer.export import tell_id
from nfl_personnel_tell.explorer.schema import ExplorerTell, TeamChunk
from nfl_personnel_tell.models import PlayCitation, ScanResult, Tell
from nfl_personnel_tell.scanner.scan import scan_features


class CardInputError(ValueError):
    """Raised when card input cannot be parsed."""


def _finite(value: Any) -> float | None:
    if value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if number != number or number in {float("inf"), float("-inf")}:
        return None
    return number


def _cite_from_play(
    cite: PlayCitation,
    *,
    kind: str = "support",
    target: str | None = None,
) -> CardCitation:
    outcome = outcome_from_desc(cite.desc, target=target) if target else None
    resolved = kind
    if kind not in {"support", "counterexample"}:
        resolved = "unknown"
    return CardCitation(
        game_id=cite.game_id,
        play_id=int(cite.play_id),
        week=cite.week,
        qtr=cite.qtr,
        clock=cite.clock,
        down=cite.down,
        ydstogo=cite.ydstogo,
        outcome=outcome,
        desc=cite.desc,
        kind=resolved,  # type: ignore[arg-type]
    )


def card_tell_from_scan(
    tell: Tell,
    *,
    data_through_week: int | None = None,
    source: str = "nflverse",
) -> CardTell:
    counter_keys = {(cite.game_id, cite.play_id) for cite in tell.counterexamples}
    citations = [
        _cite_from_play(
            cite,
            kind="counterexample" if (cite.game_id, cite.play_id) in counter_keys else "support",
            target=tell.target,
        )
        for cite in tell.citations
    ]
    counters = [
        _cite_from_play(cite, kind="counterexample", target=tell.target)
        for cite in tell.counterexamples
    ]
    weeks = sorted({cite.week for cite in tell.citations if cite.week is not None})
    return CardTell(
        id=tell_id(tell),
        team=tell.team,
        season=tell.season,
        target=tell.target,
        dimension=tell.dimension,
        cue=tell.cue,
        cue_plain=cue_plain(tell.cue),
        situation=tell.situation,
        situation_plain=situation_plain(tell.situation),
        direction=tell.direction,
        n=tell.n,
        k=tell.k,
        n_games=tell.n_games,
        raw_rate=tell.raw_rate,
        shrunk_rate=tell.shrunk_rate,
        ci_low=tell.ci_low,
        ci_high=tell.ci_high,
        team_baseline=_finite(tell.team_baseline),
        league_baseline=_finite(tell.league_baseline),
        lift_vs_team=_finite(tell.lift_vs_team),
        p_value=_finite(tell.p_value),
        q_value=tell.q_value,
        citations=citations,
        counterexamples=counters,
        surfaced=tell.surfaced,
        rejection_reasons=list(tell.rejection_reasons),
        weeks=weeks,
        data_through_week=data_through_week,
        source=source,
    )


def card_tell_from_explorer(
    tell: ExplorerTell,
    *,
    data_through_week: int | None = None,
    source: str = "nflverse",
) -> CardTell:
    citations = [
        CardCitation(
            game_id=cite.game_id,
            play_id=int(cite.play_id),
            week=cite.week,
            qtr=cite.qtr,
            clock=cite.clock,
            down=cite.down,
            ydstogo=cite.ydstogo,
            outcome=cite.outcome,
            desc=cite.desc,
            kind=cite.kind,
        )
        for cite in tell.citations
    ]
    counters = [cite for cite in citations if cite.kind == "counterexample"]
    weeks = sorted({cite.week for cite in citations if cite.week is not None})
    return CardTell(
        id=tell.id,
        team=tell.team,
        season=tell.season,
        target=tell.target,
        dimension=tell.dimension,
        cue=tell.cue,
        cue_plain=tell.cue_plain,
        situation=tell.situation,
        situation_plain=tell.situation_plain,
        direction=tell.direction,
        n=tell.n,
        k=tell.k,
        n_games=tell.n_games,
        raw_rate=tell.raw_rate,
        shrunk_rate=tell.shrunk_rate,
        ci_low=tell.ci_low,
        ci_high=tell.ci_high,
        team_baseline=_finite(tell.team_baseline),
        league_baseline=_finite(tell.league_baseline),
        lift_vs_team=_finite(tell.lift_vs_team),
        p_value=_finite(tell.p_value),
        q_value=tell.q_value,
        citations=citations,
        counterexamples=counters,
        surfaced=True,
        rejection_reasons=[],
        weeks=weeks,
        data_through_week=data_through_week,
        source=source,
    )


def _card_tell_from_mapping(payload: dict[str, Any]) -> CardTell:
    if "cue_plain" in payload and "id" in payload:
        explorer = ExplorerTell.model_validate(payload)
        return card_tell_from_explorer(explorer)
    tell = Tell.model_validate(payload)
    return card_tell_from_scan(tell)


def load_scan_json(path: Path) -> list[CardTell]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(payload, list):
        return [_card_tell_from_mapping(item) for item in payload]
    if isinstance(payload, dict) and "tells" in payload and "family_size" in payload:
        result = ScanResult.model_validate(payload)
        through = max(result.coverage.weeks) if result.coverage.weeks else None
        tells = [card_tell_from_scan(tell, data_through_week=through) for tell in result.tells]
        tells.extend(
            card_tell_from_scan(tell, data_through_week=through) for tell in result.rejected
        )
        return tells
    if isinstance(payload, dict) and "tells" in payload and "team" in payload:
        chunk = TeamChunk.model_validate(payload)
        return [card_tell_from_explorer(tell) for tell in chunk.tells]
    if isinstance(payload, dict) and {"n", "q_value", "cue"} <= payload.keys():
        return [_card_tell_from_mapping(payload)]
    raise CardInputError(f"Unrecognized scan JSON shape in {path}")


def load_explorer_snapshot(path: Path, *, team: str | None = None) -> list[CardTell]:
    if path.is_file():
        return load_scan_json(path)
    manifest_path = path / "manifest.json"
    through = None
    source = "nflverse"
    if manifest_path.is_file():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        through = manifest.get("data_through_week")
        snapshots = manifest.get("snapshots") or []
        snapshot_source = ""
        if snapshots and isinstance(snapshots[0], dict):
            snapshot_source = str(snapshots[0].get("source") or "")
        if manifest.get("demo") or snapshot_source == "fixture":
            source = "fixture"
    teams_dir = path / "teams" if (path / "teams").is_dir() else path
    if team:
        chunk_path = teams_dir / f"{team.upper()}.json"
        if not chunk_path.is_file():
            raise CardInputError(f"Explorer chunk not found: {chunk_path}")
        chunk = TeamChunk.model_validate(json.loads(chunk_path.read_text(encoding="utf-8")))
        return [
            card_tell_from_explorer(tell, data_through_week=through, source=source)
            for tell in chunk.tells
        ]
    tells: list[CardTell] = []
    for chunk_path in sorted(teams_dir.glob("*.json")):
        chunk = TeamChunk.model_validate(json.loads(chunk_path.read_text(encoding="utf-8")))
        tells.extend(
            card_tell_from_explorer(tell, data_through_week=through, source=source)
            for tell in chunk.tells
        )
    if not tells:
        raise CardInputError(f"No explorer tells found under {path}")
    return tells


def load_from_features(
    path: Path,
    *,
    team: str | None,
    season: int | None,
    weeks: tuple[int, int] | None,
    config: ScanConfig,
) -> list[CardTell]:
    features = pl.read_parquet(path)
    if season is not None and "season" in features.columns:
        features = features.filter(pl.col("season") == season)
    if weeks is not None and "week" in features.columns:
        features = features.filter(pl.col("week").is_between(weeks[0], weeks[1]))
    teams = [team.upper()] if team else None
    result = scan_features(features, teams=teams, season=season, config=config)
    through = (
        int(features["week"].max()) if features.height and "week" in features.columns else None
    )
    tells = [card_tell_from_scan(tell, data_through_week=through) for tell in result.tells]
    tells.extend(card_tell_from_scan(tell, data_through_week=through) for tell in result.rejected)
    return tells


def load_offline_fixture(
    *,
    team: str | None,
    config: ScanConfig,
) -> list[CardTell]:
    features = build_offline_features()
    teams = [team.upper()] if team else ["NE"]
    result = scan_features(features, teams=teams, season=2025, config=config)
    through = int(features["week"].max())
    tells = [
        card_tell_from_scan(tell, data_through_week=through, source="fixture")
        for tell in result.tells
    ]
    tells.extend(
        card_tell_from_scan(tell, data_through_week=through, source="fixture")
        for tell in result.rejected
    )
    return tells
