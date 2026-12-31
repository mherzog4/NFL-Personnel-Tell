import type { ExplorerCitation } from "../types";

export function CitationTable({ citations }: { citations: ExplorerCitation[] }) {
  if (citations.length === 0) {
    return <p className="empty-inline">No citations match this search.</p>;
  }
  return (
    <div className="table-wrap">
      <table className="cite-table">
        <caption className="sr-only">Play citations for film verification</caption>
        <thead>
          <tr>
            <th scope="col">game_id</th>
            <th scope="col">play_id</th>
            <th scope="col">Week</th>
            <th scope="col">Opp</th>
            <th scope="col">Qtr</th>
            <th scope="col">Clock</th>
            <th scope="col">Down & dist</th>
            <th scope="col">Formation</th>
            <th scope="col">Outcome</th>
            <th scope="col">Kind</th>
          </tr>
        </thead>
        <tbody>
          {citations.map((cite) => (
            <tr key={`${cite.game_id}-${cite.play_id}-${cite.kind}`}>
              <td>
                <code>{cite.game_id}</code>
              </td>
              <td>{cite.play_id}</td>
              <td>{cite.week ?? "—"}</td>
              <td>{cite.opponent ?? "—"}</td>
              <td>{cite.qtr ?? "—"}</td>
              <td>{cite.clock ?? "—"}</td>
              <td>
                {cite.down ?? "—"}
                {cite.ydstogo != null ? ` & ${cite.ydstogo}` : ""}
              </td>
              <td>{cite.formation ?? "—"}</td>
              <td>{cite.outcome ?? "—"}</td>
              <td>{cite.kind === "counterexample" ? "Counterexample" : "Support"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
