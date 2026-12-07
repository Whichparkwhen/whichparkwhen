# Which Park When — Direction (approved 2026-12-07)

**Brand:** Which Park When — *The American Park Almanac*. Tagline: **Every place has its season.**
**Governing principle:** Don't build the biggest park directory. Build the best mechanism for deciding which park to visit, and the most trusted source for understanding American outdoor recreation.

The full founder directive is in `DIRECTIVE_SOURCE.md`. This file is the working summary and the decisions taken.

## Decisions (founder-approved)
- Descriptor and tagline adopted as above.
- Palette: Spruce `#263C36`, Parchment `#F2EFE5`, Clay `#B85C39`, Slate `#788D98`, Grass `#C5AD73`. Clay carries "good month" emphasis; never color alone (founder is colorblind).
- Type: Fraunces (wordmark, headings) + Source Sans 3 (UI, body).
- Order of work: (1) first-party analytics → (2) colorblind-safe scoring → (3) presets + "why recommended" → (4) brand pass with concepts for approval → (5) passport (needs accounts).
- Ads stay (light). Partner listings (local businesses on park pages) are the core revenue line; institutional data products come after traffic justifies them.

## What already exists (audit, Dec 7)
- 3,222 parks + 475 NPS units, 8,245 pages, per-state planner with drive times, month scores (climate zones), filters, mood/month/tier deep links, personal score weights, visited checklist (localStorage), editorial copy on 95% of parks, lists by month/feature/city/region, partner box + /partners funnel, edge Worker with email API.
- Gaps vs directive: no event capture; green-only score encoding; no presets/explanations; no accounts/passport sync; no live conditions (weather, moon); brand is a placeholder.

## Analytics (section 11) — event taxonomy v1
Captured via `POST /api/e` → Workers Analytics Engine dataset `wpw_events`. No cookies, no PII, no precise location. Coarse origin = home-base coordinates rounded to 0.1° (~7 mi) plus Cloudflare's country/region headers.

| event | blobs | doubles |
|---|---|---|
| `search` | state, mood, tier, q | month, home_lat, home_lon |
| `month` | state | month |
| `filter` | state, kind (tag/tier/region), value | on(1/0) |
| `view` | state, park_id, source (map/list/page) | month |
| `directions` | state, park_id | drive_min, drive_miles |
| `partner_click` | state, park_id, partner_id | — |
| `visit_mark` | state, park_id | on(1/0) |
| `weights` | state | comfort, bugs, activity, crowds |
| `noresults` | state, mood, tier | month |

Every event also records `v` (taxonomy version), `page` path and `consent` (accept/essential). Searches are intent, not visits; never report them as visitation.

## Open
- Accounts + passport (magic link, D1), seasonal alerts, live conditions, distinctiveness label ("worth the road trip" / "better as a stop"), list-page intros, partner click dashboard.
