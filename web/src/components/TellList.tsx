import { tellHeadline, tellTakeaway } from "../copy";
import { formatPct } from "../filters";
import { displayRates } from "../rates";
import type { ExplorerTell, SortKey } from "../types";
import { RateChart } from "./RateChart";

const SORTS: Array<{ key: SortKey; label: string }> = [
  { key: "surprise_score", label: "Sharpest" },
  { key: "abs_league_cue_lift", label: "Vs NFL" },
  { key: "shrunk_rate", label: "Rate" },
  { key: "n", label: "Sample" },
];

interface Props {
  tells: ExplorerTell[];
  selectedId: string;
  teamName: string;
  teamNames?: Record<string, string>;
  showTeam?: boolean;
  sort: SortKey;
  dir: "asc" | "desc";
  onSelect: (id: string) => void;
  onSort: (key: SortKey) => void;
}

export function TellList({
  tells,
  selectedId,
  teamName,
  teamNames = {},
  showTeam = false,
  sort,
  dir,
  onSelect,
  onSort,
}: Props) {
  return (
    <div className="tell-list">
      <div className="list-toolbar">
        <p className="list-count">
          {tells.length} tell{tells.length === 1 ? "" : "s"}
        </p>
        <div className="sort-group" role="group" aria-label="Sort tells">
          {SORTS.map((item) => (
            <button
              key={item.key}
              type="button"
              className={sort === item.key ? "sort-chip active" : "sort-chip"}
              onClick={() => onSort(item.key)}
              aria-pressed={sort === item.key}
            >
              {item.label}
              {sort === item.key ? (dir === "asc" ? " ↑" : " ↓") : ""}
            </button>
          ))}
        </div>
      </div>
      <ol className="tell-rows">
        {tells.map((tell, index) => {
          const selected = tell.id === selectedId;
          const club = teamNames[tell.team] || (showTeam ? tell.team : teamName);
          return (
            <li key={tell.id}>
              <button
                type="button"
                className={selected ? "tell-row selected" : "tell-row"}
                onClick={() => onSelect(tell.id)}
              >
                <span className="tell-rank">{index + 1}</span>
                <span className="tell-copy">
                  {showTeam ? <span className="team-badge">{club}</span> : null}
                  <span className="tell-headline">{tellHeadline(tell)}</span>
                  <span className="tell-takeaway">{tellTakeaway(tell, club)}</span>
                  <RateChart tell={tell} compact />
                </span>
                <span className="tell-side">
                  <span className="tell-rate">{formatPct(displayRates(tell).shrunk_rate)}</span>
                  <span className="tell-open">Analysis →</span>
                </span>
              </button>
            </li>
          );
        })}
      </ol>
    </div>
  );
}
