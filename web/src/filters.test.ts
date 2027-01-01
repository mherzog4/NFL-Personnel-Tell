import { describe, expect, it } from "vitest";
import {
  DEFAULT_FILTERS,
  currentSituation,
  emptyStateMessage,
  filterTells,
  resolveSelectedTell,
  situationPatch,
  sortTells,
} from "./filters";
import { explorerHistoryUrl, parseFilters, serializeFilters, writeFilters } from "./urlState";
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
    league_cue_rate: 0.58,
    league_cue_lift: 0.33,
    abs_league_cue_lift: 0.33,
    structural_prior: false,
    default_visible: true,
    surprise_score: 0.3,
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
  it("sorts by surprise score descending by default", () => {
    const rows = [
      tell({ id: "b", surprise_score: 0.12 }),
      tell({ id: "a", surprise_score: 0.31 }),
    ];
    expect(sortTells(rows, "surprise_score", "desc").map((row) => row.id)).toEqual(["a", "b"]);
  });

  it("hides structural formation priors from the default list", () => {
    const rows = [
      tell({ id: "keep" }),
      tell({ id: "obvious", default_visible: false, structural_prior: true }),
    ];
    expect(filterTells(rows, DEFAULT_FILTERS).map((row) => row.id)).toEqual(["keep"]);
  });

  it("sorts low-direction tells by the predicted-call rate", () => {
    const runTell = tell({
      id: "run",
      direction: "low",
      predicted_call: "run",
      shrunk_rate: 0.299,
    });
    const passTell = tell({
      id: "pass",
      direction: "high",
      predicted_call: "pass",
      shrunk_rate: 0.55,
    });
    expect(sortTells([passTell, runTell], "shrunk_rate", "desc").map((row) => row.id)).toEqual([
      "run",
      "pass",
    ]);
  });
});

describe("selection and situation filters", () => {
  it("selects the first visible tell when the current selection is hidden", () => {
    const rows = [tell({ id: "keep" }), tell({ id: "hide", target: "screen" })];
    const visible = filterTells(rows, { ...DEFAULT_FILTERS, target: "pass" });
    expect(resolveSelectedTell(visible, "hide")).toBeNull();
    expect(resolveSelectedTell(rows, "hide")?.id).toBe("hide");
    expect(resolveSelectedTell(rows, "")).toBeNull();
    expect(resolveSelectedTell([], "hide")).toBeNull();
  });

  it("keeps the situation control aligned when distance is also set", () => {
    const filters = { ...DEFAULT_FILTERS, down: "third", distance: "short" };
    expect(currentSituation(filters)).toBe("third");
    expect(situationPatch("")).toEqual({ down: "", distance: "", zone: "", score: "" });
  });

  it("explains an empty search result without implying FDR was recomputed", () => {
    const message = emptyStateMessage({ ...DEFAULT_FILTERS, search: "no-such-cue" }, 4, "no-such-cue");
    expect(message).toContain("No tells match this search");
    expect(message).toContain("citation identifiers");
  });
});

describe("url state", () => {
  it("omits default filters so the canonical explorer URL stays clean", () => {
    expect(serializeFilters(DEFAULT_FILTERS)).toBe("");
    expect(explorerHistoryUrl("/nfl-personnel-tells/", DEFAULT_FILTERS)).toBe(
      "/nfl-personnel-tells/",
    );
  });

  it("serializes and round-trips non-default min_n and max_q", () => {
    const original = { ...DEFAULT_FILTERS, min_n: 30, max_q: 0.01 };
    const query = serializeFilters(original);
    expect(query).toContain("min_n=30");
    expect(query).toContain("max_q=0.01");
    const parsed = parseFilters(query);
    expect(parsed.min_n).toBe(30);
    expect(parsed.max_q).toBe(0.01);

    const minOnly = serializeFilters({ ...DEFAULT_FILTERS, min_n: 40 });
    expect(minOnly).toBe("?min_n=40");
    expect(parseFilters(minOnly).min_n).toBe(40);
    expect(parseFilters(minOnly).max_q).toBe(DEFAULT_FILTERS.max_q);

    const maxOnly = serializeFilters({ ...DEFAULT_FILTERS, max_q: 0.1 });
    expect(maxOnly).toBe("?max_q=0.1");
    expect(parseFilters(maxOnly).max_q).toBe(0.1);
    expect(parseFilters(maxOnly).min_n).toBe(DEFAULT_FILTERS.min_n);
  });

  it("round-trips team, opponent, mode, and filters", () => {
    const original = {
      ...DEFAULT_FILTERS,
      team: "BUF",
      opponent: "NE",
      mode: "opponent" as const,
      sort: "surprise_score" as const,
      dir: "desc" as const,
      target: "play_action",
      cue: "formation",
      down: "early",
      min_n: 30,
      max_q: 0.01,
      tell: "NE|2025|x",
      search: "under center",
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
    expect(parsed.search).toBe("under center");
  });

  it("keeps query filters on both /nfl-personnel-tells and /nfl-personnel-tells/ without rewriting the path", () => {
    const filters = { ...DEFAULT_FILTERS, team: "BUF", mode: "opponent" as const, opponent: "NE" };
    const query = serializeFilters(filters);
    expect(explorerHistoryUrl("/nfl-personnel-tells", filters)).toBe(`/nfl-personnel-tells${query}`);
    expect(explorerHistoryUrl("/nfl-personnel-tells/", filters)).toBe(
      `/nfl-personnel-tells/${query}`,
    );
    expect(parseFilters(query).team).toBe("BUF");
    expect(parseFilters(query).mode).toBe("opponent");
  });

  it("writes filters onto the current explorer path", () => {
    window.history.replaceState(null, "", "/nfl-personnel-tells?team=NE");
    writeFilters({ ...DEFAULT_FILTERS, team: "KC", mode: "self" });
    expect(window.location.pathname).toBe("/nfl-personnel-tells");
    expect(parseFilters(window.location.search).team).toBe("KC");

    window.history.replaceState(null, "", "/nfl-personnel-tells/?team=NE");
    writeFilters({ ...DEFAULT_FILTERS, team: "SF", mode: "self" });
    expect(window.location.pathname).toBe("/nfl-personnel-tells/");
    expect(parseFilters(window.location.search).team).toBe("SF");
  });
});
