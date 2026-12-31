"""Weekly refresh orchestration: ingest, scan, brief, validate, promote."""

from __future__ import annotations

import csv
import json
import shutil
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import polars as pl

from nfl_personnel_tell.brief.export import CITATION_FIELDS, _citation_rows, export_brief
from nfl_personnel_tell.brief.generate import generate_brief
from nfl_personnel_tell.brief.render_html import render_html
from nfl_personnel_tell.brief.render_md import render_markdown
from nfl_personnel_tell.config import DEFAULT_CACHE_DIR, ScanConfig
from nfl_personnel_tell.data.join import join_play_tables
from nfl_personnel_tell.data.loader import Fetcher
from nfl_personnel_tell.explorer.export import export_explorer_snapshot
from nfl_personnel_tell.features.builder import build_feature_table
from nfl_personnel_tell.models import CoverageReport, ScanResult
from nfl_personnel_tell.refresh.checksum import combined_checksum
from nfl_personnel_tell.refresh.clock import format_et, now_et, stamp_et
from nfl_personnel_tell.refresh.coverage import decide_coverage
from nfl_personnel_tell.refresh.ingest import ingest_seasons
from nfl_personnel_tell.refresh.manifest import (
    RefreshManifest,
    dataset_manifest,
    input_checksum,
    load_manifest,
    manifests_match,
    snapshot_id_for,
    write_manifest,
)
from nfl_personnel_tell.refresh.promote import prepare_staging, preserve_current, promote_snapshot
from nfl_personnel_tell.refresh.schedule import SeasonCalendar, build_calendar, current_nfl_season
from nfl_personnel_tell.refresh.summary import RunSummary, write_summary
from nfl_personnel_tell.refresh.validate import ValidationError, validate_staging
from nfl_personnel_tell.scanner.export import export_scan
from nfl_personnel_tell.scanner.scan import NFL_TEAMS, scan_features

PARTIAL_NOTE = (
    "PARTIAL SNAPSHOT: participation is delayed. FTN-only features were used. "
    "Personnel and participation values were not imputed."
)

StageHook = Callable[[Path], None]


@dataclass
class RefreshRequest:
    season: int | None = None
    week: int | None = None
    allow_partial: bool = False
    dry_run: bool = False
    offline: bool = False
    force: bool = False
    cache_dir: Path | str = DEFAULT_CACHE_DIR
    snapshot_dir: Path | str = "snapshots"
    repo_root: Path | str = "."
    history_seasons: list[int] = field(default_factory=list)
    fetchers: dict[str, Fetcher] | None = None
    config: ScanConfig = field(default_factory=ScanConfig)
    write_pdf: bool = True
    now: datetime | None = None
    stage_hook: StageHook | None = None


@dataclass
class RefreshResult:
    status: str
    exit_code: int
    summary: RunSummary
    snapshot_id: str | None = None
    promoted: bool = False
    staging_dir: Path | None = None


