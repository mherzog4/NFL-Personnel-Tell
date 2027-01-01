"""Explorer snapshot schema, chunk integrity, and data-boundary checks."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from nfl_personnel_tell.cli import main
from nfl_personnel_tell.config import ScanConfig
from nfl_personnel_tell.data.boundary import scan_repo_boundary
from nfl_personnel_tell.explorer.citations import opponent_from_game_id
from nfl_personnel_tell.explorer.demo import build_demo_features
from nfl_personnel_tell.explorer.export import FDR_NOTE, export_explorer_snapshot
from nfl_personnel_tell.explorer.schema import ExplorerManifest, TeamChunk
from nfl_personnel_tell.explorer.teams import NFL_TEAMS
from nfl_personnel_tell.models import ScanResult
from nfl_personnel_tell.scanner.scan import scan_features

REQUIRED_TELL_FIELDS = (
    "n",
    "k",
    "raw_rate",
    "shrunk_rate",
    "ci_low",
    "ci_high",
    "team_baseline",
    "league_baseline",
    "p_value",
    "q_value",
    "citations",
)


@pytest.fixture(scope="module")
def demo_scan() -> tuple[object, ScanResult]:
    features = build_demo_features()
    result = scan_features(
        features,
        teams=list(NFL_TEAMS),
        season=2025,
        config=ScanConfig(min_n=20, min_games=3),
    )
    return features, result


def _export_demo(tmp_path: Path, demo_scan: tuple[object, ScanResult]) -> tuple[Path, ScanResult]:
    features, result = demo_scan
    export_explorer_snapshot(
        result,
        tmp_path,
        features=features,  # type: ignore[arg-type]
        snapshot_id="demo-2025",
        demo=True,
        demo_note="fixture demo",
        source="fixture",
    )
    return tmp_path, result


def test_opponent_from_game_id() -> None:
    assert opponent_from_game_id("2025_01_LV_NE", "NE") == "LV"
    assert opponent_from_game_id("2025_01_LV_NE", "LV") == "NE"


def test_exporter_schema_chunks_and_attribution(
    tmp_path: Path, demo_scan: tuple[object, ScanResult]
) -> None:
    out, result = _export_demo(tmp_path, demo_scan)
    manifest = ExplorerManifest.model_validate(json.loads((out / "manifest.json").read_text()))
    assert manifest.schema_version == 1
    assert manifest.generated_at_et.endswith(" ET")
    assert manifest.fdr_note == FDR_NOTE
    assert "recomputes" in manifest.fdr_note
    assert len(manifest.teams) == 32
    assert {team.abbr for team in manifest.teams} == set(NFL_TEAMS)
    licenses = {item["id"] for item in manifest.attribution.licenses}
    assert licenses == {"CC-BY-4.0", "CC-BY-SA-4.0"}
    assert "nflverse" in manifest.attribution.statement
    assert "FTN Data" in manifest.attribution.statement
    assert "modified" in manifest.attribution.modifications.lower()
    assert manifest.attribution.repo_url.endswith("NFL-Personnel-Tell")
    assert manifest.data_through_week is not None
    assert manifest.top_league_tells
    assert all(tell.default_visible for tell in manifest.top_league_tells)
    assert all(tell.citations == [] for tell in manifest.top_league_tells)
    obvious = [
        tell
        for tell in manifest.top_league_tells
        if tell.cue in {"formation_EMPTY", "formation_SHOTGUN"}
        and tell.target == "pass"
        and tell.direction == "high"
        and tell.abs_league_cue_lift < 0.12
    ]
    assert obvious == []

    surfaced = {(tell.team, tell.cue, tell.situation, tell.target): tell for tell in result.tells}
    hollins_found = False
    for team in NFL_TEAMS:
        chunk_path = out / "teams" / f"{team}.json"
        assert chunk_path.exists()
        chunk = TeamChunk.model_validate(json.loads(chunk_path.read_text()))
        assert chunk.team == team
        assert chunk.snapshot_id == manifest.snapshot_id
        summary = next(item for item in manifest.teams if item.abbr == team)
        assert summary.tell_count == len(chunk.tells)
        assert summary.chunk == f"teams/{team}.json"
        for tell in chunk.tells:
            payload = tell.model_dump()
            for field in REQUIRED_TELL_FIELDS:
                assert field in payload
            source = surfaced[(tell.team, tell.cue, tell.situation, tell.target)]
            assert tell.q_value == source.q_value
            assert tell.n == source.n
            assert tell.raw_rate == source.raw_rate
            assert tell.shrunk_rate == source.shrunk_rate
            assert tell.citations
            cite = tell.citations[0]
            assert cite.game_id
            assert cite.play_id
            if (
                tell.team == "NE"
                and tell.target == "pass"
                and tell.situation == "early_down"
                and "Mack Hollins" in tell.cue_plain
                and "off the field" in tell.cue_plain
            ):
                hollins_found = True
                assert tell.n >= 50
                assert tell.raw_rate > 0.9
    assert hollins_found
    assert scan_repo_boundary(out) == []


def test_cli_explorer_export_demo(tmp_path: Path) -> None:
    code = main(["explorer-export", "--demo", "--out-dir", str(tmp_path), "--snapshot-id", "demo"])
    assert code == 0
    manifest = json.loads((tmp_path / "manifest.json").read_text())
    assert manifest["demo"] is True
    assert len(list((tmp_path / "teams").glob("*.json"))) == 32
    ne = json.loads((tmp_path / "teams" / "NE.json").read_text())
    assert any("Hollins" in tell["cue_plain"] for tell in ne["tells"])


def test_cli_explorer_export_from_scan(
    tmp_path: Path, demo_scan: tuple[object, ScanResult]
) -> None:
    features, result = demo_scan
    features_path = tmp_path / "features.parquet"
    features.write_parquet(features_path)  # type: ignore[union-attr]
    scan_path = tmp_path / "tells.json"
    scan_path.write_text(result.model_dump_json())
    out = tmp_path / "explorer"
    code = main(
        [
            "explorer-export",
            "--from-scan",
            str(scan_path),
            "--from-features",
            str(features_path),
            "--out-dir",
            str(out),
        ]
    )
    assert code == 0
    kc = json.loads((out / "teams" / "KC.json").read_text())
    assert kc["team"] == "KC"
    if kc["tells"]:
        cite = kc["tells"][0]["citations"][0]
        assert cite["opponent"]
        assert "formation" in cite
        assert "outcome" in cite


def test_committed_default_snapshot_is_partial_2026_with_2025_selectable() -> None:
    root = Path(__file__).resolve().parents[1] / "web" / "public" / "data"
    manifest = json.loads((root / "manifest.json").read_text())
    assert manifest["default_snapshot"].startswith("2026-")
    assert manifest["partial"] is True
    assert manifest["data_mode"] == "partial_ftn_only"
    assert manifest["data_through_week"] == 16
    labels = [item["label"] for item in manifest["snapshots"]]
    assert any("2026" in label and "participation pending" in label for label in labels)
    assert any(item["id"] == "2025-w22" for item in manifest["snapshots"])
    ne_2026 = json.loads((root / "teams" / "NE.json").read_text())
    assert ne_2026["snapshot_id"] == manifest["snapshot_id"]
    assert all(not tell["cue"].startswith("player_") for tell in ne_2026["tells"])
    assert manifest.get("top_league_tells")
    default_2026 = [
        tell for tell in manifest["top_league_tells"] if tell.get("default_visible", True)
    ]
    assert default_2026
    assert all(
        not (
            tell["cue"] in {"formation_EMPTY", "formation_SHOTGUN"}
            and tell["target"] == "pass"
            and tell["direction"] == "high"
            and tell.get("abs_league_cue_lift", 0) < 0.12
        )
        for tell in default_2026
    )
    ne_2025 = json.loads((root / "snapshots" / "2025-w22" / "teams" / "NE.json").read_text())
    assert ne_2025["snapshot_id"] == "2025-w22"
    assert any("Hollins" in tell["cue_plain"] for tell in ne_2025["tells"])
    visible_2025 = [tell for tell in ne_2025["tells"] if tell.get("default_visible", True)]
    assert visible_2025
    assert "Hollins" in visible_2025[0]["cue_plain"]


def test_export_rejects_forbidden_markers(
    tmp_path: Path, demo_scan: tuple[object, ScanResult]
) -> None:
    out, _ = _export_demo(tmp_path, demo_scan)
    bad = out / "teams" / "NE.json"
    payload = json.loads(bad.read_text())
    payload["attribution"] = "fantasy_points leak"
    bad.write_text(json.dumps(payload))
    violations = scan_repo_boundary(out)
    assert violations
