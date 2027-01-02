import type { ExplorerCitation } from "../types";

export function citationRoleLabel(kind: ExplorerCitation["kind"]): string {
  switch (kind) {
    case "support":
      return "Support";
    case "counterexample":
      return "Counter-example";
    default: {
      const exhaustive: never = kind;
      return exhaustive;
    }
  }
}

export function CitationTable({ citations }: { citations: ExplorerCitation[] }) {
  if (citations.length === 0) {
    return <p className="empty-inline">No citations match this search.</p>;
  }
  return (
    <div className="cite-wrap">
      <table className="cite-table">
        <caption className="sr-only">Play citations for film verification</caption>
        <thead>
          <tr>
            <th scope="col">game_id</th>
            <th scope="col">play_id</th>
            <th scope="col">Role</th>
            <th scope="col">Week</th>
            <th scope="col">Qtr</th>
            <th scope="col">Down & dist</th>
            <th scope="col">Play description</th>
          </tr>
        </thead>
        <tbody>
          {citations.map((cite) => {
            const counter = cite.kind === "counterexample";
            return (
              <tr
                key={`${cite.game_id}-${cite.play_id}-${cite.kind}`}
                className={counter ? "is-counterexample" : undefined}
              >
                <td>
                  <code>{cite.game_id}</code>
                </td>
                <td>
                  <code>{cite.play_id}</code>
                </td>
                <td>
                  <span className={counter ? "cite-role counter" : "cite-role"}>
                    {citationRoleLabel(cite.kind)}
                  </span>
                </td>
                <td>{cite.week ?? "-"}</td>
                <td>{cite.qtr ?? "-"}</td>
                <td>
                  {cite.down ?? "-"}
                  {cite.ydstogo != null ? ` & ${cite.ydstogo}` : ""}
                </td>
                <td className="cite-desc">{cite.desc ?? cite.outcome ?? "-"}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
