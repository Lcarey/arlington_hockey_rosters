# Arlington Hockey Club Roster Crawler

This repository contains a small Python utility for scraping player rosters
from the Arlington Hockey Club website. Given a list of numeric team
identifiers, it fetches each team's roster page, parses the HTML and
constructs a pandas `DataFrame` with one row per player. Each row includes
the team ID, season, team name, player name and the UTC timestamp at which
the data were fetched.

A static **player & team directory** site is generated with [Astro](https://astro.build/)
into `docs/` (suitable for GitHub Pages).

## Repository layout

| Path                         | Description                                        |
|-----------------------------|----------------------------------------------------|
| `fetch_team_roster.py`      | Library module exposing the `fetch_team_roster` function. |
| `crawl_rosters.py`          | Example script that uses `fetch_team_roster` to fetch multiple teams. |
| `build_2026_2027_rosters.py` | Discover team IDs and write `ArlingtonIce-2026-2027.csv`. |
| `generate_data.py`         | Reads `ArlingtonIce-*.csv` → `site/src/data/rosters.json` + `site/public/search-index.json`. |
| `site/`                      | Astro app; `npm run build` writes HTML to `../docs/`. |
| `requirements.txt`          | Pin list of third‑party dependencies (BeautifulSoup, pandas, requests). |

## Build the website

From the repo root (requires [Node.js](https://nodejs.org/) 22+ for the `site/` app):

```bash
make build
```

Or manually:

```bash
python3 generate_data.py
cd site && npm install && npm run build
```

Open `docs/index.html` in a browser, or serve `docs/` with any static file server.

### GitHub Pages (project site)

The default build uses **relative URLs** (`base: './'`) so you can open `docs/index.html` directly from disk (`file://`) or host the folder behind any path.

If the site is served from a **fixed** subpath (e.g. `https://user.github.io/arlington_hockey_rosters/`), set `ASTRO_BASE` when building:

```bash
cd site
ASTRO_BASE='/arlington_hockey_rosters/' ASTRO_SITE_URL='https://user.github.io' npm run build
```

(Adjust URL/path to match your repo.) For a **user** site at the domain root over `https://`, the default `./` base is fine.

## Usage (crawler)

1. **Install dependencies**

   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

2. **Run the crawler**

   By default, `crawl_rosters.py` fetches the rosters for team IDs 19120 and
   114938:

   ```bash
   python crawl_rosters.py
   ```

   The script will print a combined DataFrame of the retrieved rosters.

3. **Import as a library**

   You can also use the `fetch_team_roster` function directly in your own
   code:

   ```python
   from fetch_team_roster import fetch_team_roster

   df = fetch_team_roster(19120)
   print(df)
   ```

## Notes

* The Arlington Hockey Club website may employ basic measures to deter bots.
  The `fetch_team_roster` function sets a realistic User‑Agent and Accept
  headers to mitigate this. If additional cookies or headers are required,
  pass them via the `extra_headers` argument.
* Always be respectful when scraping remote sites. Avoid making large numbers
  of requests in rapid succession, and abide by the site's terms of use.
