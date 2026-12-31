"""Weekly 1-page scouting brief generation, layout, and audit trail."""

from __future__ import annotations

import csv
import json
from datetime import datetime
from io import BytesIO
from pathlib import Path
from zoneinfo import ZoneInfo

import polars as pl
from pypdf import PdfReader

from nfl_personnel_tell.brief.citations import select_display_citations
from nfl_personnel_tell.brief.export import export_brief
from nfl_personnel_tell.brief.generate import generate_brief
from nfl_personnel_tell.brief.language import cue_plain, self_scout_suggestion
from nfl_personnel_tell.brief.matchup import resolve_opponent
from nfl_personnel_tell.brief.models import EMPTY_STATE
from nfl_personnel_tell.brief.render_html import render_html
from nfl_personnel_tell.brief.select import deduplicate
from nfl_personnel_tell.cli import main
from nfl_personnel_tell.config import ScanConfig
from nfl_personnel_tell.models import PlayCitation, ScanResult, Tell
from nfl_personnel_tell.scanner.scan import scan_features
from tests.conftest import HOLLINS_ID, build_hollins_features

ET = ZoneInfo("America/New_York")
FROZEN = datetime(2026, 12, 31, 12, 44, tzinfo=ET)


def _cite(game_id: str, play_id: int, *, week: int = 1) -> PlayCitation:
    return PlayCitation(
        game_id=game_id,
        play_id=play_id,
        week=week,
        qtr=2,
        clock="12:00",
        down=1,
        ydstogo=10,
        desc=f"play {play_id}",
    )


def make_tell(
    *,
    team: str = "NE",
    cue: str = "personnel_11",
    situation: str = "early_down",
    target: str = "pass",
    direction: str = "high",
    n: int = 56,
    k: int = 54,
    lift: float = 0.32,
    q_value: float = 0.001,
    n_games: int = 7,
    citations: list[PlayCitation] | None = None,
    counterexamples: list[PlayCitation] | None = None,
    surfaced: bool = True,
) -> Tell:
    cites = citations or [_cite(f"2023_{week:02d}_NE_BUF", 100 + week) for week in range(1, 6)]
    counters = counterexamples if counterexamples is not None else [_cite("2023_02_NE_BUF", 999)]
    raw = k / n
    return Tell(
        team=team,
        season=2023,
        target=target,  # type: ignore[arg-type]
        dimension="personnel",
        cue=cue,
        situation=situation,
        direction=direction,  # type: ignore[arg-type]
        n=n,
        k=k,
        n_games=n_games,
        raw_rate=raw,
        shrunk_rate=min(0.99, raw - 0.02),
        ci_low=0.80,
        ci_high=0.99,
        team_baseline=0.55,
        league_baseline=0.56,
        lift_vs_team=lift,
        p_value=q_value / 2,
        q_value=q_value,
        complement_n=40,
        complement_k=22,
        prior_strength=24.0,
        testing_family="teams:NE,BUF",
        family_size=12,
        citations=cites,
        counterexamples=counters,
        surfaced=surfaced,
    )


def _scan_result(tells: list[Tell]) -> ScanResult:
    return ScanResult(
        tells=tells,
        family_size=40,
        testing_family="teams:NE,BUF",
        coverage={"eligible_snaps": 200, "notes": []},
    )


def _pdf_pages(path: Path) -> tuple[int, float, float]:
    reader = PdfReader(BytesIO(path.read_bytes()))
    box = reader.pages[0].mediabox
    return len(reader.pages), float(box.width), float(box.height)


def test_resolve_opponent_from_schedules() -> None:
    schedules = pl.DataFrame(
        {
            "season": [2024, 2024],
            "week": [8, 8],
            "home_team": ["NE", "KC"],
            "away_team": ["BUF", "LV"],
        }
    )
    assert resolve_opponent(schedules, team="NE", season=2024, week=8) == "BUF"
    assert resolve_opponent(schedules, team="BUF", season=2024, week=8) == "NE"


