# Mack Hollins Early-Down 11-Personnel Pass Tell — Live nflverse Benchmark

Play-by-play, participation, FTN charting, players, weekly rosters, schedules, and snap counts from nflverse. FTN charting and 2023+ participation © FTN Data via nflverse, licensed CC-BY-SA 4.0. Participation 2016-2022 © NFL Next Gen Stats via nflverse. Snap counts © Pro Football Reference via nflverse. Derived tables were modified by NFL-Personnel-Tell (joined, filtered, aggregated, and scored). This report is nflverse-only and contains no Fantasy Points Data.

Generated at 2026-12-31 07:00 UTC.
Season: **2025**. Team: **NE**. Player: **Mack Hollins** (`00-0033555`).

## Original source

- Author: Ryan Paganetti
- Published: 2026-09-09
- Post: https://x.com/RyanPaganetti/status/2097828676637483023
- Index: https://ryanpaganetti.com/content
- Claim: In 2025, when New England used 11 personnel WITHOUT Mack Hollins on the field, in games he played, they passed on 54 of 56 snaps in normal early down situations.
- Published counts: **54/56** (96.4% pass).
- Pass definition used here: The public post does not publish a machine-readable pass definition. This reproduction uses the v1 engine rule: a pass call is a dropback or scramble; a designed rush is a run. Sacks count as pass calls.

## Identity, availability, and primary filters

- GSIS ID resolved from nflverse `players` / `rosters_weekly`: `00-0033555`.
- Games Hollins appeared on an offensive snap: 17.
- Patriots games he missed: 2025_17_NE_NYJ, 2025_18_MIA_NE, 2025_19_LAC_NE, 2025_20_HOU_NE.
- Primary cue: New England early downs (1st-2nd), `personnel_group == 11`, valid 11-man lineup, games Hollins played, Hollins not in `offense_players`.
- Eligible snaps exclude kneels, spikes, special teams, two-point tries, aborted plays, deleted plays, and plays with no down.
- Pass = dropback or scramble. Designed rush = run. Sacks count as passes.

### Weekly roster status

| Week | Team | Status | Position |
| ---: | --- | --- | --- |
| 1 | NE | ACT | WR |
| 2 | NE | ACT | WR |
| 3 | NE | ACT | WR |
| 4 | NE | ACT | WR |
| 5 | NE | ACT | WR |
| 6 | NE | ACT | WR |
| 7 | NE | ACT | WR |
| 8 | NE | ACT | WR |
| 9 | NE | ACT | WR |
| 10 | NE | ACT | WR |
| 11 | NE | ACT | WR |
| 12 | NE | ACT | WR |
| 13 | NE | ACT | WR |
| 15 | NE | ACT | WR |
| 16 | NE | ACT | WR |
| 17 | NE | RES | WR |
| 18 | NE | RES | WR |
| 19 | NE | RES | WR |
| 20 | NE | RES | WR |
| 21 | NE | ACT | WR |
| 22 | NE | ACT | WR |

## Reproduced split

| Sample | n | k (passes) | Raw pass rate | Games | Non-passes |
| --- | ---: | ---: | ---: | ---: | ---: |
| Hollins OFF, primary | 87 | 82 | 94.3% | 16 | 5 |
| Hollins ON, primary | 290 | 171 | 59.0% | 17 | 119 |
| NE early-down 11, games played | 377 | 253 | 67.1% | 17 | 124 |
| NE early downs, all personnel | 975 | 534 | 54.8% | 21 | 441 |
| League early-down 11, excluding NE | 13682 | 8686 | 63.5% | 285 | 4996 |

Published benchmark: **54/56**. Reproduced primary split: **82/87** (94.3%). Hollins-on comparison: **171/290** (59.0%).

Counts are **not** forced to 54/56. The reconciliation table records every definitional variant that changes the numerator or denominator.

## v1 detector on the same data

