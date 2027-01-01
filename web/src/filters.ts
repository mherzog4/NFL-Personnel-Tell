import { displayRates } from "./rates";
import type { ExplorerFilters, ExplorerTell, SortKey } from "./types";

export const DEFAULT_FILTERS: ExplorerFilters = {
  team: "NE",
  opponent: "",
  mode: "league",
  snapshot: "",
  season: "",
  target: "",
  cue: "",
  down: "",
  distance: "",
  zone: "",
  score: "",
  min_n: 20,
  max_q: 0.05,
  tell: "",
  query: "",
  search: "",
  sort: "surprise_score",
  dir: "desc",
};

export function tellMatchesCue(tell: ExplorerTell, cue: string): boolean {
  if (!cue) return true;
  if (cue === "personnel_package") {
    return tell.cue_type === "personnel_package" || tell.cue_type === "interaction";
  }
  if (cue === "motion") {
    return tell.cue_type === "motion" || tell.cue_type === "interaction";
  }
  return tell.cue_type === cue;
}

export function filterTells(tells: ExplorerTell[], filters: ExplorerFilters): ExplorerTell[] {
  return tells.filter((tell) => {
    if (filters.season && String(tell.season ?? "") !== filters.season) return false;
    if (filters.target && tell.target !== filters.target) return false;
    if (!tellMatchesCue(tell, filters.cue)) return false;
    if (filters.down && tell.facets.down !== filters.down) return false;
    if (filters.distance && tell.facets.distance !== filters.distance) return false;
    if (filters.zone && tell.facets.field_zone !== filters.zone) return false;
    if (filters.score && tell.facets.score_state !== filters.score) return false;
    if (tell.n < filters.min_n) return false;
    if (tell.q_value > filters.max_q) return false;
    if (tell.default_visible === false) return false;
    return true;
  });
}

function sortValue(tell: ExplorerTell, key: SortKey): string | number {
  if (key === "raw_rate" || key === "shrunk_rate" || key === "lift_vs_team") {
    return displayRates(tell)[key];
  }
  if (key === "surprise_score") return tell.surprise_score ?? 0;
  if (key === "abs_league_cue_lift") return tell.abs_league_cue_lift ?? 0;
  return tell[key];
}

function compare(a: ExplorerTell, b: ExplorerTell, key: SortKey): number {
  const left = sortValue(a, key);
  const right = sortValue(b, key);
  if (typeof left === "string" && typeof right === "string") {
    return left.localeCompare(right);
  }
  return Number(left) - Number(right);
}

export function sortTells(
  tells: ExplorerTell[],
  sort: SortKey,
  dir: "asc" | "desc",
): ExplorerTell[] {
  const signed = dir === "asc" ? 1 : -1;
  return [...tells].sort((a, b) => {
    const primary = compare(a, b, sort) * signed;
    if (primary !== 0) return primary;
    return a.q_value - b.q_value || b.n - a.n;
  });
}

export function activeTeam(filters: ExplorerFilters): string {
  if (filters.mode === "opponent" && filters.opponent) return filters.opponent;
  return filters.team;
}

export function resolveSelectedTell(
  visible: ExplorerTell[],
  selectedId: string,
): ExplorerTell | null {
  if (!selectedId) return null;
  return visible.find((tell) => tell.id === selectedId) ?? null;
}

export function teamFromTellId(tellId: string): string {
  return (tellId.split("|")[0] || "").toUpperCase();
}

export function citationHaystack(tell: ExplorerTell): string {
  return tell.citations
    .map((cite) =>
      [
        cite.game_id,
        cite.play_id,
        `${cite.game_id} ${cite.play_id}`,
        `${cite.game_id} play ${cite.play_id}`,
        `${cite.game_id}:${cite.play_id}`,
        cite.week,
        cite.opponent,
        cite.formation,
        cite.outcome,
        cite.desc,
      ]
        .filter((part) => part !== null && part !== undefined)
        .join(" "),
    )
    .join(" ")
    .toLowerCase();
}

export function filterCitations(tell: ExplorerTell, query: string) {
  const needle = query.trim().toLowerCase();
  if (!needle) return tell.citations;
  return tell.citations.filter((cite) =>
    [
      cite.game_id,
      String(cite.play_id),
      cite.week,
      cite.opponent,
      cite.qtr,
      cite.clock,
      cite.down,
      cite.ydstogo,
      cite.formation,
      cite.outcome,
      cite.desc,
    ]
      .filter((part) => part !== null && part !== undefined)
      .join(" ")
      .toLowerCase()
      .includes(needle),
  );
}

export function formatPct(value: number): string {
  return `${(value * 100).toFixed(1)}%`;
}

export function formatQ(value: number): string {
  if (value === 0) return "0";
  if (value < 0.001) return value.toExponential(2);
  return value.toFixed(3);
}

export function currentSituation(filters: ExplorerFilters): string {
  if (filters.score === "neutral" && !filters.down && !filters.distance && !filters.zone) {
    return "neutral";
  }
  if (filters.zone === "red_zone" && !filters.down && !filters.distance && !filters.score) {
    return "red_zone";
  }
  if (filters.zone === "goal_to_go" && !filters.down && !filters.distance && !filters.score) {
    return "goal_to_go";
  }
  if (filters.down === "early" && !filters.zone && !filters.score) return "early";
  if (filters.down === "third" && !filters.zone && !filters.score) return "third";
  return "";
}

export function situationPatch(value: string): Partial<ExplorerFilters> {
  const clear = { down: "", distance: "", zone: "", score: "" };
  if (value === "early") return { ...clear, down: "early" };
  if (value === "third") return { ...clear, down: "third" };
  if (value === "red_zone") return { ...clear, zone: "red_zone" };
  if (value === "goal_to_go") return { ...clear, zone: "goal_to_go" };
  if (value === "neutral") return { ...clear, score: "neutral" };
  return clear;
}

export function emptyStateMessage(
  filters: ExplorerFilters,
  loadedCount: number,
  search = "",
): string {
  if (filters.mode === "opponent" && !filters.opponent) {
    return "Choose an opponent to see the tells you should prepare for. Opponent Tells shows that club's validated cues, not a rescan of this week's matchup.";
  }
  if (filters.mode === "league" && loadedCount === 0) {
    return "This snapshot has no sharp league-wide tells after hiding formation priors that every club shares.";
  }
  if (loadedCount === 0) {
    return "This snapshot has no surfaced tells for the selected team. The engine withheld every candidate that failed sample-size, lift, credible-interval, or FDR filters.";
  }
  if (search.trim()) {
    return "No tells match this search. Search looks at the headline, takeaway, cue, call, and film citation identifiers. Clear the search or relax a filter to see the original scan results.";
  }
  return "No reliable tells match the active filters. Displayed q-values are the original full-scan FDR values; tightening min n or max q only hides rows, it never recomputes FDR. Relax a situational filter or raise max q to inspect tells that still cleared the original scan.";
}