def test_plain_language_hollins_cue() -> None:
    cue = f"player_off:{HOLLINS_ID}:Mack Hollins|personnel_11"
    assert cue_plain(cue) == "Mack Hollins off the field in 11 personnel"


def test_display_citations_include_counterexample() -> None:
    tell = make_tell()
    shown = select_display_citations(tell)
    assert 3 <= len(shown) <= 5
    assert any(cite.kind == "counterexample" for cite in shown)
    source = {(c.game_id, c.play_id) for c in tell.citations + tell.counterexamples}
    shown_keys = [(c.game_id, c.play_id) for c in shown]
    assert set(shown_keys) <= source
    assert len(shown_keys) == len(set(shown_keys))


def test_deduplicate_overlapping_citation_sets() -> None:
    shared = [_cite("2023_01_NE_BUF", i) for i in range(1, 21)]
    left = make_tell(cue="personnel_11", citations=shared, lift=0.40, q_value=0.0001)
    right = make_tell(
        cue=f"player_off:{HOLLINS_ID}:Mack Hollins|personnel_11",
        citations=[*shared[:18], _cite("2023_08_NE_BUF", 80)],
        lift=0.30,
        q_value=0.001,
    )
    kept = deduplicate([left, right])
    assert len(kept) == 1
    assert kept[0].cue == "personnel_11"


def test_empty_brief_states_no_reliable_tells(tmp_path: Path) -> None:
    brief = generate_brief(
        _scan_result([]),
        team="NE",
        opponent="BUF",
        season=2023,
        week=9,
        data_through_week=8,
        generated_at=FROZEN,
    )
    assert brief.is_empty
    written = export_brief(brief, tmp_path)
    markdown = written["md"].read_text()
    html = written["html"].read_text()
    assert EMPTY_STATE in markdown
    assert EMPTY_STATE in html
    assert "CC-BY 4.0" in html and "CC-BY-SA 4.0" in html
    assert "not film-reviewed" in html
    pages, width, height = _pdf_pages(written["pdf"])
    assert pages == 1
    assert width == 612
    assert height == 792


def test_typical_hollins_brief_metrics_and_citations(tmp_path: Path) -> None:
    features = build_hollins_features()
    result = scan_features(
        features,
        teams=["NE", "BUF"],
        season=2023,
        config=ScanConfig(min_n=20, min_games=3, min_complement_n=20),
    )
    brief = generate_brief(
        result,
        team="NE",
        opponent="BUF",
        season=2023,
        week=9,
        data_through_week=8,
        generated_at=FROZEN,
    )
    written = export_brief(brief, tmp_path)
    html = written["html"].read_text()
    markdown = written["md"].read_text()
    displayed = brief.self_scout + brief.opponent_tells
    assert displayed, "Hollins fixture should surface at least one tell"
    source_keys = {(row["game_id"], int(row["play_id"])) for row in features.iter_rows(named=True)}
    for item in displayed:
        tell = item.tell
        assert f"{tell.n}" in html
        assert f"{tell.raw_rate:.1%}" in html
        assert f"{tell.shrunk_rate:.1%}" in html
        assert f"{tell.team_baseline:.1%}" in html
        assert f"{tell.league_baseline:.1%}" in html
        assert item.cue_plain in markdown
        assert 3 <= len(item.display_citations) <= 5 or len(tell.citations) < 3
        if tell.counterexamples:
            assert any(cite.kind == "counterexample" for cite in item.display_citations)
        shown_keys = [(cite.game_id, cite.play_id) for cite in item.display_citations]
        assert len(shown_keys) == len(set(shown_keys))
        for cite in item.display_citations:
            assert (cite.game_id, cite.play_id) in source_keys
            detector_pool = tell.citations + tell.counterexamples
            match = next(
                c for c in detector_pool if c.game_id == cite.game_id and c.play_id == cite.play_id
            )
            assert match.week == cite.week
            assert tell.n == item.tell.n
            assert tell.q_value == item.tell.q_value

    with written["citations"].open() as handle:
        rows = list(csv.DictReader(handle))
    assert rows
    for row in rows:
        assert (row["game_id"], int(row["play_id"])) in source_keys

    pages, width, height = _pdf_pages(written["pdf"])
    assert pages == 1
    assert (width, height) == (612.0, 792.0)
    assert "@page" in html and "size: letter" in html
    assert "2026-12-31 12:44 ET" in html


