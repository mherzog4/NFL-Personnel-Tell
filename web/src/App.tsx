import { useEffect, useMemo, useState } from "react";
import { CitationTable } from "./components/CitationTable";
import { RateChart } from "./components/RateChart";
import { TellList } from "./components/TellList";
import { coachingNote, snapshotOptionLabel, tellHeadline, tellSearchHaystack, tellTakeaway } from "./copy";
import { downloadBlob, loadManifest, loadSnapshotManifest, loadTeamChunk } from "./data";
import { attributionNotice, citationsToText, tellsToCsv, tellsToJson } from "./exportResults";
import {
  activeTeam,
  emptyStateMessage,
  filterCitations,
  filterTells,
  formatPct,
  formatQ,
  sortTells,
} from "./filters";
import type { ExplorerFilters, ExplorerManifest, SortKey, TeamChunk } from "./types";
import { parseFilters, writeFilters } from "./urlState";

const TARGETS = [
  ["", "All calls"],
  ["pass", "Run / pass"],
  ["screen", "Screen"],
  ["play_action", "Play-action"],
  ["rpo", "RPO"],
  ["blitz", "Blitz"],
] as const;

const CUES = [
  ["", "All cue families"],
  ["personnel_package", "Personnel"],
  ["player_on_off", "Player on/off"],
  ["formation", "Formation"],
  ["motion", "Motion"],
] as const;

const SITUATIONS = [
  ["", "Any situation"],
  ["early", "Early downs"],
  ["third", "3rd down"],
  ["red_zone", "Red zone"],
  ["goal_to_go", "Goal to go"],
  ["neutral", "Neutral"],
] as const;

