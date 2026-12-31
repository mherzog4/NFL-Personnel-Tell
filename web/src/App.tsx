import { useEffect, useMemo, useState } from "react";
import { CitationTable } from "./components/CitationTable";
import { RateChart } from "./components/RateChart";
import { TellTable } from "./components/TellTable";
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
  ["", "All targets"],
  ["pass", "Run / pass"],
  ["screen", "Screen"],
  ["play_action", "Play-action"],
  ["rpo", "RPO"],
  ["blitz", "Blitz"],
] as const;

const CUES = [
  ["", "All cue types"],
  ["personnel_package", "Personnel package"],
  ["player_on_off", "Player on/off"],
  ["formation", "Formation"],
  ["motion", "Motion"],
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

  const visible = useMemo(() => {
    const rows = chunk?.tells ?? [];
    return sortTells(filterTells(rows, filters), filters.sort, filters.dir);
  }, [chunk, filters]);

  const selected = visible.find((tell) => tell.id === filters.tell) ?? visible[0] ?? null;
  const citations = selected ? filterCitations(selected, filters.query) : [];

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

  const teams = manifest?.teams ?? [];

  return (
    <div className="page">
      <a className="skip-link" href="#tells">
        Skip to tells
      </a>
      <header className="masthead">
        <p className="kicker">Public nflverse explorer</p>
        <h1>Personnel Tell Explorer</h1>
        <p className="lede">
          Validated personnel, formation, and motion tells for all 32 clubs. Every rate is
          shrunk, every q-value is from the original scan, and every row opens to film
          citations.
        </p>
        {manifest ? (
          <p className="freshness">
            Snapshot <strong>{manifest.snapshot_id}</strong>
            {manifest.data_through_week != null ? ` · data through week ${manifest.data_through_week}` : ""}
            {` · generated ${manifest.generated_at_et}`}
            {` · ${manifest.family_size.toLocaleString()} hypotheses`}
          </p>
        ) : null}
        {manifest?.demo ? (
          <p className="demo-banner">{manifest.demo_note}</p>
        ) : manifest?.partial ? (
          <p className="demo-banner">
            Partial snapshot: play-by-play and FTN charting are live, participation is pending.
            Personnel and player on/off tells are withheld until participation is published.
            Values were not imputed.
          </p>
        ) : (
          <p className="demo-banner">
            Live nflverse snapshot. Tells are data-verified from public play-by-play,
            participation, and FTN charting. They are not film-reviewed until watched.
          </p>
        )}
      </header>

      <section className="controls" aria-label="Team, matchup, and filters">
        <div className="control-row">
          <label>
            Team
            <select
              value={filters.team}
              onChange={(event) => update({ team: event.target.value, tell: "" })}
            >
              {teams.map((team) => (
                <option key={team.abbr} value={team.abbr}>
                  {team.abbr} · {team.name}
                </option>
              ))}
            </select>
          </label>
          <label>
            Opponent
            <select
              value={filters.opponent}
              onChange={(event) => update({ opponent: event.target.value, tell: "" })}
            >
              <option value="">None</option>
              {teams
                .filter((team) => team.abbr !== filters.team)
                .map((team) => (
                  <option key={team.abbr} value={team.abbr}>
                    {team.abbr} · {team.name}
                  </option>
                ))}
            </select>
          </label>
          <fieldset className="mode-toggle">
            <legend>View</legend>
            <label>
              <input
                type="radio"
                name="mode"
                checked={filters.mode === "self"}
                onChange={() => update({ mode: "self", tell: "" })}
              />
              Self-Scout
            </label>
            <label>
              <input
                type="radio"
                name="mode"
                checked={filters.mode === "opponent"}
                onChange={() => update({ mode: "opponent", tell: "" })}
              />
              Opponent Tells
            </label>
          </fieldset>
        </div>

        <div className="control-row filters">
          <label>
            Snapshot
            <select
              value={filters.snapshot || rootManifest?.default_snapshot || ""}
              onChange={(event) => update({ snapshot: event.target.value, tell: "" })}
            >
              {(rootManifest?.snapshots ?? []).map((snapshot) => (
                <option key={snapshot.id} value={snapshot.id}>
                  {snapshot.label}
                </option>
              ))}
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
            Target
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
            Cue type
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
          <label>
            Down
            <select value={filters.down} onChange={(event) => update({ down: event.target.value })}>
              <option value="">Any down</option>
              <option value="early">Early downs</option>
              <option value="third">3rd down</option>
            </select>
          </label>
          <label>
            Distance
            <select
              value={filters.distance}
              onChange={(event) => update({ distance: event.target.value })}
            >
              <option value="">Any distance</option>
              <option value="short">Short (1–3)</option>
              <option value="medium">Medium (4–6)</option>
              <option value="long">Long (7+)</option>
            </select>
          </label>
          <label>
            Field zone
            <select value={filters.zone} onChange={(event) => update({ zone: event.target.value })}>
              <option value="">Any zone</option>
              <option value="red_zone">Red zone</option>
              <option value="goal_to_go">Goal to go</option>
            </select>
          </label>
          <label>
            Score state
            <select
              value={filters.score}
              onChange={(event) => update({ score: event.target.value })}
            >
              <option value="">Any score state</option>
              <option value="neutral">Neutral</option>
            </select>
          </label>
          <label>
            Min n
            <input
              type="number"
              min={1}
              value={filters.min_n}
              onChange={(event) => update({ min_n: Number(event.target.value) || 1 })}
            />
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
        </div>
        <p className="fdr-note">{manifest?.fdr_note}</p>
      </section>

      {error ? <p className="error">{error}</p> : null}

      <section id="tells" className="results">
        <div className="results-head">
          <h2>
            {filters.mode === "self" ? "Self-scout" : "Opponent tells"} · {teamToLoad}
            {filters.mode === "opponent" && filters.opponent
              ? ` · prepare ${filters.team} for ${filters.opponent}`
              : ""}
          </h2>
          <div className="actions">
            <button type="button" onClick={() => download("csv")} disabled={!visible.length}>
              Download CSV
            </button>
            <button type="button" onClick={() => download("json")} disabled={!visible.length}>
              Download JSON
            </button>
          </div>
        </div>
        {loading ? <p>Loading team chunk…</p> : null}
        {!loading && visible.length === 0 ? (
          <p className="empty-state">{emptyStateMessage(filters, chunk?.tells.length ?? 0)}</p>
        ) : null}
        {!loading && visible.length > 0 ? (
          <TellTable
            tells={visible}
            selectedId={selected?.id ?? ""}
            sort={filters.sort}
            dir={filters.dir}
            onSelect={(id) => update({ tell: id })}
            onSort={onSort}
          />
        ) : null}
      </section>

      {selected ? (
        <section className="detail" aria-live="polite">
          <h2>{selected.cue_plain}</h2>
          <p className="detail-meta">
            {selected.situation_plain} · predicted {selected.predicted_call} · n={selected.n} · k=
            {selected.k} · {selected.n_games} games · q={formatQ(selected.q_value)} · family{" "}
            {selected.family_size.toLocaleString()}
          </p>
          <dl className="stat-grid">
            <div>
              <dt>Raw rate</dt>
              <dd>{formatPct(selected.raw_rate)}</dd>
            </div>
            <div>
              <dt>Shrunk rate</dt>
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
              <dt>Original q</dt>
              <dd>{formatQ(selected.q_value)}</dd>
            </div>
          </dl>
          <RateChart tell={selected} />
          <div className="cite-head">
            <h3>Play citations</h3>
            <label>
              Search citations
              <input
                type="search"
                value={filters.query}
                onChange={(event) => update({ query: event.target.value })}
                placeholder="game_id, opponent, formation, outcome"
              />
            </label>
            <button type="button" onClick={() => void copyCitations()}>
              {copied ? "Copied" : "Copy Citations"}
            </button>
          </div>
          <p className="film-note">
            Citations are data-verified from nflverse. They are not film-reviewed until watched.
            {selected.citation_count > selected.citations.length
              ? ` Showing ${selected.citations.length} of ${selected.citation_count} cited plays.`
              : ` ${selected.citations.length} cited plays.`}
          </p>
          <CitationTable citations={citations} />
        </section>
      ) : null}

      {manifest ? (
        <footer className="attribution">
          <h2>Attribution and license</h2>
          <p>{manifest.attribution.statement}</p>
          <p>{manifest.attribution.modifications}</p>
          <p>{manifest.attribution.data_boundary}</p>
          <ul>
            {manifest.attribution.licenses.map((license) => (
              <li key={license.id}>
                <a href={license.url}>{license.name}</a> — {license.applies_to}
              </li>
            ))}
          </ul>
          <p>
            Source code: <a href={manifest.attribution.repo_url}>{manifest.attribution.repo_url}</a>
            . Derived snapshot license: {manifest.attribution.derived_data_license}. Software:{" "}
            {manifest.attribution.software_license}.
          </p>
          <p className="fine-print">{attributionNotice(manifest.attribution)}</p>
        </footer>
      ) : null}
    </div>
  );
}

