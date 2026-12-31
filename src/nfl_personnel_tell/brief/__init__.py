"""Weekly 1-page coach-ready scouting brief generator."""

from nfl_personnel_tell.brief.export import export_brief
from nfl_personnel_tell.brief.generate import generate_brief
from nfl_personnel_tell.brief.models import BriefDocument

__all__ = ["BriefDocument", "export_brief", "generate_brief"]