- Cue: `player_off:00-0033555:Mack Hollins|personnel_11`
- Situation / target: `early_down` / `pass`
- n / k: **87 / 82**
- Raw rate: **94.3%**
- Shrunk posterior rate: **92.0%** (95% CI 85.7%-96.6%)
- Team baseline: 57.9%; league baseline: 55.2%
- Complement (Hollins on): 171/290
- p-value: `2.001e-11`
- BH-FDR q-value: `5.542e-09`
- Rank in the scanned family: **407** of 112996
- Surfaced after filters: **yes**
- Testing family: league-wide scan, 112996 hypotheses.

Hollins-on detector row: 171/290 raw 59.0%, shrunk 59.2%, q `5.542e-09`.

## Reconciliation versus 54/56

| Definition | n | k | Raw | Δn vs 56 | Δk vs 54 | Notes |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Primary: games played, early down, personnel_group 11, Hollins off | 87 | 82 | 94.3% | +31 | +28 | Matches the v1 player-off / 11-personnel / early-down cue. |
| All NE games, including weeks Hollins missed | 160 | 133 | 83.1% | +104 | +79 | Inflates the off sample with IR/inactive weeks 17-20. |
| Games played, regular season only | 69 | 66 | 95.7% | +13 | +12 | Drops AFC Championship and Super Bowl snaps. |
| Games played, postseason only | 18 | 16 | 88.9% | -38 | -38 | Hollins returned for the AFC Championship and Super Bowl. |
| Games played, exclude two-minute | 62 | 59 | 95.2% | +6 | +5 | Two-minute is half_seconds_remaining <= 120. |
| Games played, quarters 1-3 | 62 | 57 | 91.9% | +6 | +3 | Drops fourth-quarter snaps, including Super Bowl hurry-up. |
| Games played, neutral situations | 40 | 37 | 92.5% | -16 | -17 | Neutral = quarters 1-3, one-score, not two-minute. |
| Games played, standard 11 (1 RB, 1 TE, 3 WR, 5 OL) | 85 | 81 | 95.3% | +29 | +27 | Excludes 11+OL6 tackle-eligible packages, including Super Bowl play 583. |
| Games played, standard 11, quarters 1-3 | 60 | 56 | 93.3% | +4 | +2 | This Super Bowl subset is 6 snaps, matching Paganetti's 'six times' note. |
| Games played, exclude sacks from the denominator | 80 | 75 | 93.8% | +24 | +21 | Sacks remain pass calls in the primary definition. |
| Games played, dropbacks only (exclude scrambles from passes) | 87 | 74 | 85.1% | +31 | +20 | Shows the effect of counting scrambles as runs rather than pass calls. |
| Games played, shotgun only | 78 | 75 | 96.2% | +22 | +21 | Most Hollins-off 11-personnel snaps are shotgun. |
| Games played, exclude red zone and goal-to-go | 77 | 73 | 94.8% | +21 | +19 | Field-zone sensitivity; not part of the published 54/56 wording. |
| Games played, exclude FTN no-huddle | 74 | 69 | 93.2% | +18 | +15 | No-huddle is charted by FTN; missing charting stays in the sample. |
| Games played, exclude plays with a recorded penalty flag | 85 | 80 | 94.1% | +29 | +26 | Accepted no-plays are already removed by play_type; this drops live-ball penalties. |

### How to read the gap

- Including weeks Hollins missed (IR / inactive) adds every early-down 11-personnel snap from those games to the OFF sample.
- `personnel_group == 11` still includes rare 11+OL6 tackle-eligible packages. Paganetti's Super Bowl note of six Hollins-off early-down snaps matches standard 11 personnel in quarters 1-3, which excludes the Super Bowl tackle-eligible play.
- The public post does not define 'normal early downs' with clock or score cuts. Two-minute, quarter, neutral-situation, and no-huddle variants are listed above rather than selected after seeing which one equals 56.
- Scrambles and sacks are pass calls in the v1 engine. Alternative treatments are shown so a film reviewer can match a different charting rule.
- Participation coverage for 2025 regular season and postseason is complete for the Patriots games in this extract; missing-lineup snaps are not used for the player split.

## Film-verification list

