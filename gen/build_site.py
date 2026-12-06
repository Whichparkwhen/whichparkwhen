"""Generate the static site from data/parks.json.
Usage: python3 gen/build_site.py
Output: site/ (publish this folder as-is on Cloudflare Pages / Netlify / any static host)
"""
import json, re, math, os, html, datetime, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from collections_pages import build_collections
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
DOMAIN = "https://whichparkwhen.com"
STATE = {"slug": "florida", "abbr": "FL", "name": "Florida", "total": 175, "agency": "Florida State Parks (Florida DEP)",
         "default_home": {"name": "Orlando, FL", "lat": 28.5384, "lon": -81.3789}}
MONTHS = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
MONTH_FULL = ["January","February","March","April","May","June","July","August","September","October","November","December"]
MONTH_WHY = {
 0:"Cool, dry, bug-free. Manatee season. South Florida and the Keys are at their best — and busiest (snowbirds).",
 1:"Prime month almost everywhere. Manatees still in the springs. Olustee Civil War reenactment. Campgrounds are full — reserve far ahead.",
 2:"Wildflowers, spring bird migration, comfortable statewide. Spring-break crowds hit Panhandle beaches and springs on weekends.",
 3:"Last reliably comfortable month in South Florida. Springs start to feel good. Sea-turtle nesting begins on the Atlantic coast.",
 4:"Beach season opens; water warms. Bugs ramp up inland and in the Everglades/Keys. Springs are excellent before summer crowds.",
 5:"Springs & tubing season. Hot and humid; afternoon storms. Hurricane season starts. Panhandle beaches at peak crowds.",
 6:"Peak heat. Springs are the move (72°F water). Avoid the Everglades, prairies and mangrove parks — mosquitoes own them.",
 7:"Hottest, buggiest month. Springs and shaded rivers only. Watch the tropics.",
 8:"Peak hurricane month, still hot. Quietest crowds of the year. Good for springs; keep coastal plans flexible.",
 9:"Turns the corner: Panhandle and North Florida become excellent, bugs fade, fall bird migration, campgrounds open up.",
 10:"Best all-around month. Dry season begins, manatees return, comfortable from Pensacola to Key West.",
 11:"Cool and dry. Manatees, clear skies, stargazing. Holiday weeks fill campgrounds and the Keys."}
RAMP = ["#e5e1d6","#c9ddd3","#93c6b2","#4faa8d","#0f766e"]
TODAY = datetime.date.today().isoformat()
CONFIG = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")))
ADSENSE_CLIENT = os.environ.get("ADSENSE_CLIENT", CONFIG.get("adsense_client", ""))
ADS_HEAD = f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={ADSENSE_CLIENT}" crossorigin="anonymous"></script>' if ADSENSE_CLIENT else ""

def slugify(s):
    s = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
    return re.sub(r"-state-(park|trail|reserve|recreation-area.*|archaeological-site|preserve)$", "", s) or s
def esc(s): return html.escape(str(s or ""))
def ramp(v): return RAMP[max(0, min(4, round(v) - 1))]
def hav(a, b, c, d):
    R = 3958.8; t = math.radians
    h = math.sin(t(c-a)/2)**2 + math.cos(t(a))*math.cos(t(c))*math.sin(t(d-b)/2)**2
    return 2*R*math.asin(math.sqrt(h))
def hm(m): return f"{m//60}h {m%60:02d}m" if m >= 60 else f"{m} min"

parks = json.load(open(os.path.join(ROOT, "data", "parks.json")))
CONTENT = {}
cpath = os.path.join(ROOT, "content", "fl.json")
if os.path.exists(cpath):
    CONTENT = {c["id"]: c for c in json.load(open(cpath))}
outline = json.load(open(os.path.join(ROOT, "data", "fl_outline.json")))
slugs = set()
for p in parks:
    s = slugify(p["name"])
    while s in slugs: s += "-2"
    slugs.add(s); p["slug"] = s
    p["counts"] = p.pop("counts_toward_175")
    p["ref_drive"] = {"from": "Jensen Beach, FL", "miles": p["drive_miles"], "min": p["drive_min"]}

