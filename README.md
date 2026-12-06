# Which Park When — whichparkwhen.com

Every state park, scored month-by-month (comfort · bugs · crowds · activity fit), with real drive times from wherever you live.

## Layout
- `data/` — source data per state (Florida: `parks_fdep.tsv` from FDEP GIS, `scrape_*.txt` from official park pages, `drive.json` reference routing). `parks.json` is the built master record.
- `build.py` — turns the raw data into `data/parks.json` (tags, regions, month scores, trip tiers).
- `gen/build_site.py` — generates the whole static site into `site/` (app, per-park SEO pages, state index, sitemap).
- `gen/app_template.html` — the interactive map app.
- `site/` — **the published output.** Cloudflare Pages serves this folder as-is (no build step).

## Rebuild
```
python3 build.py && python3 gen/build_site.py
```
Commit `site/` along with the change; Pages redeploys on push.

## Adding a state
1. Produce `data/<st>_parks.tsv` (id, name, county, url, address, acres, access, lat, lon) + a scrape file in the same pipe format.
2. Point `build.py` at it (regions/climate zones are per state) and extend `STATE` in `gen/build_site.py`.
