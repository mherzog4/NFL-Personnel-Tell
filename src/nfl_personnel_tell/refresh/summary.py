"""Run summary and audit log written in Eastern Time."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field


class RunSummary(BaseModel):
    status: str
    season: int
    ingestion_time_et: str
    finished_at_et: str
    latest_completed_week: int | None = None
    upcoming_week: int | None = None
    latest_processed_games: list[str] = Field(default_factory=list)
    coverage: dict[str, Any] = Field(default_factory=dict)
    brief_count: int = 0
    snapshot_id: str | None = None
    data_mode: str = "complete"
    partial: bool = False
    dry_run: bool = False
    promoted: bool = False
    warnings: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)
    idempotent_noop: bool = False

    def to_markdown(self) -> str:
        lines = [
            "# Weekly nflverse refresh summary",
            "",
            f"- Status: `{self.status}`",
            f"- Season: {self.season}",
            f"- Ingestion time: {self.ingestion_time_et}",
            f"- Finished: {self.finished_at_et}",
            f"- Latest completed week: {self.latest_completed_week}",
            f"- Upcoming week: {self.upcoming_week if self.upcoming_week is not None else 'none'}",
            f"- Latest processed games: {len(self.latest_processed_games)}",
            f"- Generated briefs: {self.brief_count}",
            f"- Snapshot: {self.snapshot_id or 'none'}",
            f"- Data mode: {self.data_mode}",
            f"- Partial: {self.partial}",
            f"- Dry run: {self.dry_run}",
            f"- Promoted: {self.promoted}",
            f"- Idempotent no-op: {self.idempotent_noop}",
            "",
            "## Coverage",
            "",
        ]
        for name, item in self.coverage.items():
            weeks = item.get("weeks") if isinstance(item, dict) else None
            rows = item.get("rows") if isinstance(item, dict) else None
            lines.append(f"- `{name}`: rows={rows} weeks={weeks}")
        if self.warnings:
            lines.extend(["", "## Warnings", ""])
            lines.extend(f"- {item}" for item in self.warnings)
        if self.errors:
            lines.extend(["", "## Errors", ""])
            lines.extend(f"- {item}" for item in self.errors)
        if self.notes:
            lines.extend(["", "## Notes", ""])
            lines.extend(f"- {item}" for item in self.notes)
        lines.append("")
        return "\n".join(lines)


def write_summary(summary: RunSummary, *directories: Path) -> list[Path]:
    written: list[Path] = []
    payload = json.dumps(summary.model_dump(), indent=2, sort_keys=True)
    markdown = summary.to_markdown()
    for directory in directories:
        directory.mkdir(parents=True, exist_ok=True)
        json_path = directory / "run_summary.json"
        md_path = directory / "run_summary.md"
        json_path.write_text(payload)
        md_path.write_text(markdown)
        written.extend([json_path, md_path])
    return written