# ---------------- app data (trimmed) ----------------
app_fields = ["id","slug","name","county","region","lat","lon","address","url","acres","access","tagline","hours","fees","fee_num","alert","intro","experiences","amenities","tags","months","best_months","season_notes","counts"]
app_parks = []
for p in parks:
    rec = {k: p[k] for k in app_fields}
    c = CONTENT.get(p["id"])
    if c:
        rec["tagline"] = c["headline"]; rec["intro"] = c["summary"]; rec["why_go"] = c.get("why_go", []); rec["good_to_know"] = c.get("good_to_know", [])
    app_parks.append(rec)

# ---------------- shared page chrome ----------------
CSS = """
:root{--sand:#f6f1e7;--ink:#1e2a2b;--muted:#5f6b6c;--line:#d9d0bf;--teal:#0f766e;--teal2:#115e59;--card:#fffdf9}
*{box-sizing:border-box}body{margin:0;background:var(--sand);color:var(--ink);font-family:Inter,system-ui,sans-serif;font-size:16px;line-height:1.55}
a{color:var(--teal2)}h1,h2,h3{font-family:Fraunces,Georgia,serif;line-height:1.15;margin:0 0 .4em}
.wrap{max-width:900px;margin:0 auto;padding:0 18px}
header.site{background:var(--card);border-bottom:1px solid var(--line)}header.site .wrap{display:flex;align-items:center;justify-content:space-between;padding:12px 18px;flex-wrap:wrap;gap:10px}
header.site .brand{font-family:Fraunces,serif;font-size:22px;font-weight:700;text-decoration:none;color:var(--ink)}header.site .brand span{color:var(--teal);font-style:italic;font-weight:500}
header.site nav a{margin-left:14px;font-weight:600;text-decoration:none;font-size:14px}
.hero{padding:34px 0 10px}.hero h1{font-size:clamp(28px,5vw,44px)}.hero .tag{font-family:Fraunces,serif;font-style:italic;color:var(--muted);font-size:19px}
.cta{display:inline-block;background:var(--teal);color:#fff;text-decoration:none;font-weight:700;padding:11px 18px;border-radius:10px;margin:10px 8px 10px 0}.cta.alt{background:#fff;color:var(--teal2);border:1px solid var(--line)}
.card{background:#fff;border:1px solid var(--line);border-radius:14px;padding:18px 20px;margin:16px 0}
.facts{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:10px 18px;font-size:15px}.facts b{display:block;font-size:12px;text-transform:uppercase;letter-spacing:.07em;color:var(--muted)}
.heat{display:grid;grid-template-columns:86px repeat(12,1fr);gap:3px;font-size:12px;align-items:center;margin:10px 0}.heat .lbl{color:var(--muted)}.heat .c{height:26px;border-radius:4px;display:flex;align-items:center;justify-content:center;font-weight:600;font-size:11px}.heat .m{text-align:center;color:var(--muted);font-weight:600}
.tags{display:flex;flex-wrap:wrap;gap:6px}.tag{font-size:13px;background:var(--sand);border:1px solid var(--line);border-radius:6px;padding:2px 8px}
.note{font-size:13px;color:var(--muted)}.alert{background:#fff4e5;border:1px solid #f3d9a4;border-radius:8px;padding:10px 12px;font-size:14px}
ul.plain{padding-left:20px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:10px}.pk{background:#fff;border:1px solid var(--line);border-radius:10px;padding:10px 12px;text-decoration:none;color:var(--ink);display:block}.pk:hover{border-color:var(--teal)}.pk b{display:block}.pk small{color:var(--muted)}.pk .hook{display:block;font-style:italic;color:var(--muted);font-size:13px;margin:2px 0 3px}
.strip{display:flex;gap:2px;margin-top:6px}.strip i{flex:1;height:7px;border-radius:2px}
footer.site{margin-top:40px;padding:18px 0 30px;border-top:1px solid var(--line);font-size:13px;color:var(--muted)}footer.site a{color:var(--muted);margin-right:14px}
.ad{background:#fff;border:1px dashed var(--line);border-radius:8px;padding:10px;text-align:center;font-size:12px;color:var(--muted);margin:14px 0;display:none}
@media (max-width:640px){.heat{grid-template-columns:70px repeat(12,1fr);font-size:10px}.heat .c{height:20px;font-size:9px}}
"""
HEAD = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title><meta name="description" content="{desc}"><meta name="google-site-verification" content="AvQ6W6nyFdJJZsQFfB3b9cvjxQdUViKacZWGEDTQn34"><meta name="msvalidate.01" content="EBF782128B12EFFE58189582CC5DFF15"><link rel="canonical" href="{url}">
<meta property="og:title" content="{title}"><meta property="og:description" content="{desc}"><meta property="og:type" content="article"><meta property="og:url" content="{url}">
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><text y='.9em' font-size='90'>🌴</text></svg>">
<link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,500;9..144,700&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>{css}</style><script>window.WPW_ADSENSE_CLIENT="{adsense}";</script>{ads_head}<script src="/assets/consent.js" defer></script>{extra}</head><body>
<header class="site"><div class="wrap"><a class="brand" href="/">Which Park <span>When</span></a><nav><a href="/">Map</a><a href="/florida/">All parks</a><a href="/florida/lists/">Lists</a><a href="/about/">About</a></nav></div></header>
"""
FOOT = f"""<footer class="site"><div class="wrap"><a href="/">Map &amp; planner</a><a href="/florida/">All Florida state parks</a><a href="/florida/lists/">Lists &amp; guides</a><a href="/about/">About &amp; data sources</a><a href="/privacy/">Privacy</a><a href="/terms/">Terms</a><div style="margin-top:8px">Park details come from official state park sources and are rechecked periodically; fees, hours and closures change — confirm on the official page before you go. Last data refresh: {TODAY}.</div></div></footer></body></html>"""

def page(path, title, desc, body, extra=""):
    url = DOMAIN + path
    os.makedirs(os.path.join(SITE, path.strip("/")), exist_ok=True)
    with open(os.path.join(SITE, path.strip("/"), "index.html"), "w") as f:
        f.write(HEAD.format(title=esc(title), desc=esc(desc), url=url, css=CSS, extra=extra, adsense=ADSENSE_CLIENT, ads_head=ADS_HEAD) + body + FOOT)
    return url

# ---------------- park page content ----------------
def when_text(p):
    o = p["months"]["overall"]; best = sorted(range(12), key=lambda i: -o[i]); worst = sorted(range(12), key=lambda i: o[i])
    top = [MONTH_FULL[i] for i in sorted(best[:3])]; low = [MONTH_FULL[i] for i in sorted(worst[:2])]
    c, b, cr, a = p["months"]["comfort"], p["months"]["bugs"], p["months"]["crowds"], p["months"]["activity"]
    s = [f"The best time to visit {p['name']} is {', '.join(top[:-1])} and {top[-1]}." if len(top) > 1 else f"The best time to visit {p['name']} is {top[0]}."]
    # explain drivers
    hot = [MONTH_FULL[i] for i in range(12) if c[i] <= 1]
    buggy = [MONTH_FULL[i] for i in range(12) if b[i] <= 1]
    crowded = [MONTH_FULL[i] for i in range(12) if cr[i] <= 2]
    peak_act = [MONTH_FULL[i] for i in range(12) if a[i] >= 5]
    if hot: s.append(f"Heat and humidity peak in {hot[0]}–{hot[-1]}" + ("." if not buggy else f", and mosquitoes are at their worst {buggy[0]}–{buggy[-1]}."))
    if crowded: s.append(f"Expect the biggest crowds in {crowded[0]}" + (f" through {crowded[-1]}" if len(crowded) > 1 else "") + "; go midweek or arrive at opening.")
    if peak_act and len(peak_act) <= 6:
        idx = [i for i in range(12) if a[i] >= 5]
        contiguous = idx == list(range(idx[0], idx[-1]+1))
        span = (f"{peak_act[0]}–{peak_act[-1]}" if contiguous and len(peak_act) > 1 else ", ".join(peak_act))
        s.append(f"If you're coming specifically for what this park does best, {span} is when it shines.")
    s.append(f"The months to skip, if you can, are {low[0]} and {low[1]}.")
    return " ".join(s)

def heat_html(p):
    rows = [("Overall","overall"),("Comfort","comfort"),("Few bugs","bugs"),("Few crowds","crowds"),("Activity fit","activity")]
    h = '<div class="heat"><div></div>' + "".join(f'<div class="m">{m}</div>' for m in MONTHS)
    for l, k in rows:
        h += f'<div class="lbl">{l}</div>' + "".join(f'<div class="c" style="background:{ramp(v)};color:{"#fff" if v>=3.5 else "#333"}">{v:.1f}' if k=="overall" else f'<div class="c" style="background:{ramp(v)};color:{"#fff" if v>=3.5 else "#333"}">{v}' for v in p["months"][k]).replace("</div>", "</div>")
        h = h  # (cells closed below)
    return h + "</div>"

def heat_html(p):
    rows = [("Overall","overall"),("Comfort","comfort"),("Few bugs","bugs"),("Few crowds","crowds"),("Activity fit","activity")]
    h = '<div class="heat"><div></div>' + "".join(f'<div class="m">{m}</div>' for m in MONTHS)
    for l, k in rows:
        h += f'<div class="lbl">{l}</div>'
        for v in p["months"][k]:
            txt = f"{v:.1f}" if k == "overall" else str(v)
            h += f'<div class="c" style="background:{ramp(v)};color:{"#fff" if v>=3.5 else "#333"}">{txt}</div>'
    return h + "</div>"

def park_card(q, dist=None, month=None):
    extra = f" · {dist:.0f} mi" if dist is not None else ""
    c = CONTENT.get(q["id"])
    hook = f'<span class="hook">{esc(c["headline"])}</span>' if c else ""
    ms = f' · <b style="display:inline;color:var(--teal2)">{q["months"]["overall"][month]:.1f}/5</b>' if month is not None else ""
    fee = "Free" if q["fee_num"] == 0 else (f"${q['fee_num']:g}" if q["fee_num"] is not None else "")
    return (f'<a class="pk" href="/{STATE["slug"]}/{q["slug"]}/"><b>{esc(q["name"])}</b>{hook}<small>{esc(q["region"])}{extra}{ms} · best {", ".join(q["best_months"])}{" · "+fee if fee else ""}</small>'
            f'<div class="strip">{"".join(f"<i style=background:{ramp(v)}></i>" for v in q["months"]["overall"])}</div></a>')

urls = []
for p in parks:
    near = sorted([(hav(p["lat"], p["lon"], q["lat"], q["lon"]), q) for q in parks if q is not p and q["counts"]], key=lambda x: x[0])[:6]
    feats = [t for t in p["tags"] if t not in ("CLOSED","call ahead / restricted")]
    c = CONTENT.get(p["id"])
    title = f"{p['name']}: Best Time to Visit, Fees, Camping & What to Do"
    desc = (c and c.get("meta_description")) or f"When to visit {p['name']} ({p['county']} County, {p['region']}): best months are {', '.join(p['best_months'])}. Fees, hours, camping, amenities and drive times."
    ld = {"@context":"https://schema.org","@type":"TouristAttraction","name":p["name"],"description":(c["headline"] if c else p["tagline"]) or desc,
          "address":{"@type":"PostalAddress","streetAddress":p["address"],"addressRegion":"FL","addressCountry":"US"},
          "geo":{"@type":"GeoCoordinates","latitude":p["lat"],"longitude":p["lon"]},"url":DOMAIN+f"/{STATE['slug']}/{p['slug']}/",
          "sameAs":[p["url"]] if p["url"] else [], "isAccessibleForFree": p["fee_num"] == 0, "touristType": p["tags"][:6]}
    body = f"""
