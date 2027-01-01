"""League-in-cue surprise ranking and structural-prior filters."""

from __future__ import annotations

from nfl_personnel_tell.config import ScanConfig
from nfl_personnel_tell.explorer.demo import build_demo_features
from nfl_personnel_tell.explorer.export import explorer_tell
from nfl_personnel_tell.explorer.league import (
    STRUCTURAL_LIFT_THRESHOLD,
    annotate_tells,
    is_structural_prior,
    league_cue_rate,
    select_top_league_tells,
)
from nfl_personnel_tell.explorer.schema import ExplorerTell, SituationFacets
from nfl_personnel_tell.explorer.teams import NFL_TEAMS
from nfl_personnel_tell.scanner.scan import scan_features


def _tell(**overrides: object) -> ExplorerTell:
    payload = {
        "id": "NE|2026|formation_EMPTY|early_down|pass|high",
        "team": "NE",
        "season": 2026,
        "unit": "offense",
        "target": "pass",
        "dimension": "formation",
        "cue_type": "formation",
        "cue": "formation_EMPTY",
        "cue_plain": "empty backfield",
        "situation": "early_down",
        "situation_plain": "early downs (1st-2nd)",
        "facets": SituationFacets(down="early"),
        "direction": "high",
        "predicted_call": "pass",
        "n": 22,
        "k": 20,
        "n_games": 11,
        "raw_rate": 0.91,
        "shrunk_rate": 0.91,
        "ci_low": 0.72,
        "ci_high": 0.98,
        "team_baseline": 0.53,
        "league_baseline": 0.54,
        "lift_vs_team": 0.38,
        "p_value": 1e-5,
        "q_value": 1.75e-5,
        "complement_n": 200,
        "complement_k": 90,
        "family_size": 100,
        "testing_family": "league",
        "citation_count": 1,
        "citations": [],
    }
    payload.update(overrides)
    return ExplorerTell.model_validate(payload)


def test_empty_backfield_pass_is_a_structural_prior() -> None:
    tell = _tell()
    assert is_structural_prior(tell, 0.91)
    near_league = tell.model_copy(
        update={
            "league_baseline": 0.90,
            "league_cue_rate": 0.90,
            "league_cue_lift": 0.01,
            "abs_league_cue_lift": 0.01,
            "structural_prior": True,
        }
    )
    annotated = annotate_tells([near_league], None)[0]
    assert annotated.default_visible is False


def test_structural_prior_stays_visible_when_team_is_a_league_outlier() -> None:
    tell = _tell(shrunk_rate=0.99, raw_rate=1.0)
    annotated = annotate_tells(
        [
            tell.model_copy(
                update={
                    "league_baseline": 0.54,
                }
            )
        ],
        None,
    )[0]
    # Without features the league-in-cue rate falls back to the situational
    # league baseline, so a 99% empty-pass rate is a genuine outlier.
    assert annotated.abs_league_cue_lift >= STRUCTURAL_LIFT_THRESHOLD
    assert annotated.default_visible is True


def test_demo_export_ranks_hollins_and_hides_obvious_empty_pass() -> None:
    features = build_demo_features()
    result = scan_features(
        features,
        teams=list(NFL_TEAMS),
        season=2025,
        config=ScanConfig(min_n=20, min_games=3),
    )
    tells = [
        explorer_tell(tell, {}, max_citations=4)
        for tell in result.tells
        if tell.team == "NE" and tell.surfaced
    ]
    annotated = annotate_tells(tells, features)
    hollins = [
        tell
        for tell in annotated
        if (
            "Hollins" in tell.cue_plain
            and "off the field" in tell.cue_plain
            and tell.situation == "early_down"
        )
    ]
    assert hollins
    assert hollins[0].default_visible
    assert hollins[0].league_cue_rate > 0
    visible = [tell for tell in annotated if tell.default_visible]
    assert visible
    assert (
        "Hollins" in visible[0].cue_plain or visible[0].surprise_score >= hollins[0].surprise_score
    )
    obvious_empty = [
        tell
        for tell in annotated
        if tell.cue == "formation_EMPTY" and tell.target == "pass" and tell.direction == "high"
    ]
    for tell in obvious_empty:
        if tell.abs_league_cue_lift < STRUCTURAL_LIFT_THRESHOLD:
            assert tell.default_visible is False


def test_top_league_tells_caps_team_and_cue_repeats() -> None:
    rows = []
    for idx, team in enumerate(["LA", "LA", "LA", "LA", "CAR", "DAL", "NE"]):
        rows.append(
            _tell(
                id=f"{team}|{idx}",
                team=team,
                cue="formation_PISTOL" if team == "CAR" else "motion_yes",
                cue_plain="pistol" if team == "CAR" else "pre-snap motion",
                target="rpo" if team == "CAR" else "play_action",
                predicted_call="RPO" if team == "CAR" else "play-action",
                dimension="formation" if team == "CAR" else "motion",
                cue_type="formation" if team == "CAR" else "motion",
                shrunk_rate=0.55 - idx * 0.01,
                league_baseline=0.10,
                surprise_score=0.4 - idx * 0.01,
                default_visible=True,
                structural_prior=False,
                abs_league_cue_lift=0.4,
            )
        )
    picked = select_top_league_tells(rows, limit=25, per_team=3)
    assert sum(1 for tell in picked if tell.team == "LA") <= 3
    assert any(tell.team == "CAR" for tell in picked)
    assert all(tell.citations == [] for tell in picked)


def test_league_cue_rate_uses_the_exact_formation_and_situation() -> None:
    features = build_demo_features()
    empty_rate = league_cue_rate(
        features,
        cue="formation_EMPTY",
        situation="early_down",
        target="pass",
        unit="offense",
        fallback=0.5,
    )
    shotgun_rate = league_cue_rate(
        features,
        cue="formation_SHOTGUN",
        situation="early_down",
        target="pass",
        unit="offense",
        fallback=0.5,
    )
    assert 0.0 <= empty_rate <= 1.0
    assert 0.0 <= shotgun_rate <= 1.0
    player_rate = league_cue_rate(
        features,
        cue="player_off:00-0033555:Mack Hollins|personnel_11",
        situation="early_down",
        target="pass",
        unit="offense",
        fallback=0.5,
    )
    personnel_rate = league_cue_rate(
        features,
        cue="personnel_11",
        situation="early_down",
        target="pass",
        unit="offense",
        fallback=0.5,
    )
    assert player_rate == personnel_rate
