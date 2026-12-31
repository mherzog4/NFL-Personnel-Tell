"""Markdown report for the Hollins benchmark and 32-team audit."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from nfl_personnel_tell.benchmark.audit import LeagueAudit
from nfl_personnel_tell.benchmark.hollins import SOURCE_STUDY, HollinsBenchmark

ATTRIBUTION = (
    "Play-by-play, participation, FTN charting, players, weekly rosters, schedules, "
    "and snap counts from nflverse. FTN charting and 2023+ participation © FTN Data "
    "via nflverse, licensed CC-BY-SA 4.0. Participation 2016-2022 © NFL Next Gen "
    "Stats via nflverse. Snap counts © Pro Football Reference via nflverse. Derived "
    "tables were modified by NFL-Personnel-Tell (joined, filtered, aggregated, and "
    "scored). This report is nflverse-only and contains no Fantasy Points Data."
)


def _pct(value: float | None) -> str:
    if value is None or value != value:
        return "—"
    return f"{value:.1%}"


def _num(value: float | None, digits: int = 3) -> str:
    if value is None or value != value:
        return "—"
    return f"{value:.{digits}g}"


def _split_line(label: str, split: Any) -> str:
    return (
        f"| {label} | {split.n} | {split.k} | {_pct(split.raw_rate)} | "
        f"{split.n_games} | {split.runs} |"
    )


def render_benchmark_report(
    bench: HollinsBenchmark,
    audit: LeagueAudit | None = None,
    *,
    generated_at: datetime | None = None,
) -> str:
    generated_at = generated_at or datetime.now(UTC)
    off = bench.primary_off
    on = bench.primary_on
    detector = bench.detector_off or {}
    lines = [
        "# Mack Hollins Early-Down 11-Personnel Pass Tell — Live nflverse Benchmark",
        "",
        ATTRIBUTION,
        "",
        f"Generated at {generated_at.strftime('%Y-%m-%d %H:%M UTC')}.",
        f"Season: **{bench.season}**. Team: **NE**. Player: **{bench.player_name}** "
        f"(`{bench.player_id}`).",
        "",
        "## Original source",
        "",
        f"- Author: {SOURCE_STUDY['author']}",
        f"- Published: {SOURCE_STUDY['published']}",
        f"- Post: {SOURCE_STUDY['url']}",
        f"- Index: {SOURCE_STUDY['site']}",
        f"- Claim: {SOURCE_STUDY['claim']}",
        f"- Published counts: **{SOURCE_STUDY['published_k']}/{SOURCE_STUDY['published_n']}** "
        f"({_pct(SOURCE_STUDY['published_rate'])} pass).",
        f"- Pass definition used here: {SOURCE_STUDY['pass_definition_note']}",
        "",
        "## Identity, availability, and primary filters",
        "",
        f"- GSIS ID resolved from nflverse `players` / `rosters_weekly`: `{bench.player_id}`.",
        f"- Games Hollins appeared on an offensive snap: {len(bench.games_played)}.",
        f"- Patriots games he missed: {', '.join(bench.games_missed) or 'none'}.",
        "- Primary cue: New England early downs (1st-2nd), `personnel_group == 11`, "
        "valid 11-man lineup, games Hollins played, Hollins not in `offense_players`.",
        "- Eligible snaps exclude kneels, spikes, special teams, two-point tries, "
        "aborted plays, deleted plays, and plays with no down.",
        "- Pass = dropback or scramble. Designed rush = run. Sacks count as passes.",
        "",
        "### Weekly roster status",
        "",
        "| Week | Team | Status | Position |",
        "| ---: | --- | --- | --- |",
    ]
    for row in bench.roster_status:
        lines.append(
            f"| {row.get('week')} | {row.get('team')} | {row.get('status')} | {row.get('position')} |"
        )

    lines.extend(
        [
            "",
            "## Reproduced split",
            "",
            "| Sample | n | k (passes) | Raw pass rate | Games | Non-passes |",
            "| --- | ---: | ---: | ---: | ---: | ---: |",
            _split_line("Hollins OFF, primary", off),
            _split_line("Hollins ON, primary", on),
            _split_line("NE early-down 11, games played", bench.team_early_11),
            _split_line("NE early downs, all personnel", bench.team_early),
            _split_line("League early-down 11, excluding NE", bench.league_early_11),
            "",
            f"Published benchmark: **54/56**. Reproduced primary split: **{off.k}/{off.n}** "
            f"({_pct(off.raw_rate)}). Hollins-on comparison: **{on.k}/{on.n}** "
            f"({_pct(on.raw_rate)}).",
            "",
            "Counts are **not** forced to 54/56. The reconciliation table records every "
            "definitional variant that changes the numerator or denominator.",
            "",
            "## v1 detector on the same data",
            "",
        ]
    )
    if detector:
        lines.extend(
            [
                f"- Cue: `{detector['cue']}`",
                f"- Situation / target: `{detector['situation']}` / `{detector['target']}`",
                f"- n / k: **{detector['n']} / {detector['k']}**",
                f"- Raw rate: **{_pct(detector['raw_rate'])}**",
                f"- Shrunk posterior rate: **{_pct(detector['shrunk_rate'])}** "
                f"(95% CI {_pct(detector['ci_low'])}-{_pct(detector['ci_high'])})",
                f"- Team baseline: {_pct(detector['team_baseline'])}; "
                f"league baseline: {_pct(detector['league_baseline'])}",
                f"- Complement (Hollins on): {detector['complement_k']}/{detector['complement_n']}",
                f"- p-value: `{_num(detector['p_value'], 4)}`",
                f"- BH-FDR q-value: `{_num(detector['q_value'], 4)}`",
                f"- Rank in the scanned family: **{bench.detector_rank}** of {bench.family_size}",
                f"- Surfaced after filters: **{'yes' if bench.surfaced else 'no'}**",
                f"- Testing family: league-wide scan, {bench.family_size} hypotheses.",
                "",
            ]
        )
        if bench.detector_on:
            on_det = bench.detector_on
            lines.append(
                f"Hollins-on detector row: {on_det['k']}/{on_det['n']} raw {_pct(on_det['raw_rate'])}, "
                f"shrunk {_pct(on_det['shrunk_rate'])}, q `{_num(on_det['q_value'], 4)}`."
            )
            lines.append("")
    else:
        lines.append("The detector did not return a Hollins-off early-down 11-personnel row.")
        lines.append("")

    lines.extend(
        [
            "## Reconciliation versus 54/56",
            "",
            "| Definition | n | k | Raw | Δn vs 56 | Δk vs 54 | Notes |",
            "| --- | ---: | ---: | ---: | ---: | ---: | --- |",
        ]
    )
    for row in bench.reconciliation:
        lines.append(
            f"| {row.definition} | {row.n} | {row.k} | {_pct(row.raw_rate)} | "
            f"{row.delta_n_vs_56:+d} | {row.delta_k_vs_54:+d} | {row.notes} |"
        )

    lines.extend(
        [
            "",
            "### How to read the gap",
            "",
            "- Including weeks Hollins missed (IR / inactive) adds every early-down 11-personnel "
            "snap from those games to the OFF sample.",
            "- `personnel_group == 11` still includes rare 11+OL6 tackle-eligible packages. "
            "Paganetti's Super Bowl note of six Hollins-off early-down snaps matches standard "
            "11 personnel in quarters 1-3, which excludes the Super Bowl tackle-eligible play.",
            "- The public post does not define 'normal early downs' with clock or score cuts. "
            "Two-minute, quarter, neutral-situation, and no-huddle variants are listed above "
            "rather than selected after seeing which one equals 56.",
            "- Scrambles and sacks are pass calls in the v1 engine. Alternative treatments are "
            "shown so a film reviewer can match a different charting rule.",
            "- Participation coverage for 2025 regular season and postseason is complete for "
            "the Patriots games in this extract; missing-lineup snaps are not used for the "
            "player split.",
            "",
            "## Film-verification list",
            "",
            "Data verification: each `game_id` + `play_id` was resolved to a Patriots early-down "
            "11-personnel snap with Hollins off the field in a game he played. "
            "**Film review status: not reviewed.** These citations are ready for coach film; "
            "they are not marked film-verified.",
            "",
            f"Primary OFF sample: {len(bench.film_plays)} snaps. "
            f"Non-pass exceptions: {len(bench.non_pass_exceptions)}.",
            "",
            "### Non-pass exceptions",
            "",
        ]
    )
    if bench.non_pass_exceptions:
        lines.extend(
            [
                "| game_id | play_id | Week | Qtr | Down | Dist | Outcome | Data verified | Film reviewed | Description |",
                "| --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- | --- |",
            ]
        )
        for play in bench.non_pass_exceptions:
            desc = (play.desc or "").replace("|", "/").replace("\n", " ")
            lines.append(
                f"| `{play.game_id}` | {play.play_id} | {play.week} | {play.qtr} | {play.down} | "
                f"{play.ydstogo} | {play.outcome} | yes | no | {desc} |"
            )
    else:
        lines.append("No non-pass exceptions in the primary sample.")

    lines.extend(
        [
            "",
            "### All primary Hollins-off snaps",
            "",
            "| game_id | play_id | Week | Qtr | Down | Dist | Outcome | Data verified | Film reviewed |",
            "| --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |",
        ]
    )
    for play in bench.film_plays:
        lines.append(
            f"| `{play.game_id}` | {play.play_id} | {play.week} | {play.qtr} | {play.down} | "
            f"{play.ydstogo} | {play.outcome} | yes | no |"
        )

    if audit is not None:
        lines.extend(_render_audit(audit))

    lines.extend(["", "## Notes", ""])
    for note in bench.notes:
        lines.append(f"- {note}")
    lines.extend(
        [
            "",
            "## License",
            "",
            "This derived report adapts 2023+ participation and FTN charting and is released "
            "under [CC-BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) with the "
            "attribution above.",
            "",
        ]
    )
    return "\n".join(lines)


def _render_audit(audit: LeagueAudit) -> list[str]:
    null = audit.null
    planted = audit.planted
    holdout = audit.holdout
    lines = [
        "",
        "## 32-team statistical audit",
        "",
        f"Observed league scan: **{len(audit.observed.tells)}** surfaced tells from "
        f"**{audit.observed.family_size}** hypotheses.",
        "",
        "### Null permutations",
        "",
        "Outcomes were shuffled within team x game x down-bucket, preserving situational "
        "structure and game-level grouping. The detector was rerun on each seeded permutation.",
        "",
        f"- Permutations: {null.n_permutations} (seed {null.seed})",
        f"- Observed discoveries: {null.observed_discoveries}",
        f"- Mean null discoveries: {null.mean_null_discoveries:.2f}",
        f"- Max null discoveries: {null.max_null_discoveries}",
        f"- Null discovery counts: {null.league_null_counts}",
        "",
        "| Team | Observed discoveries | Null discoveries across permutations |",
        "| --- | ---: | ---: |",
    ]
    observed_map = {row.team: row.discoveries for row in null.per_team_observed}
    null_map = {row.team: row.discoveries for row in null.per_team_mean_null}
    for team in observed_map:
        mean_null = null_map.get(team, 0) / null.n_permutations if null.n_permutations else 0.0
        lines.append(f"| {team} | {observed_map[team]} | {mean_null:.2f} |")

    lines.extend(
        [
            "",
            "### Planted-tell empirical FDR",
            "",
            "Each simulation starts from a within-game null permutation, then plants a "
            "high early-down 11-personnel pass rate on the OFF split of one high-snap "
            "skill player for NE, KC, BUF, and SF.",
            "",
            f"- Simulations: {planted.n_simulations} (seed {planted.seed})",
            f"- Planted keys: {', '.join(planted.planted_keys) or 'none'}",
            f"- Mean discoveries: {planted.mean_discoveries:.2f}",
            f"- Mean true positives: {planted.mean_true_positives:.2f}",
            f"- Mean false positives: {planted.mean_false_positives:.2f}",
            f"- Empirical FDR after counting planted-team 11-personnel pass complements as related: **{planted.empirical_fdr:.3f}**",
            f"- Strict empirical FDR counting only the four planted cues as true positives: **{planted.strict_empirical_fdr:.3f}**",
            f"- Planted-tell recovery rate: **{planted.recovery_rate:.1%}**",
            "- Planting one player-off split also moves the complementary on-split and overlapping 11-personnel teammates, so those related rows are not treated as false discoveries.",
            "",
            "### Temporal holdout",
            "",
            f"Tells were selected on weeks {holdout.train_weeks[0]}-{holdout.train_weeks[1]} "
            f"and scored on weeks {holdout.test_weeks[0]}-{holdout.test_weeks[1]} without "
            "refitting selection.",
            "",
            f"- Selected on train: {holdout.n_selected}",
            f"- Evaluated on holdout (n>0): {holdout.n_evaluated}",
            f"- Direction match rate: {_pct(holdout.direction_match_rate)}",
            f"- Mean |holdout raw - train shrunk|: {_pct(holdout.mean_abs_calibration_error)}",
            f"- Mean train shrunk rate: {_pct(holdout.mean_train_shrunk)}",
            f"- Mean holdout raw rate: {_pct(holdout.mean_holdout_raw)}",
            "",
        ]
    )
    if holdout.tells:
        lines.extend(
            [
                "| Team | Cue | Situation | Target | Train n | Train shrunk | Holdout n | Holdout raw | Direction match |",
                "| --- | --- | --- | --- | ---: | ---: | ---: | ---: | --- |",
            ]
        )
        for row in holdout.tells[:25]:
            match = "—" if row.direction_match is None else ("yes" if row.direction_match else "no")
            lines.append(
                f"| {row.team} | `{row.cue}` | {row.situation} | {row.target} | {row.train_n} | "
                f"{_pct(row.train_shrunk)} | {row.holdout_n} | {_pct(row.holdout_raw)} | {match} |"
            )
        if len(holdout.tells) > 25:
            lines.append(
                f"| … | {len(holdout.tells) - 25} additional holdout rows omitted | | | | | | | |"
            )

    lines.extend(
        [
            "",
            "### Sensitivity",
            "",
            "| Variant | min_n | q | Player cues | Require appearance | Discoveries | Family | Hollins tell surfaced |",
            "| --- | ---: | ---: | ---: | --- | ---: | ---: | --- |",
        ]
    )
    for row in audit.sensitivity:
        hollins = "—" if row.hollins_surfaced is None else ("yes" if row.hollins_surfaced else "no")
        lines.append(
            f"| {row.label} | {row.min_n} | {row.q_threshold:.2f} | {row.max_player_cues} | "
            f"{'yes' if row.player_require_appearance else 'no'} | {row.discoveries} | "
            f"{row.family_size} | {hollins} |"
        )

    lines.extend(
        [
            "",
            "### Top surfaced league-wide tells",
            "",
            "| Team | Cue | Situation | Target | n | k | Raw | Shrunk | 95% CI | q | Citations |",
            "| --- | --- | --- | --- | ---: | ---: | ---: | ---: | --- | ---: | --- |",
        ]
    )
    for tell in audit.top_tells:
        cites = ", ".join(f"`{c}`" for c in tell["citations"][:4])
        lines.append(
            f"| {tell['team']} | `{tell['cue']}` | {tell['situation']} | {tell['target']} | "
            f"{tell['n']} | {tell['k']} | {_pct(tell['raw_rate'])} | {_pct(tell['shrunk_rate'])} | "
            f"{_pct(tell['ci_low'])}-{_pct(tell['ci_high'])} | {_num(tell['q_value'], 3)} | {cites} |"
        )
    return lines
