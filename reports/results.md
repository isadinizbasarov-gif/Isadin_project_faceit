# Results

- Matches: **1467**, period 2024-06-07 → 2026-11-29
- Overall win rate: **49.4%**, mean K/D 1.08, mean ADR 72.8
- Sessions: 300, mean matches per session 4.9

## H1. Tilt: do I lose more after a losing streak?
- after 0 losses: 49.2% (n=725)
- after 1 losses: 47.1% (n=367)
- after 2 losses: 52.6% (n=194)
- after 3+ losses: 50.8% (n=181)
- Logistic regression (controlling for Elo difference): each extra loss in a row changes odds of winning ×1.01, p = 0.809
- **Verdict:** not supported at α = 0.05

## H2. Time of day: do I play worse at night?
- morning 6-12: 40.4% (n=52)
- day 12-18: 46.9% (n=275)
- evening 18-24: 49.5% (n=661)
- night 0-6: 51.6% (n=479)
- Chi-square test p = 0.352
- ADR at night 73.8 vs other 72.3, Mann-Whitney p = 0.182

## H3. Fatigue: does performance drop the longer I play in one sitting?
- match #1: 45.3% (n=300)
- match #2: 53.8% (n=288)
- match #3: 52.9% (n=274)
- match #4: 46.7% (n=229)
- match #5+: 48.1% (n=376)
- Spearman correlation (match # vs ADR): ρ = 0.002, p = 0.931
- Logistic regression: each next match changes odds ×0.99, p = 0.698

## H4. Friends: does a full stack win more, and with whom do I win most?
- duo (or solo): 44.5% (n=209)
- 3-stack: 50.6% (n=346)
- 4-stack: 51.8% (n=340)
- full 5-stack: 49.0% (n=572)
- Chi-square p = 0.391
- Logistic regression: each extra friend changes odds ×1.04, p = 0.466
- My own K/D vs party size: Spearman ρ = 0.037, p = 0.152

Win rate with vs without each regular teammate (anonymised):

| friend   |   games |   wr_with |   wr_without |   my_kd_with |     p |   delta_pp |
|:---------|--------:|----------:|-------------:|-------------:|------:|-----------:|
| F12      |      59 |     0.475 |        0.494 |        1.19  | 0.87  |     -1.974 |
| F1       |    1082 |     0.489 |        0.506 |        1.075 | 0.594 |     -1.758 |
| F2       |     702 |     0.487 |        0.499 |        1.075 | 0.679 |     -1.217 |
| F13      |      56 |     0.482 |        0.494 |        0.87  | 0.97  |     -1.183 |
| F10      |      61 |     0.492 |        0.494 |        1.067 | 1     |     -0.18  |
| F11      |      61 |     0.492 |        0.494 |        1.103 | 1     |     -0.18  |
| F5       |     392 |     0.492 |        0.494 |        1.138 | 1     |     -0.161 |
| F6       |     272 |     0.493 |        0.494 |        1.043 | 1     |     -0.108 |
| F3       |     549 |     0.497 |        0.491 |        1.142 | 0.867 |      0.598 |
| F9       |      65 |     0.508 |        0.493 |        1.004 | 0.915 |      1.482 |
| F4       |     444 |     0.505 |        0.489 |        1.09  | 0.619 |      1.575 |
| F7       |     239 |     0.51  |        0.49  |        1.143 | 0.616 |      2.023 |
| F8       |      87 |     0.54  |        0.491 |        1.081 | 0.431 |      4.965 |
- Note: 13 comparisons → with Bonferroni correction significance needs p < 0.0038

## H5. Maps: where am I actually good?
| map      |   n |    wr |    adr |    kd |
|:---------|----:|------:|-------:|------:|
| mirage   | 646 | 0.533 | 73.353 | 1.082 |
| inferno  | 152 | 0.513 | 74.738 | 1.094 |
| dust2    | 324 | 0.472 | 71.53  | 1.112 |
| anubis   | 200 | 0.465 | 73.771 | 1.097 |
| train    |  19 | 0.421 | 63.953 | 0.859 |
| overpass |  35 | 0.4   | 71.754 | 1.1   |
| ancient  |  69 | 0.391 | 70.141 | 1.006 |
| nuke     |  18 | 0.333 | 67.022 | 0.92  |
- Chi-square p (win rate differs between maps) = 0.109

## Progress over time: Elo vs my stats
| start   |   team_elo |   kd |   adr |   wr |   n |
|:--------|-----------:|-----:|------:|-----:|----:|
| 2024Q2  |    1481.41 | 1    | 69.65 | 0.52 |  27 |
| 2024Q3  |    1547.74 | 0.98 | 65.72 | 0.39 |  38 |
| 2024Q4  |    1633.91 | 1.05 | 73.48 | 0.48 | 137 |
| 2025Q1  |    1651.44 | 1.1  | 73.01 | 0.54 | 160 |
| 2025Q2  |    1751.11 | 1.09 | 75.78 | 0.49 | 161 |
| 2025Q3  |    1972.52 | 1.06 | 69.32 | 0.48 | 183 |
| 2025Q4  |    1865.23 | 1.11 | 74.62 | 0.51 | 145 |
| 2026Q1  |    2060.57 | 1.09 | 72.85 | 0.5  | 157 |
| 2026Q2  |    1946.13 | 1.09 | 72.67 | 0.49 | 208 |
| 2026Q3  |    2019.74 | 1.09 | 72.33 | 0.48 | 168 |
| 2026Q4  |    2083.24 | 1.13 | 74.44 | 0.49 |  83 |
- Team Elo over time: ρ = 0.700 (p = 1.11e-216); my K/D over time: ρ = 0.021 (p = 0.411)

## H6. In the game: which of MY actions matter for the win?
- ADR <58: 34.8% (n=293)
- ADR 58–68: 40.3% (n=290)
- ADR 68–77: 45.2% (n=292)
- ADR 77–87: 59.5% (n=289)
- ADR 87+: 67.2% (n=290)
- Win rate by my kill rank inside the team (1 = top-fragger): #1: 50%, #2: 47%, #3: 47%, #4: 51%, #5: 53% — chi² p = 0.494

Logistic regression on my standardized in-match stats (odds multiplier per +1 SD, all together):

|                    |   odds_x_per_1sd |     p |
|:-------------------|-----------------:|------:|
| deaths_pr          |            0.111 | 0     |
| clutch_kills_pr    |            0.681 | 0     |
| adr                |            0.826 | 0.31  |
| sniper_kills_pr    |            0.857 | 0.019 |
| hs_pct             |            0.911 | 0.245 |
| flash_successes_pr |            0.962 | 0.608 |
| utility_damage_pr  |            1.074 | 0.348 |
| first_kills_pr     |            1.249 | 0.006 |
| kr                 |            1.773 | 0.004 |
| assists_pr         |            1.889 | 0     |
- Pseudo R² = 0.409

## Model: can I predict a win before the match starts?
- Pre-match features: hour, is_weekend, match_in_session, loss_streak_before, streak_before, party_size, days_since_prev, elo_diff
- Baseline — FACEIT's own pre-match win probability: AUC 0.480
- Test ROC AUC (last 20% of matches): logistic 0.509, gradient boosting 0.473 (0.5 = coin flip)
- Feature importance (permutation, AUC drop): match_in_session +0.008, streak_before +0.007, elo_diff +0.006, party_size +0.000, is_weekend -0.001, loss_streak_before -0.001, hour -0.015, days_since_prev -0.035