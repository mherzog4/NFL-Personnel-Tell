"""Predeclared scan grid of situations, cues, and targets."""

from __future__ import annotations

SITUATIONS = (
    "early_down",
    "third_down",
    "third_short",
    "third_medium",
    "third_long",
    "red_zone",
    "goal_to_go",
    "neutral",
)

OFFENSE_TARGETS = ("pass", "screen", "play_action", "rpo")
DEFENSE_TARGETS = ("blitz",)
ALL_TARGETS = OFFENSE_TARGETS + DEFENSE_TARGETS

PERSONNEL_GROUPS = ("10", "11", "12", "13", "21", "22", "00", "20")
FORMATIONS = ("SHOTGUN", "UNDER CENTER", "PISTOL", "EMPTY", "I_FORM", "SINGLEBACK", "JUMBO")

TARGET_COLUMN = {
    "pass": "target_pass",
    "screen": "target_screen",
    "play_action": "target_play_action",
    "rpo": "target_rpo",
    "blitz": "target_blitz",
}
