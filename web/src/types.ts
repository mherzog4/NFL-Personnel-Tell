export type Mode = "league" | "self" | "opponent";
export type Target = "pass" | "screen" | "play_action" | "rpo" | "blitz";
export type CueType =
  | "personnel_package"
  | "player_on_off"
  | "formation"
  | "motion"
  | "interaction";
export type SortKey =
  | "surprise_score"
  | "q_value"
  | "n"
  | "lift_vs_team"
  | "abs_league_cue_lift"
  | "shrunk_rate"
  | "raw_rate"
  | "cue_plain";

export interface ExplorerCitation {
  game_id: string;
  play_id: number;
  week: number | null;
  opponent: string | null;
  qtr: number | null;
  clock: string | null;
  down: number | null;
  ydstogo: number | null;
  formation: string | null;
  outcome: string | null;
  desc: string | null;
  kind: "support" | "counterexample";
}

export interface SituationFacets {
  down: string | null;
  distance: string | null;
  field_zone: string | null;
  score_state: string | null;
}

export interface ExplorerTell {
  id: string;
  team: string;
  season: number | null;
  unit: "offense" | "defense";
  target: Target;
  dimension: string;
  cue_type: CueType;
  cue: string;
  cue_plain: string;
  situation: string;
  situation_plain: string;
  facets: SituationFacets;
  direction: "high" | "low";
  predicted_call: string;
  n: number;
  k: number;
  n_games: number;
  raw_rate: number;
  shrunk_rate: number;
  ci_low: number;
  ci_high: number;
  team_baseline: number;
  league_baseline: number;
  lift_vs_team: number;
  league_cue_rate: number;
  league_cue_lift: number;
  abs_league_cue_lift: number;
  structural_prior: boolean;
  default_visible: boolean;
  surprise_score: number;
  p_value: number;
  q_value: number;
  complement_n: number;
  complement_k: number;
  family_size: number;
  testing_family: string;
  citation_count: number;
  citations: ExplorerCitation[];
}

export interface TeamSummary {
  abbr: string;
  name: string;
  tell_count: number;
  offense_tells: number;
  defense_tells: number;
  chunk: string;
  bytes: number;
}

export interface SnapshotInfo {
  id: string;
  season: number | null;
  label: string;
  data_through_week: number | null;
  generated_at_et: string;
  family_size: number;
  testing_family: string;
  tell_count: number;
  source: string;
  partial?: boolean;
  data_mode?: string;
  path?: string;
}

export interface LicenseInfo {
  id: string;
  name: string;
  url: string;
  applies_to: string;
}

export interface AttributionBlock {
  statement: string;
  modifications: string;
  sources: string[];
  licenses: LicenseInfo[];
  repo_url: string;
  derived_data_license: string;
  software_license: string;
  data_boundary: string;
}

export interface ExplorerManifest {
  schema_version: number;
  snapshot_id: string;
  seasons: number[];
  snapshots: SnapshotInfo[];
  default_snapshot: string;
  data_through_week: number | null;
  generated_at_et: string;
  family_size: number;
  testing_family: string;
  fdr_note: string;
  teams: TeamSummary[];
  attribution: AttributionBlock;
  demo: boolean;
  demo_note: string | null;
  partial?: boolean;
  data_mode?: string;
  top_league_tells?: ExplorerTell[];
}

export interface TeamChunk {
  schema_version: number;
  snapshot_id: string;
  team: string;
  name: string;
  tells: ExplorerTell[];
  attribution: string;
}

export interface ExplorerFilters {
  team: string;
  opponent: string;
  mode: Mode;
  snapshot: string;
  season: string;
  target: string;
  cue: string;
  down: string;
  distance: string;
  zone: string;
  score: string;
  min_n: number;
  max_q: number;
  tell: string;
  query: string;
  search: string;
  sort: SortKey;
  dir: "asc" | "desc";
}