<div class="wrap">
<section class="hero"><div class="note"><a href="/florida/">Florida state parks</a> › {esc(p['region'])}</div>
<h1>{esc(p['name'])}</h1><div class="tag">{esc(c['headline'] if c else p['tagline'])}</div>
<p><b>Best months: {', '.join(p['best_months'])}</b> · {esc(p['county'])} County · {int(round(p['acres'])):,} acres · {esc(p['fees'].split('.')[0]) if p['fees'] else 'Fee not listed'}</p>
<a class="cta" href="/#{p['slug']}">See it on the map &amp; get your drive time →</a>{f'<a class="cta alt" href="{p["url"]}" rel="noopener">Official page ↗</a>' if p['url'] else ''}</section>

{f'<div class="alert"><b>Know before you go:</b> {esc(p["alert"])}…</div>' if p['alert'] else ''}

<div class="card"><h2>When to visit {esc(p['name'])}</h2>
<p>{esc(when_text(p))}</p>
{heat_html(p)}
<p class="note">Scores are 1 (skip) to 5 (ideal). Overall blends comfort 35%, bugs 25%, activity fit 25% and crowds 15%. They're rules of thumb built from climate, region and what the park offers — not a forecast.</p>
{('<ul class="plain">' + ''.join(f'<li>{esc(n)}</li>' for n in p['season_notes']) + '</ul>') if p['season_notes'] else ''}
</div>
<div class="ad">ad</div>
<div class="card"><h2>About the park</h2>{''.join(f"<p>{esc(par)}</p>" for par in c['summary'].split(chr(10)+chr(10))) if c else f"<p>{esc(p['intro'])}…</p>"}
{('<h3 style="font-size:16px;margin-top:10px">Why go</h3><ul class="plain">' + ''.join(f'<li>{esc(b)}</li>' for b in c['why_go']) + '</ul>') if c and c.get('why_go') else ''}
{('<h3 style="font-size:16px;margin-top:10px">Good to know</h3><ul class="plain">' + ''.join(f'<li>{esc(b)}</li>' for b in c['good_to_know']) + '</ul>') if c and c.get('good_to_know') else ''}
<div class="facts">
<div><b>Hours</b>{esc(p['hours']) or '—'}</div><div><b>Fees</b>{esc(p['fees']) or '—'}</div><div><b>Address</b>{esc(p['address'])}</div>
<div><b>Access</b>{esc(p['access'])}</div><div><b>Region</b>{esc(p['region'])} · {esc(p['county'])} County</div><div><b>Size</b>{int(round(p['acres'])):,} acres</div>
<div><b>Drive from Jensen Beach</b>{hm(p['drive_min'])} · {p['drive_miles']} mi <span class="note">(set your own home base on the <a href="/#{p['slug']}">map</a>)</span></div>
</div></div>

