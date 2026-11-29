# Is FACEIT just a coin flip?
### Testing CS2 gamer myths on 1,467 of my own matches
**Izbasarov Isadin** · FACEIT: Parad1s3B · DSA course project

**[Open the slides (PDF, 9 slides, 2 min)](reports/slides.pdf)**

> **TL;DR**
> - **Gamer myths busted:** tilt, playing at night, long sessions, full stack — none changed my win rate.
> - **Before the match it's a coin flip:** nothing predicts the result, not even FACEIT's own odds.
> - **Inside the match it's me:** with ADR 87+ I win **67%**, below 58 only **35%**. Dying less matters most.
> - **+600 Elo, same me:** my Elo grew ~1480 → 2080, my K/D and win rate stayed flat.

## Why this project
I started playing CS:GO when I was 15 and moved on to CS2 and FACEIT, where I have played 1,467 matches since 2024.
Like every player, I heard the same "rules" over and over: don't play tilted, don't play at night, a full stack wins more.
I was curious to see what my own data would say, so I tested these beliefs on my match history.

## Results at a glance
| # | Belief | Result |
|---|---|---|
| H1 | After losses you keep losing (tilt) | No: 49% / 47% / 53% / 51% after 0 / 1 / 2 / 3+ losses (p = 0.81) |
| H2 | You play worse at night | No: night 52% vs evening 50% (p = 0.35) |
| H3 | Long sessions make you worse | No: no drop (p = 0.70) |
| H4 | A full stack wins more | No: no difference (p = 0.39) |
| H5 | Some maps are much better | Partly: Mirage 53% vs Ancient 39%, not significant (p = 0.11) |
| H6 | My own play decides the game | Yes: strong effect (pseudo-R² = 0.41) |
| M | A win can be predicted before the match | No: AUC ≈ 0.5 = coin flip |

<p align="center"><img src="reports/figures/h6_adr.png" width="80%"></p>
<p align="center"><img src="reports/figures/model_auc.png" width="80%"></p>
<p align="center"><img src="reports/figures/trend.png" width="80%"></p>

## Data
My own match history from the official [FACEIT Data API](https://developers.faceit.com):
**1,467 matches** (June 2024 – Nov 2026), ~40 of my stats per match, both teams' average Elo, FACEIT's win probability,
time of play. Other players are not published; my 17 regular teammates are anonymised (F1…F17).

<details>
<summary><b>More charts: myths, friends, maps, what drives wins</b></summary>

![](reports/figures/h1_tilt.png)
![](reports/figures/h2_daypart.png)
![](reports/figures/h3_session.png)
![](reports/figures/h4_stack.png)
![](reports/figures/h4_friends.png)
![](reports/figures/h5_maps.png)
![](reports/figures/h6_drivers.png)
![](reports/figures/h2_adr_by_hour.png)
![](reports/figures/model_importance.png)
</details>

<details>
<summary><b>Methods</b></summary>

- **Features:** local hour (Asia/Almaty), sessions (break > 60 min = new session, 300 sessions), match # in session,
  win/loss streak before the match, number of regular teammates (≥ 20 games together), Elo difference.
- **Tests:** χ² for win rates, Mann-Whitney for stats, Spearman for trends, logistic regression controlling for Elo
  difference, Bonferroni correction for the 13 per-friend comparisons.
- **H6:** multivariate logistic regression on standardized per-round stats.
- **Prediction:** logistic regression and gradient boosting on pre-match features, trained on the first 80% of matches
  and tested on the most recent 20% (time-based split), compared with FACEIT's own win probability.
- All numbers: [`reports/results.md`](reports/results.md).
</details>

<details>
<summary><b>Limitations</b></summary>

- Observational data: correlation ≠ causation. In H6, losing rounds also *causes* more deaths.
- Party members are estimated from frequent teammates; the API does not say who queued together.
- Only team average Elo per match is available, not my personal Elo history.
- "No effect" means no *detectable* effect — small effects of a few p.p. would need more matches.
</details>

<details>
<summary><b>Reproduce</b></summary>

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env                       # paste your FACEIT API key
python src/fetch_matches.py --nickname <nick>
python src/build_dataset.py --tz Asia/Almaty
python src/analysis.py                     # tests + figures
python src/make_slides.py                  # reports/slides.pdf
```
No key? `python tests/make_demo_raw.py data/demo_raw && python src/build_dataset.py --raw data/demo_raw && python src/analysis.py`
</details>
