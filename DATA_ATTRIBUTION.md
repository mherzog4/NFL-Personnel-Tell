# Data Attribution and Licenses

This project uses **only public nflverse data**. It does not ingest, store, or
redistribute Fantasy Points Data tables, CSVs, or paywalled fields.

## Sources

| Dataset | Provider via nflverse | First season | License |
| --- | --- | --- | --- |
| `pbp` | nflverse / nflfastR | 1999 | [CC-BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| `players` | nflverse | — | [CC-BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| `rosters_weekly` | nflverse | 2002 | [CC-BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| `schedules` | nflverse | 1999 | [CC-BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| `snap_counts` | Pro Football Reference via nflverse | 2012 | [CC-BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| `participation` (2016–2022) | NFL Next Gen Stats via nflverse | 2016 | [CC-BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| `participation` (2023+) | FTN Data via nflverse | 2023 | [CC-BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| `ftn_charting` | FTN Data via nflverse | 2022 | [CC-BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |

nflverse data releases: [https://github.com/nflverse/nflverse-data](https://github.com/nflverse/nflverse-data)

Python loader: [`nflreadpy`](https://github.com/nflverse/nflreadpy) (MIT). The
nflreadpy package license does **not** replace the data licenses above.

## Required credits

When you publish tells, briefs, charts, or derived tables from this tool:

1. Credit **nflverse** (`https://github.com/nflverse`).
2. Credit **FTN Data via nflverse** for `ftn_charting` and 2023+ `participation`.
3. Credit **NFL Next Gen Stats via nflverse** for 2016–2022 `participation`.
4. Credit **Pro Football Reference via nflverse** for `snap_counts`.
5. State that the derived tables were **modified** (joined, filtered, aggregated,
   and scored by NFL-Personnel-Tell).

Example:

> Play-by-play, participation, and FTN charting from nflverse. FTN charting and
> 2023+ participation © FTN Data via nflverse, licensed CC-BY-SA 4.0. Derived
> tell tables modified by NFL-Personnel-Tell.

## ShareAlike

`ftn_charting` and 2023+ `participation` are licensed **CC-BY-SA 4.0**. Any
public derived dataset that adapts those tables must be released under
CC-BY-SA 4.0 (or a compatible ShareAlike license), with attribution, and with
an indication that the data were modified.

The **software** in this repository is MIT-licensed. Public derived **data**
products that include FTN or 2023+ participation fields inherit CC-BY-SA 4.0.

## Data boundary

- Public repo, CLI exports, the static explorer snapshot, visual cards, and any public app or API: nflverse only.
- The explorer snapshot in `web/public/data/` is a derived nflverse product. Because it adapts FTN charting and 2023+ participation, it is released under CC-BY-SA 4.0 with the attribution in `manifest.json`.
- Optional private work belongs in the gitignored `private/` directory and must
  never be committed. Mixed-source card notes are local-only and must carry the
  exact credit `per @FantasyPtsData` before a card can be rendered.
- `nfl-tell check-boundary --root .` scans tracked files and public builds, and
  skips untracked gitignored private inputs.
- The loader allowlists the seven nflverse tables above and rejects other
  sources.
