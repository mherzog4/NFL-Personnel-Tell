import { formatPct } from "../filters";
import type { ExplorerTell } from "../types";

interface Marker {
  key: string;
  label: string;
  value: number;
  shape: "circle" | "diamond" | "tick" | "square";
}

export function RateChart({ tell }: { tell: ExplorerTell }) {
  const markers: Marker[] = [
    { key: "raw", label: "Raw rate", value: tell.raw_rate, shape: "circle" },
    { key: "shrunk", label: "Shrunk rate", value: tell.shrunk_rate, shape: "diamond" },
    { key: "team", label: "Team baseline", value: tell.team_baseline, shape: "tick" },
    { key: "league", label: "League baseline", value: tell.league_baseline, shape: "square" },
  ];
  const width = 640;
  const height = 118;
  const left = 28;
  const right = 18;
  const axisY = 62;
  const inner = width - left - right;
  const x = (value: number) => left + Math.min(1, Math.max(0, value)) * inner;

  return (
    <figure className="rate-chart">
      <figcaption>
        Raw vs shrunk rate, with team and league baselines and the 95% credible interval.
        Markers use distinct shapes so the comparison does not depend on color.
      </figcaption>
      <svg
        viewBox={`0 0 ${width} ${height}`}
        role="img"
        aria-label={`Rate comparison for ${tell.cue_plain}: raw ${formatPct(tell.raw_rate)}, shrunk ${formatPct(tell.shrunk_rate)}, 95 percent interval ${formatPct(tell.ci_low)} to ${formatPct(tell.ci_high)}, team baseline ${formatPct(tell.team_baseline)}, league baseline ${formatPct(tell.league_baseline)}`}
      >
        <line x1={left} x2={width - right} y1={axisY} y2={axisY} className="axis" />
        {[0, 0.25, 0.5, 0.75, 1].map((tick) => (
          <g key={tick}>
            <line x1={x(tick)} x2={x(tick)} y1={axisY - 4} y2={axisY + 4} className="axis" />
            <text x={x(tick)} y={axisY + 20} textAnchor="middle" className="tick-label">
              {Math.round(tick * 100)}
            </text>
          </g>
        ))}
        <line
          x1={x(tell.ci_low)}
          x2={x(tell.ci_high)}
          y1={axisY}
          y2={axisY}
          className="ci-bar"
        />
        <line x1={x(tell.ci_low)} x2={x(tell.ci_low)} y1={axisY - 10} y2={axisY + 10} className="ci-bar" />
        <line
          x1={x(tell.ci_high)}
          x2={x(tell.ci_high)}
          y1={axisY - 10}
          y2={axisY + 10}
          className="ci-bar"
        />
        {markers.map((marker) => (
          <MarkerShape key={marker.key} marker={marker} x={x(marker.value)} y={axisY} />
        ))}
      </svg>
      <ul className="chart-legend">
        <li>
          <span className="legend-mark circle" aria-hidden="true" /> Raw {formatPct(tell.raw_rate)}
        </li>
        <li>
          <span className="legend-mark diamond" aria-hidden="true" /> Shrunk{" "}
          {formatPct(tell.shrunk_rate)}
        </li>
        <li>
          <span className="legend-mark interval" aria-hidden="true" /> 95% CI{" "}
          {formatPct(tell.ci_low)}–{formatPct(tell.ci_high)}
        </li>
        <li>
          <span className="legend-mark tick" aria-hidden="true" /> Team baseline{" "}
          {formatPct(tell.team_baseline)}
        </li>
        <li>
          <span className="legend-mark square" aria-hidden="true" /> League baseline{" "}
          {formatPct(tell.league_baseline)}
        </li>
      </ul>
    </figure>
  );
}

function MarkerShape({ marker, x, y }: { marker: Marker; x: number; y: number }) {
  if (marker.shape === "circle") {
    return <circle cx={x} cy={y} r={6} className="mark-raw" />;
  }
  if (marker.shape === "diamond") {
    return (
      <polygon
        points={`${x},${y - 8} ${x + 7},${y} ${x},${y + 8} ${x - 7},${y}`}
        className="mark-shrunk"
      />
    );
  }
  if (marker.shape === "square") {
    return <rect x={x - 5} y={y - 14} width={10} height={10} className="mark-league" />;
  }
  return <line x1={x} x2={x} y1={y - 16} y2={y + 16} className="mark-team" />;
}
