"""Export tells to JSON, CSV, and coach-ready Markdown."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from nfl_personnel_tell.models import ScanResult, Tell

CSV_FIELDS = [
    "team",
    "season",
    "target",
    "dimension",
    "cue",
    "situation",
    "direction",
    "n",
    "k",
    "n_games",
    "raw_rate",
    "shrunk_rate",
    "ci_low",
    "ci_high",
    "team_baseline",
    "league_baseline",
    "lift_vs_team",
    "p_value",
    "q_value",
    "complement_n",
    "family_size",
    "testing_family",
    "citation_keys",
]


def _citation_keys(tell: Tell) -> str:
    return ";".join(f"{c.game_id}:{c.play_id}" for c in tell.citations)


def tell_to_row(tell: Tell) -> dict[str, object]:
    return {
        "team": tell.team,
        "season": tell.season,
        "target": tell.target,
        "dimension": tell.dimension,
        "cue": tell.cue,
        "situation": tell.situation,
        "direction": tell.direction,
        "n": tell.n,
        "k": tell.k,
        "n_games": tell.n_games,
        "raw_rate": round(tell.raw_rate, 6),
        "shrunk_rate": round(tell.shrunk_rate, 6),
        "ci_low": round(tell.ci_low, 6),
        "ci_high": round(tell.ci_high, 6),
        "team_baseline": round(tell.team_baseline, 6),
        "league_baseline": round(tell.league_baseline, 6),
        "lift_vs_team": round(tell.lift_vs_team, 6),
        "p_value": tell.p_value,
        "q_value": tell.q_value,
        "complement_n": tell.complement_n,
        "family_size": tell.family_size,
        "testing_family": tell.testing_family,
        "citation_keys": _citation_keys(tell),
    }


def render_markdown(result: ScanResult, *, max_citations: int = 12) -> str:
    lines = [
        "# NFL Personnel Tell Brief",
        "",
        result.attribution,
        "",
        f"Testing family: `{result.testing_family}` ({result.family_size} hypotheses).",
        f"Eligible snaps: {result.coverage.eligible_snaps}.",
        "",
    ]
    if result.coverage.skipped_targets:
        lines.append(
            "Skipped targets (charting unavailable): " + ", ".join(result.coverage.skipped_targets)
        )
        lines.append("")
    if not result.tells:
        lines.append("No tells cleared shrinkage, lift, and FDR filters.")
        lines.append("")
        return "\n".join(lines)

    lines.extend(
        [
            "| Team | Cue | Situation | Target | n | k | Raw | Shrunk | 95% CI | Team base | League base | Lift | p | q |",
            "| --- | --- | --- | --- | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for tell in result.tells:
        lines.append(
            f"| {tell.team} | {tell.cue} | {tell.situation} | {tell.target} | {tell.n} | {tell.k} | "
            f"{tell.raw_rate:.1%} | {tell.shrunk_rate:.1%} | "
            f"{tell.ci_low:.1%}-{tell.ci_high:.1%} | {tell.team_baseline:.1%} | "
            f"{tell.league_baseline:.1%} | {tell.lift_vs_team:+.1%} | "
            f"{tell.p_value:.3g} | {tell.q_value:.3g} |"
        )
    lines.append("")
    lines.append("## Film citations")
    lines.append("")
    for tell in result.tells:
        lines.append(f"### {tell.team} · {tell.cue} · {tell.situation} · {tell.target}")
        lines.append("")
        shown = tell.citations[:max_citations]
        for cite in shown:
            desc = (cite.desc or "").replace("|", "/")
            lines.append(
                f"- `{cite.game_id}` play `{cite.play_id}` "
                f"(W{cite.week} Q{cite.qtr} {cite.down}&{cite.ydstogo}): {desc}"
            )
        extra = len(tell.citations) - len(shown)
        if extra > 0:
            lines.append(f"- … {extra} additional cited plays in the JSON export")
        lines.append("")
    return "\n".join(lines)


def export_scan(
    result: ScanResult,
    out_dir: Path | str,
    *,
    formats: list[str] | None = None,
    include_rejected: bool = True,
) -> dict[str, Path]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    formats = formats or ["json", "csv", "md"]
    written: dict[str, Path] = {}

    if "json" in formats:
        path = out / "tells.json"
        payload = result.model_dump()
        if not include_rejected:
            payload["rejected"] = []
        path.write_text(json.dumps(payload, indent=2, default=str))
        written["json"] = path

    if "csv" in formats:
        path = out / "tells.csv"
        with path.open("w", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=CSV_FIELDS)
            writer.writeheader()
            for tell in result.tells:
                writer.writerow(tell_to_row(tell))
        written["csv"] = path

    if "md" in formats:
        path = out / "tells.md"
        path.write_text(render_markdown(result))
        written["md"] = path

    return written
