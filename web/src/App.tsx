import { useEffect, useMemo, useState } from "react";
import { TellAnalysis } from "./components/TellAnalysis";
import { TellList } from "./components/TellList";
import {
  snapshotNote,
  snapshotOptionLabel,
  tellMatchesSearch,
} from "./copy";
import { downloadBlob, loadManifest, loadSnapshotManifest, loadTeamChunk } from "./data";
import { citationsToText, tellsToCsv, tellsToJson } from "./exportResults";
import {
  activeTeam,
  currentSituation,
  emptyStateMessage,
  filterCitations,
  filterTells,
  resolveSelectedTell,
  situationPatch,
  sortTells,
  teamFromTellId,
} from "./filters";
import type { ExplorerFilters, ExplorerManifest, SortKey, TeamChunk } from "./types";
import { OPEN_TELL_EVENT, type OpenTellDetail } from "./landing/openTell";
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

export function App({ embedded = false }: { embedded?: boolean }) {
  const [filters, setFilters] = useState<ExplorerFilters>(() =>
    parseFilters(window.location.search),
  );
  const [rootManifest, setRootManifest] = useState<ExplorerManifest | null>(null);
  const [manifest, setManifest] = useState<ExplorerManifest | null>(null);
  const [chunk, setChunk] = useState<TeamChunk | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [copied, setCopied] = useState(false);
  const [moreOpen, setMoreOpen] = useState(false);

  const selectedSnapshotId = filters.snapshot || rootManifest?.default_snapshot || "";
  const selectedSnapshot = (rootManifest?.snapshots ?? []).find(
    (item) => item.id === selectedSnapshotId,
  );
  const snapshotPath =
    selectedSnapshot?.path ||
    (selectedSnapshotId && selectedSnapshotId !== rootManifest?.default_snapshot
      ? `snapshots/${selectedSnapshotId}`
      : "");

  const analysisTeam = filters.tell
    ? teamFromTellId(filters.tell) || activeTeam(filters)
    : activeTeam(filters);
  const needsTeamChunk =
    Boolean(filters.tell) || filters.mode === "self" || (filters.mode === "opponent" && filters.opponent);

  useEffect(() => {
    writeFilters(filters);
  }, [filters]);

  useEffect(() => {
    function onPopState() {
      setFilters(parseFilters(window.location.search));
    }
    window.addEventListener("popstate", onPopState);
    return () => window.removeEventListener("popstate", onPopState);
  }, []);

  useEffect(() => {
    function onOpenTell(event: Event) {
      const detail = (event as CustomEvent<OpenTellDetail>).detail;
      if (!detail?.tell) return;
      setFilters((current) => ({
        ...current,
        snapshot: detail.snapshot,
        tell: detail.tell,
        query: "",
      }));
    }
    window.addEventListener(OPEN_TELL_EVENT, onOpenTell);
    return () => window.removeEventListener(OPEN_TELL_EVENT, onOpenTell);
  }, []);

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
    if (!needsTeamChunk) {
      setChunk(null);
      setLoading(false);
      return;
    }
    if (filters.mode === "opponent" && !filters.opponent && !filters.tell) {
      setChunk(null);
      setLoading(false);
      return;
    }
    let cancelled = false;
    setLoading(true);
    loadTeamChunk(analysisTeam, snapshotPath)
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
  }, [analysisTeam, filters.mode, filters.opponent, filters.tell, needsTeamChunk, snapshotPath]);

  const teams = manifest?.teams ?? rootManifest?.teams ?? [];
  const teamNames = useMemo(
    () => Object.fromEntries(teams.map((team) => [team.abbr, team.name])),
    [teams],
  );
  const teamToLoad = activeTeam(filters);
  const teamName = teamNames[teamToLoad] ?? teamToLoad;
  const scoutName = teamNames[filters.team] ?? filters.team;
  const analysisTeamName = teamNames[analysisTeam] ?? analysisTeam;

  const leagueRows = manifest?.top_league_tells ?? [];
  const sourceRows = filters.mode === "league" && !filters.tell ? leagueRows : (chunk?.tells ?? []);

  const visible = useMemo(() => {
    const filtered = sortTells(filterTells(sourceRows, filters), filters.sort, filters.dir);
    return filtered.filter((tell) =>
      tellMatchesSearch(tell, teamNames[tell.team] ?? teamName, filters.search),
    );
  }, [sourceRows, filters, teamName, teamNames]);

  const analysisPool = useMemo(() => {
    const rows = [...(chunk?.tells ?? []), ...leagueRows];
    return rows;
  }, [chunk, leagueRows]);

  const selected = resolveSelectedTell(analysisPool, filters.tell);
  const citations = selected ? filterCitations(selected, filters.query) : [];
  const situationValue = currentSituation(filters);
  const analyzing = Boolean(filters.tell);

  useEffect(() => {
    if (!analyzing) return;
    const view = document.querySelector(".analysis-view");
    if (!(view instanceof HTMLElement)) return;
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    view.scrollIntoView({ behavior: reduced ? "auto" : "smooth", block: "start" });
    const heading = view.querySelector("h1");
    if (heading instanceof HTMLElement) {
      heading.tabIndex = -1;
      heading.focus({ preventScroll: true });
    }
  }, [analyzing, selected?.id, loading]);

  function update(patch: Partial<ExplorerFilters>) {
    setFilters((current) => ({ ...current, ...patch }));
  }

  function onSort(key: SortKey) {
    setFilters((current) => ({
      ...current,
      sort: key,
      dir:
        current.sort === key
          ? current.dir === "asc"
            ? "desc"
            : "asc"
          : key === "surprise_score" || key === "abs_league_cue_lift" || key === "shrunk_rate" || key === "n"
            ? "desc"
            : "asc",
    }));
  }

  async function copyCitations() {
    if (!selected) return;
    await navigator.clipboard.writeText(citationsToText(selected));
    setCopied(true);
    window.setTimeout(() => setCopied(false), 1500);
  }

  function download(kind: "csv" | "json") {
    if (!manifest || !selected) return;
    const stamp = `${selected.team}-tell`;
    if (kind === "csv") {
      downloadBlob(
        `personnel-tell-${stamp}.csv`,
        new Blob([tellsToCsv([selected], manifest.attribution)], { type: "text/csv" }),
      );
      return;
    }
    downloadBlob(
      `personnel-tell-${stamp}.json`,
      new Blob([tellsToJson([selected], manifest.attribution)], { type: "application/json" }),
    );
  }

  const seasonSnapshots = rootManifest?.snapshots ?? [];

  return (
    <div className={embedded ? "app is-embedded" : "app"}>
      {embedded ? null : (
        <a className="skip-link" href="#tells">
          Skip to tells
        </a>
      )}

      <header className="topbar">
        {embedded ? null : (
          <div className="brand">
            <span className="brand-mark" aria-hidden="true" />
            <span className="brand-name">Personnel Tell</span>
          </div>
        )}

        <div className="mode-switch season-switch" role="tablist" aria-label="Season snapshot">
          {seasonSnapshots.map((snapshot) => (
            <button
              key={snapshot.id}
              type="button"
              role="tab"
              aria-selected={selectedSnapshotId === snapshot.id}
              className={selectedSnapshotId === snapshot.id ? "active" : undefined}
              onClick={() => update({ snapshot: snapshot.id, tell: "" })}
            >
              {snapshotOptionLabel(snapshot)}
            </button>
          ))}
        </div>

        <div className="mode-switch" role="tablist" aria-label="Explorer mode">
          <button
            type="button"
            role="tab"
            aria-selected={filters.mode === "league"}
            className={filters.mode === "league" ? "active" : undefined}
            onClick={() => update({ mode: "league", tell: "" })}
          >
            League Top Tells
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={filters.mode === "self"}
            className={filters.mode === "self" ? "active" : undefined}
            onClick={() => update({ mode: "self", tell: "" })}
          >
            Team Self-Scout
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

        {filters.mode !== "league" ? (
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
        ) : null}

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
      </header>

      <p className="season-note">{snapshotNote(selectedSnapshot, Boolean(manifest?.partial))}</p>

      {analyzing && selected ? (
        <TellAnalysis
          tell={selected}
          teamName={analysisTeamName}
          citations={citations}
          query={filters.query}
          copied={copied}
          onBack={() => update({ tell: "", query: "" })}
          onQuery={(value) => update({ query: value })}
          onCopy={() => void copyCitations()}
          onExport={download}
        />
      ) : analyzing && loading ? (
        <p className="status-line">Loading tell analysis…</p>
      ) : analyzing ? (
        <section className="analysis-view">
          <button type="button" className="back-btn" onClick={() => update({ tell: "", query: "" })}>
            ← Back to tells
          </button>
          <p className="empty-state">That tell is not in this snapshot.</p>
        </section>
      ) : (
        <>
          <section className="intro">
            <h1>
              {filters.mode === "league"
                ? "Top League Tells"
                : filters.mode === "self"
                  ? "Team Self-Scout"
                  : "Opponent Tells"}
            </h1>
            <p className="subtitle">
              {filters.mode === "league"
                ? "The sharpest non-obvious tells across the NFL, ranked by how far each club sits from the league in that same look."
                : "Spot what this offense gives away before the snap, filtered for real tendencies and backed by exact film citations."}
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
                value={filters.search}
                onChange={(event) => update({ search: event.target.value })}
                placeholder="Shotgun, motion, red zone, game_id"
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
                  <option value="short">Short (1-3)</option>
                  <option value="medium">Medium (4-6)</option>
                  <option value="long">Long (7+)</option>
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

          <main className="workspace list-workspace">
            <section className="results">
              <div className="results-head">
                <div>
                  <h2>
                    {filters.mode === "league"
                      ? "League Top Tells"
                      : filters.mode === "self"
                        ? `Self-scout · ${teamName}`
                        : `Opponent tells · ${teamName}`}
                  </h2>
                  {filters.mode === "opponent" && filters.opponent ? (
                    <p className="results-sub">
                      Prepare {scoutName} for {teamName}
                    </p>
                  ) : null}
                </div>
              </div>
              {loading && filters.mode !== "league" ? (
                <p className="status-line">Loading tells…</p>
              ) : null}
              {!loading && visible.length === 0 ? (
                <p className="empty-state">
                  {emptyStateMessage(
                    filters,
                    filters.mode === "league" ? leagueRows.length : (chunk?.tells.length ?? 0),
                    filters.search,
                  )}
                </p>
              ) : null}
              {visible.length > 0 ? (
                <TellList
                  tells={visible}
                  selectedId={filters.tell}
                  teamName={teamName}
                  teamNames={teamNames}
                  showTeam={filters.mode === "league"}
                  sort={filters.sort}
                  dir={filters.dir}
                  onSelect={(id) => update({ tell: id })}
                  onSort={onSort}
                />
              ) : null}
            </section>
          </main>
        </>
      )}

    </div>
  );
}