<div class="card"><h2>What you can do here</h2>
<h3 style="font-size:16px">Experiences</h3><div class="tags">{''.join(f'<span class="tag">{esc(t)}</span>' for t in p['experiences']) or '<span class="note">Not listed by the park</span>'}</div>
<h3 style="font-size:16px;margin-top:14px">Amenities</h3><div class="tags">{''.join(f'<span class="tag">{esc(t)}</span>' for t in p['amenities']) or '<span class="note">Not listed by the park</span>'}</div>
{'<p class="note" style="margin-top:10px">Camping available — reserve at the official Florida State Parks reservation system; peak-season sites book ~11 months ahead.</p>' if 'camping' in p['tags'] else ''}
</div>

<div class="card"><h2>Nearby state parks</h2><div class="grid">{''.join(park_card(q, d) for d, q in near)}</div></div>
</div>"""
    urls.append(page(f"/{STATE['slug']}/{p['slug']}/", title, desc, body, extra=f'<script type="application/ld+json">{json.dumps(ld)}</script>'))

# ---------------- state index ----------------
regions = {}
for p in parks:
    if p["counts"]: regions.setdefault(p["region"], []).append(p)
order = ["Treasure Coast","South Florida","Florida Keys","Central Florida","North Florida","Panhandle"]
body = f"""<div class="wrap"><section class="hero"><h1>All {STATE['total']} Florida State Parks — and when to visit each</h1>
<div class="tag">Every park, scored month by month for comfort, bugs, crowds and what it's best at.</div>
<a class="cta" href="/">Open the interactive map →</a><a class="cta alt" href="/florida/lists/">Lists: by month, activity &amp; city →</a></section>
<div class="card"><h2>Florida, month by month</h2><ul class="plain">{''.join(f'<li><b>{MONTH_FULL[i]}:</b> {esc(MONTH_WHY[i])}</li>' for i in range(12))}</ul></div>
{''.join(f'<h2 style="margin-top:28px">{esc(r)} <span class="note">({len(regions[r])} parks)</span></h2><div class="grid">{"".join(park_card(q) for q in sorted(regions[r], key=lambda q: q["name"]))}</div>' for r in order if r in regions)}
</div>"""
urls.append(page("/florida/", "All 175 Florida State Parks: Best Time to Visit Each One", "Every Florida state park with the best months to go, scored for weather, bugs, crowds and activities. Beaches, springs, camping, trails and historic sites.", body))

# ---------------- collection pages ----------------
COLS = build_collections(parks, MONTH_FULL, MONTH_WHY)
for col in COLS:
    if col["mode"] == "dist": cards = "".join(park_card(q, col["dists"][q["id"]]) for q in col["parks"])
    elif col["mode"] == "month": cards = "".join(park_card(q, month=col["month"]) for q in col["parks"])
    else: cards = "".join(park_card(q) for q in col["parks"])
    extra = ""
    if col["kind"] == "month":
        extra = f'<div class="card"><h2>Parks to skip in {MONTH_FULL[col["month"]]}</h2><p class="note">Lowest scores this month, usually heat plus mosquitoes. Fine if you must, miserable if you have a choice.</p><div class="grid">{"".join(park_card(q, month=col["month"]) for q in col["worst"])}</div></div>'
        extra += f'<div class="card"><h2>Other months</h2><p>{" · ".join(f"<a href=/florida/lists/best-in-{MONTH_FULL[i].lower()}/>{MONTH_FULL[i]}</a>" for i in range(12) if i != col["month"])}</p></div>'
    if col["kind"] in ("city","combo"):
        extra += f'<div class="card"><p><a class="cta" href="/?home={html.escape(col["city"])},+FL">Open the map with {esc(col["city"])} as home for real drive times →</a></p></div>'
        if col["kind"] == "city":
            combos = [c2 for c2 in COLS if c2["kind"] == "combo" and c2.get("city") == col["city"]]
            if combos: extra += f'<div class="card"><h2>Near {esc(col["city"])}, by what you want to do</h2><p>{" · ".join(f"<a href=/florida/lists/{c2["slug"]}/>{esc(c2["h1"])}</a>" for c2 in combos)}</p></div>'
    if col["kind"] == "feature":
        combos = [c2 for c2 in COLS if c2["kind"] == "combo" and c2.get("feature") == col["feature"]]
        if combos: extra += f'<div class="card"><h2>{esc(col["h1"])}, by city</h2><p>{" · ".join(f"<a href=/florida/lists/{c2["slug"]}/>{esc(c2["city"])}</a>" for c2 in combos)}</p></div>'
    body = f"""<div class="wrap"><section class="hero"><div class="note"><a href="/florida/lists/">Lists &amp; guides</a> › Florida</div><h1>{esc(col['h1'])}</h1><div class="tag">{len(col['parks'])} parks</div><p>{esc(col['intro'])}</p></section>