Data verification: each `game_id` + `play_id` was resolved to a Patriots early-down 11-personnel snap with Hollins off the field in a game he played. **Film review status: not reviewed.** These citations are ready for coach film; they are not marked film-verified.

Primary OFF sample: 87 snaps. Non-pass exceptions: 5.

### Non-pass exceptions

| game_id | play_id | Week | Qtr | Down | Dist | Outcome | Data verified | Film reviewed | Description |
| --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- | --- |
| `2025_05_NE_BUF` | 663 | 5 | 1 | 1 | 10 | run | yes | no | (5:07) 4-A.Gibson right guard to NE 35 for 2 yards (72-P.Mathis). |
| `2025_06_NE_NO` | 1897 | 6 | 2 | 1 | 10 | run | yes | no | (1:39) 38-R.Stevenson up the middle to NE 42 for 3 yards (90-B.Bresee). |
| `2025_15_BUF_NE` | 180 | 15 | 1 | 2 | 6 | run | yes | no | (11:52) (Shotgun) 3-D.Douglas left end to BUF 16 for 5 yards (96-D.Walker; 31-M.Hairston). |
| `2025_21_NE_DEN` | 1824 | 21 | 2 | 1 | 10 | run | yes | no | (1:35) (Shotgun) 38-R.Stevenson right tackle to NE 15 for 5 yards (49-A.Singleton; 29-J.McMillian). |
| `2025_21_NE_DEN` | 2569 | 21 | 3 | 1 | 7 | run | yes | no | (7:36) (Shotgun) 74-T.Munford reported in as eligible. 38-R.Stevenson right guard to DEN 2 for 5 yards (96-E.Uwazurike). |

### All primary Hollins-off snaps