def test_dense_brief_pdf_is_one_page(tmp_path: Path) -> None:
    tells = []
    situations = ["early_down", "third_down", "red_zone", "neutral", "third_long"]
    cues = [
        "personnel_11",
        "personnel_12",
        "formation_SHOTGUN",
        "formation_UNDER CENTER",
        "motion_yes",
        f"player_off:{HOLLINS_ID}:Mack Hollins|personnel_11",
    ]
    play_id = 1
    for team in ("NE", "BUF"):
        for cue in cues:
            for situation in situations:
                cites = [
                    _cite(f"2023_0{(i % 7) + 1}_{team}_OPP", play_id + i, week=(i % 7) + 1)
                    for i in range(8)
                ]
                play_id += 20
                tells.append(
                    make_tell(
                        team=team,
                        cue=cue,
                        situation=situation,
                        citations=cites,
                        counterexamples=[_cite(f"2023_03_{team}_OPP", play_id, week=3)],
                        lift=0.18 + (play_id % 7) * 0.01,
                        q_value=0.0005 + (play_id % 5) * 0.0001,
                    )
                )
    brief = generate_brief(
        _scan_result(tells),
        team="NE",
        opponent="BUF",
        season=2023,
        week=9,
        data_through_week=8,
        generated_at=FROZEN,
        tells_per_section=3,
    )
    assert len(brief.self_scout) <= 3
    assert len(brief.opponent_tells) <= 3
    written = export_brief(brief, tmp_path)
    pages, width, height = _pdf_pages(written["pdf"])
    assert pages == 1
    assert (width, height) == (612.0, 792.0)
    html = written["html"].read_text()
    assert "Self-Scout" in html
    assert "Opponent Tells" in html


def test_week_over_week_deltas() -> None:
    current_tell = make_tell(n=70, k=66, lift=0.36, q_value=0.0002)
    prior_tell = make_tell(n=56, k=54, lift=0.30, q_value=0.001)
    gone = make_tell(cue="formation_SHOTGUN", situation="third_down", lift=0.22)
    current = _scan_result([current_tell])
    prior = _scan_result([prior_tell, gone])
    brief = generate_brief(
        current,
        team="NE",
        opponent="BUF",
        season=2023,
        week=9,
        data_through_week=8,
        prior=prior,
        generated_at=FROZEN,
    )
    assert brief.self_scout
    assert brief.self_scout[0].delta == "STRENGTHENED"
    assert any(item.cue_plain == "shotgun" for item in brief.cleared)

    fresh = generate_brief(
        current,
        team="NE",
        opponent="BUF",
        season=2023,
        week=9,
        data_through_week=8,
        prior=_scan_result([]),
        generated_at=FROZEN,
    )
    assert fresh.self_scout[0].delta == "NEW"


def test_injury_flag_only_when_roster_supports_it() -> None:
    cue = f"player_off:{HOLLINS_ID}:Mack Hollins|personnel_11"
    tell = make_tell(cue=cue)
    tell.dimension = "player_on_off"
    rosters = pl.DataFrame(
        {
            "season": [2023],
            "week": [9],
            "team": ["NE"],
            "gsis_id": [HOLLINS_ID],
            "status": ["RES"],
            "status_description_abbr": ["IR"],
        }
    )
    brief = generate_brief(
        _scan_result([tell]),
        team="NE",
        opponent="BUF",
        season=2023,
        week=9,
        data_through_week=8,
        rosters=rosters,
        generated_at=FROZEN,
    )
    assert brief.self_scout[0].injury_flag
    assert "IR" in brief.self_scout[0].injury_flag

    healthy = generate_brief(
        _scan_result([tell]),
        team="NE",
        opponent="BUF",
        season=2023,
        week=9,
        data_through_week=8,
        generated_at=FROZEN,
    )
    assert healthy.self_scout[0].injury_flag is None


