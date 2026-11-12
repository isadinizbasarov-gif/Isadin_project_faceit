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