| game_id | play_id | Week | Qtr | Down | Dist | Outcome | Data verified | Film reviewed |
| --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| `2025_01_LV_NE` | 1331 | 1 | 2 | 2 | 10 | pass | yes | no |
| `2025_01_LV_NE` | 2423 | 1 | 3 | 1 | 10 | pass | yes | no |
| `2025_01_LV_NE` | 2448 | 1 | 3 | 2 | 3 | pass | yes | no |
| `2025_01_LV_NE` | 2473 | 1 | 3 | 1 | 10 | scramble | yes | no |
| `2025_01_LV_NE` | 2495 | 1 | 3 | 2 | 7 | pass | yes | no |
| `2025_01_LV_NE` | 3839 | 1 | 4 | 1 | 10 | pass | yes | no |
| `2025_01_LV_NE` | 3862 | 1 | 4 | 2 | 10 | pass | yes | no |
| `2025_01_LV_NE` | 3887 | 1 | 4 | 1 | 10 | sack | yes | no |
| `2025_01_LV_NE` | 4221 | 1 | 4 | 1 | 10 | pass | yes | no |
| `2025_01_LV_NE` | 4246 | 1 | 4 | 1 | 10 | pass | yes | no |
| `2025_01_LV_NE` | 4271 | 1 | 4 | 2 | 2 | pass | yes | no |
| `2025_02_NE_MIA` | 524 | 2 | 1 | 2 | 12 | pass | yes | no |
| `2025_02_NE_MIA` | 1312 | 2 | 2 | 2 | 10 | pass | yes | no |
| `2025_02_NE_MIA` | 1480 | 2 | 2 | 2 | 8 | scramble | yes | no |
| `2025_02_NE_MIA` | 2840 | 2 | 3 | 2 | 12 | pass | yes | no |
| `2025_03_PIT_NE` | 3332 | 3 | 4 | 2 | 5 | pass | yes | no |
| `2025_03_PIT_NE` | 3357 | 3 | 4 | 1 | 10 | pass | yes | no |
| `2025_03_PIT_NE` | 3816 | 3 | 4 | 1 | 10 | pass | yes | no |
| `2025_03_PIT_NE` | 3846 | 3 | 4 | 2 | 2 | pass | yes | no |
| `2025_03_PIT_NE` | 3871 | 3 | 4 | 1 | 10 | pass | yes | no |
| `2025_03_PIT_NE` | 3903 | 3 | 4 | 2 | 2 | scramble | yes | no |
| `2025_03_PIT_NE` | 3930 | 3 | 4 | 1 | 10 | sack | yes | no |
| `2025_03_PIT_NE` | 3950 | 3 | 4 | 2 | 13 | pass | yes | no |
| `2025_04_CAR_NE` | 871 | 4 | 1 | 1 | 10 | pass | yes | no |
| `2025_04_CAR_NE` | 1368 | 4 | 2 | 1 | 10 | pass | yes | no |
| `2025_04_CAR_NE` | 1420 | 4 | 2 | 1 | 10 | pass | yes | no |
| `2025_04_CAR_NE` | 2507 | 4 | 3 | 2 | 9 | pass | yes | no |
| `2025_05_NE_BUF` | 663 | 5 | 1 | 1 | 10 | run | yes | no |
| `2025_05_NE_BUF` | 1447 | 5 | 2 | 2 | 6 | pass | yes | no |
| `2025_05_NE_BUF` | 2072 | 5 | 2 | 2 | 7 | pass | yes | no |
| `2025_05_NE_BUF` | 2596 | 5 | 3 | 1 | 10 | pass | yes | no |
| `2025_05_NE_BUF` | 3157 | 5 | 3 | 1 | 10 | pass | yes | no |
| `2025_05_NE_BUF` | 3180 | 5 | 3 | 2 | 10 | pass | yes | no |
| `2025_05_NE_BUF` | 3315 | 5 | 4 | 2 | 11 | pass | yes | no |
| `2025_05_NE_BUF` | 4230 | 5 | 4 | 2 | 9 | pass | yes | no |
| `2025_06_NE_NO` | 928 | 6 | 1 | 1 | 10 | pass | yes | no |
| `2025_06_NE_NO` | 1867 | 6 | 2 | 1 | 10 | pass | yes | no |
| `2025_06_NE_NO` | 1897 | 6 | 2 | 1 | 10 | run | yes | no |
| `2025_06_NE_NO` | 1919 | 6 | 2 | 2 | 7 | pass | yes | no |
| `2025_06_NE_NO` | 1979 | 6 | 2 | 1 | 10 | pass | yes | no |
| `2025_06_NE_NO` | 2027 | 6 | 2 | 1 | 10 | pass | yes | no |
| `2025_07_NE_TEN` | 1191 | 7 | 2 | 2 | 12 | pass | yes | no |
| `2025_07_NE_TEN` | 1723 | 7 | 2 | 1 | 10 | pass | yes | no |
| `2025_08_CLE_NE` | 130 | 8 | 1 | 2 | 10 | scramble | yes | no |
| `2025_08_CLE_NE` | 179 | 8 | 1 | 1 | 10 | scramble | yes | no |
| `2025_08_CLE_NE` | 270 | 8 | 1 | 2 | 8 | pass | yes | no |
| `2025_08_CLE_NE` | 1627 | 8 | 2 | 2 | 8 | pass | yes | no |
| `2025_08_CLE_NE` | 2324 | 8 | 3 | 2 | 9 | pass | yes | no |
| `2025_10_NE_TB` | 1811 | 10 | 2 | 2 | 11 | pass | yes | no |
| `2025_11_NYJ_NE` | 2360 | 11 | 3 | 1 | 10 | pass | yes | no |
| `2025_11_NYJ_NE` | 2409 | 11 | 3 | 2 | 5 | pass | yes | no |
| `2025_11_NYJ_NE` | 3262 | 11 | 4 | 1 | 10 | pass | yes | no |
| `2025_12_NE_CIN` | 2595 | 12 | 3 | 2 | 11 | pass | yes | no |
| `2025_13_NYG_NE` | 190 | 13 | 1 | 1 | 10 | pass | yes | no |
| `2025_13_NYG_NE` | 1777 | 13 | 2 | 2 | 6 | pass | yes | no |
| `2025_13_NYG_NE` | 2118 | 13 | 2 | 1 | 10 | pass | yes | no |
| `2025_13_NYG_NE` | 3078 | 13 | 4 | 2 | 8 | pass | yes | no |
| `2025_15_BUF_NE` | 180 | 15 | 1 | 2 | 6 | run | yes | no |
| `2025_15_BUF_NE` | 2707 | 15 | 3 | 1 | 10 | pass | yes | no |
| `2025_15_BUF_NE` | 3708 | 15 | 4 | 2 | 5 | sack | yes | no |
| `2025_16_NE_BAL` | 262 | 16 | 1 | 1 | 10 | pass | yes | no |
| `2025_16_NE_BAL` | 1180 | 16 | 2 | 1 | 10 | pass | yes | no |
| `2025_16_NE_BAL` | 1340 | 16 | 2 | 2 | 9 | sack | yes | no |
| `2025_16_NE_BAL` | 1781 | 16 | 2 | 1 | 10 | pass | yes | no |
| `2025_16_NE_BAL` | 1807 | 16 | 2 | 2 | 10 | pass | yes | no |
| `2025_16_NE_BAL` | 1835 | 16 | 2 | 1 | 10 | pass | yes | no |
| `2025_16_NE_BAL` | 1872 | 16 | 2 | 1 | 10 | pass | yes | no |
| `2025_16_NE_BAL` | 2412 | 16 | 3 | 1 | 10 | scramble | yes | no |
| `2025_16_NE_BAL` | 3467 | 16 | 4 | 1 | 10 | pass | yes | no |
| `2025_21_NE_DEN` | 528 | 21 | 1 | 2 | 12 | pass | yes | no |
| `2025_21_NE_DEN` | 1234 | 21 | 2 | 2 | 13 | pass | yes | no |
| `2025_21_NE_DEN` | 1824 | 21 | 2 | 1 | 10 | run | yes | no |
| `2025_21_NE_DEN` | 1846 | 21 | 2 | 2 | 5 | pass | yes | no |
| `2025_21_NE_DEN` | 2569 | 21 | 3 | 1 | 7 | run | yes | no |
| `2025_21_NE_DEN` | 2834 | 21 | 3 | 2 | 10 | scramble | yes | no |
| `2025_22_SEA_NE` | 400 | 22 | 1 | 1 | 10 | sack | yes | no |
| `2025_22_SEA_NE` | 583 | 22 | 1 | 1 | 10 | pass | yes | no |
| `2025_22_SEA_NE` | 639 | 22 | 1 | 2 | 13 | pass | yes | no |
| `2025_22_SEA_NE` | 1238 | 22 | 2 | 2 | 7 | sack | yes | no |
| `2025_22_SEA_NE` | 2708 | 22 | 3 | 1 | 10 | sack | yes | no |
| `2025_22_SEA_NE` | 2935 | 22 | 3 | 2 | 7 | scramble | yes | no |
| `2025_22_SEA_NE` | 2996 | 22 | 3 | 2 | 10 | pass | yes | no |
| `2025_22_SEA_NE` | 3588 | 22 | 4 | 1 | 10 | pass | yes | no |
| `2025_22_SEA_NE` | 3618 | 22 | 4 | 2 | 3 | pass | yes | no |
| `2025_22_SEA_NE` | 3982 | 22 | 4 | 1 | 10 | pass | yes | no |
| `2025_22_SEA_NE` | 4007 | 22 | 4 | 1 | 10 | pass | yes | no |
| `2025_22_SEA_NE` | 4032 | 22 | 4 | 2 | 2 | pass | yes | no |