def test_cli_brief_from_features_writes_all_artifacts(tmp_path: Path) -> None:
    features_path = tmp_path / "features.parquet"
    build_hollins_features().write_parquet(features_path)
    out_dir = tmp_path / "briefs"
    code = main(
        [
            "brief",
            "--team",
            "NE",
            "--opponent",
            "BUF",
            "--season",
            "2023",
            "--week",
            "9",
            "--from-features",
            str(features_path),
            "--out-dir",
            str(out_dir),
            "--offline",
        ]
    )
    assert code == 0
    stem = "2023_w09_NE_vs_BUF_brief"
    assert (out_dir / f"{stem}.md").exists()
    assert (out_dir / f"{stem}.html").exists()
    pdf = out_dir / f"{stem}.pdf"
    assert pdf.exists()
    assert (out_dir / f"{stem}_citations.csv").exists()
    pages, width, height = _pdf_pages(pdf)
    assert pages == 1
    assert (width, height) == (612.0, 792.0)


def test_cli_brief_resolves_opponent_from_cached_schedules(tmp_path: Path) -> None:
    cache = tmp_path / "cache"
    cache.mkdir()
    schedules = pl.DataFrame(
        {
            "season": [2023],
            "week": [9],
            "home_team": ["BUF"],
            "away_team": ["NE"],
        }
    )
    schedule_dir = cache / "schedules"
    schedule_dir.mkdir()
    schedules.write_parquet(schedule_dir / "2023.parquet")
    features_path = tmp_path / "features.parquet"
    build_hollins_features().write_parquet(features_path)
    out_dir = tmp_path / "out"
    code = main(
        [
            "brief",
            "--team",
            "NE",
            "--season",
            "2023",
            "--week",
            "9",
            "--from-features",
            str(features_path),
            "--cache-dir",
            str(cache),
            "--out",
            str(out_dir),
            "--offline",
        ]
    )
    assert code == 0
    assert (out_dir / "2023_w09_NE_vs_BUF_brief.pdf").exists()


def test_cli_brief_prior_scan_marks_new(tmp_path: Path) -> None:
    features_path = tmp_path / "features.parquet"
    build_hollins_features().write_parquet(features_path)
    prior_path = tmp_path / "prior.json"
    prior_path.write_text(json.dumps(_scan_result([]).model_dump(), default=str))
    out_dir = tmp_path / "briefs"
    code = main(
        [
            "brief",
            "--team",
            "NE",
            "--opponent",
            "BUF",
            "--season",
            "2023",
            "--week",
            "9",
            "--from-features",
            str(features_path),
            "--prior-scan",
            str(prior_path),
            "--out-dir",
            str(out_dir),
        ]
    )
    assert code == 0
    html = (out_dir / "2023_w09_NE_vs_BUF_brief.html").read_text()
    assert "NEW" in html or EMPTY_STATE in html


