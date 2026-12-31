import { formatPct } from "./filters";
import type { ExplorerTell, SnapshotInfo } from "./types";

const CALL_NOUN: Record<string, string> = {
  pass: "a pass",
  run: "a run",
  "play-action": "play-action",
  "no play-action": "no play-action",
  screen: "a screen",
  "no screen": "no screen",
  RPO: "an RPO",
  "no RPO": "no RPO",
  blitz: "a blitz",
  "no blitz": "no blitz",
};

const CALL_VERB: Record<string, string> = {
  pass: "throw",
  run: "run",
  "play-action": "use play-action",
  "no play-action": "skip play-action",
  screen: "throw a screen",
  "no screen": "avoid the screen",
  RPO: "run an RPO",
  "no RPO": "skip the RPO",
  blitz: "blitz",
  "no blitz": "hold the blitz",
};

export function snapshotOptionLabel(snapshot: SnapshotInfo): string {
  if (snapshot.season === 2026 && snapshot.data_through_week != null) {
    return `2026 · Wks 1–${snapshot.data_through_week}`;
  }
  if (snapshot.season === 2025 && snapshot.data_through_week != null) {
    return `2025 · Wk ${snapshot.data_through_week}`;
  }
  return snapshot.label;
}

export function displayCue(cuePlain: string): string {
  if (!cuePlain) return "This look";
  return cuePlain.charAt(0).toUpperCase() + cuePlain.slice(1);
}

export function situationPhrase(situationPlain: string): string {
  const value = situationPlain.trim();
  if (!value) return "";
  if (value.startsWith("early downs")) return "on early downs";
  if (value === "neutral situations") return "in neutral situations";
  if (value === "red zone") return "in the red zone";
  if (value === "goal-to-go") return "on goal-to-go";
  if (value.startsWith("3rd")) return `on ${value}`;
  return `in ${value}`;
}

export function tellHeadline(tell: ExplorerTell): string {
  const cue = displayCue(tell.cue_plain);
  const situation = situationPhrase(tell.situation_plain);
  const call = CALL_NOUN[tell.predicted_call] ?? tell.predicted_call;
  return situation ? `${cue} ${situation} points to ${call}` : `${cue} points to ${call}`;
}

export function tellTakeaway(tell: ExplorerTell, teamName: string): string {
  const club = clubPhrase(teamName || tell.team);
  const cue = tell.cue_plain;
  const situation = situationPhrase(tell.situation_plain);
  const rate = formatPct(tell.shrunk_rate);
  const baseline = formatPct(tell.team_baseline);
  const verb = CALL_VERB[tell.predicted_call] ?? tell.predicted_call;
  const when = situation ? `show ${cue} ${situation}` : `show ${cue}`;

  if (tell.unit === "defense") {
    return `When ${club} ${when}, the defense ${verb} ${rate} of the time, versus ${baseline} otherwise.`;
  }
  return `When ${club} ${when}, they ${verb} ${rate} of the time, versus ${baseline} otherwise.`;
}

export function coachingNote(tell: ExplorerTell, teamName: string): string {
  const club = teamName || tell.team;
  const cue = tell.cue_plain;
  const situation = situationPhrase(tell.situation_plain);
  const look = situation ? `${cue} ${situation}` : cue;
  const lift = tell.shrunk_rate - tell.team_baseline;
  const gap = formatPct(Math.abs(lift));
  const direction = lift >= 0 ? "above" : "below";

  return `Treat ${look} as a tendency toward ${tell.predicted_call} for ${club}. The rate sits ${gap} ${direction} the team baseline, and every cited play is listed for film review.`;
}

function clubPhrase(teamName: string): string {
  return teamName.startsWith("The ") ? teamName : `the ${teamName}`;
}

export function tellSearchHaystack(tell: ExplorerTell, teamName: string): string {
  return [
    tellHeadline(tell),
    tellTakeaway(tell, teamName),
    tell.cue_plain,
    tell.situation_plain,
    tell.predicted_call,
    tell.team,
    teamName,
  ]
    .join(" ")
    .toLowerCase();
}
