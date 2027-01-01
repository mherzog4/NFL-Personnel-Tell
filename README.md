# NFL-Personnel-Tell

[![CI](https://github.com/mherzog4/NFL-Personnel-Tell/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/mherzog4/NFL-Personnel-Tell/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/downloads/)
[![Live Explorer](https://img.shields.io/badge/Live%20Explorer-mattherzog.xyz-0b6e4f.svg)](https://mattherzog.xyz/nfl-personnel-tells/)

NFL self-scout and opponent tendency analytics from public nflverse data. This
personnel tell detector finds formation, motion, and personnel cues that predict
the next call, then keeps only splits that survive hierarchical Bayesian
shrinkage, Benjamini-Hochberg FDR, and a league-in-cue surprise check. Every
surfaced tell carries sample size, raw and shrunk rates, baselines, exact p/q
values, and NFL film citations (`game_id` + `play_id`) a coach can pull.

**Live explorer:** [https://mattherzog.xyz/nfl-personnel-tells/](https://mattherzog.xyz/nfl-personnel-tells/)

This is a front-office football analytics tool: actionable cues, film-verifiable,
with the statistical filters written down.

## Verified examples from the committed snapshots

The default explorer snapshot is the live **2026** nflverse scan through week 16
(`2026-w16-partial`, generated 2026-12-31 18:15 ET). It is labeled partial
because `pbp_participation_2026` is not published yet. FTN charting and
play-by-play are live. Personnel and player on/off tells stay withheld until
participation lands. The complete **2025** week-22 snapshot remains selectable.

**2026 live #1 league-in-cue surprise.** Carolina Panthers pistol on early downs
points to an RPO.

| Field | Value |
| --- | --- |
| Tell id | `CAR\|2026\|formation_PISTOL\|early_down\|rpo\|high` |
| Sample | 40/74 = **54.1%** raw, **51.4%** shrunk, 14 games |
| NFL average from pistol in this look | **12.2%** |
| Panthers early-down RPO baseline | 11.5% |
| 95% CI | 40.5%–62.3% |
| BH-FDR q | `6.08e-14` |
| Film citation | `game_id=2026_02_CAR_ATL`, `play_id=309` |

Open that row in the explorer:
[Carolina pistol / early down / RPO](https://mattherzog.xyz/nfl-personnel-tells/?tell=CAR%7C2026%7Cformation_PISTOL%7Cearly_down%7Crpo%7Chigh).

**2025 Mack Hollins early-down 11-personnel on/off validation.** The detector
reproduces the public Patriots split without forcing the published 54/56 count.
On 2025 nflverse data, New England passed on **82/87** early-down 11-personnel
snaps with Mack Hollins off the field (**94.3%** raw, **92.0%** shrunk) versus
**171/290** (**59.0%**) with Hollins on. BH-FDR q = `5.54e-09`. Full
reconciliation lives in [`reports/hollins_benchmark.md`](reports/hollins_benchmark.md).

## System architecture and weekly pipeline

```mermaid
flowchart LR
  subgraph sources [nflverse sources]
    pbp[pbp]
    ftn[ftn_charting]
    part[participation]
    rost[rosters_weekly]
    sched[schedules]
    players[players]
    snaps[snap_counts]
  end

  ingest[Ingestion and Open-Data Boundary Check]
  matrix[Cue and Situation Matrix]
  engine[Empirical-Bayes Shrinkage plus BH-FDR plus League-in-Cue Surprise Engine]
  explorer[Interactive Explorer at mattherzog.xyz/nfl-personnel-tells]
  pdf[1-Page Coach PDF Brief]
  cards[X Visual Cards]
  refresh[Automated Tue and Wed GitHub Actions Refresh]

  pbp --> ingest
  ftn --> ingest
  part --> ingest
  rost --> ingest
  sched --> ingest
  players --> ingest
  snaps --> ingest
  ingest --> matrix --> engine
  engine --> explorer
  engine --> pdf
  engine --> cards
  engine --> refresh
```

| Module | Role |
| --- | --- |
| `data/` | Load allowlisted nflverse tables, cache parquet locally, join on `game_id` + `play_id`. |
| `features/` | One row per eligible snap. Pre-snap cues only. Situational buckets for down, distance, field zone, and score state. |
| `stats/` | League to team to cue empirical-Bayes pooling, exact binomial tests, BH-FDR. |
| `scanner/` | Predeclared scan grid across 32 teams, five targets, and tell dimensions. |
| `brief/` | Weekly 1-page US Letter self-scout and opponent-tell briefs. |
| `explorer/` | Chunked static snapshot exporter for the public web explorer. |
| `web/` | Vite + React explorer: 32 teams, shareable filters, citation drill-down. |
| `cards/` | Static X/Twitter cards for one validated tell. Draft caption only; never publishes. |
| `refresh/` | Weekly current-season ingest, delayed-source handling, 32-team scan, briefs, and atomic snapshot promotion. |

## Anti-slop statistical filtering funnel

```mermaid
flowchart TD
  raw[Raw Cue x Situation Splits]
  gate[Sample Size and Multi-Game Spread Gate]
  shrink[Hierarchical Empirical-Bayes Shrinkage]
  fdr[Benjamini-Hochberg FDR Control]
  surprise[League-in-Cue Surprise Gate]
  film[Film-Verified Tell with game_id and play_id citations]

  raw --> gate --> shrink --> fdr --> surprise --> film
```

The surprise gate suppresses obvious structural priors such as empty-backfield
pass looks unless the club is a 12 percentage-point league outlier in that same
cue and situation. Default scan gates are `min_n=20`, `min_games=3`,
`min_complement_n=20`, `min_lift=0.10`, and `q <= 0.05`. Candidates without film
citations are withheld.

## Quickstart

```bash
# from the repo root
uv sync --group dev
uv run nfl-tell load --season 2024
uv run nfl-tell scan --season 2024 --team NE --weeks 1-18 --out-dir out/ne-2024
uv run nfl-tell scan --season 2024 --all-teams --weeks 1-18 --formats json csv md
```

`nfl-tell` is an alias for `nfl-personnel-tell`.

Reproduce the Mack Hollins 2025 benchmark and the 32-team audit from live
nflverse data or the local cache:

```bash
uv run nfl-tell load --season 2025
uv run nfl-tell benchmark hollins --season 2025 --out reports/hollins_benchmark.md
```

The committed report in `reports/hollins_benchmark.md` is generated by that
command. CI stays offline and uses the synthetic 54/56 fixture.

Offline reuse of the local cache:

```bash
uv run nfl-tell scan --season 2024 --team NE --offline --out-dir out/ne-2024
```

Scan a previously built feature table with no network:

```bash
uv run nfl-tell scan --from-features out/features.parquet --team NE --out-dir out/ne
```

## CLI reference

All commands below are implemented in `src/nfl_personnel_tell/cli.py`.

### `load`

Download and cache allowlisted nflverse tables.

```bash
uv run nfl-tell load --season 2024
uv run nfl-tell load --season 2023-2024 --weeks 1-18 --offline
```

### `scan`

Scan one team or all 32 teams. Writes JSON, CSV, and coach-ready Markdown.

```bash
uv run nfl-tell scan --season 2024 --team NE --weeks 1-18 --out-dir out/ne-2024
uv run nfl-tell scan --season 2024 --all-teams --weeks 1-18 --formats json csv md
```

Useful flags: `--from-features`, `--offline`, `--refresh`, `--min-n`,
`--min-games`, `--q-threshold`, `--min-lift`, `--write-features`.

### `benchmark hollins`

Reproduce the 2025 Mack Hollins early-down 11-personnel pass tell and run the
32-team audit.

```bash
uv run nfl-tell benchmark hollins --season 2025 --out reports/hollins_benchmark.md
```

### `brief`

Generate a 1-page weekly matchup brief as Markdown, HTML, PDF, and a citations
CSV. `--week` is the upcoming game. The scan uses completed weeks through
`week-1` unless `--data-through` or `--weeks` is set. Omit `--opponent` to
resolve the matchup from nflverse `schedules`.

```bash
uv run nfl-tell brief --team NE --season 2024 --week 8 --out-dir briefs/ne-2024-w8
uv run nfl-tell brief --team NE --opponent BUF --season 2024 --week 8 --offline
uv run nfl-tell brief --team NE --opponent BUF --season 2023 --week 9 \
  --from-features out/features.parquet --prior-week 8 --out-dir briefs/ne-buf
```

PDF export uses WeasyPrint and needs native libraries (`pango`, `cairo`,
`harfbuzz`). CI installs those on Ubuntu. Markdown, HTML, and the citations CSV
do not need the PDF stack.

### `explorer-export`

Write the chunked static JSON snapshot consumed by `web/`.

```bash
uv run nfl-tell explorer-export --demo --out-dir web/public/data
uv run nfl-tell explorer-export --season 2025 --offline --out-dir web/public/data
uv run nfl-tell explorer-export --from-scan out/tells.json --from-features out/features.parquet --out-dir web/public/data
```

### `card`

Render a publication-grade X/Twitter card for one validated tell. The command
writes a PNG, optional SVG, `*.alt.txt`, and a draft `*.caption.txt`. It never
posts. Tells that missed FDR or the other detector filters are refused.

```bash
uv run nfl-tell card --from-explorer web/public/data --team LA \
  --tell "LA|2026|formation_UNDER CENTER|early_down|play_action|high" \
  --format square --out-dir cards/la-2026
uv run nfl-tell card --from-explorer web/public/data/snapshots/2025-w22 --team NE \
  --tell "player_off:00-0033555:Mack Hollins|personnel_11|early_down|pass|high" \
  --format both --svg --out-dir cards/hollins
uv run nfl-tell card --from-scan out/tells.json --team NE --format square
uv run nfl-tell card --from-features out/features.parquet --team NE
uv run nfl-tell card --offline --team NE --tell Hollins --format both
```

Default public cards use nflverse only. A local mixed-source note may be passed
with `--private-note`; that path stays gitignored and the card is refused unless
the note and the rendered card include the exact credit `per @FantasyPtsData`.

### `refresh`

Refresh the current season after nflverse updates `ftn_charting` and
`participation`. The command compares checksums and week coverage against the
previous manifest, rebuilds features, reruns the 32-team Bayesian + BH-FDR scan,
writes upcoming-matchup briefs, and atomically promotes an explorer snapshot
only after schema, coverage, citation, licensing, and data-boundary checks pass.

```bash
uv run nfl-tell refresh
uv run nfl-tell refresh --season 2025 --week 8 --dry-run
uv run nfl-tell refresh --allow-partial
uv run nfl-tell refresh --offline --snapshot-dir snapshots
```

By default the pipeline waits until both participation and FTN charting cover
the latest completed week. `--allow-partial` publishes an FTN-only snapshot when
participation lags, labels briefs and the explorer snapshot as partial, and
never invents personnel or participation values. Unchanged inputs are a no-op.
Failed validation leaves the previous successful snapshot in place. Snapshots
and run summaries are written under `snapshots/` and are not committed.

The GitHub Actions workflow `.github/workflows/weekly-refresh.yml` runs Tuesday
13:00 UTC, retries Tuesday 18:00 UTC, and retries again Wednesday 15:00 UTC,
plus manual dispatch. It never posts to X or sends external messages.

### `check-boundary`

Scan the repo for non-nflverse data artifacts.

```bash
uv run nfl-tell check-boundary --root .
```

## Web explorer

Production: [https://mattherzog.xyz/nfl-personnel-tells/](https://mattherzog.xyz/nfl-personnel-tells/)

```bash
cd web
npm install
npm run dev
```

Vite uses `base: process.env.VITE_BASE_PATH ?? "/nfl-personnel-tells/"`, so
`npm run dev` and `npm run preview` serve the app at `/nfl-personnel-tells/`
unless `VITE_BASE_PATH` is set. Data fetches resolve `data/manifest.json` and
`data/teams/{TEAM}.json` against `import.meta.env.BASE_URL`.

The explorer opens on League Top Tells from the lightweight `top_league_tells`
array in `manifest.json`, ranked by surprise versus the NFL average in that same
look. Empty-backfield and shotgun passing priors stay hidden unless a club is a
genuine league outlier. Team Self-Scout and Opponent Tells still load one
`teams/{TEAM}.json` chunk. Clicking a row opens a shareable Tell Analysis view
(`?tell=<id>`). Filters persist in the URL on both `/nfl-personnel-tells` and
`/nfl-personnel-tells/`. Displayed `q`-values are the original full-scan FDR
values; changing filters never recomputes FDR.

A fixture demo remains available for offline use via
`uv run nfl-tell explorer-export --demo`.

## Methodology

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
   league situational rate, then team situational rate, then cue rate. Prior
   strength is estimated by method of moments with safeguards. Small samples
   such as 6-for-7 shrink toward the team baseline.
4. **Testing.** Two-sided Fisher exact test of cue counts versus complementary
   plays, so uncertainty in both samples is counted. Shrinkage is used for
   effect estimation. Benjamini-Hochberg FDR is applied to the complete
   predeclared family, default `q <= 0.05`.
5. **Filters.** Configurable minimum `n`, minimum games, minimum complement `n`,
   minimum lift, and a 95% credible interval that excludes the team baseline.
   Candidates without film citations are withheld.
6. **League-in-cue surprise.** Explorer ranking compares the club's shrunk rate
   with the NFL rate in the same cue, situation, and target. Structural
   formation priors stay hidden unless the absolute league-in-cue lift is at
   least 12 percentage points.

Mandatory fields on every tell: `n`, `k`, `raw_rate`, `shrunk_rate`, `ci_low`,
`ci_high`, `team_baseline`, `league_baseline`, `lift_vs_team`, `p_value`,
`q_value`, and `citations`.

Offense targets: pass, screen, play-action, RPO. Defense target: blitz.
Situations: early down, third down, third-and-short/medium/long, red zone,
goal-to-go, and neutral.

## Strict open-data boundary and licensing

This project uses **only nflverse data** loaded through `nflreadpy`. The loader
allowlists seven tables: `pbp`, `participation`, `ftn_charting`, `players`,
`rosters_weekly`, `schedules`, and `snap_counts`.

- Most nflverse tables are [CC-BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- `ftn_charting` and **2023+ `participation`** are
  [CC-BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
- Credit nflverse, FTN Data via nflverse, NFL Next Gen Stats via nflverse, and
  Pro Football Reference via nflverse. Derived tables were modified.

See [DATA_ATTRIBUTION.md](DATA_ATTRIBUTION.md) for the full license table,
required credits, and ShareAlike rules. Public derived datasets that adapt FTN
or 2023+ participation must remain CC-BY-SA 4.0. The committed explorer snapshot
in `web/public/data/` is one of those derived products.

Software in this repository is MIT-licensed. See [LICENSE](LICENSE).

## FAQ

**What is an NFL personnel tell?**
A pre-snap cue, such as pistol, 11 personnel, or a skill player on or off the
field, that shifts the next call relative to the same club in the same
situation. The detector reports the split only after sample-size, shrinkage,
FDR, and citation checks.

**How is this different from a raw tendency report?**
Raw rates on 6-for-7 samples create false confidence. Hierarchical empirical-Bayes
shrinkage pulls thin samples toward the team baseline, and Benjamini-Hochberg
FDR controls the full scanned family. League-in-cue surprise then hides
league-wide structural looks unless a club is a real outlier.

**Why is the 2026 snapshot labeled partial?**
nflverse has not published 2026 participation yet. Formation, motion, RPO,
play-action, screen, and blitz tells can still run from play-by-play and FTN
charting. Personnel and player on/off tells wait for participation. Switch the
explorer to the 2025 week-22 snapshot for full 11-man personnel splits.

**Can I verify a tell on film?**
Yes. Every surfaced tell stores `game_id` and `play_id` citations. The explorer
Tell Analysis view lists those plays. The Hollins benchmark and the Panthers
pistol example above both include a citation you can look up.

**Does the weekly job publish automatically to social platforms?**
No. `nfl-tell card` writes a PNG and a draft caption. `nfl-tell refresh` and the
Tuesday/Wednesday GitHub Actions workflow never post to X or send external
messages.

**How should I cite this repository?**
Use the GitHub "Cite this repository" widget, which reads [`CITATION.cff`](CITATION.cff).
When you publish derived tell tables, also follow the nflverse attribution in
[DATA_ATTRIBUTION.md](DATA_ATTRIBUTION.md).

## Development

```bash
uv sync --group dev
uv run ruff check src tests
uv run ruff format --check src tests
uv run pytest
uv run nfl-tell check-boundary --root .

cd web
npm install
npm test
npm run build
```

CI runs the Python lint/offline pytest suite and the `web/` typecheck, unit
tests, and production build. Tests use synthetic fixtures and do not call the
network.

## Scope of v1

Included: ingestion, feature builder, statistical engine, scanner, CLI
exports, the live-data Hollins benchmark / 32-team audit, the 1-page weekly
coach-ready brief generator, the public personnel-tell explorer, X/Twitter
visual cards, and the weekly in-season nflverse refresh pipeline.
