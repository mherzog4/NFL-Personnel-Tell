import { tellHeadline, tellTakeaway } from "../copy";
import { formatPct, formatQ } from "../filters";
import { displayRates } from "../rates";
import type { ExplorerTell, SortKey } from "../types";
import { RateChart } from "./RateChart";

const SORTS: Array<{ key: SortKey; label: string }> = [
  { key: "q_value", label: "Strongest" },
  { key: "shrunk_rate", label: "Rate" },
  { key: "n", label: "Sample" },
  { key: "lift_vs_team", label: "Lift" },
];

interface Props {
  tells: ExplorerTell[];
  selectedId: string;
  teamName: string;
  sort: SortKey;
  dir: "asc" | "desc";
  onSelect: (id: string) => void;
  onSort: (key: SortKey) => void;
}

export function TellList({ tells, selectedId, teamName, sort, dir, onSelect, onSort }: Props) {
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
          return (
            <li key={tell.id}>
              <button
                type="button"
                className={selected ? "tell-row selected" : "tell-row"}
                aria-pressed={selected}
                onClick={() => onSelect(tell.id)}
              >
                <span className="tell-rank">{index + 1}</span>
                <span className="tell-copy">
                  <span className="tell-headline">{tellHeadline(tell)}</span>
                  <span className="tell-takeaway">{tellTakeaway(tell, teamName)}</span>
                  <RateChart tell={tell} compact />
                  <span className="tell-meta">
                    n={tell.n} · {tell.n_games} games · q={formatQ(tell.q_value)}
                  </span>
                </span>
                <span className="tell-rate">{formatPct(displayRates(tell).shrunk_rate)}</span>
              </button>
            </li>
          );
        })}
      </ol>
    </div>
  );
}
