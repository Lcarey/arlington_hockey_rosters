#!/usr/bin/env python3
"""
Discover Intercity team IDs from Wayback snapshots of arlingtonice.com, fetch
archived roster pages, parse with parse_roster_html, keep 2024/2025 Mite and
Squirt rows only, write ArlingtonIce-2024-2025-mite-squirt.csv.

Uses an anchor Wayback timestamp plus CDX fallback when the anchor capture is
missing or yields an empty roster.
"""

from __future__ import annotations

import argparse
import json
import random
import re
import sys
import time
from typing import Iterable

import pandas as pd
import requests

from build_2026_2027_rosters import normalize_season
from fetch_team_roster import parse_roster_html

ORIGIN_DISCOVERY_URLS = (
    "https://www.arlingtonice.com/",
    "https://www.arlingtonice.com/program/intercity-travel-hockey/411",
)

_TEAM_PATH_RE = re.compile(r"/team/(\d+)(?:/roster)?/?(?:[\"'>\s]|$)")

_MITE_SQUIRT_RE = re.compile(r"(?i)\b(mite|squirt)\b")

_BROWSER_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/115.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}

CDX_API = "https://web.archive.org/cdx/search/cdx"
TARGET_SEASON = "2024/2025"


def wayback_wrap(timestamp: str, original_url: str) -> str:
    return f"https://web.archive.org/web/{timestamp}/{original_url}"


def roster_original_url(team_id: int) -> str:
    return f"https://www.arlingtonice.com/team/{team_id}/roster"


def discover_team_ids_from_wayback_html(
    timestamp: str, urls: Iterable[str], session: requests.Session, timeout: int
) -> list[int]:
    found: set[int] = set()
    for url in urls:
        wb = wayback_wrap(timestamp, url)
        resp = session.get(wb, headers=_BROWSER_HEADERS, timeout=timeout)
        resp.raise_for_status()
        for m in _TEAM_PATH_RE.finditer(resp.text):
            found.add(int(m.group(1)))
    return sorted(found)


def cdx_latest_roster_timestamp(
    team_id: int,
    session: requests.Session,
    *,
    date_from: str,
    date_to: str,
    timeout: int,
) -> str | None:
    """Return latest Wayback timestamp (14-digit) with HTTP 200 for roster URL, or None."""
    orig = roster_original_url(team_id)
    params = {
        "url": orig,
        "output": "json",
        "filter": "statuscode:200",
        "from": date_from,
        "to": date_to,
        "limit": -1,
    }
    resp = session.get(CDX_API, params=params, headers=_BROWSER_HEADERS, timeout=timeout)
    resp.raise_for_status()
    try:
        data = resp.json()
    except json.JSONDecodeError:
        return None
    if not data or len(data) < 2:
        return None
    # data[0] is header row
    header = data[0]
    try:
        ts_idx = header.index("timestamp")
    except ValueError:
        ts_idx = 1
    best: int | None = None
    for row in data[1:]:
        if len(row) <= ts_idx:
            continue
        try:
            ts = int(row[ts_idx])
        except ValueError:
            continue
        if best is None or ts > best:
            best = ts
    return str(best) if best is not None else None