def test_csv_labels_counterexamples_once(tmp_path: Path) -> None:
    supports = [_cite("2023_01_NE_BUF", i) for i in range(1, 6)]
    counters = [_cite("2023_02_NE_BUF", 100 + i) for i in range(15)]
    tell = make_tell(citations=[*supports, *counters], counterexamples=counters, n=20, k=5)
    brief = generate_brief(
        _scan_result([tell]),
        team="NE",
        opponent="BUF",
        season=2023,
        week=9,
        data_through_week=8,
        generated_at=FROZEN,
    )
    written = export_brief(brief, tmp_path)
    with written["citations"].open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    keys = [(row["game_id"], row["play_id"], row["kind"]) for row in rows]
    play_keys = [(game_id, play_id) for game_id, play_id, _kind in keys]
    assert len(play_keys) == len(set(play_keys))
    counter_ids = {str(cite.play_id) for cite in counters}
    for row in rows:
        if row["play_id"] in counter_ids:
            assert row["kind"] == "counterexample"
        else:
            assert row["kind"] == "support"
    shown = brief.self_scout[0].display_citations
    shown_support = {cite.play_id for cite in shown if cite.kind == "support"}
    assert shown_support.isdisjoint({cite.play_id for cite in counters})


def test_self_scout_blitz_advice_is_defensive() -> None:
    tell = make_tell(target="blitz", cue="opp_motion_yes", direction="high")
    note = self_scout_suggestion(tell)
    assert "Disguise the pressure" in note
    assert "hot answer" not in note


def test_under_center_play_action_prep_avoids_duplicate_same() -> None:
    unknown = make_tell(target="play_action", cue="formation_UNDER CENTER", direction="high")
    unknown_note = self_scout_suggestion(unknown)
    assert "the same the same" not in unknown_note
    assert "show the same personnel package without" in unknown_note

    known = make_tell(target="play_action", cue="personnel_11", direction="high")
    known_note = self_scout_suggestion(known)
    assert "show the same 11 personnel look without" in known_note
    assert "the same the same" not in known_note


def test_prior_scan_does_not_mark_unscanned_opponent_new() -> None:
    current = _scan_result([make_tell(team="BUF", cue="personnel_11")])
    prior = ScanResult(tells=[], family_size=10, testing_family="teams:NE")
    brief = generate_brief(
        current,
        team="NE",
        opponent="BUF",
        season=2023,
        week=9,
        data_through_week=8,
        prior=prior,
        generated_at=FROZEN,
    )
    assert brief.opponent_tells
    assert brief.opponent_tells[0].delta is None


def test_cli_brief_reports_observed_data_through_week(tmp_path: Path) -> None:
    features = build_hollins_features().filter(pl.col("week") <= 6)
    features_path = tmp_path / "features.parquet"
    features.write_parquet(features_path)
    out_dir = tmp_path / "briefs"
    code = main(
        [
            "brief",
            "--team",
            "NE",
            "--opponent",
            "BUF",
            "--season",
            "2023",
            "--week",
            "9",
            "--from-features",
            str(features_path),
            "--out-dir",
            str(out_dir),
        ]
    )
    assert code == 0
    html = (out_dir / "2023_w09_NE_vs_BUF_brief.html").read_text(encoding="utf-8")
    assert "Data through Week 6" in html
    assert "available features end at week 6" in html
    markdown = (out_dir / "2023_w09_NE_vs_BUF_brief.md").read_text(encoding="utf-8")
    assert "Week 6" in markdown


def test_exports_are_utf8(tmp_path: Path) -> None:
    brief = generate_brief(
        _scan_result([make_tell()]),
        team="NE",
        opponent="BUF",
        season=2023,
        week=9,
        data_through_week=8,
        generated_at=FROZEN,
    )
    written = export_brief(brief, tmp_path)
    markdown = written["md"].read_bytes().decode("utf-8")
    html = written["html"].read_bytes().decode("utf-8")
    csv_text = written["citations"].read_bytes().decode("utf-8")
    assert "→" in markdown
    assert 'charset="utf-8"' in html
    assert "game_id" in csv_text


def test_html_print_css_avoids_splits() -> None:
    brief = generate_brief(
        _scan_result([make_tell(), make_tell(team="BUF", cue="motion_yes")]),
        team="NE",
        opponent="BUF",
        season=2023,
        week=4,
        data_through_week=3,
        generated_at=FROZEN,
    )
    html = render_html(brief)
    assert "page-break-inside: avoid" in html
    assert "break-inside: avoid" in html
