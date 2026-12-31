import { describe, expect, it } from "vitest";
import { DEFAULT_FILTERS, filterTells, sortTells } from "./filters";
import { parseFilters, serializeFilters } from "./urlState";
import type { ExplorerTell } from "./types";

function tell(partial: Partial<ExplorerTell>): ExplorerTell {
  return {
    id: "NE|2025|cue|early_down|pass|high",
    team: "NE",
    season: 2025,
    unit: "offense",
    target: "pass",
    dimension: "player_on_off",
    cue_type: "player_on_off",
    cue: "player_off:00-0033555:Mack Hollins|personnel_11",
    cue_plain: "Mack Hollins off the field in 11 personnel",
    situation: "early_down",
    situation_plain: "early downs (1st-2nd)",
    facets: { down: "early", distance: null, field_zone: null, score_state: null },
    direction: "high",
    predicted_call: "pass",
    n: 56,
    k: 54,
    n_games: 7,
    raw_rate: 0.964,
    shrunk_rate: 0.91,
    ci_low: 0.84,
    ci_high: 0.96,
    team_baseline: 0.58,
    league_baseline: 0.55,
    lift_vs_team: 0.33,
    p_value: 1e-9,
    q_value: 0.002,
    complement_n: 80,
    complement_k: 44,
    family_size: 1000,
    testing_family: "league",
    citation_count: 1,
    citations: [],
    ...partial,
  };
}

describe("filterTells", () => {
  it("keeps original q-values and does not invent new ones", () => {
    const rows = [
      tell({ id: "a", q_value: 0.002, n: 56 }),
      tell({ id: "b", q_value: 0.04, n: 22, target: "screen", cue_type: "formation" }),
    ];
    const filtered = filterTells(rows, { ...DEFAULT_FILTERS, min_n: 20, max_q: 0.05 });
    expect(filtered.map((row) => row.q_value)).toEqual([0.002, 0.04]);
    const tightened = filterTells(rows, { ...DEFAULT_FILTERS, max_q: 0.01 });
    expect(tightened).toHaveLength(1);
    expect(tightened[0]?.q_value).toBe(0.002);
  });

  it("filters by target, cue type, situation, min n, and max q", () => {
    const rows = [
      tell({ id: "pass" }),
      tell({
        id: "motion",
        target: "play_action",
        cue_type: "motion",
        situation: "third_long",
        facets: { down: "third", distance: "long", field_zone: null, score_state: null },
        n: 24,
        q_value: 0.01,
      }),
    ];
    expect(filterTells(rows, { ...DEFAULT_FILTERS, target: "play_action" })).toHaveLength(1);
    expect(filterTells(rows, { ...DEFAULT_FILTERS, cue: "motion" })[0]?.id).toBe("motion");
    expect(filterTells(rows, { ...DEFAULT_FILTERS, down: "third", distance: "long" })).toHaveLength(
      1,
    );
    expect(filterTells(rows, { ...DEFAULT_FILTERS, min_n: 40 })).toHaveLength(1);
  });
});

describe("sortTells", () => {
  it("sorts by q ascending by default", () => {
    const rows = [tell({ id: "b", q_value: 0.04 }), tell({ id: "a", q_value: 0.002 })];
    expect(sortTells(rows, "q_value", "asc").map((row) => row.id)).toEqual(["a", "b"]);
  });
});

describe("url state", () => {
  it("round-trips team, opponent, mode, and filters", () => {
    const original = {
      ...DEFAULT_FILTERS,
      team: "BUF",
      opponent: "NE",
      mode: "opponent" as const,
      target: "play_action",
      cue: "formation",
      down: "early",
      min_n: 30,
      max_q: 0.01,
      tell: "NE|2025|x",
    };
    const parsed = parseFilters(serializeFilters(original));
    expect(parsed.team).toBe("BUF");
    expect(parsed.opponent).toBe("NE");
    expect(parsed.mode).toBe("opponent");
    expect(parsed.target).toBe("play_action");
    expect(parsed.cue).toBe("formation");
    expect(parsed.down).toBe("early");
    expect(parsed.min_n).toBe(30);
    expect(parsed.max_q).toBe(0.01);
    expect(parsed.tell).toBe("NE|2025|x");
  });
});