## 32-team statistical audit

Observed league scan: **1593** surfaced tells from **112996** hypotheses.

### Null permutations

Outcomes were shuffled within team x game x down-bucket, preserving situational structure and game-level grouping. The detector was rerun on each seeded permutation.

- Permutations: 8 (seed 20251231)
- Observed discoveries: 1593
- Mean null discoveries: 2.38
- Max null discoveries: 6
- Null discovery counts: [2, 0, 0, 1, 6, 5, 5, 0]

| Team | Observed discoveries | Null discoveries across permutations |
| --- | ---: | ---: |
| ARI | 34 | 0.00 |
| ATL | 49 | 0.12 |
| BAL | 54 | 0.12 |
| BUF | 77 | 0.00 |
| CAR | 51 | 0.25 |
| CHI | 41 | 0.25 |
| CIN | 56 | 0.00 |
| CLE | 63 | 0.25 |
| DAL | 43 | 0.00 |
| DEN | 85 | 0.12 |
| DET | 47 | 0.00 |
| GB | 45 | 0.00 |
| HOU | 50 | 0.00 |
| IND | 40 | 0.12 |
| JAX | 49 | 0.25 |
| KC | 35 | 0.00 |
| LA | 64 | 0.50 |
| LAC | 53 | 0.00 |
| LV | 41 | 0.00 |
| MIA | 37 | 0.00 |
| MIN | 45 | 0.00 |
| NE | 57 | 0.12 |
| NO | 34 | 0.00 |
| NYG | 32 | 0.00 |
| NYJ | 33 | 0.00 |
| PHI | 47 | 0.00 |
| PIT | 80 | 0.00 |
| SEA | 54 | 0.12 |
| SF | 35 | 0.12 |
| TB | 57 | 0.00 |
| TEN | 46 | 0.00 |
| WAS | 59 | 0.00 |

