# NFL-Personnel-Tell

Automated NFL personnel, formation, and motion tell detector for self-scout and
opponent prep. The v1 engine loads public nflverse tables, builds pre-snap
situational features, shrinks noisy rates with hierarchical empirical-Bayes
Beta-Binomial pooling, and corrects the full hypothesis family with
Benjamini-Hochberg FDR. Every surfaced tell carries sample size, raw and shrunk
rates, baselines, exact p/q values, and `game_id` + `play_id` film citations.

This is a front-office tool: actionable cues a coach can verify on film.

## Architecture

```
nflreadpy  →  data/ (allowlisted load + parquet cache + join)
           →  features/ (personnel, on/off, formation, motion, situations, targets)
           →  stats/ (hierarchical EB shrinkage, binomial tests, BH-FDR)
           →  scanner/ + CLI (JSON, CSV, coach-ready Markdown)
```

| Module | Role |
| --- | --- |
| `data/` | Load `pbp`, `participation`, `ftn_charting`, `players`, `rosters_weekly`, `schedules`, `snap_counts`. Cache parquet locally. Join on `game_id` + `play_id`, normalizing `nflverse_game_id` / `nflverse_play_id`. |
| `features/` | One row per eligible snap. Pre-snap cues only. Situational buckets for down, distance, field zone, and score state. |
| `stats/` | League → team → cue empirical-Bayes pooling, exact binomial tests, BH-FDR. |
| `scanner/` | Predeclared scan grid across 32 teams, five targets, and tell dimensions. |

## Quickstart

```bash
# from the repo root
uv sync --group dev
uv run nfl-personnel-tell load --season 2024
uv run nfl-personnel-tell scan --season 2024 --team NE --weeks 1-18 --out-dir out/ne-2024
uv run nfl-personnel-tell scan --season 2024 --all-teams --weeks 1-18 --formats json csv md
```

Offline reuse of the local cache:

```bash
uv run nfl-personnel-tell scan --season 2024 --team NE --offline --out-dir out/ne-2024
```

Scan a previously built feature table (no network):

```bash
uv run nfl-personnel-tell scan --from-features out/features.parquet --team NE --out-dir out/ne
```

## Statistical methodology

1. **Eligible snaps.** Offensive plays with a down, excluding kneels, spikes,
   special teams, two-point tries, and no-plays. Run/pass uses `qb_dropback`
   versus designed rush; scrambles count as pass calls. Screen, play-action, and
   RPO use FTN charting. Blitz uses the defensive team and FTN `n_blitzers >= 1`
   on opponent dropbacks.
2. **Complementary baselines.** A cue is compared with the same team, situation,
   and (for player splits) personnel package on complementary plays. Candidate
   plays are excluded from the baseline so the comparison is not circular.
   League baselines use the same situation on other teams.
3. **Hierarchical shrinkage.** Empirical-Bayes Beta-Binomial pooling:
   league situational rate → team situational rate → cue rate. Prior strength is
   estimated by method of moments with safeguards. Small samples such as 6-for-7
   shrink toward the team baseline.
4. **Testing.** Two-sided Fisher exact test of cue counts versus complementary
   plays, so uncertainty in both samples is counted. Shrinkage is used for
   effect estimation. Benjamini-Hochberg FDR is applied to the complete
   predeclared family, default `q <= 0.05`.
5. **Filters.** Configurable minimum `n`, minimum games, minimum lift, and a
   95% credible interval that excludes the team baseline. Candidates without
   film citations are withheld.

Mandatory fields on every tell: `n`, `k`, `raw_rate`, `shrunk_rate`, `ci_low`,
`ci_high`, `team_baseline`, `league_baseline`, `lift_vs_team`, `p_value`,
`q_value`, and `citations`.

## Data attribution

This project uses **only nflverse data** loaded through `nflreadpy`.

- Most nflverse tables are [CC-BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- `ftn_charting` and **2023+ `participation`** are
  [CC-BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
- Credit nflverse, FTN Data via nflverse, NFL Next Gen Stats via nflverse, and
  Pro Football Reference via nflverse. Derived tables were modified.

See [DATA_ATTRIBUTION.md](DATA_ATTRIBUTION.md) for the full license table,
required credits, and ShareAlike rules. Public derived datasets that adapt FTN
or 2023+ participation must remain CC-BY-SA 4.0.

Software in this repository is MIT-licensed. See [LICENSE](LICENSE).

## Development

```bash
uv sync --group dev
uv run ruff check src tests
uv run ruff format --check src tests
uv run pytest
```

CI runs the same lint and offline pytest suite. Tests use synthetic fixtures and
do not call the network.

## Scope of v1

Included: ingestion, feature builder, statistical engine, scanner, and CLI
exports. Weekly brief automation, a public explorer, and visual cards are later
deliverables.
