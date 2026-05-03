#!/usr/bin/env python3
"""
Discover Intercity team IDs from arlingtonice.com HTML, fetch each roster via
``fetch_team_roster``, keep 2026/2027 rows only, write ArlingtonIce-2026-2027.csv.

Optional bounded ID scan (e.g. if nav omits teams): --fallback-scan START END
"""

from __future__ import annotations

import argparse
import random
import re
import sys
import time
from typing import Iterable

import pandas as pd
import requests

from fetch_team_roster import fetch_team_roster

# Pages known to embed /team/<id> links in static HTML (adjust if site structure changes).
DISCOVERY_URLS = (
    "https://www.arlingtonice.com/",
    "https://www.arlingtonice.com/program/intercity-travel-hockey/411",
)

_BROWSER_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/115.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}

_TEAM_PATH_RE = re.compile(r"/team/(\d+)(?:/roster)?/?(?:[\"'>\s]|$)")


def normalize_season(season_str: str) -> str:
    """Match generate_website.py: YYYY/YYYY from season label."""
    if not season_str or not isinstance(season_str, str):
        return str(season_str)
    match = re.search(r"(\d{2,4})[\s/\\-]+(\d{2,4})", season_str)
    if match:
        y1, y2 = match.groups()
        if len(y1) == 2:
            y1 = "20" + y1 if int(y1) < 50 else "19" + y1
        if len(y2) == 2:
            y2 = "20" + y2 if int(y2) < 50 else "19" + y2
        return f"{y1}/{y2}"
    # Some team pages use e.g. "Fall 2026" for the start of the 2026/2027 hockey year.
    if re.search(r"(?i)\bfall\b", season_str):
        m_year = re.search(r"\b(20\d{2})\b", season_str)
        if m_year:
            y = int(m_year.group(1))
            return f"{y}/{y + 1}"
    return season_str


def discover_team_ids_from_urls(urls: Iterable[str], timeout: int = 30) -> list[int]:
    found: set[int] = set()
    for url in urls:
        resp = requests.get(url, headers=_BROWSER_HEADERS, timeout=timeout)
        resp.raise_for_status()
        for m in _TEAM_PATH_RE.finditer(resp.text):
            found.add(int(m.group(1)))
    return sorted(found)


def main() -> None:
    parser = argparse.ArgumentParser(description="Build ArlingtonIce-2026-2027.csv")
    parser.add_argument(
        "--fallback-scan",
        nargs=2,
        type=int,
        metavar=("START", "END"),
        help="Probe each team ID from START through END (inclusive) and union with HTML discovery",
    )
    parser.add_argument(
        "--output",
        default="ArlingtonIce-2026-2027.csv",
        help="Output CSV path",
    )
    args = parser.parse_args()

    ids = set(discover_team_ids_from_urls(DISCOVERY_URLS))
    print(f"Discovered {len(ids)} team IDs from HTML: {sorted(ids)}", file=sys.stderr)

    if args.fallback_scan:
        lo, hi = args.fallback_scan
        if lo > hi:
            lo, hi = hi, lo
        ids.update(range(lo, hi + 1))
        print(f"Fallback scan adds IDs in [{lo}, {hi}] → {len(ids)} total candidates", file=sys.stderr)

    team_ids = sorted(ids)
    frames: list[pd.DataFrame] = []

    for i, tid in enumerate(team_ids):
        time.sleep(random.uniform(0, 1))
        try:
            df = fetch_team_roster(tid)
        except Exception as exc:
            print(f"Skip team {tid}: {exc}", file=sys.stderr)
            continue
        if df.empty:
            print(f"Skip team {tid}: empty roster", file=sys.stderr)
            continue
        frames.append(df)
        print(".", end="", file=sys.stderr, flush=True)
        if (i + 1) % 10 == 0:
            print(" ", end="", file=sys.stderr, flush=True)

    if not frames:
        print("\nNo roster data retrieved.", file=sys.stderr)
        sys.exit(1)

    combined = pd.concat(frames, ignore_index=True)
    combined["season"] = combined["season"].astype(str)
    combined["_norm_season"] = combined["season"].map(normalize_season)
    target = "2026/2027"
    filtered = combined[combined["_norm_season"] == target].drop(columns=["_norm_season"])

    if filtered.empty:
        print(
            f"\nNo rows with normalized season {target!r}. Seasons seen: "
            f"{combined['_norm_season'].unique().tolist()}",
            file=sys.stderr,
        )
        sys.exit(1)

    filtered["team_id"] = filtered["team_id"].astype(int)
    filtered.to_csv(args.output, index=False)
    n_teams = filtered["team_id"].nunique()
    print(
        f"\nWrote {args.output}: {len(filtered)} player rows, {n_teams} teams",
        file=sys.stderr,
    )


if __name__ == "__main__":
    main()