### Planted-tell empirical FDR

Each simulation starts from a within-game null permutation, then plants a high early-down 11-personnel pass rate on the OFF split of one high-snap skill player for NE, KC, BUF, and SF.

- Simulations: 4 (seed 20251231)
- Planted keys: NE|player_off:00-0033090|early_down|pass, KC|player_off:00-0030506|early_down|pass, BUF|player_off:00-0037248|early_down|pass, SF|player_off:00-0033280|early_down|pass
- Mean discoveries: 30.00
- Mean true positives: 4.00
- Mean false positives: 8.50
- Empirical FDR after counting planted-team 11-personnel pass complements as related: **0.284**
- Strict empirical FDR counting only the four planted cues as true positives: **0.866**
- Planted-tell recovery rate: **100.0%**
- Planting one player-off split also moves the complementary on-split and overlapping 11-personnel teammates, so those related rows are not treated as false discoveries.

### Temporal holdout

Tells were selected on weeks 1-9 and scored on weeks 10-22 without refitting selection.

- Selected on train: 635
- Evaluated on holdout (n>0): 630
- Direction match rate (holdout cue vs holdout complement): 97.0%
- Mean |holdout raw - train shrunk|: 7.5%
- Mean train shrunk rate: 48.6%
- Mean holdout raw rate: 49.2%

