import { formatPct } from "../filters";
import { displayRates } from "../rates";
import type { ExplorerTell } from "../types";

interface Props {
  tell: ExplorerTell;
  compact?: boolean;
}

export function RateChart({ tell, compact = false }: Props) {
  const rates = displayRates(tell);
  const focal = clamp(rates.shrunk_rate);
  const team = clamp(rates.team_baseline);
  const league = clamp(rates.league_baseline);
  const raw = clamp(rates.raw_rate);
  const ciLow = clamp(rates.ci_low);
  const ciHigh = clamp(rates.ci_high);

  if (compact) {
    return (
      <div
        className="compare-bar"
        role="img"
        aria-label={`Shrunk rate ${formatPct(rates.shrunk_rate)} versus team baseline ${formatPct(rates.team_baseline)}`}
      >
        <span className="compare-fill" style={{ width: `${focal * 100}%` }} />
        <span className="compare-marker" style={{ left: `${team * 100}%` }} />
      </div>
    );
  }

  return (
    <div className="rate-stack">
      <BarRow label="Shrunk" value={focal} tone="focal" />
      <BarRow label="Raw" value={raw} tone="raw" />
      <div className="bar-row">
        <span className="bar-label">95% CI</span>
        <div className="bar-track">
          <span
            className="ci-range"
            style={{ left: `${ciLow * 100}%`, width: `${Math.max(0, ciHigh - ciLow) * 100}%` }}
          />
        </div>
        <span className="bar-value">
          {formatPct(rates.ci_low)}–{formatPct(rates.ci_high)}
        </span>
      </div>
      <BarRow label="Team" value={team} tone="baseline" />
      <BarRow label="League" value={league} tone="league" />
    </div>
  );
}

function BarRow({
  label,
  value,
  tone,
}: {
  label: string;
  value: number;
  tone: "focal" | "raw" | "baseline" | "league";
}) {
  return (
    <div className="bar-row">
      <span className="bar-label">{label}</span>
      <div className="bar-track">
        <span className={`bar-fill ${tone}`} style={{ width: `${value * 100}%` }} />
      </div>
      <span className="bar-value">{formatPct(value)}</span>
    </div>
  );
}

function clamp(value: number): number {
  return Math.min(1, Math.max(0, value));
}
