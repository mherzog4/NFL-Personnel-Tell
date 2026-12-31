import { formatPct, formatQ } from "../filters";
import type { ExplorerTell, SortKey } from "../types";

const COLUMNS: Array<{ key: SortKey; label: string }> = [
  { key: "cue_plain", label: "Cue" },
  { key: "n", label: "n" },
  { key: "raw_rate", label: "Raw" },
  { key: "shrunk_rate", label: "Shrunk" },
  { key: "lift_vs_team", label: "Lift" },
  { key: "q_value", label: "q" },
];

interface Props {
  tells: ExplorerTell[];
  selectedId: string;
  sort: SortKey;
  dir: "asc" | "desc";
  onSelect: (id: string) => void;
  onSort: (key: SortKey) => void;
}

export function TellTable({ tells, selectedId, sort, dir, onSelect, onSort }: Props) {
  return (
    <div className="table-wrap">
      <table className="tell-table">
        <caption className="sr-only">Validated tells. Select a row to open play citations.</caption>
        <thead>
          <tr>
            {COLUMNS.map((column) => (
              <th key={column.key} scope="col">
                <button
                  type="button"
                  className="sort-btn"
                  onClick={() => onSort(column.key)}
                  aria-sort={sort === column.key ? (dir === "asc" ? "ascending" : "descending") : "none"}
                >
                  {column.label}
                  {sort === column.key ? (dir === "asc" ? " ↑" : " ↓") : ""}
                </button>
              </th>
            ))}
            <th scope="col">Situation</th>
            <th scope="col">Call</th>
            <th scope="col">Target</th>
          </tr>
        </thead>
        <tbody>
          {tells.map((tell) => {
            const selected = tell.id === selectedId;
            return (
              <tr
                key={tell.id}
                className={selected ? "selected" : undefined}
                tabIndex={0}
                aria-selected={selected}
                onClick={() => onSelect(tell.id)}
                onKeyDown={(event) => {
                  if (event.key === "Enter" || event.key === " ") {
                    event.preventDefault();
                    onSelect(tell.id);
                  }
                }}
              >
                <td>
                  <span className="cue-name">{tell.cue_plain}</span>
                  <span className="cue-meta">
                    {tell.team} · {tell.unit} · {tell.direction} rate
                  </span>
                </td>
                <td>{tell.n}</td>
                <td>{formatPct(tell.raw_rate)}</td>
                <td>{formatPct(tell.shrunk_rate)}</td>
                <td>
                  {tell.lift_vs_team >= 0 ? "+" : ""}
                  {formatPct(tell.lift_vs_team)}
                </td>
                <td>
                  <span className="q-value">{formatQ(tell.q_value)}</span>
                </td>
                <td>{tell.situation_plain}</td>
                <td>{tell.predicted_call}</td>
                <td>{tell.target.replace("_", " ")}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
