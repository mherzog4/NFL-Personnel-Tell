"""Command-line interface for loading data and scanning tells."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import polars as pl

from nfl_personnel_tell.config import DEFAULT_CACHE_DIR, ScanConfig
from nfl_personnel_tell.data.boundary import scan_repo_boundary
from nfl_personnel_tell.data.loader import NflverseLoader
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


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "load":
        return _cmd_load(args)
    if args.command == "scan":
        return _cmd_scan(args)
    if args.command == "check-boundary":
        return _cmd_check(args)
    parser.error(f"Unknown command {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