def _json_safe(value: object) -> object:
    if isinstance(value, float) and (value != value or value in {float("inf"), float("-inf")}):
        return None
    if isinstance(value, dict):
        return {str(key): _json_safe(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_json_safe(item) for item in value]
    return value


def _write_briefs_without_pdf(brief, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = brief.stem
    (out_dir / f"{stem}.md").write_text(render_markdown(brief), encoding="utf-8")
    (out_dir / f"{stem}.html").write_text(render_html(brief), encoding="utf-8")
    csv_path = out_dir / f"{stem}_citations.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=CITATION_FIELDS)
        writer.writeheader()
        for row in _citation_rows(brief):
            writer.writerow(row)


def _options_checksum(config: ScanConfig, write_pdf: bool) -> str:
    payload = {"scan_config": config.model_dump(), "write_pdf": write_pdf}
    return combined_checksum({"options": json.dumps(payload, sort_keys=True, default=str)})


def _prior_scan(
    snapshot_root: Path,
    *,
    season: int,
    upcoming_week: int | None,
) -> ScanResult | None:
    versions = snapshot_root / "versions"
    if not versions.exists() or upcoming_week is None:
        return None
    best_week: int | None = None
    best_path: Path | None = None
    for manifest_path in versions.glob("*/refresh_manifest.json"):
        manifest = load_manifest(manifest_path)
        if manifest is None or manifest.season != season or manifest.upcoming_week is None:
            continue
        if manifest.upcoming_week >= upcoming_week:
            continue
        scan_path = manifest_path.parent / "scan" / "tells.json"
        if not scan_path.exists():
            continue
        if best_week is None or manifest.upcoming_week > best_week:
            best_week = manifest.upcoming_week
            best_path = scan_path
    if best_path is None:
        return None
    return ScanResult.model_validate(json.loads(best_path.read_text()))


def _coverage_report(
    *,
    season: int,
    calendar: SeasonCalendar,
    join_cov,
    bundle: dict[str, pl.DataFrame],
    partial: bool,
    extra_notes: list[str],
) -> CoverageReport:
    weeks = list(range(1, calendar.data_through_week + 1)) if calendar.data_through_week else []
    notes = list(calendar.notes) + extra_notes
    if partial:
        notes.append(PARTIAL_NOTE)
    coverage = CoverageReport(
        seasons=[season],
        weeks=weeks,
        pbp_plays=join_cov.pbp_plays,
        joined_participation=join_cov.joined_participation,
        joined_ftn=join_cov.joined_ftn,
        missing_participation_seasons=[season]
        if bundle["participation"].is_empty() or partial
        else [],
        missing_ftn_seasons=[season] if bundle["ftn_charting"].is_empty() else [],
        notes=notes,
    )
    if bundle["ftn_charting"].is_empty():
        coverage.skipped_targets = ["screen", "play_action", "rpo", "blitz"]
    return coverage


def _filter_through(frame: pl.DataFrame, season: int, through: int | None) -> pl.DataFrame:
    if frame.is_empty():
        return frame
    out = frame
    if "season" in out.columns:
        out = out.filter(pl.col("season") == season)
    if through is not None and "week" in out.columns:
        out = out.filter(pl.col("week") <= through)
    return out


def _build_refresh_manifest(
    *,
    season: int,
    calendar: SeasonCalendar,
    ingest_coverage,
    data_mode: str,
    generated_at_et: str,
    brief_count: int,
    notes: list[str],
    config: ScanConfig,
    write_pdf: bool,
) -> RefreshManifest:
    checksum = input_checksum(ingest_coverage)
    options = _options_checksum(config, write_pdf)
    snapshot_id = snapshot_id_for(
        season=season,
        data_through_week=calendar.data_through_week,
        checksum=checksum,
        data_mode=data_mode,
        upcoming_week=calendar.upcoming_week,
        options_checksum=options,
    )
    return RefreshManifest(
        snapshot_id=snapshot_id,
        season=season,
        data_through_week=calendar.data_through_week,
        upcoming_week=calendar.upcoming_week,
        completed_game_ids=calendar.completed_game_ids,
        completed_game_count=len(calendar.completed_game_ids),
        input_checksum=checksum,
        datasets={name: dataset_manifest(item) for name, item in ingest_coverage.items()},
        data_mode=data_mode,
        partial=data_mode == "partial_ftn_only",
        brief_count=brief_count,
        generated_at_et=generated_at_et,
        notes=notes,
        scan_config=config.model_dump(),
        write_pdf=write_pdf,
    )


def _summary_coverage(ingest_coverage) -> dict[str, dict]:
    return {
        name: {
            "rows": item.rows,
            "weeks": item.weeks,
            "max_week": item.max_week,
            "available": item.available,
            "checksum": item.checksum,
            "error": item.error,
        }
        for name, item in ingest_coverage.items()
    }


def run_refresh(request: RefreshRequest) -> RefreshResult:
    started = now_et(request.now)
    ingestion_time = format_et(started)
    season = request.season or current_nfl_season(started)
    snapshot_root = Path(request.snapshot_dir)
    repo_root = Path(request.repo_root)
    runs_dir = snapshot_root / "runs"
    snapshot_root.mkdir(parents=True, exist_ok=True)

    ingest = ingest_seasons(
        season=season,
        history_seasons=request.history_seasons,
        cache_dir=request.cache_dir,
        offline=request.offline,
        fetchers=request.fetchers,
    )
    warnings = list(ingest.warnings)
    errors = list(ingest.errors)

    def finish(
        status: str,
        *,
        exit_code: int,
        calendar: SeasonCalendar | None = None,
        snapshot_id: str | None = None,
        brief_count: int = 0,
        data_mode: str = "complete",
        promoted: bool = False,
        idempotent: bool = False,
        extra_warnings: list[str] | None = None,
        extra_errors: list[str] | None = None,
        staging: Path | None = None,
        notes: list[str] | None = None,
    ) -> RefreshResult:
        summary = RunSummary(
            status=status,
            season=season,
            ingestion_time_et=ingestion_time,
            finished_at_et=format_et(request.now),
            latest_completed_week=None if calendar is None else calendar.latest_completed_week,
            upcoming_week=None if calendar is None else calendar.upcoming_week,
            latest_processed_games=[] if calendar is None else calendar.completed_game_ids,
            coverage=_summary_coverage(ingest.coverage),
            brief_count=brief_count,
            snapshot_id=snapshot_id,
            data_mode=data_mode,
            partial=data_mode == "partial_ftn_only",
            dry_run=request.dry_run,
            promoted=promoted,
            warnings=warnings + (extra_warnings or []),
            errors=errors + (extra_errors or []),
            notes=(calendar.notes if calendar else []) + (notes or []),
            idempotent_noop=idempotent,
        )
        write_summary(summary, runs_dir, snapshot_root)
        if staging is not None:
            write_summary(summary, staging)
        return RefreshResult(
            status=status,
            exit_code=exit_code,
            summary=summary,
            snapshot_id=snapshot_id,
            promoted=promoted,
            staging_dir=staging,
        )

    if errors:
        return finish("failed", exit_code=1, extra_errors=errors)

    calendar = build_calendar(
        ingest.bundle.get("schedules", pl.DataFrame()),
        season=season,
        upcoming_week=request.week,
    )
    decision = decide_coverage(
        ingest.coverage,
        latest_completed_week=calendar.latest_completed_week,
        completed_game_ids=calendar.completed_game_ids,
        allow_partial=request.allow_partial,
    )
    warnings.extend(decision.warnings)
    warnings.extend(decision.wait_reasons)

    if decision.waiting:
        current = preserve_current(snapshot_root)
        previous_id = None
        if current is not None:
            previous = load_manifest(current / "refresh_manifest.json")
            previous_id = None if previous is None else previous.snapshot_id
        return finish(
            "waiting",
            exit_code=0,
            calendar=calendar,
            snapshot_id=previous_id,
            data_mode="waiting",
            extra_warnings=decision.wait_reasons,
            notes=[
                "Previous successful snapshot preserved while waiting for delayed nflverse data."
            ],
        )

    data_mode = decision.data_mode
    draft_manifest = _build_refresh_manifest(
        season=season,
        calendar=calendar,
        ingest_coverage=ingest.coverage,
        data_mode=data_mode,
        generated_at_et=ingestion_time,
        brief_count=0,
        notes=calendar.notes + decision.warnings,
        config=request.config,
        write_pdf=request.write_pdf,
    )
    previous = load_manifest(snapshot_root / "current" / "refresh_manifest.json")
    current_path = snapshot_root / "current"
    current_exists = current_path.exists() or current_path.is_symlink()
    if not request.force and current_exists and manifests_match(previous, draft_manifest):
        return finish(
            "noop",
            exit_code=0,
            calendar=calendar,
            snapshot_id=previous.snapshot_id if previous else draft_manifest.snapshot_id,
            brief_count=previous.brief_count if previous else 0,
            data_mode=previous.data_mode if previous else data_mode,
            idempotent=True,
            notes=["Inputs unchanged; skipped recomputation and snapshot publication."],
        )

    run_id = stamp_et(started)
    staging = prepare_staging(snapshot_root / "staging", run_id)
    try:
        pbp = _filter_through(
            ingest.bundle.get("pbp", pl.DataFrame()), season, calendar.data_through_week
        )
        participation = ingest.bundle.get("participation", pl.DataFrame())
        ftn = ingest.bundle.get("ftn_charting", pl.DataFrame())
        if (
            decision.partial_ftn_only
            and not participation.is_empty()
            and calendar.data_through_week
        ):
            # Keep earlier participation weeks; never fabricate the delayed week.
            participation = _filter_through(participation, season, calendar.data_through_week)
        else:
            participation = _filter_through(participation, season, calendar.data_through_week)
        ftn = _filter_through(ftn, season, calendar.data_through_week)

        if pbp.is_empty():
            features = pl.DataFrame()
            join_cov = join_play_tables(pl.DataFrame({"game_id": [], "play_id": []}))[1]
            coverage = CoverageReport(seasons=[season], notes=calendar.notes)
            scan = ScanResult(tells=[], coverage=coverage, config=request.config.model_dump())
        else:
            joined, join_cov = join_play_tables(pbp, participation, ftn)
            features = build_feature_table(
                joined, rosters_weekly=ingest.bundle.get("rosters_weekly")
            )
            coverage = _coverage_report(
                season=season,
                calendar=calendar,
                join_cov=join_cov,
                bundle={"participation": participation, "ftn_charting": ftn},
                partial=decision.partial_ftn_only,
                extra_notes=decision.warnings,
            )
            scan = scan_features(
                features,
                teams=list(NFL_TEAMS),
                season=season,
                config=request.config,
                coverage=coverage,
            )

        features.write_parquet(staging / "features.parquet")
        export_scan(scan, staging / "scan", formats=["json", "csv", "md"])
        (staging / "scan" / "tells.json").write_text(
            json.dumps(_json_safe(scan.model_dump()), indent=2, default=str, allow_nan=False)
        )

        prior = _prior_scan(
            snapshot_root,
            season=season,
            upcoming_week=calendar.upcoming_week,
        )
        briefs_dir = staging / "briefs"
        brief_count = 0
        seen_teams: set[str] = set()
        for game in calendar.upcoming_games:
            for team, opponent in (
                (game.home_team, game.away_team),
                (game.away_team, game.home_team),
            ):
                if team in seen_teams or team not in NFL_TEAMS or opponent not in NFL_TEAMS:
                    continue
                brief = generate_brief(
                    scan,
                    team=team,
                    opponent=opponent,
                    season=season,
                    week=game.week,
                    data_through_week=calendar.data_through_week,
                    prior=prior,
                    rosters=ingest.bundle.get("rosters_weekly"),
                    generated_at=started,
                )
                if decision.partial_ftn_only and PARTIAL_NOTE not in brief.coverage_warnings:
                    brief.coverage_warnings.insert(0, PARTIAL_NOTE)
                out_dir = briefs_dir / f"{team}_vs_{opponent}"
                if request.write_pdf:
                    export_brief(brief, out_dir)
                else:
                    _write_briefs_without_pdf(brief, out_dir)
                brief_count += 1
                seen_teams.add(team)

        snapshot_id = draft_manifest.snapshot_id
        export_explorer_snapshot(
            scan,
            staging / "explorer",
            features=features if not features.is_empty() else None,
            snapshot_id=snapshot_id,
            generated_at=started,
            demo=False,
            source="nflverse",
            partial=decision.partial_ftn_only,
            data_mode=data_mode,
        )

        manifest = _build_refresh_manifest(
            season=season,
            calendar=calendar,
            ingest_coverage=ingest.coverage,
            data_mode=data_mode,
            generated_at_et=ingestion_time,
            brief_count=brief_count,
            notes=calendar.notes + decision.warnings,
            config=request.config,
            write_pdf=request.write_pdf,
        )
        write_manifest(staging / "refresh_manifest.json", manifest)
        if request.stage_hook is not None:
            request.stage_hook(staging)

        validate_staging(
            staging,
            manifest=manifest,
            scan=scan,
            repo_root=repo_root,
            partial=decision.partial_ftn_only,
        )
    except (ValidationError, ValueError, OSError, RuntimeError) as exc:
        current = preserve_current(snapshot_root)
        failed_dir = snapshot_root / "failed" / run_id
        if staging.exists():
            if failed_dir.exists():
                shutil.rmtree(failed_dir)
            shutil.copytree(staging, failed_dir)
        return finish(
            "failed",
            exit_code=1,
            calendar=calendar,
            snapshot_id=None
            if current is None or not (current / "refresh_manifest.json").exists()
            else load_manifest(current / "refresh_manifest.json").snapshot_id,
            data_mode=data_mode,
            extra_errors=[str(exc)],
            staging=failed_dir if failed_dir.exists() else staging,
            notes=["Validation or publication failed; previous successful snapshot preserved."],
        )

    if request.dry_run:
        return finish(
            "dry_run",
            exit_code=0,
            calendar=calendar,
            snapshot_id=manifest.snapshot_id,
            brief_count=brief_count,
            data_mode=data_mode,
            staging=staging,
            notes=["Dry run: staged outputs were validated and not promoted."],
        )

    promote_snapshot(staging, snapshot_root=snapshot_root, snapshot_id=manifest.snapshot_id)
    return finish(
        "promoted",
        exit_code=0,
        calendar=calendar,
        snapshot_id=manifest.snapshot_id,
        brief_count=brief_count,
        data_mode=data_mode,
        promoted=True,
        staging=staging,
    )
