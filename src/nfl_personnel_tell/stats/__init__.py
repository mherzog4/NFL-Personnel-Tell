"""Hierarchical shrinkage, hypothesis tests, and FDR control."""

from nfl_personnel_tell.stats.engine import evaluate_counts, evaluate_tell
from nfl_personnel_tell.stats.fdr import benjamini_hochberg
from nfl_personnel_tell.stats.shrinkage import shrink_rate

__all__ = [
    "benjamini_hochberg",
    "evaluate_counts",
    "evaluate_tell",
    "shrink_rate",
]
