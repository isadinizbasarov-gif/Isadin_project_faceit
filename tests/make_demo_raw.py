"""Generate fake raw FACEIT JSON (same shape as the API) to test the pipeline
without an API key:  python tests/make_demo_raw.py data/demo_raw"""
import json
import sys
from pathlib import Path

import numpy as np

rng = np.random.default_rng(1)
out = Path(sys.argv[1] if len(sys.argv) > 1 else "data/demo_raw")
(out / "matches").mkdir(parents=True, exist_ok=True)
(out / "stats").mkdir(parents=True, exist_ok=True)
ME = "me-0000"
friends = [f"friend-{i}" for i in range(3)]
maps = ["de_mirage", "de_inferno", "de_dust2", "de_ancient", "de_nuke", "de_anubis", "de_vertigo"]
json.dump({"player_id": ME, "nickname": "demo"}, open(out / "player.json", "w"))

t = 1_640_000_000
history, loss_streak = [], 0
for i in range(1000):
    if rng.random() < 0.25:
        t += int(rng.integers(6, 72) * 3600)  # new session
    else:
        t += int(rng.integers(5, 20) * 60)
    start, end = t, t + int(rng.integers(30, 50) * 60)
    t = end
    hour = (start // 3600 + 5) % 24
    mates = [f for f in friends if rng.random() < .3]
    mates += [f"rnd-{rng.integers(1e6)}" for _ in range(4 - len(mates))]
    elo_diff = rng.normal(0, 60)
    logit = elo_diff / 120 - 0.15 * loss_streak - (0.3 if hour < 6 else 0) + 0.25 * (len(mates) < 4) * 0 + 0.1 * sum(m in friends for m in mates)
    win = int(rng.random() < 1 / (1 + np.exp(-logit)))
    loss_streak = 0 if win else loss_streak + 1
    mid = f"1-{i:05d}"
    kills = int(rng.normal(19 + 3 * win, 5)); deaths = max(1, int(rng.normal(18 - 3 * win, 4)))
    rounds = int(rng.integers(16, 30))
    my = {"player_id": ME, "nickname": "demo", "player_stats": {
        "Result": str(win), "Kills": str(kills), "Deaths": str(deaths), "Assists": str(rng.integers(1, 9)),
        "Headshots %": str(rng.integers(30, 65)), "K/D Ratio": f"{kills/deaths:.2f}",
        "K/R Ratio": f"{kills/rounds:.2f}", "ADR": f"{rng.normal(80 + 10*win - (8 if hour < 6 else 0), 15):.1f}",
        "MVPs": str(rng.integers(0, 6))}}
    team_a = {"team_id": "A", "team_stats": {"Final Score": "13" if win else str(rounds - 13)},
              "players": [my] + [{"player_id": m, "player_stats": {"Kills": str(rng.integers(8, 28))}} for m in mates]}
    team_b = {"team_id": "B", "team_stats": {"Final Score": str(rounds - 13) if win else "13"},
              "players": [{"player_id": f"e{j}", "player_stats": {"Kills": "15"}} for j in range(5)]}
    json.dump({"rounds": [{"round_stats": {"Map": str(rng.choice(maps)), "Rounds": str(rounds),
                                           "Winner": "A" if win else "B"}, "teams": [team_a, team_b]}]},
              open(out / "stats" / f"{mid}.json", "w"))
    json.dump({"match_id": mid, "teams": {
        "faction1": {"roster": [{"player_id": ME, "game_skill_level": 8}] + [{"player_id": m, "game_skill_level": 8} for m in mates],
                     "stats": {"rating": 1800 + elo_diff / 2}},
        "faction2": {"roster": [{"player_id": f"e{j}", "game_skill_level": 8} for j in range(5)],
                     "stats": {"rating": 1800 - elo_diff / 2}}}}, open(out / "matches" / f"{mid}.json", "w"))
    history.append({"match_id": mid, "started_at": start, "finished_at": end, "status": "finished", "_game": "cs2"})
json.dump(history[::-1], open(out / "history.json", "w"))
print(f"demo raw data in {out}")