| Team | Cue | Situation | Target | Train n | Train shrunk | Holdout n | Holdout raw | Direction match |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | --- |
| ATL | `formation_SHOTGUN` | early_down | pass | 177 | 90.3% | 129 | 84.5% | yes |
| ATL | `formation_PISTOL` | early_down | pass | 179 | 23.4% | 143 | 22.4% | yes |
| BUF | `formation_UNDER CENTER` | early_down | pass | 216 | 23.6% | 296 | 34.5% | yes |
| LA | `formation_UNDER CENTER` | early_down | play_action | 108 | 73.3% | 156 | 85.3% | yes |
| BUF | `formation_SHOTGUN` | early_down | pass | 170 | 83.0% | 225 | 77.3% | yes |
| HOU | `formation_UNDER CENTER` | early_down | play_action | 59 | 84.3% | 77 | 84.4% | yes |
| LA | `formation_SHOTGUN` | early_down | play_action | 104 | 5.6% | 182 | 5.5% | yes |
| HOU | `formation_SHOTGUN` | early_down | play_action | 164 | 9.5% | 209 | 11.0% | yes |
| CHI | `formation_SHOTGUN` | early_down | play_action | 128 | 13.4% | 178 | 9.0% | yes |
| ATL | `formation_SHOTGUN` | neutral | pass | 119 | 90.2% | 113 | 87.6% | yes |
| NE | `formation_SHOTGUN` | early_down | pass | 185 | 83.1% | 287 | 79.1% | yes |
| NE | `formation_UNDER CENTER` | early_down | pass | 228 | 33.4% | 272 | 27.6% | yes |
| CHI | `formation_UNDER CENTER` | early_down | play_action | 78 | 79.2% | 121 | 84.3% | yes |
| JAX | `formation_SHOTGUN` | early_down | play_action | 176 | 10.7% | 194 | 9.3% | yes |
| DET | `formation_UNDER CENTER` | early_down | play_action | 63 | 73.5% | 90 | 93.3% | yes |
| DET | `formation_SHOTGUN` | early_down | play_action | 107 | 3.7% | 172 | 5.8% | yes |
| JAX | `formation_UNDER CENTER` | early_down | play_action | 57 | 77.9% | 60 | 85.0% | yes |
| TB | `formation_SHOTGUN` | early_down | pass | 201 | 80.3% | 230 | 76.5% | yes |
| TB | `formation_SHOTGUN` | early_down | play_action | 163 | 8.9% | 176 | 8.0% | yes |
| DEN | `formation_SHOTGUN` | early_down | pass | 225 | 75.5% | 268 | 80.6% | yes |
| NE | `formation_UNDER CENTER` | early_down | play_action | 73 | 76.4% | 75 | 78.7% | yes |
| NE | `formation_SHOTGUN` | early_down | play_action | 157 | 14.4% | 227 | 7.9% | yes |
| NYJ | `formation_UNDER CENTER` | early_down | play_action | 39 | 77.2% | 48 | 85.4% | yes |
| JAX | `formation_SHOTGUN` | early_down | pass | 212 | 81.6% | 242 | 80.2% | yes |
| TB | `formation_UNDER CENTER` | early_down | play_action | 40 | 85.7% | 43 | 81.4% | yes |
| … | 610 additional holdout rows omitted | | | | | | | |

### Sensitivity

| Variant | min_n | q | Player cues | Require appearance | Discoveries | Family | Hollins tell surfaced |
| --- | ---: | ---: | ---: | --- | ---: | ---: | --- |
| baseline | 20 | 0.05 | 18 | yes | 1593 | 112996 | yes |
| min_n=10 | 10 | 0.05 | 18 | yes | 1845 | 112996 | yes |
| min_n=30 | 30 | 0.05 | 18 | yes | 1386 | 112996 | yes |
| alpha/q=0.01 | 20 | 0.01 | 18 | yes | 1277 | 112996 | yes |
| alpha/q=0.10 | 20 | 0.10 | 18 | yes | 1779 | 112996 | yes |
| player_cues=8 | 20 | 0.05 | 8 | yes | 1517 | 67576 | yes |
| player_cues=30 | 20 | 0.05 | 30 | yes | 1588 | 115124 | yes |
| include_missed_games | 20 | 0.05 | 18 | no | 1556 | 126096 | yes |

### Top surfaced league-wide tells

