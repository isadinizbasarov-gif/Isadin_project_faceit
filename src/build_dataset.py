"""
Step 2 — turn raw FACEIT JSON into one tidy table: data/matches.csv
(one row = one of your matches, with your stats and engineered features).

Usage:
    python src/build_dataset.py [--tz Asia/Almaty] [--session-gap 60] [--friend-min 20]
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent


def num(x):
    try:
        return float(str(x).replace(",", "."))
    except (TypeError, ValueError):
        return np.nan


def pick(d, *keys):
    for k in keys:
        if k in d and d[k] not in (None, ""):
            return d[k]
    return None


def parse_match(mid, hist, details, stats, me):
    rnd = (stats or {}).get("rounds", [{}])[0] if stats else {}
    rs = rnd.get("round_stats", {})
    teams = rnd.get("teams", [])

    my_team = enemy_team = my_stats = None
    for t in teams:
        for p in t.get("players", []):
            if p.get("player_id") == me:
                my_team, my_stats = t, p.get("player_stats", {})
    if my_team is None:
        return None
    enemy_team = next((t for t in teams if t is not my_team), {})

    # result
    res = pick(my_stats, "Result")
    win = int(num(res)) if res is not None else None
    if win is None:
        win = int(rs.get("Winner") == my_team.get("team_id"))

    my_ts, en_ts = my_team.get("team_stats", {}), enemy_team.get("team_stats", {})
    my_score = num(pick(my_ts, "Final Score"))
    en_score = num(pick(en_ts, "Final Score"))

    # teammates (from stats, fall back to history)
    mates = [p["player_id"] for p in my_team.get("players", []) if p.get("player_id") != me]

    # average elo / level per faction from match details (if available)
    my_elo = en_elo = my_lvl = en_lvl = win_prob = np.nan
    if details:
        for fkey, fac in (details.get("teams") or {}).items():
            roster = fac.get("roster", [])
            ids = {p.get("player_id") for p in roster}
            st = fac.get("stats") or {}
            lvls = [num(p.get("game_skill_level")) for p in roster]
            lvl = np.nanmean(lvls) if lvls and not all(np.isnan(lvls)) else np.nan
            rating = num(st.get("rating"))
            if me in ids:
                my_elo, my_lvl = rating, lvl
                win_prob = num(st.get("winProbability"))
            else:
                en_elo, en_lvl = rating, lvl

    started = pick(hist, "started_at") or pick(details or {}, "started_at")
    finished = pick(hist, "finished_at") or pick(details or {}, "finished_at")

    s = my_stats
    rounds = num(pick(rs, "Rounds"))
    kills = num(pick(s, "Kills"))
    return dict(
        match_id=mid,
        game=hist.get("_game", ""),
        started_at=started,
        finished_at=finished,
        map=str(pick(rs, "Map") or "unknown").replace("de_", ""),
        win=win,
        rounds=rounds,
        my_score=my_score,
        enemy_score=en_score,
        kills=kills,
        deaths=num(pick(s, "Deaths")),
        assists=num(pick(s, "Assists")),
        hs_pct=num(pick(s, "Headshots %")),
        kd=num(pick(s, "K/D Ratio")),
        kr=num(pick(s, "K/R Ratio")),
        adr=num(pick(s, "ADR")),
        mvps=num(pick(s, "MVPs")),
        triple_kills=num(pick(s, "Triple Kills")),
        quadro_kills=num(pick(s, "Quadro Kills")),
        penta_kills=num(pick(s, "Penta Kills")),
        damage=num(pick(s, "Damage")),
        first_kills=num(pick(s, "First Kills")),
        entry_count=num(pick(s, "Entry Count")),
        entry_wins=num(pick(s, "Entry Wins")),
        clutch_kills=num(pick(s, "Clutch Kills")),
        wins_1v1=num(pick(s, "1v1Wins")),
        wins_1v2=num(pick(s, "1v2Wins")),
        utility_damage=num(pick(s, "Utility Damage")),
        enemies_flashed=num(pick(s, "Enemies Flashed")),
        flash_successes=num(pick(s, "Flash Successes")),
        sniper_kills=num(pick(s, "Sniper Kills")),
        kill_rank_in_team=1 + sum(
            num(p.get("player_stats", {}).get("Kills")) > kills for p in my_team.get("players", [])
        ),
        my_team_elo=my_elo,
        enemy_team_elo=en_elo,
        my_team_level=my_lvl,
        enemy_team_level=en_lvl,
        faceit_win_prob=win_prob,
        teammates="|".join(mates),
    )


def add_features(df, tz, session_gap, friend_min):
    df = df.sort_values("started_at").reset_index(drop=True)
    df["start"] = pd.to_datetime(df["started_at"], unit="s", utc=True).dt.tz_convert(tz)
    df["end"] = pd.to_datetime(df["finished_at"], unit="s", utc=True).dt.tz_convert(tz)
    df["duration_min"] = (df["end"] - df["start"]).dt.total_seconds() / 60
    df["hour"] = df["start"].dt.hour
    df["weekday"] = df["start"].dt.dayofweek  # 0 = Monday
    df["is_weekend"] = (df["weekday"] >= 5).astype(int)
    df["month"] = df["start"].dt.strftime("%Y-%m")
    df["match_index"] = np.arange(len(df))

    # time-of-day buckets (local time)
    df["daypart"] = pd.cut(
        df["hour"], bins=[-1, 5, 11, 17, 23], labels=["night 0-6", "morning 6-12", "day 12-18", "evening 18-24"]
    )

    # sessions: new session if break since previous match end > session_gap minutes
    gap = (df["start"] - df["end"].shift()).dt.total_seconds() / 60
    df["gap_min"] = gap
    df["days_since_prev"] = gap / 1440
    df["session_id"] = (gap.isna() | (gap > session_gap)).cumsum()
    df["match_in_session"] = df.groupby("session_id").cumcount() + 1
    df["session_length"] = df.groupby("session_id")["match_id"].transform("count")

    # streak BEFORE the match: +k = k wins in a row, -k = k losses in a row
    streak, cur = [], 0
    for w in df["win"]:
        streak.append(cur)
        cur = (cur + 1 if cur >= 0 else 1) if w == 1 else (cur - 1 if cur <= 0 else -1)
    df["streak_before"] = streak
    df["loss_streak_before"] = (-df["streak_before"]).clip(lower=0)
    df["prev_win"] = df["win"].shift()
    df["prev_kd"] = df["kd"].shift()

    # friends = teammates you played with at least `friend_min` times.
    # They get anonymous labels F1, F2, ... (F1 = most frequent) so no real ids are published.
    counts = pd.Series([t for ts in df["teammates"] for t in ts.split("|") if t]).value_counts()
    friends = counts[counts >= friend_min].index
    label = {pid: f"F{i+1}" for i, pid in enumerate(friends)}
    df["friends"] = df["teammates"].apply(lambda s: "|".join(sorted(
        (label[t] for t in s.split("|") if t in label), key=lambda x: int(x[1:]))))
    df["friends_in_team"] = df["friends"].apply(lambda s: len(s.split("|")) if s else 0)
    df["with_friends"] = (df["friends_in_team"] > 0).astype(int)
    df["party_size"] = df["friends_in_team"] + 1  # estimate: you + regular friends

    df["elo_diff"] = df["my_team_elo"] - df["enemy_team_elo"]
    df["overperformance"] = df["win"] - df["faceit_win_prob"]  # >0 = won more than FACEIT expected
    df["level_diff"] = df["my_team_level"] - df["enemy_team_level"]
    df["round_diff"] = df["my_score"] - df["enemy_score"]
    # per-round versions of in-match stats (matches have different lengths)
    for c in ["first_kills", "entry_count", "entry_wins", "clutch_kills", "utility_damage",
              "enemies_flashed", "flash_successes", "sniper_kills", "deaths", "assists"]:
        if c in df:
            df[c + "_pr"] = df[c] / df["rounds"]
    return df


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default=str(ROOT / "data" / "raw"))
    ap.add_argument("--out", default=str(ROOT / "data" / "matches.csv"))
    ap.add_argument("--tz", default="Asia/Almaty", help="your local time zone")
    ap.add_argument("--session-gap", type=int, default=60, help="minutes of break that start a new session")
    ap.add_argument("--friend-min", type=int, default=20, help="games together to count as a friend")
    args = ap.parse_args()

    raw = Path(args.raw)
    me = json.loads((raw / "player.json").read_text(encoding="utf-8"))["player_id"]
    history = json.loads((raw / "history.json").read_text(encoding="utf-8"))

    def load(kind, mid):
        f = raw / kind / f"{mid}.json"
        return json.loads(f.read_text(encoding="utf-8")) if f.exists() else None

    rows, skipped = [], 0
    for h in history:
        if h.get("status", "FINISHED") not in ("FINISHED", "finished"):
            skipped += 1
            continue
        r = parse_match(h["match_id"], h, load("matches", h["match_id"]), load("stats", h["match_id"]), me)
        if r is None:
            skipped += 1
        else:
            rows.append(r)

    df = add_features(pd.DataFrame(rows), args.tz, args.session_gap, args.friend_min)
    df = df.drop(columns=["teammates"])  # keep other players' ids out of the public repo
    df.to_csv(args.out, index=False)
    print(f"Saved {len(df)} matches to {args.out} (skipped {skipped}: unfinished/cancelled/no stats)")
    print(f"Period: {df['start'].min():%Y-%m-%d} → {df['start'].max():%Y-%m-%d}, winrate {df['win'].mean():.1%}")


if __name__ == "__main__":
    main()
