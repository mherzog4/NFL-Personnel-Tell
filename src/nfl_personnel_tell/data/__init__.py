"""nflverse ingestion, caching, joins, and data-boundary checks."""

from nfl_personnel_tell.data.boundary import assert_nflverse_only, scan_repo_boundary
from nfl_personnel_tell.data.join import join_play_tables, normalize_keys
from nfl_personnel_tell.data.loader import NflverseLoader, load_season_bundle
from nfl_personnel_tell.data.normalize import normalize_play_frame

__all__ = [
    "NflverseLoader",
    "assert_nflverse_only",
    "join_play_tables",
    "load_season_bundle",
    "normalize_keys",
    "normalize_play_frame",
    "scan_repo_boundary",
]