<div class="card"><div class="grid">{cards}</div></div>{extra}
<p class="note">Scores blend comfort, bugs, crowds and activity fit for each month (1 = skip, 5 = ideal); see <a href="/about/">how they work</a>. Fees and closures change — confirm on the official page before you go.</p></div>"""
    urls.append(page(f"/florida/lists/{col['slug']}/", col["title"], col["desc"], body))
# hub
def hub_group(kind, title, note=""):
    items = [c for c in COLS if c["kind"] == kind]
    return f'<div class="card"><h2>{title}</h2>{f"<p class=note>{note}</p>" if note else ""}<p>{" · ".join(f"<a href=/florida/lists/{c["slug"]}/>{esc(c["h1"])}</a>" for c in items)}</p></div>'
hub = f"""<div class="wrap"><section class="hero"><h1>Florida state park lists &amp; guides</h1><div class="tag">Every list is built from the same data as the map, so it stays current.</div></section>
{hub_group("month","Best parks by month","Ranked by that month's score; also shows the parks to avoid.")}
{hub_group("feature","By what you want to do")}
{hub_group("city","Near a city","Within 75 miles; nearest first.")}
{hub_group("region","By region")}
<div class="card"><h2>Near a city, by activity</h2><p>{" · ".join(f"<a href=/florida/lists/{c["slug"]}/>{esc(c["h1"])}</a>" for c in COLS if c["kind"]=="combo")}</p></div>
</div>"""
urls.append(page("/florida/lists/", "Florida State Park Lists: best by month, by activity, and near every city", "Ranked lists of Florida state parks: best in each month, parks with cabins, camping, springs, beaches, dog-friendly parks, and the parks nearest Orlando, Tampa, Miami, Jacksonville and more.", hub))

# ---------------- about / privacy ----------------
about = """<div class="wrap"><section class="hero"><h1>About Which Park When</h1><div class="tag">A planning tool built by someone trying to visit every state park in Florida.</div></section>
<div class="card"><h2>What this is</h2><p>Official park websites tell you what a park has. They don't tell you <em>when</em> it's worth the drive. Which Park When scores every park for every month — comfort, mosquitoes, crowds, and whether the thing the park is famous for is actually happening — and measures the drive from wherever you live. It started as a personal checklist for Florida's 175 state parks and is growing state by state.</p></div>
<div class="card"><h2>Where the data comes from</h2><ul class="plain">
<li><b>Park list, boundaries, entrances, acreage, counties:</b> Florida Department of Environmental Protection, Division of Recreation and Parks, public GIS data.</li>
<li><b>Hours, fees, amenities, alerts, descriptions:</b> each park's official page at floridastateparks.org, rechecked periodically. Fees and closures change; always confirm with the park.</li>
<li><b>Drive times:</b> road routing via OSRM / OpenStreetMap, from the home base you set (default Orlando). Island parks route to the nearest launch point; add the ferry.</li>
<li><b>Month scores:</b> our own model built from climate region, park type and features, weighted comfort 35%, bugs 25%, activity fit 25%, crowds 15%. Rules of thumb, not forecasts.</li>
<li><b>Map:</b> OpenFreeMap tiles, © OpenStreetMap contributors.</li></ul></div>
<div class="card"><h2>Corrections</h2><p>Found something wrong or out of date? Email hello@whichparkwhen.com and it'll be fixed in the next data refresh.</p></div></div>"""
urls.append(page("/about/", "About Which Park When — data sources and how the month scores work", "How Which Park When scores every state park by month, where the park data comes from, and how drive times are computed.", about))
privacy = """<div class="wrap"><section class="hero"><h1>Privacy policy</h1><div class="tag">Last updated """+TODAY+"""</div></section><div class="card">
<h2>What we collect</h2><p>Which Park When does not require an account. Parks you mark as visited, your ratings, notes and your chosen home base are stored only in your own browser (localStorage) and are never sent to our servers.</p>
<h2>Third-party services</h2><p>When you set a home base, the place name you type is sent to OpenStreetMap's Nominatim geocoder and the resulting coordinates to the OSRM routing service, to compute drive times. Map tiles load from OpenFreeMap; fonts from Google Fonts. These services receive your IP address as part of a normal web request.</p>
<h2>Cookies, analytics and advertising</h2><p>We may use Google AdSense to show advertising. Google and its partners use cookies to serve ads based on your prior visits to this and other websites; you can opt out of personalized advertising at <a href="https://www.google.com/settings/ads" rel="noopener">Google Ads Settings</a> or <a href="https://www.aboutads.info" rel="noopener">aboutads.info</a>. If you choose "Essential only" in our cookie banner, ads are requested in non-personalized mode. We may use privacy-respecting analytics that do not use cookies. Third-party vendors' use of cookies is governed by their own privacy policies, including <a href="https://policies.google.com/technologies/partner-sites" rel="noopener">Google's</a>.</p>
<h2>Your choices</h2><p>You can clear everything we store by clearing your browser's site data for whichparkwhen.com. You can change your cookie choice by clearing that data, which brings the banner back.</p>
<h2>Children</h2><p>This site is not directed at children under 13 and we do not knowingly collect information from them.</p>
<h2>Contact</h2><p>hello@whichparkwhen.com</p></div></div>"""
terms = """<div class="wrap"><section class="hero"><h1>Terms of use</h1><div class="tag">Last updated """+TODAY+"""</div></section><div class="card">
<p>Which Park When is a planning aid. Park hours, fees, closures, conditions and drive times change and can be wrong here; confirm with the park before you travel. Month scores are opinions generated from climate and park data, not forecasts or guarantees. Use the site at your own risk; we are not liable for trips planned with it.</p>
<p>Park names, official descriptions and data belong to their respective agencies. Our original text, scores and design are © Which Park When; you may link to and quote briefly with attribution, but not republish pages wholesale.</p>
<p>Some links may be affiliate links, meaning we may earn a commission if you book or buy through them at no extra cost to you. Sponsored listings, where present, are labeled.</p>
<p>Contact: hello@whichparkwhen.com</p></div></div>"""
urls.append(page("/terms/", "Terms of use — Which Park When", "Terms of use for whichparkwhen.com.", terms))
urls.append(page("/privacy/", "Privacy — Which Park When", "Privacy policy for whichparkwhen.com.", privacy))

