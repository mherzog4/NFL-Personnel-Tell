"""Plain-language cue, situation, call, and football-prep copy."""

from __future__ import annotations

from nfl_personnel_tell.models import Tell

SITUATION_PLAIN = {
    "early_down": "early downs (1st-2nd)",
    "third_down": "3rd down",
    "third_short": "3rd-and-short (1-3)",
    "third_medium": "3rd-and-medium (4-6)",
    "third_long": "3rd-and-long (7+)",
    "red_zone": "red zone",
    "goal_to_go": "goal-to-go",
    "neutral": "neutral situations",
    "backed_up": "backed up",
}

FORMATION_PLAIN = {
    "SHOTGUN": "shotgun",
    "UNDER CENTER": "under center",
    "PISTOL": "pistol",
    "EMPTY": "empty backfield",
    "I_FORM": "I-formation",
    "SINGLEBACK": "singleback",
    "JUMBO": "jumbo / extra OL",
}

TARGET_HIGH = {
    "pass": "pass",
    "screen": "screen",
    "play_action": "play-action",
    "rpo": "RPO",
    "blitz": "blitz",
}

TARGET_LOW = {
    "pass": "run",
    "screen": "no screen",
    "play_action": "no play-action",
    "rpo": "no RPO",
    "blitz": "no blitz",
}


def situation_plain(situation: str) -> str:
    return SITUATION_PLAIN.get(situation, situation.replace("_", " "))


def predicted_call(tell: Tell) -> str:
    table = TARGET_HIGH if tell.direction == "high" else TARGET_LOW
    return table.get(tell.target, tell.target.replace("_", " "))


def _personnel_label(token: str) -> str:
    group = token.replace("personnel_", "").replace("opp_", "")
    if group.isdigit() and len(group) == 2:
        return f"{group} personnel"
    return token.replace("_", " ")


def cue_plain(cue: str) -> str:
    if cue.startswith("player_off:") or cue.startswith("player_on:"):
        side, rest = cue.split(":", 1)
        player_part, _, pkg = rest.partition("|")
        _player_id, _, name = player_part.partition(":")
        label = " ".join(name.split()) or _player_id
        status = "off the field" if side == "player_off" else "on the field"
        package = _personnel_label(pkg) if pkg else "that package"
        return f"{label} {status} in {package}"
    if "&" in cue:
        left, right = cue.split("&", 1)
        return f"{cue_plain(left)} with {cue_plain(right)}"
    if cue.startswith("opp_personnel_"):
        return f"opponent {_personnel_label(cue)}"
    if cue.startswith("personnel_"):
        return _personnel_label(cue)
    if cue.startswith("formation_"):
        key = cue.removeprefix("formation_")
        return FORMATION_PLAIN.get(key, key.replace("_", " ").lower())
    if cue in {"motion_yes", "opp_motion_yes"}:
        prefix = "opponent " if cue.startswith("opp_") else ""
        return f"{prefix}pre-snap motion"
    if cue == "motion_no":
        return "no pre-snap motion"
    return cue.replace("_", " ")


def _package_phrase(tell: Tell) -> str:
    cue = tell.cue
    if "personnel_" in cue:
        group = cue.rsplit("personnel_", 1)[-1]
        if group.isdigit():
            return f"{group} personnel"
    plain = cue_plain(cue)
    if "personnel" in plain:
        return plain
    return "the same personnel package"


def self_scout_suggestion(tell: Tell) -> str:
    package = _package_phrase(tell)
    call = predicted_call(tell)
    if tell.target == "pass" and tell.direction == "high":
        return (
            f"Disguise it: mix in play-action and under-center runs from {package} "
            "so the defense cannot sit on the dropback."
        )
    if tell.target == "pass" and tell.direction == "low":
        return (
            f"Break the run key: throw play-action and quick game from {package} "
            "before they load the box unpunished."
        )
    if tell.target == "play_action" and tell.direction == "high":
        look = package if package == "the same personnel package" else f"the same {package} look"
        return (
            f"Keep the run fake honest, then show {look} without "
            "play-action so the second-level defenders cannot jump the boot."
        )
    if tell.target == "screen" and tell.direction == "high":
        return (
            "Do not live in the screen on this cue. Call a dropback or designed run "
            f"from {package} so the overhang cannot sit on the smoke."
        )
    if tell.target == "rpo" and tell.direction == "high":
        return (
            f"Give them a true dropback and a true run from {package}; do not let "
            "the RPO become the only conflict they have to defend."
        )
    if tell.target == "blitz" and tell.direction == "high":
        return (
            "Disguise the pressure: show the same front, then drop or mug from a "
            "different picture so the offense cannot key the extra rusher."
        )
    if tell.target == "blitz" and tell.direction == "low":
        return (
            "They are seeing coverage on this cue. Mix in a simulated pressure or "
            "a late mug so the offense cannot sit on the four-man rush."
        )
    return (
        f"Change the call without changing the picture: show {package} and mix in "
        f"the opposite of the {call} tendency."
    )


def opponent_prep_note(tell: Tell, *, our_team: str) -> str:
    call = predicted_call(tell)
    situation = situation_plain(tell.situation)
    if tell.target == "blitz" and tell.direction == "high":
        return (
            f"{our_team} offense: expect extra rushers on {situation}. Identify the "
            "mike, keep the back in, and have a hot throw tagged."
        )
    if tell.target == "blitz" and tell.direction == "low":
        return (
            f"{our_team} offense: this cue is a coverage tell, not a pressure tell. "
            "Stay patient and work the sticks."
        )
    if tell.target == "pass" and tell.direction == "high":
        return (
            f"{our_team} defense: on {situation}, play pass-first from this cue. "
            "Match personnel, disguise the shell, and tackle the catch."
        )
    if tell.target == "pass" and tell.direction == "low":
        return (
            f"{our_team} defense: this is a run cue on {situation}. Fit the run, "
            "spill or box depending on the scheme, and stay honest vs play-action."
        )
    if tell.target == "play_action" and tell.direction == "high":
        return (
            f"{our_team} defense: honor the run fake on {situation}, then plaster "
            "the leak and the shot. Do not bite the first step blindly."
        )
    if tell.target == "screen" and tell.direction == "high":
        return (
            f"{our_team} defense: look for the screen on {situation}. Squeeze the "
            "overhang and rally to the throwback side."
        )
    if tell.target == "rpo" and tell.direction == "high":
        return (
            f"{our_team} defense: conflict player must stay square on {situation}. "
            "Do not both scrape and carry the glance."
        )
    return (
        f"{our_team} prep: treat {cue_plain(tell.cue)} on {situation} as a {call} "
        "lean and confirm it on the first series of film."
    )