def fetch_roster_via_wayback(
    team_id: int,
    session: requests.Session,
    *,
    try_timestamps: list[str],
    cdx_from: str,
    cdx_to: str,
    timeout: int,
) -> tuple[pd.DataFrame, str] | tuple[None, str]:
    """
    Try each timestamp in order; if all fail or yield zero players, try CDX latest.
    Returns (df, wayback_url) or (None, reason).
    """
    tried: list[str] = []
    for ts in try_timestamps:
        url = wayback_wrap(ts, roster_original_url(team_id))
        tried.append(ts)
        time.sleep(random.uniform(0.3, 0.9))
        try:
            resp = session.get(url, headers=_BROWSER_HEADERS, timeout=timeout)
        except requests.RequestException as exc:
            print(f"  team {team_id} ts {ts}: request error {exc}", file=sys.stderr)
            continue
        if resp.status_code != 200:
            print(f"  team {team_id} ts {ts}: HTTP {resp.status_code}", file=sys.stderr)
            continue
        df = parse_roster_html(resp.text, team_id)
        if not df.empty:
            return df, url

    cdx_ts = cdx_latest_roster_timestamp(
        team_id, session, date_from=cdx_from, date_to=cdx_to, timeout=timeout
    )
    if cdx_ts and cdx_ts not in tried:
        url = wayback_wrap(cdx_ts, roster_original_url(team_id))
        time.sleep(random.uniform(0.3, 0.9))
        try:
            resp = session.get(url, headers=_BROWSER_HEADERS, timeout=timeout)
        except requests.RequestException as exc:
            return None, f"cdx fetch failed: {exc}"
        if resp.status_code == 200:
            df = parse_roster_html(resp.text, team_id)
            if not df.empty:
                return df, url

    return None, "no usable Wayback capture with roster players"


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build ArlingtonIce-2024-2025-mite-squirt.csv from Wayback"
    )
    parser.add_argument(
        "--anchor-ts",
        default="20241112105251",
        help="Primary Wayback timestamp (14-digit) for discovery and first roster fetch",
    )
    parser.add_argument(
        "--extra-ts",
        nargs="*",
        default=["20250115120000", "20250427120000"],
        help="Additional timestamps to try before CDX (default: mid-2025 captures)",
    )
    parser.add_argument(
        "--cdx-from",
        default="20240901",
        help="CDX 'from' YYYYMMDD for roster captures",
    )
    parser.add_argument(
        "--cdx-to",
        default="20250630",
        help="CDX 'to' YYYYMMDD for roster captures",
    )
    parser.add_argument(
        "--output",
        default="ArlingtonIce-2024-2025-mite-squirt.csv",
        help="Output CSV path",
    )
    parser.add_argument("--timeout", type=int, default=45, help="HTTP timeout seconds")
    args = parser.parse_args()

    try_ts = [args.anchor_ts] + list(args.extra_ts)

    session = requests.Session()

    print(f"Discovering team IDs from Wayback (ts={args.anchor_ts})...", file=sys.stderr)
    time.sleep(random.uniform(0.3, 0.7))
    ids = discover_team_ids_from_wayback_html(
        args.anchor_ts, ORIGIN_DISCOVERY_URLS, session, args.timeout
    )
    print(f"Found {len(ids)} candidate team IDs: {ids}", file=sys.stderr)

    frames: list[pd.DataFrame] = []
    ok = empty = wrong_season = not_mite_squirt = 0

    for i, tid in enumerate(ids):
        print(f"Fetching team {tid} ({i + 1}/{len(ids)})...", file=sys.stderr)
        result = fetch_roster_via_wayback(
            tid,
            session,
            try_timestamps=try_ts,
            cdx_from=args.cdx_from,
            cdx_to=args.cdx_to,
            timeout=args.timeout,
        )
        if result[0] is None:
            print(f"  skip {tid}: {result[1]}", file=sys.stderr)
            empty += 1
            continue

        df, _wb_url = result

        season_raw = str(df["season"].iloc[0]) if len(df) else ""
        team_name = str(df["team_name"].iloc[0]) if len(df) else ""

        norm = normalize_season(season_raw)
        if norm != TARGET_SEASON:
            print(
                f"  skip {tid}: season {season_raw!r} -> {norm!r} (want {TARGET_SEASON})",
                file=sys.stderr,
            )
            wrong_season += 1
            continue
        if not team_name or not _MITE_SQUIRT_RE.search(team_name):
            print(
                f"  skip {tid}: team_name {team_name!r} not Mite/Squirt",
                file=sys.stderr,
            )
            not_mite_squirt += 1
            continue

        frames.append(df)
        ok += 1

    print(
        f"\nSummary: included={ok}, no_capture={empty}, "
        f"wrong_season={wrong_season}, not_mite_squirt={not_mite_squirt}",
        file=sys.stderr,
    )

    if not frames:
        print("No rows after filters.", file=sys.stderr)
        sys.exit(1)

    combined = pd.concat(frames, ignore_index=True)
    combined["team_id"] = combined["team_id"].astype(int)
    combined.to_csv(args.output, index=False)
    n_teams = combined["team_id"].nunique()
    print(
        f"Wrote {args.output}: {len(combined)} player rows, {n_teams} teams",
        file=sys.stderr,
    )


if __name__ == "__main__":
    main()
