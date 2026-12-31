import type { ExplorerTell } from "./types";

export interface DisplayRates {
  raw_rate: number;
  shrunk_rate: number;
  ci_low: number;
  ci_high: number;
  team_baseline: number;
  league_baseline: number;
  league_cue_rate: number;
  lift_vs_team: number;
  league_cue_lift: number;
}

function complement(value: number): number {
  return 1 - value;
}

function cueRate(tell: ExplorerTell): number {
  return tell.league_cue_rate ?? tell.league_baseline;
}

/**
 * Rates in the snapshot describe the measured target (for example pass rate).
 * Low-direction tells predict the opposite call, so the explorer displays the
 * complement without mutating the exported JSON or recomputing FDR.
 */
export function displayRates(tell: ExplorerTell): DisplayRates {
  const leagueCue = cueRate(tell);
  if (tell.direction !== "low") {
    return {
      raw_rate: tell.raw_rate,
      shrunk_rate: tell.shrunk_rate,
      ci_low: tell.ci_low,
      ci_high: tell.ci_high,
      team_baseline: tell.team_baseline,
      league_baseline: tell.league_baseline,
      league_cue_rate: leagueCue,
      lift_vs_team: tell.lift_vs_team,
      league_cue_lift: tell.shrunk_rate - leagueCue,
    };
  }

  return {
    raw_rate: complement(tell.raw_rate),
    shrunk_rate: complement(tell.shrunk_rate),
    ci_low: complement(tell.ci_high),
    ci_high: complement(tell.ci_low),
    team_baseline: complement(tell.team_baseline),
    league_baseline: complement(tell.league_baseline),
    league_cue_rate: complement(leagueCue),
    lift_vs_team: complement(tell.shrunk_rate) - complement(tell.team_baseline),
    league_cue_lift: complement(tell.shrunk_rate) - complement(leagueCue),
  };
}