export function App() {
  const [filters, setFilters] = useState<ExplorerFilters>(() =>
    parseFilters(window.location.search),
  );
  const [rootManifest, setRootManifest] = useState<ExplorerManifest | null>(null);
  const [manifest, setManifest] = useState<ExplorerManifest | null>(null);
  const [chunk, setChunk] = useState<TeamChunk | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [copied, setCopied] = useState(false);
  const [listQuery, setListQuery] = useState("");
  const [moreOpen, setMoreOpen] = useState(false);

  const teamToLoad = activeTeam(filters);
  const selectedSnapshotId = filters.snapshot || rootManifest?.default_snapshot || "";
  const selectedSnapshot = (rootManifest?.snapshots ?? []).find(
    (item) => item.id === selectedSnapshotId,
  );
  const snapshotPath =
    selectedSnapshot?.path ||
    (selectedSnapshotId && selectedSnapshotId !== rootManifest?.default_snapshot
      ? `snapshots/${selectedSnapshotId}`
      : "");

  useEffect(() => {
    writeFilters(filters);
  }, [filters]);

  useEffect(() => {
    let cancelled = false;
    loadManifest()
      .then((payload) => {
        if (!cancelled) {
          setRootManifest(payload);
          setManifest(payload);
        }
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof Error ? err.message : "Failed to load manifest");
      });
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    if (!rootManifest) return;
    let cancelled = false;
    const loader = snapshotPath ? loadSnapshotManifest(snapshotPath) : Promise.resolve(rootManifest);
    loader
      .then((payload) => {
        if (!cancelled) {
          setManifest({
            ...payload,
            snapshots: rootManifest.snapshots,
            default_snapshot: rootManifest.default_snapshot,
            seasons: rootManifest.seasons,
          });
        }
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "Failed to load snapshot manifest");
        }
      });
    return () => {
      cancelled = true;
    };
  }, [rootManifest, snapshotPath]);

  useEffect(() => {
    if (filters.mode === "opponent" && !filters.opponent) {
      setChunk(null);
      setLoading(false);
      return;
    }
    let cancelled = false;
    setLoading(true);
    loadTeamChunk(teamToLoad, snapshotPath)
      .then((payload) => {
        if (!cancelled) {
          setChunk(payload);
          setError(null);
        }
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof Error ? err.message : "Failed to load team chunk");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [teamToLoad, filters.mode, filters.opponent, snapshotPath]);

  const teams = manifest?.teams ?? rootManifest?.teams ?? [];
  const teamName =
    teams.find((team) => team.abbr === teamToLoad)?.name ?? teamToLoad;
  const scoutName = teams.find((team) => team.abbr === filters.team)?.name ?? filters.team;

  const visible = useMemo(() => {
    const rows = chunk?.tells ?? [];
    const filtered = sortTells(filterTells(rows, filters), filters.sort, filters.dir);
    const needle = listQuery.trim().toLowerCase();
    if (!needle) return filtered;
    return filtered.filter((tell) => tellSearchHaystack(tell, teamName).includes(needle));
  }, [chunk, filters, listQuery, teamName]);

  const selected = visible.find((tell) => tell.id === filters.tell) ?? visible[0] ?? null;
  const citations = selected ? filterCitations(selected, filters.query) : [];
  const situationValue = currentSituation(filters);

  function update(patch: Partial<ExplorerFilters>) {
    setFilters((current) => ({ ...current, ...patch }));
  }

  function onSort(key: SortKey) {
    setFilters((current) => ({
      ...current,
      sort: key,
      dir: current.sort === key && current.dir === "asc" ? "desc" : "asc",
    }));
  }

  async function copyCitations() {
    if (!selected) return;
    await navigator.clipboard.writeText(citationsToText(selected));
    setCopied(true);
    window.setTimeout(() => setCopied(false), 1500);
  }

  function download(kind: "csv" | "json") {
    if (!manifest) return;
    const stamp = `${teamToLoad}-${filters.mode}`;
    if (kind === "csv") {
      downloadBlob(
        `personnel-tells-${stamp}.csv`,
        new Blob([tellsToCsv(visible, manifest.attribution)], { type: "text/csv" }),
      );
      return;
    }
    downloadBlob(
      `personnel-tells-${stamp}.json`,
      new Blob([tellsToJson(visible, manifest.attribution)], { type: "application/json" }),
    );
  }

  return (
    <div className="app">
      <a className="skip-link" href="#tells">
        Skip to tells
      </a>

      <header className="topbar">
        <div className="brand">
          <span className="brand-mark" aria-hidden="true" />
          <span className="brand-name">Personnel Tell</span>
        </div>

        <div className="mode-switch" role="tablist" aria-label="Explorer mode">
          <button
            type="button"
            role="tab"
            aria-selected={filters.mode === "self"}
            className={filters.mode === "self" ? "active" : undefined}
            onClick={() => update({ mode: "self", tell: "" })}
          >
            Self-Scout
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={filters.mode === "opponent"}
            className={filters.mode === "opponent" ? "active" : undefined}
            onClick={() => update({ mode: "opponent", tell: "" })}
          >
            Opponent Tells
          </button>
        </div>

        <label className="top-select">
          <span className="sr-only">Team</span>
          <select
            value={filters.team}
            onChange={(event) => update({ team: event.target.value, tell: "" })}
          >
            {teams.map((team) => (
              <option key={team.abbr} value={team.abbr}>
                {team.name}
              </option>
            ))}
          </select>
        </label>

        {filters.mode === "opponent" ? (
          <label className="top-select">
            <span className="sr-only">Opponent</span>
            <select
              value={filters.opponent}
              onChange={(event) => update({ opponent: event.target.value, tell: "" })}
            >
              <option value="">Choose opponent</option>
              {teams
                .filter((team) => team.abbr !== filters.team)
                .map((team) => (
                  <option key={team.abbr} value={team.abbr}>
                    {team.name}
                  </option>
                ))}
            </select>
          </label>
        ) : null}

        <label className="top-select snapshot-select">
          <span className="sr-only">Season snapshot</span>
          <select
            value={selectedSnapshotId}
            onChange={(event) => update({ snapshot: event.target.value, tell: "" })}
          >
            {(rootManifest?.snapshots ?? []).map((snapshot) => (
              <option key={snapshot.id} value={snapshot.id}>
                {snapshotOptionLabel(snapshot)}
              </option>
            ))}
          </select>
        </label>

        {manifest?.partial ? (
          <span
            className="status-pill"
            title="Play-by-play and FTN charting are live. Participation is pending, so personnel and player on/off tells stay withheld. Values were not imputed."
          >
            Participation pending
          </span>
        ) : manifest?.demo ? (
          <span className="status-pill" title={manifest.demo_note ?? undefined}>
            Demo snapshot
          </span>
        ) : null}
      </header>

      <section className="intro">
        <h1>Personnel Tell Explorer</h1>
        <p className="subtitle">
          Spot what NFL offenses give away before the snap — filtered for real tendencies and
          backed by exact film citations.
        </p>
      </section>

      <section className="filterbar" aria-label="Tell filters">
        <label>
          Situation
          <select
            value={situationValue}
            onChange={(event) => update({ ...situationPatch(event.target.value), tell: "" })}
          >
            {SITUATIONS.map(([value, label]) => (
              <option key={value || "any"} value={value}>
                {label}
              </option>
            ))}
          </select>
        </label>
        <label>
          Cue family
          <select
            value={filters.cue}
            onChange={(event) => update({ cue: event.target.value, tell: "" })}
          >
            {CUES.map(([value, label]) => (
              <option key={value || "all"} value={value}>
                {label}
              </option>
            ))}
          </select>
        </label>
        <label className="min-sample">
          Min sample
          <input
            type="number"
            min={1}
            value={filters.min_n}
            onChange={(event) => update({ min_n: Number(event.target.value) || 1 })}
          />
        </label>
        <label className="search-field">
          Search
          <input
            type="search"
            value={listQuery}
            onChange={(event) => setListQuery(event.target.value)}
            placeholder="Shotgun, motion, red zone"
          />
        </label>
        <button
          type="button"
          className="ghost-btn more-toggle"
          aria-expanded={moreOpen}
          onClick={() => setMoreOpen((open) => !open)}
        >
          {moreOpen ? "Fewer filters" : "More filters"}
        </button>
      </section>

      {moreOpen ? (
        <section className="more-filters" aria-label="Additional filters">
          <label>
            Call
            <select
              value={filters.target}
              onChange={(event) => update({ target: event.target.value, tell: "" })}
            >
              {TARGETS.map(([value, label]) => (
                <option key={value || "all"} value={value}>
                  {label}
                </option>
              ))}
            </select>
          </label>
          <label>
            Distance
            <select
              value={filters.distance}
              onChange={(event) => update({ distance: event.target.value, tell: "" })}
            >
              <option value="">Any distance</option>
              <option value="short">Short (1–3)</option>
              <option value="medium">Medium (4–6)</option>
              <option value="long">Long (7+)</option>
            </select>
          </label>
          <label>
            Season
            <select
              value={filters.season}
              onChange={(event) => update({ season: event.target.value })}
            >
              <option value="">All seasons</option>
              {(manifest?.seasons ?? []).map((season) => (
                <option key={season} value={String(season)}>
                  {season}
                </option>
              ))}
            </select>
          </label>
          <label>
            Max q
            <input
              type="number"
              min={0}
              max={1}
              step={0.01}
              value={filters.max_q}
              onChange={(event) => update({ max_q: Number(event.target.value) })}
            />
          </label>
          <p className="fdr-note">
            {manifest?.fdr_note ??
              "Displayed q-values are the original full-scan FDR values. Filtering never recomputes FDR."}
          </p>
        </section>
      ) : null}

      {error ? <p className="error">{error}</p> : null}

      <main className="workspace">
        <section id="tells" className="results">
          <div className="results-head">
            <div>
              <h2>
                {filters.mode === "self" ? "Self-scout" : "Opponent tells"}
                {` · ${teamName}`}
              </h2>
              {filters.mode === "opponent" && filters.opponent ? (
                <p className="results-sub">Prepare {scoutName} for {teamName}</p>
              ) : null}
            </div>
          </div>
          {loading ? <p className="status-line">Loading tells…</p> : null}
          {!loading && visible.length === 0 ? (
            <p className="empty-state">{emptyStateMessage(filters, chunk?.tells.length ?? 0)}</p>
          ) : null}
          {!loading && visible.length > 0 ? (
            <TellList
              tells={visible}
              selectedId={selected?.id ?? ""}
              teamName={teamName}
              sort={filters.sort}
              dir={filters.dir}
              onSelect={(id) => update({ tell: id })}
              onSort={onSort}
            />
          ) : null}
        </section>

        <aside className="detail-panel" aria-live="polite">
          {selected ? (
            <>
              <p className="detail-kicker">
                {teamName}
                {selected.season != null ? ` · ${selected.season}` : ""}
              </p>
              <h2>{tellHeadline(selected)}</h2>
              <p className="hero-rate">{formatPct(selected.shrunk_rate)}</p>
              <p className="detail-takeaway">{tellTakeaway(selected, teamName)}</p>
              <RateChart tell={selected} />
              <dl className="stat-grid">
                <div>
                  <dt>Snaps</dt>
                  <dd>{selected.n}</dd>
                </div>
                <div>
                  <dt>Raw</dt>
                  <dd>{formatPct(selected.raw_rate)}</dd>
                </div>
                <div>
                  <dt>Shrunk</dt>
                  <dd>{formatPct(selected.shrunk_rate)}</dd>
                </div>
                <div>
                  <dt>95% CI</dt>
                  <dd>
                    {formatPct(selected.ci_low)}–{formatPct(selected.ci_high)}
                  </dd>
                </div>
                <div>
                  <dt>Team baseline</dt>
                  <dd>{formatPct(selected.team_baseline)}</dd>
                </div>
                <div>
                  <dt>League baseline</dt>
                  <dd>{formatPct(selected.league_baseline)}</dd>
                </div>
                <div>
                  <dt>q-value</dt>
                  <dd>{formatQ(selected.q_value)}</dd>
                </div>
                <div>
                  <dt>Games</dt>
                  <dd>{selected.n_games}</dd>
                </div>
              </dl>
              <p className="coach-note">{coachingNote(selected, teamName)}</p>
              <div className="detail-actions">
                <button type="button" onClick={() => void copyCitations()}>
                  {copied ? "Copied" : "Copy Citations"}
                </button>
                <button type="button" className="ghost-btn" onClick={() => download("csv")} disabled={!visible.length}>
                  CSV
                </button>
                <button type="button" className="ghost-btn" onClick={() => download("json")} disabled={!visible.length}>
                  JSON
                </button>
              </div>
              <div className="cite-head">
                <h3>Film citations</h3>
                <label>
                  <span className="sr-only">Search citations</span>
                  <input
                    type="search"
                    value={filters.query}
                    onChange={(event) => update({ query: event.target.value })}
                    placeholder="game_id, play_id, opponent"
                  />
                </label>
              </div>
              <p className="film-note">
                Data-verified from nflverse. Not film-reviewed until watched.
                {selected.citation_count > selected.citations.length
                  ? ` Showing ${selected.citations.length} of ${selected.citation_count} cited plays.`
                  : ` ${selected.citations.length} cited plays.`}
              </p>
              <CitationTable citations={citations} />
            </>
          ) : (
            <p className="empty-state">Select a tell to open the film breakdown.</p>
          )}
        </aside>
      </main>

      {manifest ? (
        <footer className="attribution">
          <p>{manifest.attribution.statement}</p>
          <p>{manifest.attribution.modifications}</p>
          <p>
            {manifest.attribution.licenses.map((license, index) => (
              <span key={license.id}>
                {index > 0 ? " · " : ""}
                <a href={license.url}>{license.name}</a>
              </span>
            ))}
            {" · "}
            Derived data {manifest.attribution.derived_data_license}. Software{" "}
            {manifest.attribution.software_license}.{" "}
            <a href={manifest.attribution.repo_url}>Source</a>
          </p>
          <p className="fine-print">{attributionNotice(manifest.attribution)}</p>
        </footer>
      ) : null}
    </div>
  );
}

function currentSituation(filters: ExplorerFilters): string {
  if (filters.down === "early" && !filters.distance && !filters.zone && !filters.score) return "early";
  if (filters.down === "third" && !filters.distance && !filters.zone && !filters.score) return "third";
  if (filters.zone === "red_zone" && !filters.down && !filters.distance && !filters.score) {
    return "red_zone";
  }
  if (filters.zone === "goal_to_go" && !filters.down && !filters.distance && !filters.score) {
    return "goal_to_go";
  }
  if (filters.score === "neutral" && !filters.down && !filters.distance && !filters.zone) {
    return "neutral";
  }
  return "";
}

function situationPatch(value: string): Partial<ExplorerFilters> {
  const clear = { down: "", distance: "", zone: "", score: "" };
  if (value === "early") return { ...clear, down: "early" };
  if (value === "third") return { ...clear, down: "third" };
  if (value === "red_zone") return { ...clear, zone: "red_zone" };
  if (value === "goal_to_go") return { ...clear, zone: "goal_to_go" };
  if (value === "neutral") return { ...clear, score: "neutral" };
  return clear;
}
