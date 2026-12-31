"""Visual card generation, refusal, layout stress, and mixed-source credit."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from PIL import Image

from nfl_personnel_tell.cards.credit import MixedSourceCreditError, validate_mixed_source_credit
from nfl_personnel_tell.cards.export import generate_cards
from nfl_personnel_tell.cards.language import TAKEAWAY_JARGON, headline, pct, takeaway
from nfl_personnel_tell.cards.layout import boxes_overflow, boxes_overlap, build_scene
from nfl_personnel_tell.cards.load import (
    card_tell_from_scan,
    load_explorer_snapshot,
    load_scan_json,
)
from nfl_personnel_tell.cards.models import CardCitation, CardTell
from nfl_personnel_tell.cards.select import CardRefused, display_citations, select_tell
from nfl_personnel_tell.cli import main
from nfl_personnel_tell.data.boundary import scan_repo_boundary
from nfl_personnel_tell.models import PlayCitation, ScanResult, Tell
from tests.test_brief import make_tell

ROOT = Path(__file__).resolve().parents[1]
NE_EXPLORER = ROOT / "web" / "public" / "data" / "snapshots" / "2025-w22" / "teams" / "NE.json"


def _cite(game_id: str, play_id: int, *, week: int = 1) -> PlayCitation:
    return PlayCitation(
        game_id=game_id,
        play_id=play_id,
        week=week,
        qtr=2,
        clock="8:14",
        down=1,
        ydstogo=10,
        desc=f"play {play_id}",
    )


def _card_from_tell(tell: Tell) -> CardTell:
    return card_tell_from_scan(tell)


def _hollins_explorer_tell() -> CardTell:
    tells = load_explorer_snapshot(NE_EXPLORER)
    matches = [
        tell
        for tell in tells
        if tell.cue.startswith("player_off:")
        and "Hollins" in tell.cue
        and tell.situation == "early_down"
        and tell.target == "pass"
    ]
    assert matches, "committed explorer snapshot is missing the Hollins tell"
    return matches[0]


def test_png_dimensions_square_and_portrait(tmp_path: Path) -> None:
    tell = _card_from_tell(make_tell())
    written = generate_cards(tell, tmp_path, formats=["square", "portrait"], svg=True)
    with Image.open(written["square_png"]) as image:
        assert image.size == (1200, 1200)
    with Image.open(written["portrait_png"]) as image:
        assert image.size == (1200, 1500)
    assert written["square_svg"].read_text(encoding="utf-8").startswith("<svg")
    assert 'width="1200"' in written["portrait_svg"].read_text(encoding="utf-8")


def test_rendered_text_matches_source_numbers_and_citations(tmp_path: Path) -> None:
    source = make_tell(
        n=56,
        k=54,
        citations=[_cite("2023_01_NE_BUF", 101), _cite("2023_02_NE_BUF", 202)],
        counterexamples=[_cite("2023_03_NE_BUF", 303)],
    )
    tell = _card_from_tell(source)
    written = generate_cards(tell, tmp_path, formats=["square"], svg=True)
    svg = written["square_svg"].read_text(encoding="utf-8")
    alt = written["square_alt"].read_text(encoding="utf-8")
    caption = written["square_caption"].read_text(encoding="utf-8")
    scene = build_scene(tell, "square")
    rendered = scene.rendered_text
    for blob in (svg, alt, caption, rendered):
        assert pct(source.raw_rate) in blob
        assert pct(source.shrunk_rate) in blob
        assert pct(source.ci_low) in blob
        assert pct(source.ci_high) in blob
        assert pct(source.team_baseline) in blob
        assert pct(source.league_baseline) in blob
        assert str(source.n) in blob
        assert str(source.n_games) in blob
    citations = display_citations(tell)
    assert citations
    for cite in citations:
        key_a = f"{cite.game_id} #{cite.play_id}"
        key_b = f"{cite.game_id} #{cite.play_id}"
        assert cite.game_id in svg and str(cite.play_id) in svg
        assert key_a in alt
        assert cite.game_id in caption and str(cite.play_id) in caption
        source_keys = {(item.game_id, item.play_id) for item in source.citations}
        source_keys |= {(item.game_id, item.play_id) for item in source.counterexamples}
        assert (cite.game_id, cite.play_id) in source_keys
        assert key_b
    assert "CC-BY 4.0" in alt and "CC-BY-SA 4.0" in alt
    assert "Not yet film-reviewed" in caption
    assert "NFL Next Gen Stats" in caption
    assert "Draft caption only" in caption
    assert "q =" in rendered
    assert headline(tell) in alt
    assert takeaway(tell) in alt
    collapsed = " ".join(rendered.split())
    assert takeaway(tell) in collapsed


def test_refuses_unvalidated_tell(tmp_path: Path) -> None:
    rejected = make_tell(q_value=0.42, surfaced=False)
    rejected.rejection_reasons = ["q>0.05"]
    tell = _card_from_tell(rejected)
    try:
        generate_cards(tell, tmp_path)
        raise AssertionError("expected refusal")
    except CardRefused as exc:
        assert "unvalidated" in str(exc)

    scan = ScanResult(tells=[], rejected=[rejected], family_size=4)
    scan_path = tmp_path / "tells.json"
    scan_path.write_text(json.dumps(scan.model_dump(), default=str), encoding="utf-8")
    code = main(
        [
            "card",
            "--from-scan",
            str(scan_path),
            "--team",
            "NE",
            "--tell",
            "0",
            "--out-dir",
            str(tmp_path / "cards"),
        ]
    )
    assert code == 1
    assert not list((tmp_path / "cards").glob("*.png")) if (tmp_path / "cards").exists() else True


def test_cli_offline_and_from_features(tmp_path: Path) -> None:
    out_dir = tmp_path / "offline"
    code = main(
        [
            "card",
            "--offline",
            "--team",
            "NE",
            "--tell",
            "Hollins",
            "--format",
            "square",
            "--out-dir",
            str(out_dir),
        ]
    )
    assert code == 0
    pngs = list(out_dir.glob("*.png"))
    assert pngs
    with Image.open(pngs[0]) as image:
        assert image.size == (1200, 1200)
    assert list(out_dir.glob("*.alt.txt"))
    caption = next(out_dir.glob("*.caption.txt")).read_text(encoding="utf-8")
    assert "Synthetic fixture" in caption
    assert "not film-verifiable" in caption

    from nfl_personnel_tell.cards.fixture import build_offline_features

    features_path = tmp_path / "features.parquet"
    build_offline_features().write_parquet(features_path)
    feat_out = tmp_path / "features-cards"
    code = main(
        [
            "card",
            "--from-features",
            str(features_path),
            "--team",
            "NE",
            "--format",
            "portrait",
            "--svg",
            "--out-dir",
            str(feat_out),
        ]
    )
    assert code == 0
    portrait = next(feat_out.glob("*.png"))
    with Image.open(portrait) as image:
        assert image.size == (1200, 1500)


def test_explorer_snapshot_hollins_card(tmp_path: Path) -> None:
    tell = _hollins_explorer_tell()
    assert tell.n == 87
    assert tell.k == 82
    written = generate_cards(tell, tmp_path, formats=["square", "portrait"], svg=True)
    alt = written["square_alt"].read_text(encoding="utf-8")
    assert "82 of 87" in alt
    assert pct(tell.raw_rate) in alt
    cite = tell.citations[0]
    assert cite.game_id in alt
    code = main(
        [
            "card",
            "--from-explorer",
            str(ROOT / "web" / "public" / "data" / "snapshots" / "2025-w22"),
            "--team",
            "NE",
            "--tell",
            "player_off:00-0033555:Mack Hollins|personnel_11|early_down|pass|high",
            "--format",
            "both",
            "--out-dir",
            str(tmp_path / "explorer"),
        ]
    )
    assert code == 0


def test_stress_long_names_cues_and_missing_baselines() -> None:
    long_name = "Bartholomew Maximilian von Hohenstein-Williams Jr."
    tell = CardTell(
        id="NE|2025|player_off:00-0099999:long|personnel_11|early_down|pass|high",
        team="NE",
        season=2025,
        target="pass",
        dimension="player_on_off",
        cue=f"player_off:00-0099999:{long_name}|personnel_11",
        cue_plain=f"{long_name} off the field in 11 personnel",
        situation="early_down",
        situation_plain="early downs (1st-2nd)",
        direction="high",
        n=56,
        k=54,
        n_games=7,
        raw_rate=54 / 56,
        shrunk_rate=0.93,
        ci_low=0.84,
        ci_high=0.98,
        team_baseline=None,
        league_baseline=None,
        q_value=0.001,
        citations=[
            CardCitation(game_id="2025_01_NE_BUF", play_id=11, week=1, kind="support"),
            CardCitation(game_id="2025_02_NE_MIA", play_id=22, week=2, kind="support"),
            CardCitation(game_id="2025_03_NE_NYJ", play_id=33, week=3, kind="counterexample"),
        ],
        counterexamples=[
            CardCitation(game_id="2025_03_NE_NYJ", play_id=33, week=3, kind="counterexample")
        ],
        surfaced=True,
        weeks=[1, 2, 3],
    )
    long_cue = (
        "shotgun empty trips leftNasty bunch with orbit motion from the boundary "
        "and a displaced tight end attached to the core"
    )
    cue_tell = tell.model_copy(
        update={
            "cue": "formation_SHOTGUN",
            "cue_plain": long_cue,
            "dimension": "formation",
            "team_baseline": 0.55,
            "league_baseline": 0.54,
        }
    )
    for candidate in (tell, cue_tell):
        for fmt in ("square", "portrait"):
            scene = build_scene(candidate, fmt)
            assert boxes_overflow(scene) == []
            assert boxes_overlap(scene) == []
            if candidate.team_baseline is None:
                assert "Team baseline unavailable" in scene.rendered_text
                assert "League baseline unavailable" in scene.rendered_text
            collapsed = " ".join(scene.rendered_text.split())
            assert long_name in collapsed or "shotgun empty trips" in collapsed


def test_mixed_source_credit_required(tmp_path: Path) -> None:
    tell = _card_from_tell(make_tell())
    note = tmp_path / "note.txt"
    note.write_text("Local cross-check only. No public credit.\n", encoding="utf-8")
    code = main(
        [
            "card",
            "--offline",
            "--team",
            "NE",
            "--private-note",
            str(note),
            "--out-dir",
            str(tmp_path / "mixed"),
        ]
    )
    assert code == 1
    try:
        validate_mixed_source_credit("no credit here")
        raise AssertionError("expected credit error")
    except MixedSourceCreditError:
        pass

    note.write_text("Coverage split agrees with the tell, per @FantasyPtsData.\n", encoding="utf-8")
    out_dir = tmp_path / "credited"
    code = main(
        [
            "card",
            "--offline",
            "--team",
            "NE",
            "--tell",
            "Hollins",
            "--format",
            "square",
            "--private-note",
            str(note),
            "--out-dir",
            str(out_dir),
        ]
    )
    assert code == 0
    caption = next(out_dir.glob("*.caption.txt")).read_text(encoding="utf-8")
    alt = next(out_dir.glob("*.alt.txt")).read_text(encoding="utf-8")
    assert "per @FantasyPtsData" in caption
    assert "per @FantasyPtsData" in alt
    generate_cards(
        tell,
        tmp_path / "direct",
        formats=["square"],
        mixed_source=True,
        private_note=note.read_text(encoding="utf-8"),
    )


def test_public_cards_omit_mixed_source_credit(tmp_path: Path) -> None:
    tell = _card_from_tell(make_tell())
    written = generate_cards(tell, tmp_path, formats=["square"])
    caption = written["square_caption"].read_text(encoding="utf-8")
    alt = written["square_alt"].read_text(encoding="utf-8")
    assert "FantasyPtsData" not in caption
    assert "FantasyPtsData" not in alt
    assert "nflverse" in caption


def test_boundary_gitignore_and_tracked_private(tmp_path: Path) -> None:
    subprocess.run(["git", "init"], cwd=tmp_path, check=True, capture_output=True)
    (tmp_path / ".gitignore").write_text("private/\n", encoding="utf-8")
    private = tmp_path / "private"
    private.mkdir()
    leaked = private / "fantasy_points_week1.csv"
    leaked.write_text("1READ%\n0.4\n", encoding="utf-8")
    assert scan_repo_boundary(tmp_path) == []

    public = tmp_path / "fantasy_points_week1.csv"
    public.write_text("1READ%\n0.4\n", encoding="utf-8")
    violations = scan_repo_boundary(tmp_path)
    assert violations

    public.unlink()
    subprocess.run(
        ["git", "add", "-f", "private/fantasy_points_week1.csv"], cwd=tmp_path, check=True
    )
    tracked = scan_repo_boundary(tmp_path)
    assert any("fantasy_points" in item or "tracked private" in item for item in tracked)


def test_headline_is_sentence_case_and_takeaway_is_plain_english() -> None:
    tell = _card_from_tell(make_tell())
    head = headline(tell)
    assert head[0].isupper()
    text = takeaway(tell)
    lowered = text.lower()
    for marker in TAKEAWAY_JARGON:
        assert marker not in lowered
    assert text.endswith(".")
    scene = build_scene(tell, "square")
    takeaway_boxes = [box for box in scene.texts if box.role == "takeaway"]
    headline_boxes = [box for box in scene.texts if box.role == "headline"]
    assert takeaway_boxes
    assert headline_boxes
    assert takeaway_boxes[0].y > headline_boxes[-1].y
    assert all(box.fill == "#52525B" for box in takeaway_boxes)
    assert all(20 <= box.size <= 24 for box in takeaway_boxes)
    assert len(takeaway_boxes) <= 3
    assert boxes_overflow(scene) == []
    assert boxes_overlap(scene) == []


def test_takeaway_examples_follow_cue_rate_and_baseline() -> None:
    rams = CardTell(
        id="LA|2026|formation_UNDER CENTER|early_down|play_action|high",
        team="LA",
        season=2026,
        target="play_action",
        dimension="formation",
        cue="formation_UNDER CENTER",
        cue_plain="under center",
        situation="early_down",
        situation_plain="early downs (1st-2nd)",
        direction="high",
        n=132,
        k=116,
        n_games=15,
        raw_rate=116 / 132,
        shrunk_rate=0.857,
        ci_low=0.81,
        ci_high=0.93,
        team_baseline=0.143,
        league_baseline=0.306,
        q_value=2.98e-58,
        citations=[
            CardCitation(game_id="2026_01_SF_LA", play_id=640, week=1, qtr=1, down=1, ydstogo=10)
        ],
        surfaced=True,
        weeks=list(range(1, 17)),
    )
    panthers = rams.model_copy(
        update={
            "id": "CAR|2026|formation_PISTOL|early_down|rpo|high",
            "team": "CAR",
            "target": "rpo",
            "cue": "formation_PISTOL",
            "cue_plain": "pistol",
            "n": 74,
            "k": 40,
            "raw_rate": 40 / 74,
            "shrunk_rate": 0.54,
            "team_baseline": 0.18,
            "league_baseline": 0.064,
        }
    )
    cowboys = rams.model_copy(
        update={
            "id": "DAL|2026|motion_yes|early_down|play_action|high",
            "team": "DAL",
            "target": "play_action",
            "dimension": "motion",
            "cue": "motion_yes",
            "cue_plain": "pre-snap motion",
            "n": 90,
            "k": 43,
            "raw_rate": 0.478,
            "shrunk_rate": 0.45,
            "team_baseline": 0.21,
            "league_baseline": 0.24,
        }
    )
    rams_text = takeaway(rams)
    panthers_text = takeaway(panthers)
    cowboys_text = takeaway(cowboys)
    assert "under center" in rams_text
    assert "nearly 9 out of 10" in rams_text
    assert "fake a handoff" in rams_text
    assert "pistol" in panthers_text
    assert "more than half" in panthers_text
    assert "run-pass options" in panthers_text
    assert "NFL average" in panthers_text
    assert "motion" in cowboys_text
    assert "nearly half" in cowboys_text
    assert "double" in cowboys_text
    for candidate in (rams, panthers, cowboys):
        for fmt in ("square", "portrait"):
            scene = build_scene(candidate, fmt)
            assert boxes_overflow(scene) == []
            assert boxes_overlap(scene) == []
            lines = [box.text for box in scene.texts if box.role == "takeaway"]
            assert 1 <= len(lines) <= 2


def test_modern_card_uses_white_canvas(tmp_path: Path) -> None:
    tell = _card_from_tell(make_tell())
    written = generate_cards(tell, tmp_path, formats=["square"], svg=True)
    with Image.open(written["square_png"]) as image:
        assert image.getpixel((4, 4)) == (255, 255, 255)
        assert image.getpixel((20, 20)) == (255, 255, 255)
    svg = written["square_svg"].read_text(encoding="utf-8")
    assert "#F6F1E7" not in svg
    assert "#F3EFE6" not in svg
    assert "#FFFFFF" in svg
    assert "#2563EB" in svg


def test_low_tendency_headline_uses_complement_count() -> None:
    from nfl_personnel_tell.cards.language import headline

    tell = _card_from_tell(
        make_tell(target="screen", direction="low", n=40, k=6, cue="personnel_11")
    )
    text = headline(tell)
    assert "skipped the screen on 34 of 40" in text
    assert "skipped the screen on 6 of 40" not in text


def test_play_action_cards_keep_support_citations_without_charting_words() -> None:
    tell = CardTell(
        id="LA|2026|formation_UNDER CENTER|early_down|play_action|high",
        team="LA",
        season=2026,
        target="play_action",
        dimension="formation",
        cue="formation_UNDER CENTER",
        cue_plain="under center",
        situation="early_down",
        situation_plain="early downs (1st-2nd)",
        direction="high",
        n=132,
        k=116,
        n_games=15,
        raw_rate=116 / 132,
        shrunk_rate=0.857,
        ci_low=0.79,
        ci_high=0.91,
        team_baseline=0.143,
        league_baseline=0.306,
        q_value=0.001,
        citations=[
            CardCitation(
                game_id="2026_01_SF_LA",
                play_id=640,
                week=1,
                qtr=1,
                down=1,
                ydstogo=10,
                desc="(4:18) 9-M.Stafford pass incomplete deep left",
                kind="support",
            ),
            CardCitation(
                game_id="2026_02_LA_NYG",
                play_id=701,
                week=2,
                qtr=2,
                down=2,
                ydstogo=7,
                desc="(8:11) 9-M.Stafford pass short right",
                kind="support",
            ),
            CardCitation(
                game_id="2026_03_LA_ARI",
                play_id=812,
                week=3,
                qtr=1,
                down=1,
                ydstogo=10,
                desc="(11:02) 9-M.Stafford pass deep middle",
                kind="support",
            ),
        ],
        counterexamples=[
            CardCitation(
                game_id="2026_01_SF_LA",
                play_id=2462,
                week=1,
                qtr=3,
                down=1,
                ydstogo=15,
                desc="(6:56) 9-M.Stafford pass short left",
                kind="counterexample",
            )
        ]
        * 12,
        surfaced=True,
        weeks=[1, 2, 3],
    )
    picked = display_citations(tell, max_support=3)
    supports = [cite for cite in picked if cite.kind == "support"]
    assert len(supports) == 3
    scene = build_scene(tell, "square")
    assert "2026_01_SF_LA #640" in scene.rendered_text
    assert "counterexample" in scene.rendered_text


def test_support_citations_follow_play_outcome() -> None:
    tell = _hollins_explorer_tell()
    on_tell = next(
        item
        for item in load_explorer_snapshot(NE_EXPLORER)
        if item.id == "NE|2025|player_on:00-0033555:Mack Hollins|personnel_11|early_down|pass|low"
    )
    picked = display_citations(on_tell, max_support=3)
    supports = [cite for cite in picked if cite.kind == "support"]
    assert supports
    for cite in supports:
        source = next(
            item
            for item in on_tell.citations
            if item.game_id == cite.game_id and item.play_id == cite.play_id
        )
        assert source.outcome == "run"
    counters = [cite for cite in picked if cite.kind == "counterexample"]
    assert counters
    assert counters[0].outcome in {"pass", "scramble", "sack"}
    assert tell.direction == "high"


def test_unknown_team_cannot_escape_output_dir(tmp_path: Path) -> None:
    tell = _card_from_tell(make_tell())
    tell = tell.model_copy(update={"team": "../escape"})
    try:
        generate_cards(tell, tmp_path, formats=["square"])
        raise AssertionError("expected refusal")
    except Exception as exc:
        assert "unknown team" in str(exc) or "unvalidated" in str(exc)


def test_capped_citations_do_not_shrink_coverage_label() -> None:
    from nfl_personnel_tell.cards.language import coverage_label

    tell = _card_from_tell(make_tell())
    tell = tell.model_copy(
        update={
            "season": 2025,
            "n": 87,
            "citations": tell.citations[:1],
            "weeks": [1],
            "data_through_week": 22,
        }
    )
    assert coverage_label(tell) == "2025 · through week 22"


def test_select_tell_from_scan_json(tmp_path: Path) -> None:
    good = make_tell()
    bad = make_tell(q_value=0.4, surfaced=False, cue="personnel_22")
    scan = ScanResult(tells=[good], rejected=[bad], family_size=8)
    path = tmp_path / "scan.json"
    path.write_text(json.dumps(scan.model_dump(), default=str), encoding="utf-8")
    tells = load_scan_json(path)
    chosen = select_tell(tells, team="NE")
    assert chosen.surfaced
    assert chosen.q_value <= 0.05