| Team | Cue | Situation | Target | n | k | Raw | Shrunk | 95% CI | q | Citations |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | --- | ---: | --- |
| LA | `formation_UNDER CENTER` | early_down | play_action | 264 | 217 | 82.2% | 80.2% | 75.3%-84.7% | 4.68e-84 | `2025_01_HOU_LA:209`, `2025_01_HOU_LA:296`, `2025_01_HOU_LA:328`, `2025_01_HOU_LA:948` |
| LA | `formation_SHOTGUN` | early_down | play_action | 286 | 12 | 4.2% | 5.8% | 3.4%-8.7% | 2.64e-81 | `2025_01_HOU_LA:847`, `2025_01_HOU_LA:1234`, `2025_01_HOU_LA:1685`, `2025_01_HOU_LA:2142` |
| DET | `formation_UNDER CENTER` | early_down | play_action | 153 | 133 | 86.9% | 84.3% | 78.3%-89.5% | 2.51e-69 | `2025_01_DET_GB:894`, `2025_01_DET_GB:919`, `2025_01_DET_GB:1432`, `2025_01_DET_GB:1595` |
| DET | `formation_SHOTGUN` | early_down | play_action | 279 | 12 | 4.3% | 5.4% | 3.1%-8.3% | 1.06e-68 | `2025_01_DET_GB:468`, `2025_01_DET_GB:1097`, `2025_01_DET_GB:1222`, `2025_01_DET_GB:1681` |
| CHI | `formation_SHOTGUN` | early_down | play_action | 306 | 29 | 9.5% | 11.2% | 8.0%-14.9% | 1.06e-68 | `2025_01_MIN_CHI:171`, `2025_01_MIN_CHI:620`, `2025_01_MIN_CHI:688`, `2025_01_MIN_CHI:1027` |
| ATL | `formation_SHOTGUN` | early_down | pass | 306 | 272 | 88.9% | 88.0% | 84.1%-91.3% | 5.31e-67 | `2025_01_TB_ATL:63`, `2025_01_TB_ATL:110`, `2025_01_TB_ATL:316`, `2025_01_TB_ATL:402` |
| CHI | `formation_UNDER CENTER` | early_down | play_action | 199 | 170 | 85.4% | 82.3% | 76.8%-87.1% | 1.56e-61 | `2025_01_MIN_CHI:201`, `2025_01_MIN_CHI:250`, `2025_01_MIN_CHI:275`, `2025_01_MIN_CHI:366` |
| HOU | `formation_UNDER CENTER` | early_down | play_action | 136 | 119 | 87.5% | 85.0% | 78.7%-90.4% | 1.48e-59 | `2025_01_HOU_LA:2455`, `2025_01_HOU_LA:2513`, `2025_01_HOU_LA:2770`, `2025_02_TB_HOU:67` |
| HOU | `formation_SHOTGUN` | early_down | play_action | 373 | 36 | 9.7% | 10.3% | 7.4%-13.6% | 1.48e-59 | `2025_01_HOU_LA:114`, `2025_01_HOU_LA:495`, `2025_01_HOU_LA:569`, `2025_01_HOU_LA:599` |
| NE | `formation_UNDER CENTER` | early_down | pass | 500 | 148 | 29.6% | 30.1% | 26.2%-34.2% | 3.44e-58 | `2025_01_LV_NE:302`, `2025_01_LV_NE:661`, `2025_01_LV_NE:750`, `2025_01_LV_NE:851` |
| NE | `formation_SHOTGUN` | early_down | pass | 472 | 384 | 81.4% | 80.8% | 77.1%-84.2% | 2.78e-57 | `2025_01_LV_NE:280`, `2025_01_LV_NE:683`, `2025_01_LV_NE:705`, `2025_01_LV_NE:725` |
| JAX | `formation_SHOTGUN` | early_down | play_action | 370 | 34 | 9.2% | 10.2% | 7.3%-13.4% | 6.67e-53 | `2025_01_CAR_JAX:63`, `2025_01_CAR_JAX:86`, `2025_01_CAR_JAX:188`, `2025_01_CAR_JAX:211` |

## Notes

- Primary definition follows the v1 detector: early downs (1st-2nd), personnel_group 11, valid 11-man lineup, games in which Hollins appeared on at least one offensive snap, Hollins absent from offense_players.
- The published source says 'normal early down situations' and does not publish the exact clock, score, or garbage-time exclusions. Those variants are reported in the reconciliation table and are not used to force 54/56.
- Aborted plays and deleted plays are excluded by the live-data eligibility rules. Kneels, spikes, special teams, and two-point tries remain excluded.
- Film review status is separate from data verification. Every citation below was checked against nflverse participation and pbp; none has been re-watched on coach film in this run.
- All 87 primary citations resolve to NE early-down 11-personnel snaps with Hollins off the field and the recorded run/pass outcome.

## License

This derived report adapts 2023+ participation and FTN charting and is released under [CC-BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) with the attribution above.
