import { coachingNote, fieldExplanation, rigorSummary, tellHeadline, tellTakeaway } from "../copy";
import { formatPct, formatQ } from "../filters";
import { displayRates } from "../rates";
import type { ExplorerCitation, ExplorerTell } from "../types";
import { CitationTable } from "./CitationTable";
import { RateChart } from "./RateChart";

interface Props {
  tell: ExplorerTell;
  teamName: string;
  citations: ExplorerCitation[];
  query: string;
  copied: boolean;
  onBack: () => void;
  onQuery: (value: string) => void;
  onCopy: () => void;
  onExport: (kind: "csv" | "json") => void;
}

export function TellAnalysis({
  tell,
  teamName,
  citations,
  query,
  copied,
  onBack,
  onQuery,
  onCopy,
  onExport,
}: Props) {
  const rates = displayRates(tell);
  return (
    <article className="analysis-view">
      <button type="button" className="back-btn" onClick={onBack}>
        ← Back to tells
      </button>
      <p className="detail-kicker">
        {teamName}
        {tell.season != null ? ` · ${tell.season}` : ""}
      </p>
      <h1>{tellHeadline(tell)}</h1>
      <p className="hero-rate">{formatPct(rates.shrunk_rate)}</p>
      <p className="detail-takeaway">{tellTakeaway(tell, teamName)}</p>
      <p className="field-explanation">{fieldExplanation(tell, teamName)}</p>
      <p className="coach-note">{coachingNote(tell, teamName)}</p>

      <section className="analysis-card">
        <h2>This look versus the NFL</h2>
        <RateChart tell={tell} />
      </section>

      <section className="analysis-card">
        <h2>Statistical rigor</h2>
        <p>{rigorSummary(tell)}</p>
        <dl className="stat-grid">
          <div>
            <dt>Snaps</dt>
            <dd>
              {tell.n} across {tell.n_games} games
            </dd>
          </div>
          <div>
            <dt>Raw rate</dt>
            <dd>{formatPct(rates.raw_rate)}</dd>
          </div>
          <div>
            <dt>Shrunk rate</dt>
            <dd>{formatPct(rates.shrunk_rate)}</dd>
          </div>
          <div>
            <dt>95% CI</dt>
            <dd>
              {formatPct(rates.ci_low)} to {formatPct(rates.ci_high)}
            </dd>
          </div>
          <div>
            <dt>NFL in this look</dt>
            <dd>{formatPct(rates.league_cue_rate)}</dd>
          </div>
          <div>
            <dt>Team overall</dt>
            <dd>{formatPct(rates.team_baseline)}</dd>
          </div>
          <div>
            <dt>q-value</dt>
            <dd>{formatQ(tell.q_value)}</dd>
          </div>
          <div>
            <dt>FDR family</dt>
            <dd>{tell.family_size.toLocaleString()} tests</dd>
          </div>
        </dl>
      </section>

      <section className="analysis-card">
        <div className="cite-head">
          <h2>Film citations</h2>
          <label>
            <span className="sr-only">Search citations</span>
            <input
              type="search"
              value={query}
              onChange={(event) => onQuery(event.target.value)}
              placeholder="game_id, play_id, week, description"
            />
          </label>
        </div>
        <div className="detail-actions">
          <button type="button" onClick={onCopy}>
            {copied ? "Copied" : "Copy Citations"}
          </button>
          <button type="button" className="ghost-btn" onClick={() => onExport("csv")}>
            CSV
          </button>
          <button type="button" className="ghost-btn" onClick={() => onExport("json")}>
            JSON
          </button>
        </div>
        <p className="film-note">
          Data-verified from nflverse. Not film-reviewed until watched.
          {tell.citation_count > tell.citations.length
            ? ` Showing ${tell.citations.length} of ${tell.citation_count} cited plays.`
            : ` ${tell.citations.length} cited plays.`}
        </p>
        <CitationTable citations={citations} />
      </section>
    </article>
  );
}
