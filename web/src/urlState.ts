import { DEFAULT_FILTERS } from "./filters";
import type { ExplorerFilters, Mode, SortKey } from "./types";

const SORT_KEYS: SortKey[] = [
  "surprise_score",
  "q_value",
  "n",
  "lift_vs_team",
  "abs_league_cue_lift",
  "shrunk_rate",
  "raw_rate",
  "cue_plain",
];

function asMode(value: string | null): Mode {
  if (value === "opponent") return "opponent";
  if (value === "self") return "self";
  return "league";
}

function asSort(value: string | null): SortKey {
  return SORT_KEYS.includes(value as SortKey) ? (value as SortKey) : DEFAULT_FILTERS.sort;
}

function asNumber(value: string | null, fallback: number): number {
  if (value === null || value === "") return fallback;
  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed : fallback;
}

export function parseFilters(search: string): ExplorerFilters {
  const params = new URLSearchParams(search.startsWith("?") ? search.slice(1) : search);
  return {
    team: (params.get("team") || DEFAULT_FILTERS.team).toUpperCase(),
    opponent: (params.get("opponent") || "").toUpperCase(),
    mode: asMode(params.get("mode")),
    snapshot: params.get("snapshot") || "",
    season: params.get("season") || "",
    target: params.get("target") || "",
    cue: params.get("cue") || "",
    down: params.get("down") || "",
    distance: params.get("distance") || "",
    zone: params.get("zone") || "",
    score: params.get("score") || "",
    min_n: asNumber(params.get("min_n"), DEFAULT_FILTERS.min_n),
    max_q: asNumber(params.get("max_q"), DEFAULT_FILTERS.max_q),
    tell: params.get("tell") || "",
    query: params.get("query") || "",
    search: params.get("search") || "",
    sort: asSort(params.get("sort")),
    dir: params.get("dir") === "asc" ? "asc" : DEFAULT_FILTERS.dir,
  };
}

export function serializeFilters(filters: ExplorerFilters): string {
  const params = new URLSearchParams();
  const entries: Array<[string, string]> = [
    ["team", filters.team],
    ["opponent", filters.opponent],
    ["mode", filters.mode],
    ["snapshot", filters.snapshot],
    ["season", filters.season],
    ["target", filters.target],
    ["cue", filters.cue],
    ["down", filters.down],
    ["distance", filters.distance],
    ["zone", filters.zone],
    ["score", filters.score],
    ["min_n", String(filters.min_n)],
    ["max_q", String(filters.max_q)],
    ["tell", filters.tell],
    ["query", filters.query],
    ["search", filters.search],
    ["sort", filters.sort],
    ["dir", filters.dir],
  ];
  for (const [key, value] of entries) {
    if (!value) continue;
    if (key === "mode" && value === DEFAULT_FILTERS.mode) continue;
    if (key === "sort" && value === DEFAULT_FILTERS.sort) continue;
    if (key === "dir" && value === DEFAULT_FILTERS.dir) continue;
    if (key === "min_n" && filters.min_n === DEFAULT_FILTERS.min_n) continue;
    if (key === "max_q" && filters.max_q === DEFAULT_FILTERS.max_q) continue;
    if (key === "team" && (filters.mode === "league" || value === DEFAULT_FILTERS.team)) {
      if (filters.mode !== "self" && filters.mode !== "opponent") continue;
    }
    params.set(key, value);
  }
  const text = params.toString();
  return text ? `?${text}` : "";
}

export function explorerHistoryUrl(
  pathname: string,
  filters: ExplorerFilters,
  hash = "",
): string {
  const path = pathname || "/";
  return `${path}${serializeFilters(filters)}${hash}`;
}

export function writeFilters(filters: ExplorerFilters): void {
  const next = explorerHistoryUrl(window.location.pathname, filters, window.location.hash);
  const current = `${window.location.pathname}${window.location.search}${window.location.hash}`;
  if (next === current) return;
  window.history.replaceState(window.history.state, "", next);
}
