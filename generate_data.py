#!/usr/bin/env python3
"""
Emit normalized JSON for the Astro static site from ArlingtonIce-*.csv files.

Uses only the Python standard library (no pandas required for site builds).

Writes:
  - site/src/data/rosters.json  (full data; gitignored)
  - site/public/search-index.json  (slim index for client-side search)
"""

from __future__ import annotations

import csv
import glob
import json
import re
from pathlib import Path
from typing import Any

# Roster typos / alternate spellings → display name used across the site.
_PLAYER_NAME_CANONICAL: dict[str, str] = {
    "Manel Carey": "Manu Carey",
    "Robert Hatfield": "Robbie Hatfield",
}


def canonical_player_name(name: str) -> str:
    n = str(name).strip()
    return _PLAYER_NAME_CANONICAL.get(n, n)


def normalize_season(season_str: str) -> str:
    """Extract two years and format as 'YYYY/YYYY' (matches generate_website.py)."""
    if season_str is None:
        return ""
    s = str(season_str)
    match = re.search(r"(\d{2,4})[\s/\\-]+(\d{2,4})", s)
    if match:
        y1, y2 = match.groups()
        if len(y1) == 2:
            y1 = "20" + y1 if int(y1) < 50 else "19" + y1
        if len(y2) == 2:
            y2 = "20" + y2 if int(y2) < 50 else "19" + y2
        return f"{y1}/{y2}"
    return s


def read_all_rows() -> list[dict[str, str]]:
    """Read all ArlingtonIce CSV rows and return deduped list of dicts."""
    csv_files = glob.glob("ArlingtonIce-*.csv")
    if not csv_files:
        raise FileNotFoundError("No ArlingtonIce CSV files found in current directory")

    print(f"Found {len(csv_files)} CSV files: {csv_files}")
    seen: set[tuple[Any, ...]] = set()
    rows: list[dict[str, str]] = []

    for path in csv_files:
        with open(path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for r in reader:
                team_id = int(float(r["team_id"]))
                season = normalize_season(r.get("season", "") or "")
                team_name = str(r.get("team_name", "") or "")
                player_name = canonical_player_name(str(r.get("player_name", "") or ""))
                key = (team_id, season, team_name, player_name)
                if key in seen:
                    continue
                seen.add(key)
                rows.append(
                    {
                        "team_id": team_id,
                        "season": season,
                        "team_name": team_name,
                        "player_name": player_name,
                    }
                )
        print(f"Loaded rows from {path}")

    if not rows:
        raise ValueError("No data could be loaded from CSV files")
    print(f"Combined dataset has {len(rows)} unique roster rows")
    return rows


def slug_player(name: str) -> str:
    """Match generate_website.py player filename rule."""
    s = str(name).replace(" ", "_").replace("/", "_").replace("\\", "_")
    return "".join(c for c in s if c.isalnum() or c in "._-")


def slug_team(team_id: int, season: str) -> str:
    """Match generate_website.py team filename rule."""
    s = f"{team_id}_{str(season).replace('/', '_').replace(' ', '_')}"
    return "".join(c for c in s if c.isalnum() or c in "._-")


def parse_age_level(team_name: str) -> str | None:
    """Best-effort age / division label from team_name for UI color coding."""
    if not team_name:
        return None
    t = team_name
    ordered: list[tuple[str, str]] = [
        (r"\bU18\b", "U18"),
        (r"\bU16\b", "U16"),
        (r"\bU14\b", "U14"),
        (r"\bU12\b", "U12"),
        (r"\bU10\b", "U10"),
        (r"\bU9\b", "U9"),
        (r"\bU8\b", "U8"),
        (r"\bMidget\b", "Midget"),
        (r"\bBantam\b", "Bantam"),
        (r"\bSquirt\b", "Squirt"),
        (r"\bPee[\s-]?Wee\b", "PeeWee"),
        (r"\bMite\b", "Mite"),
        (r"\bMini\b", "Mini"),
    ]
    for pattern, label in ordered:
        if re.search(pattern, t, re.I):
            return label
    return None


def main() -> None:
    repo_root = Path(__file__).resolve().parent
    site_data = repo_root / "site" / "src" / "data"
    site_public = repo_root / "site" / "public"
    site_data.mkdir(parents=True, exist_ok=True)
    site_public.mkdir(parents=True, exist_ok=True)

    rows = read_all_rows()

    player_names = sorted({r["player_name"] for r in rows})
    players = [{"slug": slug_player(n), "name": n} for n in player_names]
    name_to_slug = {p["name"]: p["slug"] for p in players}

    team_keys: dict[tuple[int, str], str] = {}
    for r in rows:
        key = (r["team_id"], r["season"])
        if key not in team_keys:
            team_keys[key] = r["team_name"]

    teams: list[dict[str, Any]] = []
    for (tid, season), tname in sorted(team_keys.items(), key=lambda x: (x[0][1], x[1])):
        roster_names = sorted(
            {r["player_name"] for r in rows if r["team_id"] == tid and r["season"] == season}
        )
        teams.append(
            {
                "id": tid,
                "slug": slug_team(tid, season),
                "name": tname,
                "season": season,
                "ageLevel": parse_age_level(tname),
                "playerSlugs": [name_to_slug[n] for n in roster_names],
            }
        )

    teams.sort(key=lambda t: (t["season"], t["name"]))

    rosters: list[dict[str, str]] = []
    roster_seen: set[tuple[str, str]] = set()
    for r in rows:
        ts = slug_team(r["team_id"], r["season"])
        ps = slug_player(r["player_name"])
        k = (ts, ps)
        if k in roster_seen:
            continue
        roster_seen.add(k)
        rosters.append({"teamSlug": ts, "playerSlug": ps})

    payload: dict[str, Any] = {
        "players": players,
        "teams": teams,
        "rosters": rosters,
    }

    out_rosters = site_data / "rosters.json"
    with open(out_rosters, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    print(f"Wrote {out_rosters}")

    search_index: list[dict[str, str]] = []
    for p in players:
        search_index.append({"kind": "player", "name": p["name"], "slug": p["slug"]})
    for t in teams:
        search_index.append(
            {
                "kind": "team",
                "name": t["name"],
                "slug": t["slug"],
                "season": t["season"],
            }
        )
    out_search = site_public / "search-index.json"
    with open(out_search, "w", encoding="utf-8") as f:
        json.dump(search_index, f, ensure_ascii=False)
    print(f"Wrote {out_search}")


if __name__ == "__main__":
    main()
