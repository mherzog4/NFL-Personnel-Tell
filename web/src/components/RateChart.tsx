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
  const leagueCue = clamp(rates.league_cue_rate);
  const team = clamp(rates.team_baseline);
  const raw = clamp(rates.raw_rate);
  const ciLow = clamp(rates.ci_low);
  const ciHigh = clamp(rates.ci_high);

  if (compact) {
    return (
      <div
        className="compare-bar"
        role="img"
        aria-label={`Shrunk rate ${formatPct(rates.shrunk_rate)} versus NFL average in this look ${formatPct(rates.league_cue_rate)}`}
      >
        <span className="compare-fill" style={{ width: `${focal * 100}%` }} />
        <span className="compare-marker" style={{ left: `${leagueCue * 100}%` }} />
      </div>
    );
  }

  return (
    <div className="rate-stack">
      <BarRow
        label="This team in this look"
        value={focal}
        tone="focal"
        detail={`${formatPct(rates.shrunk_rate)} shrunk · ${formatPct(rates.raw_rate)} raw`}
      />
      <div className="bar-row analysis-bar">
        <span className="bar-label">95% CI</span>
        <div className="bar-track">
          <span
            className="ci-range"
            style={{ left: `${ciLow * 100}%`, width: `${Math.max(0, ciHigh - ciLow) * 100}%` }}
          />
        </div>
        <span className="bar-value">
          {formatPct(rates.ci_low)} to {formatPct(rates.ci_high)}
        </span>
      </div>
      <BarRow
        label="NFL average in this look"
        value={leagueCue}
        tone="league"
        detail={formatPct(rates.league_cue_rate)}
      />
      <BarRow
        label="This team overall"
        value={team}
        tone="baseline"
        detail={formatPct(rates.team_baseline)}
      />
      <p className="rate-footnote">
        Raw {formatPct(raw)} is the unshrunk count. The headline rate is the shrunk estimate.
      </p>
    </div>
  );
}

function BarRow({
  label,
  value,
  tone,
  detail,
}: {
  label: string;
  value: number;
  tone: "focal" | "raw" | "baseline" | "league";
  detail: string;
}) {
  return (
    <div className="bar-row analysis-bar">
      <span className="bar-label">{label}</span>
      <div className="bar-track">
        <span className={`bar-fill ${tone}`} style={{ width: `${value * 100}%` }} />
      </div>
      <span className="bar-value">{detail}</span>
    </div>
  );
}

function clamp(value: number): number {
  return Math.min(1, Math.max(0, value));
}
