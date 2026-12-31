import { citationHaystack, formatPct } from "./filters";
import { displayRates } from "./rates";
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
    return `2026 Live (Wks 1–${snapshot.data_through_week})`;
  }
  if (snapshot.season === 2025) {
    return "2025 Full Personnel & On/Off";
  }
  return snapshot.label;
}

export function snapshotNote(snapshot: SnapshotInfo | undefined, partial: boolean): string {
  if (snapshot?.season === 2025) {
    return "2025 includes full 11-man personnel and player on/off splits.";
  }
  if (partial || snapshot?.partial) {
    return "2026 participation is pending, so personnel and player on/off tells stay withheld. Switch to 2025 for full 11-man personnel and player on/off splits.";
  }
  return "Live nflverse scan of formation, motion, and charted call tells.";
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
  const rates = displayRates(tell);
  const rate = formatPct(rates.shrunk_rate);
  const nfl = formatPct(rates.league_cue_rate);
  const verb = CALL_VERB[tell.predicted_call] ?? tell.predicted_call;
  const when = situation ? `show ${cue} ${situation}` : `show ${cue}`;
  const vsLeague =
    tell.cue_type === "player_on_off"
      ? `vs. ${nfl} NFL average in that personnel look`
      : `vs. ${nfl} NFL average from ${cue}`;

  if (tell.unit === "defense") {
    return `When ${club} ${when}, the defense ${verb} ${rate} of the time, ${vsLeague}.`;
  }
  return `When ${club} ${when}, they ${verb} ${rate} of the time, ${vsLeague}.`;
}

export function fieldExplanation(tell: ExplorerTell, teamName: string): string {
  const club = teamName || tell.team;
  const cue = tell.cue_plain;
  const situation = situationPhrase(tell.situation_plain);
  const look = situation ? `${cue} ${situation}` : cue;
  const rates = displayRates(tell);
  const gap = formatPct(Math.abs(rates.league_cue_lift));
  const direction = rates.league_cue_lift >= 0 ? "above" : "below";
  return `${club} uses ${tell.predicted_call} ${formatPct(rates.shrunk_rate)} of the time from ${look}. That is ${gap} ${direction} the NFL average in the same look (${formatPct(rates.league_cue_rate)}), and ${formatPct(Math.abs(rates.lift_vs_team))} away from this club's overall rate in the same situation.`;
}

export function coachingNote(tell: ExplorerTell, teamName: string): string {
  const club = teamName || tell.team;
  const cue = tell.cue_plain;
  const situation = situationPhrase(tell.situation_plain);
  const look = situation ? `${cue} ${situation}` : cue;
  const rates = displayRates(tell);
  const lift = rates.league_cue_lift;
  const gap = formatPct(Math.abs(lift));
  const direction = lift >= 0 ? "above" : "below";

  if (tell.unit === "defense") {
    return `Prep note: treat ${look} as a ${tell.predicted_call} tell for ${club}. The rate sits ${gap} ${direction} the NFL average in this same look. Confirm the first series on film before locking the call.`;
  }
  return `Prep note: treat ${look} as a tendency toward ${tell.predicted_call} for ${club}. The rate sits ${gap} ${direction} the NFL average in this same look, so the defense can sit on the call unless the offense mixes it. Every cited play is listed for film review.`;
}

export function rigorSummary(tell: ExplorerTell): string {
  const rates = displayRates(tell);
  return `This tell is based on ${tell.n} snaps across ${tell.n_games} games. The raw rate is ${formatPct(rates.raw_rate)}; hierarchical shrinkage pulls that toward the club and league so a small sample cannot dominate, leaving a shrunk rate of ${formatPct(rates.shrunk_rate)}. The 95% credible interval is ${formatPct(rates.ci_low)}–${formatPct(rates.ci_high)}. The q-value ${formatQValue(tell.q_value)} is the original Benjamini-Hochberg false-discovery rate from the full scan family; filtering this explorer never recomputes it.`;
}

function formatQValue(value: number): string {
  if (value === 0) return "0";
  if (value < 0.001) return value.toExponential(2);
  return value.toFixed(3);
}

function clubPhrase(teamName: string): string {
  return teamName.startsWith("The ") ? teamName : `the ${teamName}`;
}

export function tellSearchHaystack(tell: ExplorerTell, teamName: string): string {
  return [
    tellHeadline(tell),
    tellTakeaway(tell, teamName),
    tell.id,
    tell.cue,
    tell.cue_plain,
    tell.cue_type,
    tell.target,
    tell.target.replaceAll("_", " "),
    tell.situation,
    tell.situation_plain,
    tell.predicted_call,
    tell.direction,
    tell.team,
    teamName,
    citationHaystack(tell),
  ]
    .join(" ")
    .toLowerCase();
}

export function tellMatchesSearch(tell: ExplorerTell, teamName: string, query: string): boolean {
  const needle = query.trim().toLowerCase();
  if (!needle) return true;
  return tellSearchHaystack(tell, teamName).includes(needle);
}
