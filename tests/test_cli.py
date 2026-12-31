"""CLI export path using a local feature table."""

from __future__ import annotations

import json
from pathlib import Path

from nfl_personnel_tell.cli import main
from tests.conftest import build_hollins_features


def test_cli_scan_from_features_exports_json_csv_md(tmp_path: Path) -> None:
    features_path = tmp_path / "features.parquet"
    build_hollins_features().write_parquet(features_path)
    out_dir = tmp_path / "out"
    code = main(
        [
            "scan",
            "--from-features",
            str(features_path),
            "--team",
            "NE",
            "--out-dir",
            str(out_dir),
            "--formats",
            "json",
            "csv",
            "md",
        ]
    )
    assert code == 0
    payload = json.loads((out_dir / "tells.json").read_text())
    assert "tells" in payload
    assert payload["attribution"]
    assert (out_dir / "tells.csv").exists()
    markdown = (out_dir / "tells.md").read_text()
    assert "NFL Personnel Tell Brief" in markdown
    assert "CC-BY-SA 4.0" in markdown
    if payload["tells"]:
        top = payload["tells"][0]
        for field in (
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
        ):
            assert field in top
        assert top["citations"]
        assert "game_id" in top["citations"][0]
        assert "play_id" in top["citations"][0]


def test_cli_check_boundary(tmp_path: Path) -> None:
    code = main(["check-boundary", "--root", str(tmp_path)])
    assert code == 0


def test_cli_from_features_honors_week_window(tmp_path: Path) -> None:
    features_path = tmp_path / "features.parquet"
    build_hollins_features().write_parquet(features_path)
    out_dir = tmp_path / "out"
    code = main(
        [
            "scan",
            "--from-features",
            str(features_path),
            "--team",
            "NE",
            "--weeks",
            "1-1",
            "--min-n",
            "5",
            "--min-games",
            "1",
            "--out-dir",
            str(out_dir),
            "--formats",
            "json",
        ]
    )
    assert code == 0
    payload = json.loads((out_dir / "tells.json").read_text())
    for tell in payload["tells"] + payload["rejected"]:
        for cite in tell["citations"]:
            assert cite["week"] == 1