# ---------------- app ----------------
tpl = open(os.path.join(ROOT, "gen", "app_template.html")).read()
app = (tpl.replace("{{TITLE}}", "Which Park When — every Florida state park, when to go, how far from you")
          .replace("{{DESC}}", "Interactive map of all 175 Florida state parks with the best month to visit each one, real drive times from your home, filters for camping, beaches, springs and more, and a checklist to track your visits.")
          .replace("{{STATE}}", json.dumps(STATE)).replace("{{OUTLINE}}", json.dumps(outline, separators=(",",":")))
          .replace("{{PARKS}}", json.dumps(app_parks, separators=(",",":")).replace("</script", "<\\/script"))
          .replace("{{MONTH_WHY}}", json.dumps(MONTH_WHY)).replace("{{ADSENSE}}", ADSENSE_CLIENT).replace("{{ADS_HEAD}}", ADS_HEAD).replace("{{DEFAULT_HOME}}", json.dumps(STATE["default_home"])))
os.makedirs(SITE, exist_ok=True)
open(os.path.join(SITE, "index.html"), "w").write(app)
import shutil; shutil.copytree(os.path.join(ROOT, "gen", "assets"), os.path.join(SITE, "assets"), dirs_exist_ok=True)
os.makedirs(os.path.join(SITE, "data"), exist_ok=True)
json.dump(app_parks, open(os.path.join(SITE, "data", f"{STATE['abbr'].lower()}.json"), "w"), separators=(",",":"))

# ---------------- sitemap / robots / headers ----------------
urls.insert(0, DOMAIN + "/")
open(os.path.join(SITE, "sitemap.xml"), "w").write('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(f"<url><loc>{u}</loc><lastmod>{TODAY}</lastmod></url>" for u in urls) + "</urlset>")
open(os.path.join(SITE, "404.html"), "w").write(open(os.path.join(ROOT, "gen", "404.html")).read()) if os.path.exists(os.path.join(ROOT, "gen", "404.html")) else None
open(os.path.join(SITE, "ads.txt"), "w").write(("google.com, " + ADSENSE_CLIENT.replace("ca-", "") + ", DIRECT, f08c47fec0942fa0\n") if ADSENSE_CLIENT else "")
open(os.path.join(SITE, "robots.txt"), "w").write(f"User-agent: *\nAllow: /\nSitemap: {DOMAIN}/sitemap.xml\n")
open(os.path.join(SITE, "_headers"), "w").write("/*\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: strict-origin-when-cross-origin\n/data/*\n  Cache-Control: public, max-age=3600\n")
print(f"built {len(urls)} pages → {SITE}")
