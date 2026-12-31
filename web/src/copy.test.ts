import { describe, expect, it } from "vitest";
import { coachingNote, snapshotOptionLabel, tellHeadline, tellTakeaway } from "./copy";
import type { ExplorerTell, SnapshotInfo } from "./types";

function tell(partial: Partial<ExplorerTell> = {}): ExplorerTell {
  return {
    id: "NE|2026|formation_SHOTGUN|early_down|pass|high",
    team: "NE",
    season: 2026,
    unit: "offense",
    target: "pass",
    dimension: "formation",
    cue_type: "formation",
    cue: "formation_SHOTGUN",
    cue_plain: "shotgun",
    situation: "early_down",
    situation_plain: "early downs (1st-2nd)",
    facets: { down: "early", distance: null, field_zone: null, score_state: null },
    direction: "high",
    predicted_call: "pass",
    n: 356,
    k: 272,
    n_games: 15,
    raw_rate: 0.764,
    shrunk_rate: 0.758,
    ci_low: 0.713,
    ci_high: 0.801,
    team_baseline: 0.362,
    league_baseline: 0.544,
    lift_vs_team: 0.396,
    p_value: 1e-30,
    q_value: 1e-28,
    complement_n: 317,
    complement_k: 93,
    family_size: 5720,
    testing_family: "league",
    citation_count: 2,
    citations: [],
    ...partial,
  };
}

describe("plain-English tell copy", () => {
  it("leads with a field-level headline instead of internal tokens", () => {
    expect(tellHeadline(tell())).toBe("Shotgun on early downs points to a pass");
    expect(tellHeadline(tell({ cue_plain: "under center", predicted_call: "run" }))).toBe(
      "Under center on early downs points to a run",
    );
    expect(
      tellHeadline(
        tell({
          cue_plain: "Mack Hollins off the field in 11 personnel",
          predicted_call: "pass",
        }),
      ),
    ).toBe("Mack Hollins off the field in 11 personnel on early downs points to a pass");
  });

  it("writes a one-sentence takeaway with rates and the team baseline", () => {
    expect(tellTakeaway(tell(), "New England Patriots")).toBe(
      "When the New England Patriots show shotgun on early downs, they throw 75.8% of the time, versus 36.2% otherwise.",
    );
  });

  it("keeps a coaching note in plain English", () => {
    expect(coachingNote(tell(), "New England Patriots")).toContain("tendency toward pass");
    expect(coachingNote(tell(), "New England Patriots")).not.toMatch(/qb_|is_|formation_/);
  });
});

describe("snapshot labels", () => {
  it("uses compact season-week labels", () => {
    const current: SnapshotInfo = {
      id: "2026-w16",
      season: 2026,
      label: "2026 through week 16 (partial, participation pending)",
      data_through_week: 16,
      generated_at_et: "2026-12-31 15:05 ET",
      family_size: 5720,
      testing_family: "league",
      tell_count: 700,
      source: "nflverse",
    };
    const archived: SnapshotInfo = {
      ...current,
      id: "2025-w22",
      season: 2025,
      label: "2025 through week 22",
      data_through_week: 22,
    };
    expect(snapshotOptionLabel(current)).toBe("2026 · Wks 1–16");
    expect(snapshotOptionLabel(archived)).toBe("2025 · Wk 22");
  });
});
