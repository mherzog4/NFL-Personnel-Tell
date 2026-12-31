import { describe, expect, it } from "vitest";
import {
  coachingNote,
  snapshotOptionLabel,
  tellHeadline,
  tellMatchesSearch,
  tellTakeaway,
} from "./copy";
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
    league_cue_rate: 0.701,
    league_cue_lift: 0.057,
    abs_league_cue_lift: 0.057,
    structural_prior: true,
    default_visible: false,
    surprise_score: 0.01,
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

function lowRunTell(): ExplorerTell {
  return tell({
    id: "NE|2026|formation_UNDER CENTER|early_down|pass|low",
    cue: "formation_UNDER CENTER",
    cue_plain: "under center",
    direction: "low",
    predicted_call: "run",
    n: 311,
    k: 91,
    raw_rate: 0.29260450160771706,
    shrunk_rate: 0.29925500249635856,
    ci_low: 0.2501009221154171,
    ci_high: 0.3508150314994809,
    team_baseline: 0.7039876060763701,
    league_baseline: 0.5443502177400871,
    lift_vs_team: -0.40473260358001156,
    league_cue_rate: 0.316,
    citations: [
      {
        game_id: "2026_03_NE_NYJ",
        play_id: 1842,
        week: 3,
        opponent: "NYJ",
        qtr: 2,
        clock: "8:11",
        down: 1,
        ydstogo: 10,
        formation: "UNDER CENTER",
        outcome: "run",
        desc: "rush for 4 yards",
        kind: "support",
      },
    ],
  });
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

  it("writes a one-sentence takeaway with rates and the NFL average in that look", () => {
    expect(tellTakeaway(tell(), "New England Patriots")).toBe(
      "When the New England Patriots show shotgun on early downs, they throw 75.8% of the time, vs. 70.1% NFL average from shotgun.",
    );
  });

  it("phrases headlines and prep notes from the NFL surprise, not the team complement", () => {
    const kcRun = tell({
      id: "KC|2026|formation_UNDER CENTER|third_down|pass|low",
      team: "KC",
      cue: "formation_UNDER CENTER",
      cue_plain: "under center",
      situation: "third_down",
      situation_plain: "3rd down",
      direction: "low",
      predicted_call: "run",
      shrunk_rate: 0.528,
      league_cue_rate: 0.241,
    });
    const ariPa = tell({
      id: "ARI|2026|formation_UNDER CENTER|neutral|play_action|high",
      team: "ARI",
      cue: "formation_UNDER CENTER",
      cue_plain: "under center",
      situation: "neutral",
      situation_plain: "neutral situations",
      target: "play_action",
      direction: "high",
      predicted_call: "play-action",
      shrunk_rate: 0.575,
      league_cue_rate: 0.809,
    });
    const sfPa = tell({
      id: "SF|2026|formation_UNDER CENTER|early_down|play_action|high",
      team: "SF",
      cue: "formation_UNDER CENTER",
      cue_plain: "under center",
      target: "play_action",
      direction: "high",
      predicted_call: "play-action",
      shrunk_rate: 0.586,
      league_cue_rate: 0.811,
    });

    expect(tellHeadline(kcRun)).toBe("Under center on 3rd down leans pass vs. the NFL");
    expect(tellHeadline(ariPa)).toBe(
      "Under center in neutral situations uses far less play-action than the NFL",
    );
    expect(tellHeadline(sfPa)).toBe(
      "Under center on early downs uses far less play-action than the NFL",
    );
    expect(tellHeadline(kcRun)).not.toContain("points to a run");
    expect(tellHeadline(ariPa)).not.toContain("points to play-action");
    expect(coachingNote(kcRun, "Kansas City Chiefs")).toContain("leans pass vs. the NFL");
    expect(coachingNote(kcRun, "Kansas City Chiefs")).not.toContain("tendency toward run");
    expect(coachingNote(ariPa, "Arizona Cardinals")).toContain(
      "uses far less play-action than the NFL",
    );
    expect(coachingNote(ariPa, "Arizona Cardinals")).not.toContain("tendency toward play-action");
  });

  it("aligns a low-direction takeaway with the predicted run rate", () => {
    expect(tellHeadline(lowRunTell())).toBe("Under center on early downs points to a run");
    expect(tellTakeaway(lowRunTell(), "New England Patriots")).toBe(
      "When the New England Patriots show under center on early downs, they run 70.1% of the time, vs. 68.4% NFL average from under center.",
    );
    expect(coachingNote(lowRunTell(), "New England Patriots")).toContain("tendency toward run");
    expect(coachingNote(lowRunTell(), "New England Patriots")).toContain("NFL average in this same look");
  });

  it("keeps a coaching note in plain English", () => {
    expect(coachingNote(tell(), "New England Patriots")).toContain("tendency toward pass");
    expect(coachingNote(tell(), "New England Patriots")).not.toMatch(/qb_|is_|formation_/);
  });
});

describe("tell search", () => {
  it("matches plain-English headline and takeaway copy", () => {
    expect(tellMatchesSearch(lowRunTell(), "New England Patriots", "points to a run")).toBe(true);
    expect(
      tellMatchesSearch(
        tell({
          cue_plain: "under center",
          situation_plain: "3rd down",
          direction: "low",
          predicted_call: "run",
          shrunk_rate: 0.528,
          league_cue_rate: 0.241,
        }),
        "Kansas City Chiefs",
        "leans pass vs. the NFL",
      ),
    ).toBe(true);
    expect(tellMatchesSearch(lowRunTell(), "New England Patriots", "they run 70.1%")).toBe(true);
    expect(
      tellTakeaway(
        tell({
          cue_type: "player_on_off",
          cue_plain: "Mack Hollins off the field in 11 personnel",
          league_cue_rate: 0.636,
        }),
        "New England Patriots",
      ),
    ).toContain("vs. 63.6% NFL average in that personnel look");
  });

  it("matches raw cue, target, and citation identifiers", () => {
    const row = lowRunTell();
    expect(tellMatchesSearch(row, "New England Patriots", "formation_UNDER CENTER")).toBe(true);
    expect(tellMatchesSearch(row, "New England Patriots", "play_action")).toBe(false);
    expect(tellMatchesSearch(row, "New England Patriots", "pass")).toBe(true);
    expect(tellMatchesSearch(row, "New England Patriots", "2026_03_NE_NYJ")).toBe(true);
    expect(tellMatchesSearch(row, "New England Patriots", "1842")).toBe(true);
    expect(tellMatchesSearch(row, "New England Patriots", "2026_03_NE_NYJ play 1842")).toBe(true);
    expect(tellMatchesSearch(row, "New England Patriots", "2026_03_NE_NYJ:1842")).toBe(true);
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
    expect(snapshotOptionLabel(current)).toBe("2026 Live (Wks 1–16)");
    expect(snapshotOptionLabel(archived)).toBe("2025 Full Personnel & On/Off");
  });
});
