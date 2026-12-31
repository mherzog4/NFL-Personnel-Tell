"""Export a scan result into chunked static JSON for the web explorer."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import polars as pl

from nfl_personnel_tell.brief.language import cue_plain, predicted_call, situation_plain
from nfl_personnel_tell.data.boundary import scan_repo_boundary
from nfl_personnel_tell.data.sources import FORBIDDEN_FIELD_MARKERS, FORBIDDEN_PATH_MARKERS
from nfl_personnel_tell.explorer.citations import enrich_tell_citations, play_index
from nfl_personnel_tell.explorer.league import annotate_tells, select_top_league_tells
from nfl_personnel_tell.explorer.schema import (
    SCHEMA_VERSION,
    AttributionBlock,
    CueType,
    ExplorerManifest,
    ExplorerTell,
    SituationFacets,
    SnapshotInfo,
    TeamChunk,
    TeamSummary,
    Unit,
)
from nfl_personnel_tell.explorer.teams import NFL_TEAMS, TEAM_NAMES
from nfl_personnel_tell.models import ScanResult, Tell

ET = ZoneInfo("America/New_York")
REPO_URL = "https://github.com/mherzog4/NFL-Personnel-Tell"
FDR_NOTE = (
    "Displayed q-values are the original Benjamini-Hochberg FDR values from the full "
    "scan family. Filtering the explorer never recomputes or restates FDR."
)
ATTRIBUTION_STATEMENT = (
    "Play-by-play, participation, FTN charting, players, weekly rosters, schedules, "
    "and snap counts from nflverse. FTN charting and 2023+ participation © FTN Data "
    "via nflverse, licensed CC-BY-SA 4.0. Participation 2016-2022 © NFL Next Gen Stats "
    "via nflverse. Snap counts © Pro Football Reference via nflverse. Derived tell "
    "tables modified by NFL-Personnel-Tell."
)
MODIFICATIONS = (
    "Derived tables were modified by NFL-Personnel-Tell: nflverse tables were joined "
    "on game_id + play_id, pre-snap personnel, formation, and motion features were "
    "built, hierarchical empirical-Bayes rates were estimated, Benjamini-Hochberg FDR "
    "was applied, and the resulting tell snapshot was exported."
)

SITUATION_FACETS: dict[str, SituationFacets] = {
    "early_down": SituationFacets(down="early"),
    "third_down": SituationFacets(down="third"),
    "third_short": SituationFacets(down="third", distance="short"),
    "third_medium": SituationFacets(down="third", distance="medium"),
    "third_long": SituationFacets(down="third", distance="long"),
    "red_zone": SituationFacets(field_zone="red_zone"),
    "goal_to_go": SituationFacets(field_zone="goal_to_go"),
    "neutral": SituationFacets(score_state="neutral"),
    "backed_up": SituationFacets(field_zone="backed_up"),
}


def generated_at_et(when: datetime | None = None) -> str:
    stamp = when or datetime.now(ET)
    stamp = stamp.replace(tzinfo=ET) if stamp.tzinfo is None else stamp.astimezone(ET)
    return stamp.strftime("%Y-%m-%d %H:%M ET")


def cue_type_for(dimension: str) -> CueType:
    mapping: dict[str, CueType] = {
        "personnel": "personnel_package",
        "player_on_off": "player_on_off",
        "formation": "formation",
        "motion": "motion",
        "interaction": "interaction",
    }
    return mapping.get(dimension, "personnel_package")


def unit_for(tell: Tell) -> Unit:
    return "defense" if tell.target == "blitz" else "offense"


def tell_id(tell: Tell) -> str:
    season = tell.season if tell.season is not None else "na"
    return f"{tell.team}|{season}|{tell.cue}|{tell.situation}|{tell.target}|{tell.direction}"


def attribution_block() -> AttributionBlock:
    return AttributionBlock(
        statement=ATTRIBUTION_STATEMENT,
        modifications=MODIFICATIONS,
        sources=[
            "nflverse (https://github.com/nflverse)",
            "FTN Data via nflverse",
            "NFL Next Gen Stats via nflverse",
            "Pro Football Reference via nflverse",
        ],
        licenses=[
            {
                "id": "CC-BY-4.0",
                "name": "Creative Commons Attribution 4.0",
                "url": "https://creativecommons.org/licenses/by/4.0/",
                "applies_to": "Most nflverse tables, including pbp, players, rosters, schedules, snap counts, and 2016-2022 participation",
            },
            {
                "id": "CC-BY-SA-4.0",
                "name": "Creative Commons Attribution-ShareAlike 4.0",
                "url": "https://creativecommons.org/licenses/by-sa/4.0/",
                "applies_to": "ftn_charting and 2023+ participation; public derived tell snapshots inherit ShareAlike",
            },
        ],
        repo_url=REPO_URL,
        derived_data_license="CC-BY-SA-4.0",
        software_license="MIT",
        data_boundary="This snapshot uses only public nflverse tables.",
    )


def _json_safe(value: object) -> object:
    if isinstance(value, float) and (value != value or value in {float("inf"), float("-inf")}):
        return None
    if isinstance(value, dict):
        return {str(key): _json_safe(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_json_safe(item) for item in value]
    return value


def _dump(path: Path, payload: dict[str, Any], *, compact: bool) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(
        _json_safe(payload),
        indent=None if compact else 2,
        separators=(",", ":") if compact else None,
        default=str,
        allow_nan=False,
    )
    path.write_text(text)
    return path.stat().st_size


def assert_payload_boundary(payload: object, *, label: str) -> None:
    blob = json.dumps(payload, default=str).lower()
    for marker in (*FORBIDDEN_FIELD_MARKERS, *FORBIDDEN_PATH_MARKERS):
        if marker in blob:
            raise ValueError(f"Data-boundary violation in {label}: found {marker!r}")


def explorer_tell(
    tell: Tell,
    plays: dict[tuple[str, int], dict[str, Any]],
    *,
    max_citations: int | None = None,
) -> ExplorerTell:
    citations = enrich_tell_citations(tell, plays, max_citations=max_citations)
    return ExplorerTell(
        id=tell_id(tell),
        team=tell.team,
        season=tell.season,
        unit=unit_for(tell),
        target=tell.target,
        dimension=tell.dimension,
        cue_type=cue_type_for(tell.dimension),
        cue=tell.cue,
        cue_plain=cue_plain(tell.cue),
        situation=tell.situation,
        situation_plain=situation_plain(tell.situation),
        facets=SITUATION_FACETS.get(tell.situation, SituationFacets()),
        direction=tell.direction,
        predicted_call=predicted_call(tell),
        n=tell.n,
        k=tell.k,
        n_games=tell.n_games,
        raw_rate=tell.raw_rate,
        shrunk_rate=tell.shrunk_rate,
        ci_low=tell.ci_low,
        ci_high=tell.ci_high,
        team_baseline=tell.team_baseline,
        league_baseline=tell.league_baseline,
        lift_vs_team=tell.lift_vs_team,
        league_cue_rate=tell.league_baseline,
        league_cue_lift=tell.shrunk_rate - tell.league_baseline,
        abs_league_cue_lift=abs(tell.shrunk_rate - tell.league_baseline),
        p_value=tell.p_value,
        q_value=tell.q_value,
        complement_n=tell.complement_n,
        complement_k=tell.complement_k,
        family_size=tell.family_size,
        testing_family=tell.testing_family,
        citation_count=len(tell.citations),
        citations=citations,
    )


def _data_through_week(result: ScanResult, features: pl.DataFrame | None) -> int | None:
    if result.coverage.weeks:
        return max(result.coverage.weeks)
    if features is not None and not features.is_empty() and "week" in features.columns:
        value = features["week"].max()
        return None if value is None else int(value)
    weeks: list[int] = []
    for tell in result.tells:
        for cite in tell.citations:
            if cite.week is not None:
                weeks.append(cite.week)
    return max(weeks) if weeks else None


def _season_of(result: ScanResult, features: pl.DataFrame | None) -> int | None:
    seasons = {tell.season for tell in result.tells if tell.season is not None}
    if len(seasons) == 1:
        return next(iter(seasons))
    if result.coverage.seasons and len(set(result.coverage.seasons)) == 1:
        return result.coverage.seasons[0]
    if features is not None and not features.is_empty() and "season" in features.columns:
        values = {int(v) for v in features["season"].drop_nulls().unique().to_list()}
        if len(values) == 1:
            return next(iter(values))
    return None


def export_explorer_snapshot(
    result: ScanResult,
    out_dir: Path | str,
    *,
    features: pl.DataFrame | None = None,
    snapshot_id: str | None = None,
    generated_at: datetime | None = None,
    max_citations: int | None = None,
    demo: bool = False,
    demo_note: str | None = None,
    source: str = "nflverse",
    partial: bool = False,
    data_mode: str = "complete",
) -> dict[str, Path]:
    """Write manifest.json and teams/{TEAM}.json for all 32 clubs."""

    out = Path(out_dir)
    teams_dir = out / "teams"
    teams_dir.mkdir(parents=True, exist_ok=True)

    stamp = generated_at_et(generated_at)
    season = _season_of(result, features)
    through = _data_through_week(result, features)
    snap_id = snapshot_id or (f"{season}-w{through}" if season and through else "snapshot")
    plays = play_index(features)
    attribution = attribution_block()

    surfaced = [tell for tell in result.tells if tell.surfaced]
    by_team: dict[str, list[Tell]] = {team: [] for team in NFL_TEAMS}
    for tell in surfaced:
        if tell.team in by_team:
            by_team[tell.team].append(tell)

    summaries: list[TeamSummary] = []
    written: dict[str, Path] = {}
    total_tells = 0
    league_pool: list[ExplorerTell] = []
    for team in NFL_TEAMS:
        tells = [explorer_tell(tell, plays, max_citations=max_citations) for tell in by_team[team]]
        tells = annotate_tells(tells, features)
        league_pool.extend(tells)
        chunk = TeamChunk(
            schema_version=SCHEMA_VERSION,
            snapshot_id=snap_id,
            team=team,
            name=TEAM_NAMES[team],
            tells=tells,
            attribution=ATTRIBUTION_STATEMENT,
        )
        payload = chunk.model_dump()
        assert_payload_boundary(payload, label=f"teams/{team}.json")
        path = teams_dir / f"{team}.json"
        size = _dump(path, payload, compact=True)
        written[team] = path
        total_tells += len(tells)
        summaries.append(
            TeamSummary(
                abbr=team,
                name=TEAM_NAMES[team],
                tell_count=len(tells),
                offense_tells=sum(1 for item in tells if item.unit == "offense"),
                defense_tells=sum(1 for item in tells if item.unit == "defense"),
                chunk=f"teams/{team}.json",
                bytes=size,
            )
        )

    snapshot = SnapshotInfo(
        id=snap_id,
        season=season,
        label=(
            f"{season} demo snapshot through week {through}"
            if demo and season and through
            else (
                f"{season} through week {through} (partial, participation pending)"
                if partial and season and through
                else (f"{season} through week {through}" if season and through else snap_id)
            )
        ),
        data_through_week=through,
        generated_at_et=stamp,
        family_size=result.family_size,
        testing_family=result.testing_family,
        tell_count=total_tells,
        source=source,
        partial=partial,
        data_mode=data_mode,
    )
    manifest = ExplorerManifest(
        schema_version=SCHEMA_VERSION,
        snapshot_id=snap_id,
        seasons=[season] if season is not None else [],
        snapshots=[snapshot],
        default_snapshot=snap_id,
        data_through_week=through,
        generated_at_et=stamp,
        family_size=result.family_size,
        testing_family=result.testing_family,
        fdr_note=FDR_NOTE,
        teams=summaries,
        attribution=attribution,
        coverage=result.coverage.model_dump(),
        config=result.config,
        demo=demo,
        demo_note=demo_note,
        partial=partial,
        data_mode=data_mode,
        top_league_tells=select_top_league_tells(league_pool),
    )
    manifest_payload = manifest.model_dump()
    assert_payload_boundary(manifest_payload, label="manifest.json")
    manifest_path = out / "manifest.json"
    _dump(manifest_path, manifest_payload, compact=False)
    written["manifest"] = manifest_path

    violations = scan_repo_boundary(out)
    if violations:
        raise ValueError("Data-boundary violations in explorer export: " + "; ".join(violations))
    return written


def attach_snapshot_catalog(
    root_dir: Path | str,
    archived: list[tuple[str, str]],
) -> Path:
    """Keep archived snapshots selectable from the root explorer manifest."""

    root = Path(root_dir)
    manifest_path = root / "manifest.json"
    payload = json.loads(manifest_path.read_text())
    snapshots = list(payload.get("snapshots") or [])
    seasons = list(payload.get("seasons") or [])
    known_ids = {item.get("id") for item in snapshots}
    for snapshot_id, rel_path in archived:
        archived_manifest = json.loads((root / rel_path / "manifest.json").read_text())
        info = {
            "id": archived_manifest.get("snapshot_id", snapshot_id),
            "season": (archived_manifest.get("seasons") or [None])[0],
            "label": (archived_manifest.get("snapshots") or [{}])[0].get(
                "label", archived_manifest.get("snapshot_id", snapshot_id)
            ),
            "data_through_week": archived_manifest.get("data_through_week"),
            "generated_at_et": archived_manifest.get("generated_at_et"),
            "family_size": archived_manifest.get("family_size", 0),
            "testing_family": archived_manifest.get("testing_family", ""),
            "tell_count": sum(
                team.get("tell_count", 0) for team in archived_manifest.get("teams", [])
            ),
            "source": "nflverse",
            "path": rel_path,
            "partial": bool(archived_manifest.get("partial")),
            "data_mode": archived_manifest.get("data_mode", "complete"),
        }
        if info["id"] not in known_ids:
            snapshots.append(info)
            known_ids.add(info["id"])
        season = info["season"]
        if season is not None and season not in seasons:
            seasons.append(season)
    payload["snapshots"] = snapshots
    payload["seasons"] = seasons
    assert_payload_boundary(payload, label="manifest.json")
    _dump(manifest_path, payload, compact=False)
    return manifest_path
