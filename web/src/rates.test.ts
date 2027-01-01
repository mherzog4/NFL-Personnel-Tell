import { describe, expect, it } from "vitest";
import { displayRates } from "./rates";
import type { ExplorerTell } from "./types";

function tell(partial: Partial<ExplorerTell> = {}): ExplorerTell {
  return {
    id: "NE|2026|formation_UNDER CENTER|early_down|pass|low",
    team: "NE",
    season: 2026,
    unit: "offense",
    target: "pass",
    dimension: "formation",
    cue_type: "formation",
    cue: "formation_UNDER CENTER",
    cue_plain: "under center",
    situation: "early_down",
    situation_plain: "early downs (1st-2nd)",
    facets: { down: "early", distance: null, field_zone: null, score_state: null },
    direction: "low",
    predicted_call: "run",
    n: 311,
    k: 91,
    n_games: 15,
    raw_rate: 0.29260450160771706,
    shrunk_rate: 0.29925500249635856,
    ci_low: 0.2501009221154171,
    ci_high: 0.3508150314994809,
    team_baseline: 0.7039876060763701,
    league_baseline: 0.5443502177400871,
    lift_vs_team: -0.40473260358001156,
    league_cue_rate: 0.316,
    league_cue_lift: -0.0167,
    abs_league_cue_lift: 0.0167,
    structural_prior: true,
    default_visible: false,
    surprise_score: 0.02,
    p_value: 1e-30,
    q_value: 1e-28,
    complement_n: 200,
    complement_k: 140,
    family_size: 5720,
    testing_family: "league",
    citation_count: 1,
    citations: [],
    ...partial,
  };
}

describe("displayRates", () => {
  it("leaves high-direction measured-target rates unchanged", () => {
    const high = tell({
      id: "NE|2026|formation_SHOTGUN|early_down|pass|high",
      direction: "high",
      predicted_call: "pass",
      raw_rate: 0.764,
      shrunk_rate: 0.758,
      ci_low: 0.713,
      ci_high: 0.801,
      team_baseline: 0.362,
      league_baseline: 0.544,
      lift_vs_team: 0.396,
      league_cue_rate: 0.772,
    });
    expect(displayRates(high)).toEqual({
      raw_rate: 0.764,
      shrunk_rate: 0.758,
      ci_low: 0.713,
      ci_high: 0.801,
      team_baseline: 0.362,
      league_baseline: 0.544,
      league_cue_rate: 0.772,
      lift_vs_team: 0.396,
      league_cue_lift: 0.758 - 0.772,
    });
  });

  it("complements low-direction rates so they match the predicted run call", () => {
    const rates = displayRates(tell());
    expect(rates.raw_rate).toBeCloseTo(1 - 0.29260450160771706, 12);
    expect(rates.shrunk_rate).toBeCloseTo(0.7007449975036414, 12);
    expect(rates.ci_low).toBeCloseTo(1 - 0.3508150314994809, 12);
    expect(rates.ci_high).toBeCloseTo(1 - 0.2501009221154171, 12);
    expect(rates.ci_low).toBeLessThan(rates.ci_high);
    expect(rates.team_baseline).toBeCloseTo(1 - 0.7039876060763701, 12);
    expect(rates.league_baseline).toBeCloseTo(1 - 0.5443502177400871, 12);
    expect(rates.league_cue_rate).toBeCloseTo(1 - 0.316, 12);
    expect(rates.lift_vs_team).toBeCloseTo(rates.shrunk_rate - rates.team_baseline, 12);
    expect(rates.league_cue_lift).toBeCloseTo(rates.shrunk_rate - rates.league_cue_rate, 12);
    expect(rates.shrunk_rate).toBeGreaterThan(0.7);
    expect(rates.shrunk_rate).toBeLessThan(0.702);
  });

  it("does not mutate the source tell", () => {
    const source = tell();
    const snapshot = { ...source };
    displayRates(source);
    expect(source).toEqual(snapshot);
    expect(source.shrunk_rate).toBe(0.29925500249635856);
    expect(source.ci_low).toBe(0.2501009221154171);
    expect(source.ci_high).toBe(0.3508150314994809);
  });
});
