"""Command-line interface for loading data and scanning tells."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import polars as pl

from nfl_personnel_tell.benchmark.audit import run_league_audit
from nfl_personnel_tell.benchmark.hollins import resolve_hollins_gsis_id, run_hollins_benchmark
from nfl_personnel_tell.benchmark.report import render_benchmark_report
from nfl_personnel_tell.brief.matchup import MatchupError, resolve_opponent
from nfl_personnel_tell.cards.credit import MixedSourceCreditError, load_private_note
from nfl_personnel_tell.cards.export import generate_cards
from nfl_personnel_tell.cards.load import (
    CardInputError,
    load_explorer_snapshot,
    load_from_features,
    load_offline_fixture,
    load_scan_json,
)
from nfl_personnel_tell.cards.select import CardRefused, CardSelectionError, select_tell
from nfl_personnel_tell.config import DEFAULT_CACHE_DIR, ScanConfig
from nfl_personnel_tell.data.boundary import scan_repo_boundary
from nfl_personnel_tell.data.cache import CacheMissError
from nfl_personnel_tell.data.loader import NflverseLoader, load_season_bundle
from nfl_personnel_tell.explorer.demo import build_demo_features
from nfl_personnel_tell.explorer.export import attach_snapshot_catalog, export_explorer_snapshot
from nfl_personnel_tell.features.builder import build_feature_table
from nfl_personnel_tell.models import ScanResult
from nfl_personnel_tell.refresh.pipeline import RefreshRequest, run_refresh
from nfl_personnel_tell.scanner.export import export_scan
from nfl_personnel_tell.scanner.scan import NFL_TEAMS, scan_features, scan_season


def _parse_weeks(value: str | None) -> tuple[int, int] | None:
    if not value:
        return None
    if "-" in value:
        start, end = value.split("-", 1)
        return int(start), int(end)
    week = int(value)
    return week, week


def _parse_seasons(value: str) -> list[int]:
    if "-" in value:
        start, end = value.split("-", 1)
        return list(range(int(start), int(end) + 1))
    return [int(part) for part in value.split(",") if part]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="nfl-personnel-tell",
        description="Detect NFL personnel, formation, and motion tells from nflverse data.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    load = sub.add_parser("load", help="Download and cache nflverse tables")
    load.add_argument("--season", required=True, help="Season or range, e.g. 2024 or 2023-2024")
    load.add_argument("--weeks", help="Week or range, e.g. 1-18")
    load.add_argument("--cache-dir", default=str(DEFAULT_CACHE_DIR))
    load.add_argument("--refresh", action="store_true")
    load.add_argument("--offline", action="store_true")

    scan = sub.add_parser("scan", help="Scan one team or all teams for tells")
    scan.add_argument("--season", help="Season or range, e.g. 2024")
    scan.add_argument("--weeks", help="Week or range, e.g. 1-18")
    scan.add_argument("--team", help="Team abbreviation, e.g. NE")
    scan.add_argument("--all-teams", action="store_true")
    scan.add_argument(
        "--from-features", help="Scan a local feature parquet instead of loading nflverse"
    )
    scan.add_argument("--cache-dir", default=str(DEFAULT_CACHE_DIR))
    scan.add_argument("--out-dir", default="out")
    scan.add_argument("--formats", nargs="+", default=["json", "csv", "md"])
    scan.add_argument("--offline", action="store_true")
    scan.add_argument("--refresh", action="store_true")
    scan.add_argument("--min-n", type=int, default=20)
    scan.add_argument("--min-games", type=int, default=3)
    scan.add_argument("--q-threshold", type=float, default=0.05)
    scan.add_argument("--min-lift", type=float, default=0.10)
    scan.add_argument("--write-features", action="store_true")

    check = sub.add_parser("check-boundary", help="Scan the repo for non-nflverse data artifacts")
    check.add_argument("--root", default=".")

    bench = sub.add_parser(
        "benchmark",
        help="Reproduce the Mack Hollins benchmark and run the 32-team audit",
    )
    bench_sub = bench.add_subparsers(dest="benchmark_command", required=True)
    hollins = bench_sub.add_parser(
        "hollins",
        help="Reproduce the 2025 Mack Hollins early-down 11-personnel pass tell",
    )
    hollins.add_argument("--season", type=int, default=2025)
    hollins.add_argument("--cache-dir", default=str(DEFAULT_CACHE_DIR))
    hollins.add_argument("--offline", action="store_true")
    hollins.add_argument("--refresh", action="store_true")
    hollins.add_argument(
        "--from-features",
        help="Use a local feature parquet instead of loading nflverse",
    )
    hollins.add_argument("--out", default="reports/hollins_benchmark.md")
    hollins.add_argument("--json-out", help="Optional JSON sidecar path")
    hollins.add_argument("--permutations", type=int, default=8)
    hollins.add_argument("--planted", type=int, default=4)
    hollins.add_argument("--seed", type=int, default=20251231)
    hollins.add_argument("--skip-audit", action="store_true")
    hollins.add_argument("--min-n", type=int, default=20)
    hollins.add_argument("--min-games", type=int, default=3)
    hollins.add_argument("--q-threshold", type=float, default=0.05)
    hollins.add_argument("--min-lift", type=float, default=0.10)

    brief = sub.add_parser(
        "brief",
        help="Generate a 1-page weekly self-scout and opponent-tell brief",
    )
    brief.add_argument("--team", required=True, help="Team abbreviation, e.g. NE")
    brief.add_argument(
        "--opponent", help="Opponent abbreviation; resolved from schedules if omitted"
    )
    brief.add_argument("--season", type=int, required=True)
    brief.add_argument("--week", type=int, required=True, help="Upcoming matchup week")
    brief.add_argument(
        "--data-through",
        type=int,
        help="Last completed week to include (default: week-1)",
    )
    brief.add_argument("--weeks", help="Explicit scan window, e.g. 1-7; overrides --data-through")
    brief.add_argument("--from-features", help="Local feature parquet; skips nflverse play tables")
    brief.add_argument("--cache-dir", default=str(DEFAULT_CACHE_DIR))
    brief.add_argument("--out-dir", default="briefs")
    brief.add_argument("--out", help="Alias for --out-dir")
    brief.add_argument("--offline", action="store_true")
    brief.add_argument("--refresh", action="store_true")
    brief.add_argument("--prior-scan", help="Prior ScanResult JSON for week-over-week deltas")
    brief.add_argument(
        "--prior-week",
        type=int,
        help="Previous matchup week; rescans data through prior-week-1 when --prior-scan is omitted",
    )
    brief.add_argument("--min-n", type=int, default=20)
    brief.add_argument("--min-games", type=int, default=3)
    brief.add_argument("--q-threshold", type=float, default=0.05)
    brief.add_argument("--min-lift", type=float, default=0.10)
    brief.add_argument("--tells-per-section", type=int, default=3)

    explorer = sub.add_parser(
        "explorer-export",
        help="Export a chunked static JSON snapshot for the public web explorer",
    )
    explorer.add_argument("--season", help="Season or range, e.g. 2025")
    explorer.add_argument("--weeks", help="Week or range, e.g. 1-18")
    explorer.add_argument(
        "--from-scan",
        help="Existing ScanResult JSON from nfl-tell scan; skips a new scan",
    )
    explorer.add_argument(
        "--from-features",
        help="Local feature parquet used to scan and to enrich play citations",
    )
    explorer.add_argument("--cache-dir", default=str(DEFAULT_CACHE_DIR))
    explorer.add_argument("--out-dir", default="web/public/data")
    explorer.add_argument("--snapshot-id", help="Snapshot id written into the manifest")
    explorer.add_argument("--offline", action="store_true")
    explorer.add_argument("--refresh", action="store_true")
    explorer.add_argument("--min-n", type=int, default=20)
    explorer.add_argument("--min-games", type=int, default=3)
    explorer.add_argument("--q-threshold", type=float, default=0.05)
    explorer.add_argument("--min-lift", type=float, default=0.10)
    explorer.add_argument(
        "--max-citations",
        type=int,
        help="Optional cap on citations stored per tell; omit to keep every play",
    )
    explorer.add_argument(
        "--demo",
        action="store_true",
        help="Scan the built-in 32-team fixture, including the Mack Hollins Patriots tell",
    )
    explorer.add_argument(
        "--partial",
        action="store_true",
        help="Label the snapshot partial when participation is pending",
    )
    explorer.add_argument(
        "--data-mode",
        default="",
        help="Snapshot data mode, e.g. partial_ftn_only or complete",
    )
    explorer.add_argument(
        "--archive-snapshot",
        action="append",
        default=[],
        help="Archived snapshot as id=relative/path, kept selectable on the root manifest",
    )

    card = sub.add_parser(
        "card",
        help="Render a publication-grade X/Twitter card for one validated tell",
    )
    card.add_argument("--from-scan", help="ScanResult JSON, tell list, or explorer team chunk")
    card.add_argument(
        "--from-explorer",
        help="Explorer snapshot directory or team chunk JSON",
    )
    card.add_argument("--from-features", help="Local feature parquet; scans then cards a tell")
    card.add_argument("--offline", action="store_true", help="Use the built-in Hollins fixture")
    card.add_argument("--season", type=int, help="Season filter for --from-features")
    card.add_argument("--weeks", help="Week window for --from-features, e.g. 1-18")
    card.add_argument("--team", help="Team abbreviation, e.g. NE")
    card.add_argument(
        "--tell",
        help="Tell id, cue substring, or surfaced-tell index (default: strongest validated tell)",
    )
    card.add_argument(
        "--format",
        choices=["square", "portrait", "both"],
        default="both",
        help="square=1200x1200, portrait=1200x1500, or both",
    )
    card.add_argument("--svg", action="store_true", help="Also write SVG alongside each PNG")
    card.add_argument("--out-dir", default="cards")
    card.add_argument("--q-threshold", type=float, default=0.05)
    card.add_argument("--min-n", type=int, default=20)
    card.add_argument("--min-games", type=int, default=3)
    card.add_argument("--min-lift", type=float, default=0.10)
    card.add_argument(
        "--private-note",
        help=(
            "Local-only mixed-source note. Requires the exact credit "
            "'per @FantasyPtsData'. Never publishes."
        ),
    )
    card.add_argument(
        "--list",
        action="store_true",
        help="List cardable tells for the selected input and exit",
    )

    refresh = sub.add_parser(
        "refresh",
        help="Weekly in-season nflverse refresh, 32-team scan, briefs, and snapshot promotion",
    )
    refresh.add_argument("--season", type=int, help="NFL season year (default: current season)")
    refresh.add_argument(
        "--week",
        type=int,
        help="Upcoming slate week to brief; inferred from schedules when omitted",
    )
    refresh.add_argument(
        "--allow-partial",
        action="store_true",
        help="If participation lags, publish an FTN-only snapshot labeled partial",
    )
    refresh.add_argument(
        "--dry-run",
        action="store_true",
        help="Ingest, scan, validate, and stage outputs without promoting a snapshot",
    )
    refresh.add_argument("--offline", action="store_true", help="Use the local nflverse cache only")
    refresh.add_argument(
        "--force",
        action="store_true",
        help="Recompute even when the input manifest is unchanged",
    )
    refresh.add_argument("--cache-dir", default=str(DEFAULT_CACHE_DIR))
    refresh.add_argument("--snapshot-dir", default="snapshots")
    refresh.add_argument("--root", default=".", help="Repository root for the data-boundary check")
    refresh.add_argument(
        "--history-seasons",
        help="Optional prior seasons to reuse from cache, e.g. 2023-2024",
    )
    refresh.add_argument("--min-n", type=int, default=20)
    refresh.add_argument("--min-games", type=int, default=3)
    refresh.add_argument("--q-threshold", type=float, default=0.05)
    refresh.add_argument("--min-lift", type=float, default=0.10)
    refresh.add_argument(
        "--skip-pdf",
        action="store_true",
        help="Write Markdown/HTML/CSV briefs without PDF rendering",
    )
    return parser


def _cmd_load(args: argparse.Namespace) -> int:
    seasons = _parse_seasons(args.season)
    weeks = _parse_weeks(args.weeks)
    loader = NflverseLoader(args.cache_dir, offline=args.offline, refresh=args.refresh)
    bundle = loader.load_bundle(seasons, weeks=weeks)
    for name, frame in bundle.items():
        print(f"{name}: {frame.height} rows")
    return 0


def _cmd_scan(args: argparse.Namespace) -> int:
    if not args.team and not args.all_teams and not args.from_features:
        print("Provide --team, --all-teams, or --from-features", file=sys.stderr)
        return 2
    config = ScanConfig(
        min_n=args.min_n,
        min_games=args.min_games,
        q_threshold=args.q_threshold,
        min_lift=args.min_lift,
    )
    if args.all_teams:
        teams = list(NFL_TEAMS)
    elif args.team:
        teams = [args.team.upper()]
    else:
        teams = None

    if args.from_features:
        features = pl.read_parquet(args.from_features)
        if args.season and "season" in features.columns:
            seasons = _parse_seasons(args.season)
            features = features.filter(pl.col("season").is_in(seasons))
        if args.weeks and "week" in features.columns:
            weeks = _parse_weeks(args.weeks)
            if weeks:
                features = features.filter(pl.col("week").is_between(weeks[0], weeks[1]))
        season = None
        if args.season:
            parsed = _parse_seasons(args.season)
            season = parsed[0] if len(set(parsed)) == 1 else None
        result = scan_features(features, teams=teams, season=season, config=config)
    else:
        if not args.season:
            print("--season is required unless --from-features is set", file=sys.stderr)
            return 2
        seasons = _parse_seasons(args.season)
        weeks = _parse_weeks(args.weeks)
        result, features = scan_season(
            seasons=seasons if len(seasons) > 1 else seasons[0],
            weeks=weeks,
            teams=teams,
            cache_dir=args.cache_dir,
            offline=args.offline,
            refresh=args.refresh,
            config=config,
        )
        if args.write_features:
            out = Path(args.out_dir)
            out.mkdir(parents=True, exist_ok=True)
            features.write_parquet(out / "features.parquet")

    written = export_scan(result, args.out_dir, formats=args.formats)
    print(f"Surfaced {len(result.tells)} tells from {result.family_size} hypotheses")
    for kind, path in written.items():
        print(f"{kind}: {path}")
    return 0


def _cmd_check(args: argparse.Namespace) -> int:
    violations = scan_repo_boundary(Path(args.root))
    if violations:
        print("Data-boundary violations:")
        for item in violations:
            print(f"  - {item}")
        return 1
    print("Data boundary clean: nflverse-only paths")
    return 0


def _json_safe(value: object) -> object:
    if isinstance(value, float) and (value != value or value in {float("inf"), float("-inf")}):
        return None
    if isinstance(value, dict):
        return {str(key): _json_safe(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_json_safe(item) for item in value]
    return value


def _cmd_benchmark_hollins(args: argparse.Namespace) -> int:
    config = ScanConfig(
        min_n=args.min_n,
        min_games=args.min_games,
        q_threshold=args.q_threshold,
        min_lift=args.min_lift,
    )
    joined = None
    rosters = None
    players = None
    if args.from_features:
        features = pl.read_parquet(args.from_features)
        if "season" in features.columns:
            features = features.filter(pl.col("season") == args.season)
        player_id = None
        if "offense_names" in features.columns and "offense_player_ids" in features.columns:
            for row in features.iter_rows(named=True):
                names = row.get("offense_names") or []
                ids = row.get("offense_player_ids") or []
                for idx, name in enumerate(names):
                    if str(name).strip().lower() == "mack hollins" and idx < len(ids):
                        player_id = str(ids[idx])
                        break
                if player_id:
                    break
        if not player_id:
            print("Could not resolve Mack Hollins from the feature table", file=sys.stderr)
            return 2
    else:
        bundle, joined, _, _ = load_season_bundle(
            args.season,
            cache_dir=args.cache_dir,
            offline=args.offline,
            refresh=args.refresh,
        )
        features = build_feature_table(joined, rosters_weekly=bundle.get("rosters_weekly"))
        players = bundle.get("players")
        rosters = bundle.get("rosters_weekly")
        player_id = resolve_hollins_gsis_id(players, rosters)

    print("Scoring Hollins split and league-wide detector...", flush=True)
    bench, scan_result = run_hollins_benchmark(
        features,
        player_id=player_id,
        season=args.season,
        joined=joined,
        rosters_weekly=rosters,
        config=config,
        league_scan=True,
    )
    audit = None
    if not args.skip_audit:
        scan_result.rejected = []
        print("Running 32-team null, planted, holdout, and sensitivity audit...", flush=True)
        audit = run_league_audit(
            features,
            season=args.season,
            config=config,
            observed=scan_result,
            player_id=player_id,
            n_permutations=args.permutations,
            n_planted=args.planted,
            seed=args.seed,
        )
    report = render_benchmark_report(bench, audit)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(report)
    print(f"Wrote {out}")
    print(
        f"Hollins OFF primary: {bench.primary_off.k}/{bench.primary_off.n} "
        f"({bench.primary_off.raw_rate:.1%}); ON: {bench.primary_on.k}/{bench.primary_on.n} "
        f"({bench.primary_on.raw_rate:.1%})"
    )
    if bench.detector_off:
        det = bench.detector_off
        print(
            f"Detector: n={det['n']} raw={det['raw_rate']:.1%} shrunk={det['shrunk_rate']:.1%} "
            f"q={det['q_value']:.3g} rank={bench.detector_rank} surfaced={bench.surfaced}"
        )
    if args.json_out:
        import json

        payload = {"benchmark": bench.as_dict()}
        if audit is not None:
            payload["audit"] = audit.as_dict()
        Path(args.json_out).write_text(
            json.dumps(_json_safe(payload), indent=2, default=str, allow_nan=False)
        )
        print(f"Wrote {args.json_out}")
    return 0


def _filter_features_weeks(features: pl.DataFrame, weeks: tuple[int, int] | None) -> pl.DataFrame:
    if weeks is None or "week" not in features.columns:
        return features
    return features.filter(pl.col("week").is_between(weeks[0], weeks[1]))


def _brief_data_window(args: argparse.Namespace) -> tuple[tuple[int, int] | None, int | None]:
    if args.weeks:
        window = _parse_weeks(args.weeks)
        through = window[1] if window else None
        return window, through
    through = args.data_through if args.data_through is not None else args.week - 1
    if through < 1:
        return None, None
    return (1, through), through


def _load_prior_scan(path: str | Path) -> ScanResult:
    payload = json.loads(Path(path).read_text())
    return ScanResult.model_validate(payload)


def _resolve_brief_opponent(
    args: argparse.Namespace,
    *,
    team: str,
) -> str:
    if args.opponent:
        return args.opponent.upper()
    loader = NflverseLoader(args.cache_dir, offline=args.offline, refresh=args.refresh)
    try:
        schedules = loader.load_dataset("schedules", args.season)
    except (CacheMissError, RuntimeError, ValueError) as exc:
        raise MatchupError(
            "Opponent omitted and schedules could not be loaded. "
            "Pass --opponent or cache nflverse schedules."
        ) from exc
    return resolve_opponent(schedules, team=team, season=args.season, week=args.week)


def _load_rosters(args: argparse.Namespace) -> pl.DataFrame | None:
    loader = NflverseLoader(args.cache_dir, offline=True, refresh=False)
    try:
        frame = loader.load_dataset("rosters_weekly", args.season)
    except (CacheMissError, RuntimeError, ValueError):
        if args.offline or args.from_features:
            return None
        try:
            live = NflverseLoader(args.cache_dir, offline=False, refresh=args.refresh)
            frame = live.load_dataset("rosters_weekly", args.season)
        except (CacheMissError, RuntimeError, ValueError):
            return None
    return None if frame.is_empty() else frame


def _scan_brief_window(
    args: argparse.Namespace,
    *,
    teams: list[str],
    window: tuple[int, int] | None,
    config: ScanConfig,
    features: pl.DataFrame | None = None,
) -> tuple[ScanResult, pl.DataFrame]:
    if features is not None:
        scoped = features
        if "season" in scoped.columns:
            scoped = scoped.filter(pl.col("season") == args.season)
        scoped = scoped.head(0) if window is None else _filter_features_weeks(scoped, window)
        return scan_features(scoped, teams=teams, season=args.season, config=config), scoped
    if window is None:
        empty = ScanResult(tells=[], family_size=0, testing_family="scanned_teams")
        return empty, pl.DataFrame()
    result, built = scan_season(
        seasons=args.season,
        weeks=window,
        teams=teams,
        cache_dir=args.cache_dir,
        offline=args.offline,
        refresh=args.refresh,
        config=config,
    )
    return result, built


def _cmd_brief(args: argparse.Namespace) -> int:
    team = args.team.upper()
    if team not in NFL_TEAMS:
        print(f"Unknown team {team!r}", file=sys.stderr)
        return 2
    if args.week < 1:
        print("--week must be >= 1", file=sys.stderr)
        return 2
    try:
        opponent = _resolve_brief_opponent(args, team=team)
    except MatchupError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    if opponent not in NFL_TEAMS:
        print(f"Unknown opponent {opponent!r}", file=sys.stderr)
        return 2
    if opponent == team:
        print("Team and opponent must differ", file=sys.stderr)
        return 2

    config = ScanConfig(
        min_n=args.min_n,
        min_games=args.min_games,
        q_threshold=args.q_threshold,
        min_lift=args.min_lift,
    )
    window, data_through = _brief_data_window(args)
    features = None
    if args.from_features:
        features = pl.read_parquet(args.from_features)

    result, scoped = _scan_brief_window(
        args,
        teams=[team, opponent],
        window=window,
        config=config,
        features=features,
    )
    observed_through = data_through
    if not scoped.is_empty() and "week" in scoped.columns:
        observed_through = int(scoped["week"].max())
    elif scoped.is_empty():
        observed_through = None
    if (
        data_through is not None
        and observed_through is not None
        and observed_through < data_through
    ):
        result.coverage.notes.append(
            f"Requested data through week {data_through}, but available features end at week {observed_through}."
        )
        data_through = observed_through

    prior = None
    if args.prior_scan:
        prior = _load_prior_scan(args.prior_scan)
    elif args.prior_week is not None:
        prior_through = args.prior_week - 1
        prior_window = (1, prior_through) if prior_through >= 1 else None
        prior, _ = _scan_brief_window(
            args,
            teams=[team, opponent],
            window=prior_window,
            config=config,
            features=features,
        )

    from nfl_personnel_tell.brief.export import export_brief
    from nfl_personnel_tell.brief.generate import generate_brief

    brief = generate_brief(
        result,
        team=team,
        opponent=opponent,
        season=args.season,
        week=args.week,
        data_through_week=data_through,
        prior=prior,
        rosters=_load_rosters(args),
        tells_per_section=args.tells_per_section,
    )
    out_dir = args.out or args.out_dir
    written = export_brief(brief, out_dir)
    print(
        f"{brief.team} vs {brief.opponent} week {brief.week}: "
        f"{len(brief.self_scout)} self-scout tells, {len(brief.opponent_tells)} opponent tells"
    )
    if brief.is_empty:
        print(brief.empty_state)
    for kind, path in written.items():
        print(f"{kind}: {path}")
    return 0


def _load_scan_result(path: str | Path) -> ScanResult:
    payload = json.loads(Path(path).read_text())
    return ScanResult.model_validate(payload)


def _cmd_explorer_export(args: argparse.Namespace) -> int:
    config = ScanConfig(
        min_n=args.min_n,
        min_games=args.min_games,
        q_threshold=args.q_threshold,
        min_lift=args.min_lift,
    )
    features: pl.DataFrame | None = None
    demo = bool(args.demo)
    source = "nflverse"
    demo_note = None

    if demo:
        features = build_demo_features()
        result = scan_features(features, teams=list(NFL_TEAMS), season=2025, config=config)
        source = "fixture"
        demo_note = (
            "Committed demo snapshot scored by the v1 engine on a 32-team fixture. "
            "Includes the Mack Hollins Patriots early-down 11-personnel tell. "
            "Replace this snapshot with a live nflverse export via nfl-tell explorer-export."
        )
    elif args.from_scan:
        result = _load_scan_result(args.from_scan)
        if args.from_features:
            features = pl.read_parquet(args.from_features)
    elif args.from_features:
        features = pl.read_parquet(args.from_features)
        if args.season and "season" in features.columns:
            seasons = _parse_seasons(args.season)
            features = features.filter(pl.col("season").is_in(seasons))
        if args.weeks and "week" in features.columns:
            weeks = _parse_weeks(args.weeks)
            if weeks:
                features = features.filter(pl.col("week").is_between(weeks[0], weeks[1]))
        season = None
        if args.season:
            parsed = _parse_seasons(args.season)
            season = parsed[0] if len(set(parsed)) == 1 else None
        result = scan_features(features, teams=list(NFL_TEAMS), season=season, config=config)
    else:
        if not args.season:
            print(
                "Provide --season, --from-scan, --from-features, or --demo",
                file=sys.stderr,
            )
            return 2
        seasons = _parse_seasons(args.season)
        weeks = _parse_weeks(args.weeks)
        result, features = scan_season(
            seasons=seasons if len(seasons) > 1 else seasons[0],
            weeks=weeks,
            teams=list(NFL_TEAMS),
            cache_dir=args.cache_dir,
            offline=args.offline,
            refresh=args.refresh,
            config=config,
        )

    partial = bool(args.partial) or bool(result.coverage.missing_participation_seasons)
    data_mode = args.data_mode or ("partial_ftn_only" if partial else "complete")
    written = export_explorer_snapshot(
        result,
        args.out_dir,
        features=features,
        snapshot_id=args.snapshot_id,
        max_citations=args.max_citations,
        demo=demo,
        demo_note=demo_note,
        source=source,
        partial=partial,
        data_mode=data_mode,
    )
    archived: list[tuple[str, str]] = []
    for item in args.archive_snapshot:
        snapshot_id, _, rel_path = item.partition("=")
        if snapshot_id and rel_path:
            archived.append((snapshot_id, rel_path))
    if archived:
        attach_snapshot_catalog(args.out_dir, archived)
    print(
        f"Exported {sum(1 for tell in result.tells if tell.surfaced)} tells "
        f"from {result.family_size} hypotheses to {args.out_dir}"
    )
    print(f"manifest: {written['manifest']}")
    print(f"team chunks: {len(NFL_TEAMS)}")
    return 0


def _cmd_card(args: argparse.Namespace) -> int:
    config = ScanConfig(
        min_n=args.min_n,
        min_games=args.min_games,
        q_threshold=args.q_threshold,
        min_lift=args.min_lift,
    )
    sources = [
        bool(args.from_scan),
        bool(args.from_explorer),
        bool(args.from_features),
        bool(args.offline),
    ]
    if sum(sources) != 1:
        print(
            "Provide exactly one of --from-scan, --from-explorer, --from-features, or --offline",
            file=sys.stderr,
        )
        return 2
    try:
        if args.from_scan:
            tells = load_scan_json(Path(args.from_scan))
        elif args.from_explorer:
            tells = load_explorer_snapshot(Path(args.from_explorer), team=args.team)
        elif args.from_features:
            tells = load_from_features(
                Path(args.from_features),
                team=args.team,
                season=args.season,
                weeks=_parse_weeks(args.weeks),
                config=config,
            )
        else:
            tells = load_offline_fixture(team=args.team, config=config)
    except (CardInputError, OSError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 2

    if args.team:
        tells = [tell for tell in tells if tell.team.upper() == args.team.upper()]
    if args.list:
        cardable = [
            tell
            for tell in tells
            if tell.surfaced and tell.q_value <= args.q_threshold and tell.citations
        ]
        if not cardable:
            print("No validated tells available for cards")
            return 1
        for index, tell in enumerate(cardable):
            print(f"{index}\t{tell.id}\tq={tell.q_value:.3g}\tn={tell.n}")
        return 0

    try:
        tell = select_tell(
            tells,
            team=args.team,
            query=args.tell,
            q_threshold=args.q_threshold,
        )
        private_note = load_private_note(args.private_note) if args.private_note else None
        formats = ["square", "portrait"] if args.format == "both" else [args.format]
        written = generate_cards(
            tell,
            args.out_dir,
            formats=formats,  # type: ignore[arg-type]
            svg=args.svg,
            q_threshold=args.q_threshold,
            mixed_source=private_note is not None,
            private_note=private_note,
        )
    except (CardRefused, CardSelectionError, MixedSourceCreditError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    except (OSError, RuntimeError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 1

    print(f"Carded {tell.id}")
    print("Draft only: caption and alt text were written; nothing was published.")
    for kind, path in written.items():
        print(f"{kind}: {path}")
    return 0


def _cmd_refresh(args: argparse.Namespace) -> int:
    history = _parse_seasons(args.history_seasons) if args.history_seasons else []
    request = RefreshRequest(
        season=args.season,
        week=args.week,
        allow_partial=args.allow_partial,
        dry_run=args.dry_run,
        offline=args.offline,
        force=args.force,
        cache_dir=args.cache_dir,
        snapshot_dir=args.snapshot_dir,
        repo_root=args.root,
        history_seasons=history,
        config=ScanConfig(
            min_n=args.min_n,
            min_games=args.min_games,
            q_threshold=args.q_threshold,
            min_lift=args.min_lift,
        ),
        write_pdf=not args.skip_pdf,
    )
    result = run_refresh(request)
    summary = result.summary
    print(f"Refresh status: {summary.status}")
    print(f"Season {summary.season} · ingestion {summary.ingestion_time_et}")
    print(
        f"Latest completed week: {summary.latest_completed_week} · "
        f"upcoming week: {summary.upcoming_week}"
    )
    print(f"Processed games: {len(summary.latest_processed_games)}")
    print(f"Briefs: {summary.brief_count} · snapshot: {summary.snapshot_id or 'none'}")
    print(f"Data mode: {summary.data_mode} · promoted: {summary.promoted}")
    for warning in summary.warnings:
        print(f"Warning: {warning}")
    for error in summary.errors:
        print(f"Error: {error}", file=sys.stderr)
    print(f"Summary: {Path(args.snapshot_dir) / 'run_summary.md'}")
    return result.exit_code


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "load":
        return _cmd_load(args)
    if args.command == "scan":
        return _cmd_scan(args)
    if args.command == "check-boundary":
        return _cmd_check(args)
    if args.command == "benchmark" and args.benchmark_command == "hollins":
        return _cmd_benchmark_hollins(args)
    if args.command == "brief":
        return _cmd_brief(args)
    if args.command == "explorer-export":
        return _cmd_explorer_export(args)
    if args.command == "card":
        return _cmd_card(args)
    if args.command == "refresh":
        return _cmd_refresh(args)
    parser.error(f"Unknown command {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
