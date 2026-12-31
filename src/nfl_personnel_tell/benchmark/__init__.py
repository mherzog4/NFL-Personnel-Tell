"""Live-data benchmark reproduction and league-wide detector audits."""

from nfl_personnel_tell.benchmark.hollins import (
    HOLLINS_NAME,
    SOURCE_STUDY,
    resolve_hollins_gsis_id,
    run_hollins_benchmark,
)
from nfl_personnel_tell.benchmark.report import render_benchmark_report

__all__ = [
    "HOLLINS_NAME",
    "SOURCE_STUDY",
    "render_benchmark_report",
    "resolve_hollins_gsis_id",
    "run_hollins_benchmark",
]
