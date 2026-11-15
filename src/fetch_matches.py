"""
Step 1 — download your FACEIT match history via the official Data API.

Usage:
    export FACEIT_API_KEY=xxxxxxxx      (Windows: set FACEIT_API_KEY=xxxxxxxx)
    python src/fetch_matches.py --nickname YOUR_NICK [--game cs2] [--also-csgo]

Raw JSON is cached in data/raw/, so the script can be stopped and re-run:
already downloaded matches are skipped.
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

import requests

BASE = "https://open.faceit.com/data/v4"
ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"


def load_env():
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


class Faceit:
    def __init__(self, key):
        self.s = requests.Session()
        self.s.headers["Authorization"] = f"Bearer {key}"

    def get(self, path, **params):
        for attempt in range(8):
            r = self.s.get(BASE + path, params=params, timeout=30)
            if r.status_code == 429 or r.status_code >= 500:
                wait = 2 ** attempt
                print(f"  {r.status_code}, waiting {wait}s...", file=sys.stderr)
                time.sleep(wait)
                continue
            if r.status_code == 404:
                return None
            r.raise_for_status()
            return r.json()
        raise RuntimeError(f"Failed after retries: {path}")


def fetch_history(api, player_id, game):
    """All matches of a game. Pages by offset; when the API refuses large
    offsets, continues with a 'to' timestamp window."""
    items, seen = [], set()
    to_ts, offset = None, 0
    while True:
        params = dict(game=game, offset=offset, limit=100)
        if to_ts:
            params["to"] = to_ts
        try:
            page = api.get(f"/players/{player_id}/history", **params)
        except requests.HTTPError:
            page = None  # e.g. offset too large
        batch = (page or {}).get("items", [])
        new = [m for m in batch if m["match_id"] not in seen]
        for m in new:
            seen.add(m["match_id"])
            items.append(m)
        print(f"  history: {len(items)} matches", end="\r")

        if new and len(batch) == 100 and offset + 100 < 1000:
            offset += 100  # next page in the current window
            continue
        if offset == 0 and not new:
            break  # window gave nothing new -> reached the beginning
        # API caps offsets around 1000: slide the time window to the oldest match seen
        to_ts, offset = _oldest(items), 0
    print()
    return items


def _oldest(items):
    ts = [m.get("started_at") or m.get("finished_at") for m in items]
    ts = [t for t in ts if t]
    return min(ts) if ts else None


def main():
    load_env()
    ap = argparse.ArgumentParser()
    ap.add_argument("--nickname", required=True)
    ap.add_argument("--game", default="cs2")
    ap.add_argument("--also-csgo", action="store_true", help="also download old CS:GO matches")
    args = ap.parse_args()

    key = os.environ.get("FACEIT_API_KEY")
    if not key:
        sys.exit("Set FACEIT_API_KEY (env var or .env file). Get it at https://developers.faceit.com")

    api = Faceit(key)
    player = api.get("/players", nickname=args.nickname)
    if not player:
        sys.exit(f"Player '{args.nickname}' not found")
    pid = player["player_id"]
    print(f"Player {player['nickname']} ({pid})")

    (RAW / "matches").mkdir(parents=True, exist_ok=True)
    (RAW / "stats").mkdir(parents=True, exist_ok=True)
    (RAW / "player.json").write_text(json.dumps(player, indent=1), encoding="utf-8")

    games = [args.game] + (["csgo"] if args.also_csgo else [])
    history = []
    for g in games:
        print(f"Fetching {g} history...")
        h = fetch_history(api, pid, g)
        for m in h:
            m["_game"] = g
        history += h
    (RAW / "history.json").write_text(json.dumps(history, indent=1), encoding="utf-8")
    print(f"Total matches in history: {len(history)}")

    for i, m in enumerate(history, 1):
        mid = m["match_id"]
        for kind, path in (("matches", f"/matches/{mid}"), ("stats", f"/matches/{mid}/stats")):
            f = RAW / kind / f"{mid}.json"
            if f.exists():
                continue
            data = api.get(path)
            f.write_text(json.dumps(data), encoding="utf-8")
            time.sleep(0.1)
        print(f"  details {i}/{len(history)}", end="\r")
    print("\nDone. Next: python src/build_dataset.py")


if __name__ == "__main__":
    main()
