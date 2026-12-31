import type { AttributionBlock, ExplorerTell } from "./types";

export function attributionNotice(attribution: AttributionBlock): string {
  const licenses = attribution.licenses
    .map((item) => `${item.id} (${item.url})`)
    .join("; ");
  return [
    attribution.statement,
    attribution.modifications,
    `Licenses: ${licenses}.`,
    `Derived data: ${attribution.derived_data_license}. Software: ${attribution.software_license}.`,
    attribution.data_boundary,
    `Source: ${attribution.repo_url}`,
  ].join(" ");
}

export function tellsToCsv(tells: ExplorerTell[], attribution: AttributionBlock): string {
  const header = [
    "team",
    "cue",
    "situation",
    "target",
    "direction",
    "n",
    "k",
    "raw_rate",
    "shrunk_rate",
    "ci_low",
    "ci_high",
    "team_baseline",
    "league_baseline",
    "lift_vs_team",
    "p_value",
    "q_value",
    "citation_keys",
  ];
  const lines = [
    `# ${attributionNotice(attribution)}`,
    header.join(","),
    ...tells.map((tell) =>
      [
        tell.team,
        csvCell(tell.cue_plain),
        csvCell(tell.situation_plain),
        tell.target,
        tell.direction,
        tell.n,
        tell.k,
        tell.raw_rate,
        tell.shrunk_rate,
        tell.ci_low,
        tell.ci_high,
        tell.team_baseline,
        tell.league_baseline,
        tell.lift_vs_team,
        tell.p_value,
        tell.q_value,
        csvCell(tell.citations.map((cite) => `${cite.game_id}:${cite.play_id}`).join(";")),
      ].join(","),
    ),
  ];
  return `${lines.join("\n")}\n`;
}

export function tellsToJson(tells: ExplorerTell[], attribution: AttributionBlock): string {
  return JSON.stringify(
    {
      attribution: attributionNotice(attribution),
      fdr_note:
        "q-values are the original full-scan Benjamini-Hochberg values. Filtering did not recompute FDR.",
      tells,
    },
    null,
    2,
  );
}

export function citationsToText(tell: ExplorerTell): string {
  return tell.citations
    .map((cite) => `${cite.game_id} play ${cite.play_id}`)
    .join("\n");
}

function csvCell(value: string): string {
  if (/[",\n]/.test(value)) return `"${value.replaceAll('"', '""')}"`;
  return value;
}
