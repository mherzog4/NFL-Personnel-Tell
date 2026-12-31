import type { ExplorerFilters, ExplorerTell, SortKey } from "./types";

export const DEFAULT_FILTERS: ExplorerFilters = {
  team: "NE",
  opponent: "",
  mode: "self",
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
  sort: "q_value",
  dir: "asc",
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
    return true;
  });
}

function compare(a: ExplorerTell, b: ExplorerTell, key: SortKey): number {
  const left = a[key];
  const right = b[key];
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

export function citationHaystack(tell: ExplorerTell): string {
  return tell.citations
    .map((cite) =>
      [
        cite.game_id,
        cite.play_id,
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

export function emptyStateMessage(filters: ExplorerFilters, loadedCount: number): string {
  if (filters.mode === "opponent" && !filters.opponent) {
    return "Choose an opponent to see the tells you should prepare for. Opponent Tells shows that club's validated cues, not a rescan of this week's matchup.";
  }
  if (loadedCount === 0) {
    return "This snapshot has no surfaced tells for the selected team. The engine withheld every candidate that failed sample-size, lift, credible-interval, or FDR filters.";
  }
  return "No reliable tells match the active filters. Displayed q-values are the original full-scan FDR values; tightening min n or max q only hides rows, it never recomputes FDR. Relax a situational filter or raise max q to inspect tells that still cleared the original scan.";
}
