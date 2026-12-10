"""Generate the static site for every state.
Usage: python3 gen/build_site.py [ST ...]   (no args = FL + every data/states/*.json)
Output: site/
"""
import json, re, math, os, html, datetime, sys, shutil, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from collections_pages import build_collections, FL_CITIES, FL_REGION_BLURB, slugify as cslug
from list_content import park_reason, list_intro
from compare_pages import pairs_for, compare_page, phenomenon_pages, PHENOMENA, PHEN_IMAGES, PHEN_META, PHERO_CSS
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "pipeline"))
from seasons import ZONES
from hours import parse as parse_hours
from fingerprint import fingerprint
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
DOMAIN = "https://whichparkwhen.com"
MONTHS = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
MONTH_FULL = ["January","February","March","April","May","June","July","August","September","October","November","December"]
exec(open("/tmp/month_why_fl.txt").read()) if os.path.exists("/tmp/month_why_fl.txt") and not os.path.exists(os.path.join(ROOT, "gen", "month_why_fl.json")) else None
if "MONTH_WHY" in globals() and not os.path.exists(os.path.join(ROOT, "gen", "month_why_fl.json")):
    json.dump([MONTH_WHY[i] for i in range(12)], open(os.path.join(ROOT, "gen", "month_why_fl.json"), "w"), indent=0)
FL_MONTH_WHY = json.load(open(os.path.join(ROOT, "gen", "month_why_fl.json")))
RAMP = ["#E8E3D9","#E1C9AD","#C5AD73","#708B80","#263C36"]
TODAY = datetime.date.today().isoformat()
CONFIG = json.load(open(os.path.join(ROOT, "gen", "config.json")))
ADSENSE_CLIENT = os.environ.get("ADSENSE_CLIENT", CONFIG.get("adsense_client", ""))
ADS_HEAD = f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={ADSENSE_CLIENT}" crossorigin="anonymous"></script>' if ADSENSE_CLIENT else ""
PARTNERS = [x for x in json.load(open(os.path.join(ROOT, "data", "partners.json"))) if x.get("active")]
PARTNERS_BY_PARK = {}
for _pt in PARTNERS:
    for _pid in _pt.get("park_ids", []): PARTNERS_BY_PARK.setdefault(_pid, []).append(_pt)
OUTLINES = {f["properties"]["name"]: f for f in json.load(open(os.path.join(ROOT, "data", "national", "us_states_outline.json")))["features"]}

def slugify(s, legacy=False):
    s = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
    if legacy: return re.sub(r"-state-(park|trail|reserve|recreation-area.*|archaeological-site|preserve)$", "", s) or s
    return re.sub(r"-state-(park|trail|reserve|recreation-area.*|archaeological-site|preserve|historic-site|historical-park|historic-park|natural-area|beach|forest|memorial|monument|recreation-site|scenic-area|fishing-area|wildlife-area)$", "", s) or s
def esc(s): return html.escape(str(s or ""))
def ramp(v): return RAMP[max(0, min(4, round(v) - 1))]
def band(v): return max(1, min(5, round(v)))
def hav(a, b, c, d):
    R = 3958.8; t = math.radians
    h = math.sin(t(c-a)/2)**2 + math.cos(t(a))*math.cos(t(c))*math.sin(t(d-b)/2)**2
    return 2*R*math.asin(math.sqrt(h))
def hm(m): return f"{m//60}h {m%60:02d}m" if m >= 60 else f"{m} min"
def bbox(feature):
    xs = []; ys = []
    def walk(c):
        if isinstance(c[0], (int, float)): xs.append(c[0]); ys.append(c[1])
        else:
            for x in c: walk(x)
    walk(feature["geometry"]["coordinates"])
    return [[min(xs), min(ys)], [max(xs), max(ys)]]

# ---------------- load states ----------------
def load_fl():
    parks = json.load(open(os.path.join(ROOT, "data", "parks.json")))
    for p in parks: p["schedule"] = parse_hours(p.get("hours"))
    content = {}
    cpath = os.path.join(ROOT, "content", "fl.json")
    if os.path.exists(cpath): content = {c["id"]: c for c in json.load(open(cpath))}
    fli = {}
    ipath = os.path.join(ROOT, "data", "fl_images.json")
    if os.path.exists(ipath): fli = json.load(open(ipath))
    acc = json.load(open(os.path.join(ROOT, "data", "national", "access.json"))) if os.path.exists(os.path.join(ROOT, "data", "national", "access.json")) else {}
    for p in parks:
        p["counts"] = p.pop("counts_toward_175", True)
        p["amenities"] = [a for a in p["amenities"] if a != "Accessible Amenities"]
        p["accessibility"] = acc.get(p["id"])
        if p["accessibility"] and "accessible" not in p["tags"]: p["tags"].append("accessible")
        if fli.get(p["id"], {}).get("image"): p["image"] = fli[p["id"]]["image"]; p["image_credit"] = fli[p["id"]].get("credit") or "Wikimedia Commons"
        p["ref_drive"] = {"from": "Jensen Beach, FL", "miles": p["drive_miles"], "min": p["drive_min"]}
        p.setdefault("zone_label", "Florida")
    return {"slug": "florida", "abbr": "FL", "name": "Florida", "agency": "Florida State Parks (Florida DEP)",
            "default_home": {"name": "Orlando, FL", "lat": 28.5384, "lon": -81.3789}, "parks": parks, "content": content,
            "outline": json.load(open(os.path.join(ROOT, "data", "fl_outline.json"))), "month_why": FL_MONTH_WHY,
            "cities": FL_CITIES, "region_blurb": FL_REGION_BLURB, "region_order": list(FL_REGION_BLURB)}

def state_month_why(st, parks):
    zones = {}
    for p in parks: zones[p["zone"]] = zones.get(p["zone"], 0) + 1
    dom = max(zones, key=zones.get)
    out = []
    for m in range(12):
        avg = sum(p["months"]["overall"][m] for p in parks) / max(1, len(parks))
        top = sorted(parks, key=lambda p: -p["months"]["overall"][m])[:3]
        c = ZONES[dom]["comfort"][m]; b = ZONES[dom]["bugs"][m]; cr = ZONES[dom]["crowds"][m]
        feel = ("one of the best months of the year" if avg >= 3.9 else "a good month" if avg >= 3.4 else "a mixed month" if avg >= 2.8 else "a month to pick your park carefully")
        why = []
        if c <= 1: why.append("weather is the limiting factor")
        elif c >= 5: why.append("weather is about as good as it gets")
        if b <= 2: why.append("bugs peak")
        if cr <= 2: why.append("expect peak crowds and full campgrounds")
        elif cr >= 5: why.append("parks are quiet")
        out.append(f"{MONTH_FULL[m]} is {feel} for {st['name']} {st.get('noun','state parks')} ({'statewide' if st['abbr']!='NP' else 'systemwide'} average {avg:.1f}/5)" + (f": {', '.join(why)}" if why else "") + f". Top picks: {', '.join(p['name'] for p in top)}.")
    return out

def load_state(path):
    d = json.load(open(path))
    parks = d["parks"]
    for p in parks: p["ref_drive"] = None; p["schedule"] = parse_hours(p.get("hours"))
    # nps.gov serves multi-MB originals: use the 960 px copies from pipeline/nps_images.py when present
    for p in parks:
        if p.get("image") and "nps.gov" in p["image"] and os.path.exists(os.path.join(ROOT, "gen", "assets", "img", "nps", p["id"] + ".jpg")):
            p["image"] = f"{DOMAIN}/assets/img/nps/{p['id']}.jpg"
    name = d["name"]
    cities = [(cslug(c["name"]), c["name"], c["lat"], c["lon"]) for c in d.get("cities", [])[:8]]
    home = d.get("default_home_ll")
    st = {"slug": d["slug"], "abbr": d["abbr"], "name": name, "agency": f"{name} state parks",
          "default_home": {"name": f"{d['default_home']}, {d['abbr']}", "lat": home[0], "lon": home[1]} if home else {"name": "Denver, CO", "lat": 39.74, "lon": -104.99},
          "parks": parks, "content": {}, "outline": OUTLINES.get(name), "cities": cities, "region_blurb": {}, "region_order": None}
    if d["abbr"] == "NP":
        st.update({"noun": "national park sites", "noun1": "national park site", "agency": "National Park Service", "outline": None})
    cpath = os.path.join(ROOT, "content", f"{d['abbr'].lower()}.json")
    if os.path.exists(cpath): st["content"] = {c["id"]: c for c in json.load(open(cpath))}
    st["month_why"] = state_month_why(st, parks)
    return st

# ---------------- shared page chrome ----------------
CSS = """
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font-family:var(--font-body);font-size:var(--body-size);line-height:1.6}
a{color:var(--link);text-underline-offset:3px}a:hover{color:var(--link-hover)}
h1,h2,h3{font-family:var(--font-display);color:var(--text);margin:0 0 .4em}h1{font-size:var(--h1-size);font-weight:500;line-height:1.06;letter-spacing:-.035em}h2{font-size:var(--h2-size);font-weight:500;line-height:1.15;letter-spacing:-.025em}h3{font-size:var(--h3-size);font-weight:600;line-height:1.25;letter-spacing:-.015em}
.wrap{max-width:var(--container);margin:0 auto;padding:0 var(--gutter)}.reading{max-width:var(--container-reading)}
header.site{background:var(--nav-bg);border-bottom:1px solid var(--rule)}header.site .wrap{display:flex;align-items:center;justify-content:space-between;padding:14px var(--gutter);flex-wrap:wrap;gap:10px}
header.site.masthead .wrap{flex-direction:column;gap:14px;padding:22px var(--gutter) 16px}header.site.masthead nav a{margin:0 11px;font-size:16px}
header.site nav a{margin-left:18px;font-weight:600;text-decoration:none;font-size:14px;color:var(--spruce)}header.site nav a:hover{color:var(--link-hover)}
.hero{padding:40px 0 16px}.hero h1{font-size:clamp(34px,4.5vw,56px)}.hero .tagline{font-family:var(--font-display);font-style:italic;font-weight:400;color:var(--text-secondary);font-size:21px;line-height:1.35;max-width:760px}
.hero .crumbs{font-size:var(--caption-size);color:var(--text-muted);margin-bottom:6px}
.park-hero{display:grid;grid-template-columns:1.15fr 1fr;align-items:center;gap:40px;padding:32px 0;border-bottom:1px solid var(--rule)}.park-hero.noimg{grid-template-columns:1fr}
.park-hero__image{aspect-ratio:4/3;overflow:hidden;border-radius:var(--radius-image);background:var(--surface-muted)}.park-hero__image img{display:block;width:100%;height:100%;object-fit:cover}
.park-hero__title{font-family:var(--font-display);font-size:clamp(36px,4vw,56px);font-weight:500;line-height:1.06;letter-spacing:-.035em;margin:12px 0 16px}.park-hero__title::after{content:"";display:block;width:64px;height:1px;background:var(--clay);margin-top:20px}
.park-hero__score{font-family:var(--font-display);font-size:40px;font-weight:600;line-height:1;font-variant-numeric:tabular-nums}.park-hero__summary{color:var(--text-secondary);font-size:var(--body-size);line-height:1.6}
.park-hero .actions{display:flex;flex-wrap:wrap;gap:10px;margin-top:18px}
.home-hero{display:grid;grid-template-columns:1.1fr 1fr;gap:36px;align-items:center;padding:28px 0 8px}.home-hero .park-hero__image{aspect-ratio:16/10}.home-hero h1{font-size:clamp(34px,4.2vw,54px);margin:6px 0 10px}.home-hero .intro{font-family:var(--font-body);font-size:18px;line-height:1.5;color:var(--text-secondary);max-width:520px}
.contour{display:block;width:100%;height:28px;margin:6px 0 2px;opacity:.55}
.credit{font-size:11px;color:var(--text-muted);margin-top:4px}
.card{background:var(--surface);border:1px solid var(--rule);border-radius:var(--radius-card);padding:20px 22px;margin:18px 0}
.facts{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:10px 18px;font-size:15px}.facts b{display:block;font-size:11px;text-transform:uppercase;letter-spacing:.14em;color:var(--text-secondary);font-weight:600}
.heat{display:grid;grid-template-columns:86px repeat(12,1fr);gap:3px;font-size:12px;align-items:center;margin:10px 0}.heat .lbl{color:var(--text-muted)}.heat .c{height:26px;border-radius:3px;display:flex;align-items:center;justify-content:center;font-weight:700;font-size:11px;font-variant-numeric:tabular-nums;background:var(--score-bg);color:var(--score-fg)}.heat .m{text-align:center;color:var(--text-muted);font-weight:600}
.tags{display:flex;flex-wrap:wrap;gap:6px}.tag{font-size:13px;background:var(--surface-muted);border:1px solid var(--rule);border-radius:3px;padding:2px 8px}
.note{font-size:var(--caption-size);color:var(--text-muted)}.alert{background:var(--sponsored-bg);border:1px solid var(--sponsored-border);border-radius:var(--radius-card);padding:10px 12px;font-size:14px;color:var(--sponsored-fg)}
ul.plain{padding-left:20px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:14px}
.pk{background:var(--surface);border:1px solid var(--rule);border-radius:var(--radius-card);text-decoration:none;color:var(--text);display:block;overflow:hidden;transition:border-color var(--transition);position:relative}.pk:hover{border-color:var(--rule-strong);color:var(--text)}
.pk .media{aspect-ratio:16/10;background:var(--surface-muted);overflow:hidden}.pk .media img{display:block;width:100%;height:100%;object-fit:cover}
.pk .body{padding:14px 16px 16px}.pk .eyebrow{display:block;margin-bottom:4px}.pk b.name{display:block;font-family:var(--font-display);font-size:19px;font-weight:600;line-height:1.2;margin-bottom:4px}
.pk .hook{display:block;font-style:italic;font-family:var(--font-display);font-weight:400;color:var(--text-secondary);font-size:15px;margin:2px 0 6px}
.pk .reason{margin:6px 0 0;font-size:14px;line-height:1.45;color:var(--text-secondary)}.pk small{display:block;color:var(--text-muted);font-size:13px;margin-top:10px;padding-top:10px;border-top:1px solid var(--rule)}
.pk .score-chip{position:absolute;top:12px;right:12px;font-size:14px;padding:5px 9px;border:1px solid rgba(255,255,255,.7)}.pk.noimg .score-chip{position:static;margin-bottom:6px}
.strip{display:flex;gap:2px;margin-top:8px;align-items:flex-end;height:12px}.strip i{flex:1;border-radius:1px 1px 0 0;min-height:2px}
.states{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:12px}.states a{background:var(--surface);border:1px solid var(--rule);border-radius:var(--radius-card);padding:14px 16px;text-decoration:none;color:var(--text);transition:border-color var(--transition)}.states a:hover{border-color:var(--rule-strong);color:var(--text)}.states b{display:block;font-family:var(--font-display);font-size:19px;font-weight:600}.states small{color:var(--text-muted)}
footer.site{margin-top:48px;padding:22px 0 36px;border-top:1px solid var(--rule);font-size:13px;color:var(--text-muted)}footer.site a{color:var(--text-muted);margin-right:16px}
.ad{background:var(--surface);border:1px dashed var(--rule);border-radius:var(--radius-card);padding:10px;text-align:center;font-size:12px;color:var(--text-muted);margin:14px 0;display:none}
.partner .pt{border-top:1px solid var(--rule);padding:10px 0}.partner .pt:first-of-type{border-top:0}.partner .pt.feat{background:var(--sponsored-bg);margin:0 -22px;padding:12px 22px}.partner .pt p{margin:4px 0}
.pform label{display:block;font-size:13px;font-weight:600;margin:10px 0 4px}.pform input,.pform select,.pform textarea{width:100%;font:inherit;padding:9px 10px;border:1px solid var(--rule);border-radius:var(--radius-control);background:#fff}.pform .g2{display:grid;grid-template-columns:1fr 1fr;gap:12px}@media(max-width:600px){.pform .g2{grid-template-columns:1fr}}
.engine .g3{display:grid;grid-template-columns:2fr 1fr 1fr;gap:12px}.engine label{display:block;font-size:11px;font-weight:600;letter-spacing:.14em;text-transform:uppercase;color:var(--text-secondary)}.engine input,.engine select{width:100%;font:inherit;font-size:16px;padding:10px 12px;border:1px solid var(--rule);border-radius:var(--radius-control);background:#fff;margin-top:4px;color:var(--text)}.engine .row{display:flex;gap:8px;align-items:center}.engine .row button[type=button]{display:inline-flex;align-items:center;justify-content:center;color:var(--spruce);padding:0 11px;min-height:44px;border:1px solid var(--rule);border-radius:var(--radius-control);background:#fff;margin-top:4px;cursor:pointer}
.moods{display:flex;flex-wrap:wrap;gap:6px;margin-top:12px}.chip{font-size:14px;border:1px solid var(--rule-strong);border-radius:var(--radius-pill);padding:6px 12px;background:var(--surface);cursor:pointer;color:var(--text)}.chip.on{background:var(--spruce);color:var(--parchment);border-color:var(--spruce)}
@media (max-width:767px){.home-hero{grid-template-columns:1fr;gap:12px;padding:12px 0 0}.home-hero .park-hero__image{aspect-ratio:16/9}.home-hero h1{font-size:34px;margin:4px 0 6px}.home-hero .intro{font-size:17px}.engine{padding:14px}.engine .g3{grid-template-columns:1fr 1fr}.engine .g3 label:first-child{grid-column:1 / -1}.engine .cta{width:100%}.moods{margin-top:10px}.moods .chip{padding:7px 12px}header.site.masthead .wrap{padding:16px var(--gutter) 10px;gap:10px}header.site.masthead nav a{margin:0 8px;font-size:15px}.park-hero{grid-template-columns:1fr;gap:20px;padding:16px 0 24px}.park-hero__image{aspect-ratio:16/10}.park-hero__title{font-size:36px}.park-hero__score{font-size:32px}.heat{grid-template-columns:70px repeat(12,1fr);font-size:10px}.heat .c{height:20px;font-size:9px}.hero{padding:24px 0 10px}}
"""
HEAD = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title><meta name="description" content="{desc}"><meta name="google-site-verification" content="AvQ6W6nyFdJJZsQFfB3b9cvjxQdUViKacZWGEDTQn34"><meta name="google-site-verification" content="xtQZgPPXbPG9JVcuIfae9PohkSRRHZ87xTSphTF0L-s"><meta name="msvalidate.01" content="EBF782128B12EFFE58189582CC5DFF15"><link rel="canonical" href="{url}">
<meta property="og:title" content="{title}"><meta property="og:description" content="{desc}"><meta property="og:type" content="article"><meta property="og:url" content="{url}">{og_image}
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'><rect width='24' height='24' rx='5' fill='%23F2EFE5'/><g fill='none' stroke='%23263C36' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'><path d='M12 2.5 6.5 10h3L4.5 17h15l-5-7h3z'/><path d='M12 17v4.5M9.5 21.5h5'/></g></svg>">
<link href="https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght@0,9..144,500;0,9..144,600;0,9..144,700;1,9..144,400;1,9..144,500&family=Source+Sans+3:wght@400;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/assets/brand.css"><style>{css}</style><script>window.WPW_ADSENSE_CLIENT="{adsense}";</script>{ads_head}<script src="/assets/consent.js" defer></script><script src="/assets/wpw.js" defer></script>{extra}</head><body{bodyattr}>
{masthead}
"""
FOOT = """<footer class="site"><div class="wrap"><a href="/{mapslug}/map/">Map &amp; planner</a><a href="/{slug}/">{footlabel}</a><a href="/{slug}/lists/">Lists &amp; guides</a><a href="/">All states</a><a href="/about/">About &amp; data sources</a><a href="/accessible/">Accessibility</a><a href="/phenomena/">Phenomena</a><a href="/partners/">For businesses</a><a href="/privacy/">Privacy</a><a href="/terms/">Terms</a><div style="margin-top:8px">Park details come from official state park sources and Wikipedia and are rechecked periodically; fees, hours and closures change — confirm on the official page before you go. Last data refresh: """ + TODAY + """. Questions or corrections: hello@whichparkwhen.com</div></div></footer></body></html>"""

urls = []
def page(path, title, desc, body, extra="", st=None, og_image="", index=True, park_id=""):
    url = DOMAIN + path
    os.makedirs(os.path.join(SITE, path.strip("/")), exist_ok=True)
    slug = st["slug"] if st else "florida"; name = st["name"] if st else "Florida"
    navlabel = "National parks" if slug == "national-parks" else f"{name} parks"; navhref = f"/{slug}/"
    if path in ("/", "/about/", "/privacy/", "/terms/", "/partners/"): navlabel, navhref = "About", "/about/"
    if path == "/":
        masthead = '<header class="site masthead"><div class="wrap"><a class="brand-lockup" href="/"><span class="brand-wordmark">Which Park <em>When.</em></span><span class="brand-descriptor">The American Park Almanac</span></a><nav><a href="#explore">Explore</a><a href="/florida/map/">Map</a><a href="/florida/lists/">Lists</a><a href="#states">All states</a></nav></div></header>'
    else:
        masthead = f'<header class="site"><div class="wrap"><a class="brand-lockup brand-lockup--compact" href="/"><span class="brand-wordmark">Which Park <em>When.</em></span><span class="brand-descriptor">The American Park Almanac</span></a><nav><a href="/{slug}/map/">Map</a><a href="{navhref}">{navlabel}</a><a href="/{slug}/lists/">Lists</a><a href="/">All states</a>{"" if navlabel == "About" else "<a href=/about/>About</a>"}</nav></div></header>'
    footlabel = "All national park sites" if slug == "national-parks" else f"All {name} state parks"
    ogi = f'<meta property="og:image" content="{esc(og_image)}">' if og_image else ""
    with open(os.path.join(SITE, path.strip("/"), "index.html"), "w") as f:
        f.write(HEAD.format(title=esc(title), desc=esc(desc), url=url, css=CSS, extra=extra, adsense=ADSENSE_CLIENT, ads_head=ADS_HEAD, slug=slug, state=name, mapslug=slug, og_image=ogi, navlabel=navlabel, navhref=navhref, masthead=masthead, bodyattr=(f' data-park="{esc(park_id)}"' if park_id else ""))
                + body + FOOT.format(slug=slug, state=name, mapslug=slug, footlabel=footlabel))
    if index: urls.append(url)
    return url

# ---------------- park page content ----------------

def spans(idx):
    """Month indices -> 'Nov–Mar, June' style text with year wrap."""
    if not idx: return ""
    idx = sorted(set(idx))
    if len(idx) == 12: return "every month"
    runs = []; cur = [idx[0]]
    for i in idx[1:]:
        if i == cur[-1] + 1: cur.append(i)
        else: runs.append(cur); cur = [i]
    runs.append(cur)
    if len(runs) > 1 and runs[0][0] == 0 and runs[-1][-1] == 11: runs[-1].extend(runs.pop(0))  # wrap
    return ", ".join(f"{MONTH_FULL[r[0]]}–{MONTH_FULL[r[-1]]}" if len(r) > 1 else MONTH_FULL[r[0]] for r in runs)

def ldjson(obj): return f'<script type="application/ld+json">{json.dumps(obj, ensure_ascii=False)}</script>'
def crumbs(items):
    return ldjson({"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":i+1,"name":n,"item":DOMAIN+u} for i,(n,u) in enumerate(items)]})

def when_text(p):
    o = p["months"]["overall"]; best = sorted(range(12), key=lambda i: -o[i]); worst = sorted(range(12), key=lambda i: o[i])
    top = [MONTH_FULL[i] for i in sorted(best[:3])]; low = [MONTH_FULL[i] for i in sorted(worst[:2])]
    c, b, cr, a = p["months"]["comfort"], p["months"]["bugs"], p["months"]["crowds"], p["months"]["activity"]
    s = [f"The best time to visit {p['name']} is {', '.join(top[:-1])} and {top[-1]}." if len(top) > 1 else f"The best time to visit {p['name']} is {top[0]}."]
    hot = [i for i in range(12) if c[i] <= 1]
    buggy = [i for i in range(12) if b[i] <= 1]
    crowded = [i for i in range(12) if cr[i] <= 2]
    peak = [i for i in range(12) if a[i] >= 5]
    cold_zone = p.get("zone") in ("humid_continental","semi_arid_plains","mountain_west","marine_west","alaska")
    if hot:
        word = "Cold, snow and short days" if cold_zone else "Heat and humidity"
        s.append(f"{word} make {spans(hot)} the most demanding stretch" + ("." if not buggy else f", and biting insects peak in {spans(buggy)} — bring repellent."))
    elif buggy:
        s.append(f"Biting insects peak in {spans(buggy)}; bring repellent.")
    if crowded: s.append(f"Expect the biggest crowds in {spans(crowded)}; go midweek or arrive at opening.")
    if peak and len(peak) <= 6:
        s.append(f"If you're coming specifically for what this park does best, {spans(peak)} is when it shines.")
    s.append(f"{low[0]} and {low[1]} are the quietest months here" + (" — start early, carry water and plan around the midday heat." if (hot and not cold_zone) else " — shorter days and weather call for layers and a flexible plan." if hot else " — a fine time if you want the place to yourself."))
    return " ".join(s)

def heat_html(p):
    rows = [("Overall","overall"),("Comfort","comfort"),("Few bugs","bugs"),("Few crowds","crowds"),("Activity fit","activity")]
    h = '<div class="heat"><div></div>' + "".join(f'<div class="m">{m}</div>' for m in MONTHS)
    for l, k in rows:
        h += f'<div class="lbl">{l}</div>'
        for v in p["months"][k]:
            txt = f"{v:.1f}" if k == "overall" else str(v)
            h += f'<div class="c" data-score-band="{band(v)}">{txt}</div>'
    return h + "</div>"

def park_card(st, q, dist=None, month=None, reason=None):
    extra = f" · {dist:.0f} mi" if dist is not None else ""
    c = st["content"].get(q["id"])
    hook = f'<span class="hook">{esc(c["headline"])}</span>' if c else ""
    sc = q["months"]["overall"][month] if month is not None else sum(q["months"]["overall"])/12
    chip = f'<span class="score-chip" data-score-band="{band(sc)}" title="{MONTH_FULL[month] + " score" if month is not None else "Average month score"}">{(MONTHS[month] + " ") if month is not None else ""}{sc:.1f}</span>'
    fee = "Free" if q["fee_num"] == 0 else (f"${q['fee_num']:g}" if q["fee_num"] is not None else "")
    img = q.get("image") or ""
    media = f'<div class="media"><img src="{esc(img)}" alt="" loading="lazy"></div>' if img else ""
    return (f'<a class="pk{"" if img else " noimg"}" href="/{st["slug"]}/{q["slug"]}/">{media}{chip}<div class="body"><span class="eyebrow">{esc(q["region"])}{(" · " + esc(q["county"]) + " County") if q.get("county") else ""}</span><b class="name">{esc(q["name"])}</b>{hook}'
            f'<div class="strip" aria-label="Month scores">{"".join(f"<i style=\"background:{ramp(v)};height:{round(12*max(0.2,(v-1)/4))}px\" title=\"{MONTHS[i]} {v:.1f}\"></i>" for i, v in enumerate(q["months"]["overall"]))}</div>'
            f'{f"<p class=reason>{esc(reason)}</p>" if reason else ""}<small>Best {", ".join(q["best_months"])}{extra}{" · "+fee if fee else ""}</small></div></a>')

def fmt_n(n):
    return f"{n/1e6:.1f}M" if n >= 1e6 else (f"{round(n/1000)}k" if n >= 10000 else f"{n:,}")

def visits_box(p):
    v = p.get("visits")
    if not v: return ""
    mo = v["monthly"]; peak = max(mo)
    bars = "".join(f'<div class="vb"><i style="height:{max(3, round(64*m/peak))}px" data-score-band="{5 - (1 if m/peak>=0.85 else 2 if m/peak>=0.6 else 3 if m/peak>=0.4 else 4 if m/peak>=0.2 else 5) + 1}"></i><b>{MONTHS[i][0]}</b><small>{fmt_n(m)}</small></div>' for i, m in enumerate(mo))
    return (f'<section class="card visits"><h2>Crowds, month by month</h2><p>About <b>{fmt_n(v["annual"])}</b> recreation visits a year. Busiest in <b>{MONTH_FULL[v["peak"]]}</b> ({fmt_n(peak)}); quietest in <b>{MONTH_FULL[v["quiet"]]}</b> ({fmt_n(mo[v["quiet"]])}, {round(100*mo[v["quiet"]]/peak)}% of the peak).</p>'
            f'<div class="vbars" role="img" aria-label="Monthly visits: {", ".join(f"{MONTHS[i]} {fmt_n(m)}" for i, m in enumerate(mo))}">{bars}</div>'
            f'<p class="note">Source: {esc(v["source"])}. Counts are the park\'s own recreation-visit tallies, averaged across the three years.</p></section>')

def access_box(st, p):
    a = p.get("accessibility") or {}
    feats = a.get("features") or []; note = a.get("note") or ""; url = a.get("url") or ""
    if not feats and not note and not url:
        return ('<div class="card"><h2>Accessibility</h2><p class="note">This park\'s official page doesn\'t describe wheelchair or ADA access. Call the park before you go; most state park systems will tell you which trails, restrooms and campsites are accessible.'
                + (f' <a href="{esc(p["url"])}" rel="noopener">Official page ↗</a>' if p.get("url") else "") + '</p></div>')
    items = "".join(f"<li>{esc(x[0].upper() + x[1:])}</li>" for x in feats)
    return (f'<div class="card"><h2>Accessibility</h2>' + (f'<ul class="plain">{items}</ul>' if items else "")
            + (f'<p>In the park\'s own words: <em>{esc(note)}</em></p>' if note else "")
            + (f'<p><a class="cta alt" href="{esc(url)}" rel="noopener">Official accessibility page ↗</a></p>' if url else "")
            + '<p class="note">Taken from the park\'s official page and refreshed with the data. Facilities change — confirm with the park, and tell us at hello@whichparkwhen.com if this is wrong or out of date.</p></div>')

def partner_box(st, p):
    allp = PARTNERS_BY_PARK.get(p["id"], [])
    paid = sorted([x for x in allp if x.get("tier") in ("local", "featured", "founding")], key=lambda x: (x.get("tier") != "featured", x["name"]))[:3]
    free = sorted([x for x in allp if x.get("tier") == "free"], key=lambda x: x["name"])[:6]
    apply = f'/partners/?park={html.escape(p["name"])}&state={st["abbr"]}'
    badge = f'/partners/badge/?state={st["slug"]}&park={p["slug"]}'
    foot = f'<p class="note"><a href="{apply}">List your business here →</a> · <a href="{badge}">Get the "best time to visit" badge for your site</a></p>'
    if not paid and not free:
        return (f'<div class="card partner"><h2>Near {esc(p["name"])}</h2><p class="note">No local partner yet. Run an outfitter, campground, cabin, restaurant or guide service near this park? '
                f'<a href="{apply}">Get listed here — your first park is free →</a></p></div>')
    rows = "".join(f'<div class="pt{" feat" if x.get("tier")=="featured" else ""}"><b>{esc(x["name"])}</b> <span class="note">{esc(x.get("kind",""))}</span><p>{esc(x.get("blurb",""))}</p>'
                   f'<p class="note">{f"<a href=\"{esc(x["url"])}\" rel=\"sponsored noopener\" target=\"_blank\" data-partner=\"{esc(x["id"])}\">Website ↗</a>" if x.get("url") else ""}'
                   f'{" · " + esc(x["phone"]) if x.get("phone") else ""}</p></div>' for x in paid)
    frows = ("".join(f'<li><b>{f"<a href=\"{esc(x["url"])}\" rel=\"nofollow noopener\" target=\"_blank\" data-partner=\"{esc(x["id"])}\">{esc(x["name"])}</a>" if x.get("url") else esc(x["name"])}</b> <span class="note">{esc(x.get("kind",""))}{" · " + esc(x["town"]) if x.get("town") else ""}{" · " + esc(x["phone"]) if x.get("phone") else ""}</span></li>' for x in free))
    free_html = f'<ul class="pt-free">{frows}</ul>' if free else ""
    label = ' <span class="sponsored-label">Sponsored</span>' if paid else ""
    return f'<div class="card partner"><h2>Local businesses near {esc(p["name"])}{label}</h2>{rows}{free_html}{foot}</div>'

def acres_txt(p): return f"{int(round(p['acres'])):,} acres" if p.get("acres") else ""

# ---- embeddable "best time to visit" badge (SVG) ----
def badge_svg(st, p):
    o = p["months"]["overall"]; top = sorted(range(12), key=lambda i: -o[i])[:3]; best = max(o)
    months = ", ".join(MONTHS[i] for i in sorted(top))
    name = p["name"] if len(p["name"]) <= 34 else p["name"][:32].rstrip() + "…"
    stars = f"{best:.1f}"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="300" height="88" viewBox="0 0 300 88" role="img" aria-label="{html.escape(p["name"])}: best in {months}. Which Park When.">'
            f'<rect width="300" height="88" rx="10" fill="#F2EFE5" stroke="#263C36" stroke-width="2"/>'
            f'<text x="16" y="24" font-family="Georgia,serif" font-size="11" letter-spacing="1.5" fill="#B85C39">BEST TIME TO VISIT</text>'
            f'<text x="16" y="46" font-family="Georgia,serif" font-size="16" font-weight="700" fill="#263C36">{html.escape(name)}</text>'
            f'<text x="16" y="66" font-family="Helvetica,Arial,sans-serif" font-size="13" fill="#263C36">{html.escape(months)} · {stars}/5</text>'
            f'<text x="284" y="80" text-anchor="end" font-family="Helvetica,Arial,sans-serif" font-size="9" letter-spacing="1" fill="#788D98">WHICHPARKWHEN.COM</text></svg>')

# ---- contextual links on park pages: guides a park appears in, its comparisons, phenomena, other nearby sites ----
def is_thin(st, p): return st["abbr"] != "FL" and not p.get("intro") and len(p["tags"]) < 4 and not st["content"].get(p["id"])
def related_links(st, parks, cols, pairs):
    slug = st["slug"]; out = {}
    member = {}
    for col in cols:
        if len(col["parks"]) < 4: continue          # noindexed small lists are not link targets
        for i, q in enumerate(col["parks"]): member.setdefault(q["id"], []).append((col, i))
    cmp = {}
    for a, b, sig, d in pairs:
        path = f"/{slug}/compare/{a['slug']}-vs-{b['slug']}/"
        cmp.setdefault(a["id"], []).append((path, f"{a['name']} vs {b['name']}"))
        cmp.setdefault(b["id"], []).append((path, f"{a['name']} vs {b['name']}"))
    others_pool = [q for q in parks if not q["counts"] and not is_thin(st, q)]
    for p in parks:
        ms = member.get(p["id"], [])
        pick = []
        def take(kind, k, key=lambda x: x[1]):
            pick.extend(sorted([m for m in ms if m[0]["kind"] == kind], key=key)[:k])
        take("feature", 4)
        take("month", 2)
        take("visits", 2)
        take("region", 1)
        take("city", 2, key=lambda m: m[0].get("dists", {}).get(p["id"], 999))
        lines = []
        if pick: lines.append("<b>Lists:</b> " + " · ".join(f'<a href="/{slug}/lists/{c["slug"]}/">{esc(c["h1"])}</a>' for c, i in pick))
        if cmp.get(p["id"]): lines.append("<b>Compare:</b> " + " · ".join(f'<a href="{u}">{esc(t)}</a>' for u, t in cmp[p["id"]]))
        ph = [(ps, h1) for ps, tag, h1, intro, months in PHENOMENA if ps in PHEN_LIVE and tag in p["tags"] and p["counts"]]
        if ph: lines.append("<b>Across the country:</b> " + " · ".join(f'<a href="/phenomena/{ps}/">{esc(h1)}</a>' for ps, h1 in ph))
        guides = f'<div class="card"><h2>More on {esc(p["name"])}</h2>' + "".join(f"<p>{l}</p>" for l in lines) + "</div>" if lines else ""
        near_o = sorted([(hav(p["lat"], p["lon"], q["lat"], q["lon"]), q) for q in others_pool if q is not p], key=lambda x: x[0])
        near_o = [(d, q) for d, q in near_o if d <= 120][:5]
        others = ('<p class="note" style="margin-top:12px">Also nearby: ' + " · ".join(f'<a href="/{slug}/{q["slug"]}/">{esc(q["name"])}</a> ({d:.0f} mi)' for d, q in near_o) + "</p>") if near_o else ""
        out[p["id"]] = {"guides": guides, "others": others}
    return out

def other_sites(st, parks):
    """Hub section linking every indexable page that is not one of the headline parks (NPS monuments, historic sites, trails...)."""
    slug = st["slug"]; oth = [q for q in parks if not q["counts"] and not is_thin(st, q)]
    if not oth: return ""
    groups = {}
    for q in oth: groups.setdefault(q.get("designation") or q["region"], []).append(q)
    big = {k: v for k, v in groups.items() if len(v) >= 3}
    rest = [q for k, v in groups.items() if len(v) < 3 for q in v]
    if rest: big["Other sites"] = rest
    def label(k):
        if k == "Other sites": return k
        fixed = {"National Park": "Memorials, parks and other units", "Park": "Parks", "National Monument & Preserve": "National Monuments & Preserves",
                 "Part of Colonial National Historical Park": "Part of Colonial National Historical Park"}
        if k in fixed: return fixed[k]
        return k + ("es" if k.endswith(("s","sh","ch")) else "s") if st["abbr"] == "NP" else k
    head = f"All {len(oth)} other National Park Service sites" if st["abbr"] == "NP" else f"Other {esc(st['agency'])} sites"
    note = "National monuments, historic sites, battlefields, seashores, trails and recreation areas. Each has its own page with hours, fees and when to go." if st["abbr"] == "NP" else "Trails, preserves and other managed sites with their own pages."
    secs = "".join(f'<h3 style="font-size:16px;margin-top:14px">{esc(label(k))} <span class="note">({len(v)})</span></h3><p>{" · ".join(f"<a href=/{slug}/{q["slug"]}/>{esc(q["name"])}</a>" for q in sorted(v, key=lambda q: q["name"]))}</p>' for k, v in sorted(big.items(), key=lambda kv: (kv[0] == "Other sites", -len(kv[1]))))
    return f'<div class="card" style="margin-top:28px"><h2>{head}</h2><p class="note">{note}</p>{secs}</div>'

def build_state(st):
    parks = st["parks"]; S = st["name"]; slug = st["slug"]; CONTENT = st["content"]
    N = st.get("noun","state parks"); N1 = st.get("noun1","state park"); NT = N.title(); NT1 = N1.title()
    slugs = set()
    for p in parks:
        s = slugify(p["name"], legacy=(st["abbr"] == "FL"))
        while s in slugs: s += "-2"
        slugs.add(s); p["slug"] = s
    live = [p for p in parks if p["counts"]]
    MW = st["month_why"]
    COLS = build_collections(parks, MONTH_FULL, MW, st)
    PAIRS = pairs_for(parks, CONTENT)
    # home-page search index: states, every indexable park, and activity/region lists
    SN = "National parks" if st["abbr"] == "NP" else S
    SEARCH.append([SN if st["abbr"] == "NP" else S, ("All National Park Service sites" if st["abbr"] == "NP" else f"All {len(live)} state parks"), f"/{slug}/", "s"])
    for p in parks:
        if is_thin(st, p): continue
        SEARCH.append([p["name"], (p.get("designation") or "National Park Service") + (" · " + p["region"] if p.get("region") else "") if st["abbr"] == "NP" else f"{S} · {p['region']}", f"/{slug}/{p['slug']}/", "p", " ".join(p["tags"][:12])])
    for c in COLS:
        if c["kind"] in ("feature", "region", "visits", "city", "combo") and len(c["parks"]) >= 4:
            SEARCH.append([c["h1"], f"{len(c['parks'])} parks", f"/{slug}/lists/{c['slug']}/", "l"])
    related = related_links(st, parks, COLS, PAIRS)
    # ---- park pages ----
    for p in parks:
        near = sorted([(hav(p["lat"], p["lon"], q["lat"], q["lon"]), q) for q in parks if q is not p and q["counts"]], key=lambda x: x[0])[:6]
        c = CONTENT.get(p["id"])
        title = f"{p['name']}: Best Time to Visit, Fees, Camping & What to Do"
        where = f"{p['county']} County, {p['region']}" if p.get("county") else p["region"]
        desc = (c and c.get("meta_description")) or f"When to visit {p['name']} ({where}, {S}): best months are {', '.join(p['best_months'])}. Fees, hours, camping, amenities and drive times."
        ld = {"@context":"https://schema.org","@type":"TouristAttraction","name":p["name"],"description":(c["headline"] if c else p.get("tagline")) or desc,
              "address":{"@type":"PostalAddress","streetAddress":p.get("address",""),"addressRegion":st["abbr"],"addressCountry":"US"},
              "geo":{"@type":"GeoCoordinates","latitude":p["lat"],"longitude":p["lon"]},"url":DOMAIN+f"/{slug}/{p['slug']}/",
              "sameAs":[u for u in (p.get("url"), p.get("wikipedia")) if u], "isAccessibleForFree": p["fee_num"] == 0, "touristType": p["tags"][:6]}
        if p.get("image"): ld["image"] = p["image"]
        intro_html = ("".join(f"<p>{esc(par)}</p>" for par in c["summary"].split(chr(10)+chr(10))) if c
                      else (f"<p>{esc(p['intro'])}</p>" + ('<p class="note">Description adapted from <a href="'+esc(p.get("wikipedia",""))+'" rel="noopener">Wikipedia</a> (CC BY-SA).</p>' if p.get("intro_src") == "wikipedia" and p.get("wikipedia") else "")) if p.get("intro")
                      else f"<p>{esc(p['name'])} is a {S} {N1} in the {esc(p['region'])}. The official page below has the current description, hours and fees; our month scores are based on its climate zone ({esc(p.get('zone_label',''))}) and what the park offers.</p>")
        ref = p.get("ref_drive")
        drive_fact = (f"<div><b>Drive from {esc(ref['from'])}</b>{hm(ref['min'])} · {ref['miles']} mi <span class=note>(our test home base — set your own on the <a href=\"/{slug}/map/#{p['slug']}\">map</a>)</span></div>" if ref and ref.get("min") is not None
                      else (f"<div><b>Distance from {esc(st['default_home']['name'].split(',')[0])}</b>about {p['drive_miles']} road miles <span class=note>(set your own home base on the <a href=\"/{slug}/map/#{p['slug']}\">map</a>)</span></div>" if p.get("drive_miles") else ""))
        hero_img = f'<img class="heroimg" src="{esc(p["image"])}" alt="{esc(p["name"])}" loading="lazy">' if p.get("image") else ""
        body = f"""
<div class="wrap">
<section class="park-hero{'' if p.get('image') else ' noimg'}">{f'<div><div class="park-hero__image"><img fetchpriority="high" src="{esc(p["image"])}" alt="{esc(p["name"])}"></div>{f"<div class=credit>Photo: {esc(p.get('image_credit') or ('Wikimedia Commons' if p.get('intro_src')=='wikipedia' else ''))}</div>" if (p.get('image_credit') or p.get('intro_src')=='wikipedia') else ""}</div>' if p.get('image') else ''}
<div><div class="eyebrow"><a href="/{slug}/" style="color:inherit;text-decoration:none">{"National park sites" if st["abbr"]=="NP" else S + " " + N}</a> · {esc(p['region'])}{(' · ' + esc(p['county']) + ' County') if p.get('county') else ''}</div>
<h1 class="park-hero__title">{esc(p['name'])}</h1><div class="park-hero__summary" style="font-family:var(--font-display);font-style:italic;font-size:20px">{esc(c['headline'] if c else p.get('tagline',''))}</div>
<div style="display:flex;gap:18px;align-items:baseline;margin-top:16px"><div><div class="park-hero__score" data-score-band="{band(max(p['months']['overall']))}">{max(p['months']['overall']):.1f}</div><div class="eyebrow">Best month · {MONTH_FULL[p['months']['overall'].index(max(p['months']['overall']))]}</div></div><div class="park-hero__summary">Best months {', '.join(p['best_months'])}{' · ' + acres_txt(p) if acres_txt(p) else ''}<br>{esc(p['fees'].split('.')[0]) if p['fees'] else 'Fee not listed'}</div></div>
<div class="actions"><a class="cta" href="/{slug}/map/#{p['slug']}">See it on the map &amp; get your drive time →</a>{f'<a class="cta alt" href="{esc(p["url"])}" rel="noopener">Official page ↗</a>' if p.get('url') else ''}</div></div></section>

{f'<div class="alert"><b>Know before you go:</b> {esc(p["alert"])}…</div>' if p.get('alert') else ''}

<div class="card"><h2>When to visit {esc(p['name'])}</h2>
<p>{esc(when_text(p))}</p>
{heat_html(p)}
<p class="note">Scores run 1 (off-season) to 5 (ideal). Overall blends comfort 35%, bugs 25%, activity fit 25% and crowds 15%. They're rules of thumb built from the climate zone ({esc(p.get('zone_label','Florida'))}) and what the park offers — not a forecast.</p>
{('<ul class="plain">' + ''.join(f'<li>{esc(n)}</li>' for n in p['season_notes']) + '</ul>') if p.get('season_notes') else ''}
</div>
<div class="ad">ad</div>
{partner_box(st, p)}
<div class="card"><h2>About the park</h2>{intro_html}
{('<h3 style="font-size:16px;margin-top:10px">Why go</h3><ul class="plain">' + ''.join(f'<li>{esc(b)}</li>' for b in c['why_go']) + '</ul>') if c and c.get('why_go') else ''}
{('<h3 style="font-size:16px;margin-top:10px">Good to know</h3><ul class="plain">' + ''.join(f'<li>{esc(b)}</li>' for b in c['good_to_know']) + '</ul>') if c and c.get('good_to_know') else ''}
<div class="facts">
<div><b>Hours</b>{('<b style="color:var(--clay)">' + esc(p['schedule']['label']) + '.</b> ') if p.get('schedule') and p['schedule'].get('label') else ''}{esc(p.get('hours')) or '—'}</div><div><b>Fees</b>{esc(p.get('fees')) or '—'}{' <span class="note">(statewide rate; confirm at the gate)</span>' if p.get('fee_source') == 'state' else ''}</div>{f"<div><b>Address</b>{esc(p['address'])}</div>" if p.get('address') else ''}
<div><b>Access</b>{esc(p.get('access')) or '—'}</div><div><b>Region</b>{esc(p['region'])}{' · ' + esc(p['county']) + ' County' if p.get('county') else ''}</div>{f"<div><b>Size</b>{acres_txt(p)}</div>" if acres_txt(p) else ''}
{drive_fact}{f"<div><b>Established</b>{esc(p['inception'])}</div>" if p.get('inception') else ''}
</div></div>

<div class="card"><h2>What you can do here</h2>
<h3 style="font-size:16px">Experiences</h3><div class="tags">{''.join(f'<span class="tag">{esc(t)}</span>' for t in p['experiences']) or '<span class="note">Not listed by the park</span>'}</div>
<h3 style="font-size:16px;margin-top:14px">Amenities</h3><div class="tags">{''.join(f'<span class="tag">{esc(t)}</span>' for t in p['amenities']) or '<span class="note">Not listed by the park</span>'}</div>
{f'<p class="note" style="margin-top:10px">Camping available — reserve through the official {esc(st["agency"])} reservation system; peak-season sites can book months ahead.</p>' if 'camping' in p['tags'] else ''}
</div>

{visits_box(p)}{access_box(st, p)}
<div class="card"><h2>Nearby {esc(N)}</h2><div class="grid">{''.join(park_card(st, q, d) for d, q in near)}</div>{related[p["id"]]["others"]}</div>
{related[p["id"]]["guides"]}
</div>"""
        thin = is_thin(st, p)
        faq = ldjson({"@context":"https://schema.org","@type":"FAQPage","mainEntity":[
            {"@type":"Question","name":f"When is the best time to visit {p['name']}?","acceptedAnswer":{"@type":"Answer","text":when_text(p)}},
            {"@type":"Question","name":f"How much does it cost to enter {p['name']}?","acceptedAnswer":{"@type":"Answer","text":(p.get('fees') or 'The park has not published an entrance fee; check the official page.')[:300]}},
            {"@type":"Question","name":f"What can you do at {p['name']}?","acceptedAnswer":{"@type":"Answer","text":(", ".join(p['experiences'] + p['amenities']) or "See the official page for current facilities.")[:300]}}]})
        bc = crumbs([("Which Park When","/"),(S if st["abbr"] != "NP" else "National parks", f"/{slug}/"),(p["name"], f"/{slug}/{p['slug']}/")])
        os.makedirs(os.path.join(SITE, "badge", slug), exist_ok=True)
        open(os.path.join(SITE, "badge", slug, p["slug"] + ".svg"), "w").write(badge_svg(st, p))
        page(f"/{slug}/{p['slug']}/", title, desc, body, extra=f'<script type="application/ld+json">{json.dumps(ld)}</script>' + faq + bc + ('<meta name="robots" content="noindex,follow">' if thin else ''), st=st, og_image=p.get("image",""), index=not thin, park_id=p["id"])

    # ---- state index ----
    regions = {}
    for p in live: regions.setdefault(p["region"], []).append(p)
    order = st["region_order"] or sorted(regions, key=lambda r: -len(regions[r]))
    n = len(live)
    m_now_ = datetime.date.today().month - 1
    photo = sorted([p for p in live if p.get("image")], key=lambda p: -p["months"]["overall"][m_now_])
    hp = photo[0] if photo else None
    body = f"""<div class="wrap"><section class="park-hero{'' if hp else ' noimg'}">{f'<div><div class="park-hero__image"><img fetchpriority="high" src="{esc(hp["image"])}" alt="{esc(hp["name"])}"></div><div class="credit">{esc(hp["name"])} · best this month ({MONTH_FULL[m_now_]} {hp["months"]["overall"][m_now_]:.1f}){" · Photo: " + esc(hp.get("image_credit","")) if hp.get("image_credit") else ""}</div></div>' if hp else ''}
<div><div class="eyebrow" style="color:var(--clay)">The American Park Almanac · {S}</div><h1 class="park-hero__title">{f"All {n} {S} {NT}" if st["abbr"] != "NP" else f"All {len(parks)} National Park Service sites"}</h1>
<div class="park-hero__summary" style="font-family:var(--font-display);font-style:italic;font-size:19px">Every park, scored month by month for comfort, bugs, crowds and what it's best at — and when to visit each.</div>
<div class="actions"><a class="cta" href="/{slug}/map/">Open the interactive map →</a><a class="cta alt" href="/{slug}/lists/">Lists: by month, activity &amp; city →</a></div></div></section>
<div class="card"><h2>{S}, month by month</h2><ul class="plain">{''.join(f'<li><b>{MONTH_FULL[i]}:</b> {esc(MW[i])}</li>' for i in range(12))}</ul></div>
{''.join(f'<h2 style="margin-top:28px">{esc(r)} <span class="note">({len(regions[r])} parks)</span></h2><div class="grid">{"".join(park_card(st, q) for q in sorted(regions[r], key=lambda q: q["name"]))}</div>' for r in order if r in regions)}
{other_sites(st, parks)}
</div>"""
    page(f"/{slug}/", f"All {n} {S} {NT}: Best Time to Visit Each One", f"Every {S} {N1} with the best months to go, scored for weather, bugs, crowds and activities. Camping, trails, water, historic sites and more.", body, st=st, extra=crumbs([("Which Park When","/"),(S if st["abbr"] != "NP" else "National parks", f"/{slug}/")]))

    # ---- collections ----
    for col in COLS:
        if col["mode"] == "dist": cards = "".join(park_card(st, q, col["dists"][q["id"]], reason=park_reason(col, q, st)) for q in col["parks"])
        elif col["mode"] == "month": cards = "".join(park_card(st, q, month=col["month"], reason=park_reason(col, q, st)) for q in col["parks"])
        else: cards = "".join(park_card(st, q, reason=park_reason(col, q, st)) for q in col["parks"])
        col_intro = list_intro(col, st, live)
        extra = ""
        if col["kind"] == "month":
            extra = f'<div class="card"><h2>Quietest in {MONTH_FULL[col["month"]]}</h2><p class="note">Parks in their off-season this month: fewer people, lower scores, and the ones to pick if solitude is the point.</p><div class="grid">{"".join(park_card(st, q, month=col["month"]) for q in col["worst"])}</div></div>'
            extra += f'<div class="card"><h2>Other months</h2><p>{" · ".join(f"<a href=/{slug}/lists/best-in-{MONTH_FULL[i].lower()}/>{MONTH_FULL[i]}</a>" for i in range(12) if i != col["month"])}</p></div>'
            lc = next((c2 for c2 in COLS if c2["kind"] == "visits" and c2.get("month") == col["month"]), None)
            if lc: extra += f'<div class="card"><p>Rather avoid the crowds? <a href="/{slug}/lists/{lc["slug"]}/">{esc(lc["h1"])} →</a></p></div>'
        if col["kind"] == "visits":
            vm = [c2 for c2 in COLS if c2["kind"] == "visits" and c2.get("month") is not None and c2 is not col]
            mv = next((c2 for c2 in COLS if c2["kind"] == "visits" and c2.get("month") is None and c2 is not col), None)
            links = [f'<a href="/{slug}/lists/{c2["slug"]}/">{MONTH_FULL[c2["month"]]}</a>' for c2 in vm]
            extra += '<div class="card"><h2>Least crowded, other months</h2><p>' + " · ".join(links) + "</p>"
            if col.get("month") is not None: extra += f'<p>Best overall in {MONTH_FULL[col["month"]]}: <a href="/{slug}/lists/best-in-{MONTH_FULL[col["month"]].lower()}/">{esc("The best " + N + " in " + MONTH_FULL[col["month"]])} →</a></p>'
            if mv: extra += f'<p><a href="/{slug}/lists/{mv["slug"]}/">{esc(mv["h1"])} →</a></p>'
            extra += "</div>"
        if col["kind"] in ("city","combo","hours"):
            extra += f'<div class="card"><p><a class="cta" href="/{slug}/map/?home={html.escape(col["city"])},+{st["abbr"]}{"&tier=" + {1:"day",2:"long",3:"weekend"}[col["hours"]] if col["kind"]=="hours" else ""}">Open the map with {esc(col["city"])} as home for real drive times →</a></p></div>'
            if col["kind"] == "city":
                combos = [c2 for c2 in COLS if c2["kind"] == "combo" and c2.get("city") == col["city"]]
                if combos: extra += f'<div class="card"><h2>Near {esc(col["city"])}, by what you want to do</h2><p>{" · ".join(f"<a href=/{slug}/lists/{c2["slug"]}/>{esc(c2["h1"])}</a>" for c2 in combos)}</p></div>'
        if col["kind"] == "feature":
            combos = [c2 for c2 in COLS if c2["kind"] == "combo" and c2.get("feature") == col["feature"]]
            if combos: extra += f'<div class="card"><h2>{esc(col["h1"])}, by city</h2><p>{" · ".join(f"<a href=/{slug}/lists/{c2["slug"]}/>{esc(c2["city"])}</a>" for c2 in combos)}</p></div>'
        body = f"""<div class="wrap"><section class="hero"><div class="eyebrow"><a href="/{slug}/lists/" style="color:inherit;text-decoration:none">Lists &amp; guides</a> · {S} · {len(col['parks'])} parks</div><h1>{esc(col['h1'])}</h1><p class="reading" style="font-size:17px;line-height:1.6;color:var(--text-secondary)">{esc(col_intro)}</p></section>
<div class="card"><div class="grid">{cards}</div></div>{extra}
<p class="note">Scores blend comfort, bugs, crowds and activity fit for each month (1 = off-season, 5 = ideal); see <a href="/about/">how they work</a>. Fees and closures change — confirm on the official page before you go.</p></div>"""
        small = len(col["parks"]) < 4
        il = ldjson({"@context":"https://schema.org","@type":"ItemList","name":col["h1"],"numberOfItems":len(col["parks"]),"itemListElement":[{"@type":"ListItem","position":i+1,"name":q["name"],"url":DOMAIN+f"/{slug}/{q['slug']}/"} for i,q in enumerate(col["parks"][:50])]})
        bc = crumbs([("Which Park When","/"),(S if st["abbr"] != "NP" else "National parks", f"/{slug}/"),("Lists", f"/{slug}/lists/"),(col["h1"], f"/{slug}/lists/{col['slug']}/")])
        page(f"/{slug}/lists/{col['slug']}/", col["title"], col["desc"], body, st=st, index=not small, extra=il + bc + ('<meta name="robots" content="noindex,follow">' if small else ""))
    cmp_links = [(f"/{slug}/compare/{a['slug']}-vs-{b['slug']}/", f"{a['name']} vs {b['name']}") for a, b, sg, d in pairs_for(parks, CONTENT)]
    def hub_group(kind, title, note=""):
        items = [c for c in COLS if c["kind"] == kind]
        if not items: return ""
        return f'<div class="card"><h2>{title}</h2>{f"<p class=note>{note}</p>" if note else ""}<p>{" · ".join(f"<a href=/{slug}/lists/{c["slug"]}/>{esc(c["h1"])}</a>" for c in items)}</p></div>'
    combos = [c for c in COLS if c["kind"]=="combo"]
    hub = f"""<div class="wrap"><section class="hero"><h1>{S} {N1} lists &amp; guides</h1><div class="tagline">Every list is built from the same data as the map, so it stays current.</div></section>
{hub_group("month","Best parks by month","Ranked by that month's score, with the quietest parks for the month.")}
{hub_group("feature","By what you want to do")}
{hub_group("city","Near a city","Within 75 miles; nearest first.")}
{hub_group("hours","By drive time from a city","Roughly one, two or three hours out.")}
{hub_group("region","By region")}
{hub_group("visits","By visitor numbers","From the National Park Service's own monthly visitor counts.")}
{f'<div class="card"><h2>Head-to-head</h2><p><a href="/{slug}/compare/">{len(cmp_links)} park comparisons →</a></p></div>' if cmp_links else ''}
{f'<div class="card"><h2>Near a city, by activity</h2><p>{" · ".join(f"<a href=/{slug}/lists/{c["slug"]}/>{esc(c["h1"])}</a>" for c in combos)}</p></div>' if combos else ''}
</div>"""
    cities_txt = ", ".join(c[1] for c in st["cities"][:5])
    page(f"/{slug}/lists/", f"{S} {NT1} Lists: best by month, by activity, and near every city", f"Ranked lists of {S} {N}: best in each month, parks with cabins, camping, swimming, trails, dog-friendly parks, and the parks nearest {cities_txt}.", hub, st=st)

    # ---- comparisons ----
    pairs = pairs_for(parks, CONTENT)
    cmp_links = []
    for a, b, sig, dist in pairs:
        path, title, desc, cbody = compare_page(st, a, b, sig, dist, CONTENT, band, ramp, park_card)
        bc = crumbs([("Which Park When","/"),(S, f"/{slug}/"),("Compare", f"/{slug}/lists/"),(f"{a['name']} vs {b['name']}", path)])
        page(path, title, desc, cbody, st=st, extra=bc, og_image=a.get("image",""))
        cmp_links.append((path, f"{a['name']} vs {b['name']}"))
    if cmp_links:
        hubc = f"""<div class="wrap"><section class="hero"><div class="eyebrow"><a href="/{slug}/lists/" style="color:inherit;text-decoration:none">Lists &amp; guides</a> · {S}</div><h1>{S} park comparisons</h1><p class="reading" style="color:var(--text-secondary)">Nearby pairs that offer the same thing — springs, beaches, waterfalls, camping — compared month by month so you can pick one.</p></section>
<div class="card"><p>{" · ".join(f"<a href={p}>{esc(t)}</a>" for p, t in cmp_links)}</p></div></div>"""
        page(f"/{slug}/compare/", f"{S} state park comparisons: {len(cmp_links)} head-to-head guides", f"Head-to-head comparisons of nearby {S} parks with the same draw: month scores, fees, size and which to choose when.", hubc, st=st)
    # ---- app ----
    app_fields = ["id","slug","name","county","region","lat","lon","address","url","acres","access","accessibility","tagline","hours","fees","fee_num","fee_source","alert","intro","experiences","amenities","tags","months","best_months","season_notes","counts","image","designation","schedule"]
    app_parks = []
    for p in parks:
        rec = {k: p.get(k) for k in app_fields}
        c = CONTENT.get(p["id"])
        if c: rec["tagline"] = c["headline"]; rec["intro"] = c["summary"]; rec["why_go"] = c.get("why_go", []); rec["good_to_know"] = c.get("good_to_know", [])
        app_parks.append(rec)
    outline = st["outline"]
    bb = bbox(outline) if outline else [[-125, 24], [-66, 49]]
    state_obj = {"slug": slug, "abbr": st["abbr"], "name": S, "total": n, "agency": st["agency"], "default_home": st["default_home"]}
    options = "".join(f'<option value="/{s["slug"]}/map/"{" selected" if s["slug"]==slug else ""}>{"Every " + s["name"] + " state park" if s["abbr"] != "NP" else "National parks (NPS)"}</option>' for s in ALL_STATES)
    app = (TPL.replace("{{TITLE}}", (f"Which Park When — every {S} state park, when to go, how far from you" if st["abbr"] != "NP" else "Which Park When — every National Park Service site, when to go, how far from you"))
              .replace("{{DESC}}", f"Interactive map of all {n} {S} {N} with the best month to visit each one, real drive times from your home, filters for camping, water, trails and more, and a checklist to track your visits.")
              .replace("{{STATE}}", json.dumps(state_obj)).replace("{{OUTLINE}}", json.dumps(outline, separators=(",",":")) if outline else "null")
              .replace("{{PARKS}}", json.dumps(app_parks, separators=(",",":")).replace("</script", "<\\/script"))
              .replace("{{MONTH_WHY}}", json.dumps(MW)).replace("{{ADSENSE}}", ADSENSE_CLIENT).replace("{{ADS_HEAD}}", ADS_HEAD).replace("{{DEFAULT_HOME}}", json.dumps(st["default_home"]))
              .replace("{{STATE_OPTIONS}}", options).replace("{{STATE_SLUG}}", slug).replace("{{STATE_NAME}}", S).replace("{{BBOX}}", json.dumps(bb)))
    os.makedirs(os.path.join(SITE, slug, "map"), exist_ok=True)
    open(os.path.join(SITE, slug, "map", "index.html"), "w").write(app)
    urls.append(DOMAIN + f"/{slug}/map/")
    json.dump(app_parks, open(os.path.join(SITE, "data", f"{st['abbr'].lower()}.json"), "w"), separators=(",",":"))
    return {"slug": slug, "abbr": st["abbr"], "name": S, "n": n, "units": len(parks), "parks": live, "month_why": MW, "cols": len(COLS), "st": st}

# ---------------- main ----------------
want = set(a.upper() for a in sys.argv[1:])
states = []
if not want or "FL" in want: states.append(load_fl())
for f in sorted(glob.glob(os.path.join(ROOT, "data", "states", "*.json"))):
    ab = os.path.basename(f)[:2].upper()
    if ab == "FL" or (want and ab not in want): continue
    states.append(load_state(f))
states.sort(key=lambda s: s["name"])
ALL_STATES = states
SEARCH = []
PHEN_LIVE = {ps for ps, tag, *_ in PHENOMENA if sum(1 for st_ in states for p in st_["parks"] if tag in p["tags"] and p.get("counts")) >= 4}
TPL = open(os.path.join(ROOT, "gen", "app_template.html")).read()
if os.path.exists(SITE): shutil.rmtree(SITE)
os.makedirs(os.path.join(SITE, "data"), exist_ok=True)
summaries = [build_state(st) for st in states]
total_parks = sum(s["n"] for s in summaries)

# ---------------- phenomena ----------------
phen = phenomenon_pages(summaries, band, park_card)
for path, title, desc, pbody in phen:
    _im = PHEN_IMAGES.get(PHEN_META[path]["slug"], {}).get("img", "")
    page(path, title, desc, pbody, st={"slug":"florida","name":"Florida"}, og_image=(DOMAIN + _im if _im.startswith("/") else _im), extra=crumbs([("Which Park When","/"),("Phenomena","/phenomena/"),(title.split(" (")[0], path)]))
phen_hub = f"""<style>{PHERO_CSS}</style><div class="wrap"><section class="hero"><div class="eyebrow" style="color:var(--clay)">Natural phenomena</div><h1>Where and when to see it</h1><p class="reading" style="color:var(--text-secondary)">Manatees, fall color, wildflowers, waterfalls, dark skies, hot springs: the parks across the country where each is worth the trip, ranked by their peak month.</p></section>
<div class="ptiles">{"".join(f'<a class="ptile" href="{p}"><img src="{esc(PHEN_IMAGES.get(PHEN_META[p]["slug"],{}).get("card",""))}" alt="{esc(PHEN_IMAGES.get(PHEN_META[p]["slug"],{}).get("alt",""))}" loading="lazy"><b>{esc(t.split(" (")[0])}</b><span>Best {esc(PHEN_META[p]["season"])} · {PHEN_META[p]["n"]} parks</span><small>{esc(PHEN_IMAGES.get(PHEN_META[p]["slug"],{}).get("park",""))} · Photo: {esc(PHEN_IMAGES.get(PHEN_META[p]["slug"],{}).get("credit",""))}</small></a>' for p, t, d, b in phen)}</div></div>"""
page("/phenomena/", "Natural phenomena in America's parks: where and when to see them", "Manatees, fall color, wildflowers, waterfalls, dark skies and hot springs, ranked by park and peak month.", phen_hub, st={"slug":"florida","name":"Florida"})

# ---------------- accessibility hub ----------------
acc_rows = []
for s_ in summaries:
    k = sum(1 for p in s_["parks"] if "accessible" in p["tags"])
    if k >= 3: acc_rows.append((s_, k))
acc_rows.sort(key=lambda x: -x[1])
acc_body = f"""<div class="wrap"><section class="hero"><div class="eyebrow" style="color:var(--clay)">Accessibility</div><h1>Parks with wheelchair and ADA access, by state</h1>
<p class="reading" style="font-size:17px;line-height:1.6;color:var(--text-secondary)">{sum(k for s_, k in acc_rows):,} parks whose official pages describe wheelchair or ADA access — accessible trails, restrooms, campsites, fishing piers, beach and all-terrain wheelchairs, cabins. Every park page on this site has an Accessibility section that quotes what the agency says and links to its official accessibility information; where the agency says nothing, the page says that too. This is extracted from official text, not an audit: call the park before you go.</p></section>
<div class="states">{"".join(f'<a href="/{s_["slug"]}/lists/wheelchair-accessible/"><b>{esc(s_["name"])}</b><small>{k} parks with documented access</small></a>' for s_, k in acc_rows)}</div>
<div class="card"><h2>What the categories mean</h2><ul class="plain"><li><b>Wheelchair-accessible trails</b> — the agency describes a paved, boardwalk or ADA trail by name.</li><li><b>Accessible campsites / cabins</b> — designated ADA sites or units.</li><li><b>Beach or all-terrain wheelchairs</b> — loaner beach wheelchairs, track chairs or beach mats.</li><li><b>Accessible fishing pier or dock</b>, <b>restrooms</b>, <b>picnic areas</b>, <b>visitor center</b>, <b>pool lift / zero-entry swimming</b> — as described on the official page.</li></ul><p class="note">If you know a park's access is better or worse than what we show, email hello@whichparkwhen.com and it will be corrected in the next refresh.</p></div></div>"""
page("/accessible/", "Wheelchair-accessible state and national parks, by state", "Parks whose official pages describe wheelchair and ADA access: accessible trails, campsites, restrooms, piers and beach wheelchairs, state by state, with the agency's own words on each park page.", acc_body, st={"slug":"florida","name":"Florida"}, extra=crumbs([("Which Park When","/"),("Accessibility","/accessible/")]))

# ---------------- national home ----------------
def best_now(s):
    m = datetime.date.today().month - 1
    return sorted(s["parks"], key=lambda p: -p["months"]["overall"][m])[:3]
m_now = datetime.date.today().month - 1
summaries.sort(key=lambda s: (s["abbr"] != "NP", s["name"]))
cards = "".join(f'<a href="/{s["slug"]}/map/"><b>{esc(s["name"])}</b><small>{str(s["n"]) + " state parks" if s["abbr"] != "NP" else "every national park + " + str(s["units"]-s["n"]) + " other NPS sites"} · best in {MONTH_FULL[m_now]}: {esc(best_now(s)[0]["name"]) if s["parks"] else "—"}</small></a>' for s in summaries)
slug_map = {s["name"]: s["slug"] for s in summaries if s["abbr"] != "NP"}
# hero photo: the best-scoring national park this month that has a photo; seasonal edit: top photo parks this month across the NPS set
nps = next(s for s in summaries if s["abbr"] == "NP")
def edit_cards(summary, month, k=6):
    ps = [p for p in summary["parks"] if p.get("image")]
    ps.sort(key=lambda p: -p["months"]["overall"][month])
    return ps[:k]
HERO_EXCLUDE = {"nps-hosp","nps-jeff","nps-indu","nps-cuva","nps-gate","nps-wica","nps-mammoth","nps-maca","nps-pinn"}
hero_pool = [p for p in nps["parks"] if p.get("image") and p["counts"] and p["id"] not in HERO_EXCLUDE]
hero_pool.sort(key=lambda p: -p["months"]["overall"][m_now])
hero_pick = hero_pool[0]
hero_c = nps["st"]["content"].get(hero_pick["id"])
edit = edit_cards(nps, m_now, 6)
def edit_card(summary, p, month):
    c = summary["st"]["content"].get(p["id"]); sc = p["months"]["overall"][month]
    return (f'<a class="pk" href="/{summary["slug"]}/{p["slug"]}/"><div class="media"><img src="{esc(p["image"])}" alt="" loading="lazy"></div><span class="score-chip" data-score-band="{band(sc)}">{MONTHS[month]} {sc:.1f}</span>'
            f'<div class="body"><span class="eyebrow">{esc(p["region"])}</span><b class="name">{esc(p["name"])}</b>{f"<span class=hook>{esc(c["headline"])}</span>" if c else ""}<small>{esc(whyline(p, month))}</small></div></a>')
def whyline(p, m):
    c, b, cr, a = p["months"]["comfort"][m], p["months"]["bugs"][m], p["months"]["crowds"][m], p["months"]["activity"][m]
    good = [t for v, t in ((c, "comfortable weather"), (b, "few bugs"), (cr, "light crowds"), (a, "its best season")) if v >= 4]
    return (", ".join(good).capitalize() + ".") if good else f"Best months {', '.join(p['best_months'])}."
CONTOUR = '<svg class="contour" viewBox="0 0 1200 28" preserveAspectRatio="none" xmlns="http://www.w3.org/2000/svg" fill="none" stroke="#788D98" stroke-width=".8" aria-hidden="true"><path d="M0 20c80-10 140-14 220-8s150 14 240 6 170-22 260-14 160 18 250 10 150-14 230-6"/><path d="M0 12c90-8 150-6 230 2s160 10 250 0 170-16 250-8 150 14 240 6 140-8 230-2"/><path d="M0 26c70-4 130-12 210-10s150 8 240 2 170-14 260-10 160 10 250 4 150-6 240 0"/></svg>'
# ---- home: search index file ----
for path, title, desc, pbody in phen:
    SEARCH.append([title.split(" (")[0], "Natural phenomena, nationwide", path, "l"])
SEARCH.append(["Wheelchair-accessible parks", "By state", "/accessible/", "l"])
json.dump(SEARCH, open(os.path.join(SITE, "data", "search.json"), "w"), separators=(",", ":"))
print("search index:", len(SEARCH), "entries")
# Booking links (Where to Stay / Book Your Trip) stay hidden until booking partners are live
SHOW_BOOKING = False
hero_big = os.path.exists(os.path.join(ROOT, "gen", "assets", "img", "nps", hero_pick["id"] + "-1600.jpg"))
hero_srcset = f' srcset="{esc(hero_pick["image"])} 960w, {DOMAIN}/assets/img/nps/{hero_pick["id"]}-1600.jpg 1600w" sizes="100vw"' if hero_big else ""
ICON = {
 "cal": '<svg width="30" height="30" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3.5" y="5" width="17" height="15.5" rx="2"/><path d="M3.5 9.5h17M8 3v4M16 3v4"/><path d="M8 13h.01M12 13h.01M16 13h.01M8 16.5h.01M12 16.5h.01"/></svg>',
 "hike": '<svg width="30" height="30" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="13" cy="4" r="1.8"/><path d="M11 21l2-6 3 2.5V21M9.5 12.5l1.5-5 3.5 1.5 2 3M11 7.5 8 10l-.5 3.5M13 15l-1.5-4"/></svg>',
 "map": '<svg width="30" height="30" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 4 3.5 6v14L9 18l6 2 5.5-2V4L15 6 9 4z"/><path d="M9 4v14M15 6v14"/></svg>',
 "pin": '<svg width="30" height="30" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 21s-6.5-6-6.5-11a6.5 6.5 0 0 1 13 0c0 5-6.5 11-6.5 11z"/><circle cx="12" cy="10" r="2.3"/></svg>',
 "bed": '<svg width="30" height="30" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 6v13M3 15h18v4M21 15v-3a3 3 0 0 0-3-3h-7v6"/><circle cx="7" cy="11" r="1.8"/></svg>',
 "ticket": '<svg width="30" height="30" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 8.5a2 2 0 0 0 0 4v3.5h16v-3.5a2 2 0 0 0 0-4V5H4z" transform="rotate(-20 12 12)"/></svg>',
}
quick = [("cal", "Best time to go", f"/national-parks/lists/best-in-{MONTH_FULL[m_now].lower()}/"), ("hike", "Things to do", "/phenomena/"), ("map", "Trip planner", "#explore"), ("pin", "Browse by state", "#states")]
if SHOW_BOOKING: quick += [("bed", "Where to stay", "/stay/"), ("ticket", "Book your trip", "/book/")]
right_now = edit[:4]
def now_card(p):
    sc = p["months"]["overall"][m_now]
    return (f'<a class="nowc" href="/national-parks/{p["slug"]}/"><div class="nowc__img"><img src="{esc(p["image"])}" alt="{esc(p["name"])}" loading="lazy"><span class="score-chip" data-score-band="{band(sc)}">{MONTHS[m_now]} {sc:.1f}</span></div>'
            f'<div class="nowc__name"><b>{esc(p["name"].replace("National Park of ", "").replace(" National Park", "").replace(" and Preserve", "").replace(" & Preserve", ""))}</b><span aria-hidden="true">→</span></div></a>')
HOME_CSS = """<style>
.hhero{position:relative;min-height:540px;display:flex;align-items:center;overflow:hidden;background:#263C36;color:#FAF8F1}
.hhero>img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.hhero:after{content:"";position:absolute;inset:0;background:linear-gradient(90deg,rgba(20,30,27,.78) 0%,rgba(20,30,27,.45) 55%,rgba(20,30,27,.1) 100%)}
.hhero .in{position:relative;z-index:1;width:100%;max-width:var(--container);margin:0 auto;padding:56px var(--gutter)}
.hhero h1{font-family:var(--font-display);font-weight:600;font-size:clamp(40px,6vw,76px);line-height:1.02;margin:10px 0 14px;max-width:12ch;color:#FAF8F1}
.hhero .sub{font-size:19px;line-height:1.5;max-width:34em;margin:0 0 24px;color:#F2EFE5}
.hhero .eyebrow{color:#E7B48F}
.hsearch{position:relative;max-width:640px}
.hsearch form{display:flex;background:#FAF8F1;border-radius:6px;box-shadow:0 6px 24px rgba(0,0,0,.25);overflow:hidden}
.hsearch svg.pin{flex:none;margin:0 2px 0 16px;align-self:center;color:#263C36}
.hsearch input{flex:1;min-width:0;border:0;background:transparent;font:inherit;font-size:18px;color:#263C36;padding:18px 12px;outline:none}
.hsearch button{flex:none;border:0;background:var(--clay);color:#fff;width:72px;cursor:pointer;display:grid;place-items:center}
.hsearch button:hover{background:#963F26}
.hsearch input:focus-visible{outline:2px solid var(--focus);outline-offset:-2px}
.hres{position:absolute;left:0;right:0;top:calc(100% + 6px);background:#FAF8F1;border-radius:6px;box-shadow:0 10px 30px rgba(0,0,0,.25);list-style:none;margin:0;padding:6px 0;z-index:20;max-height:420px;overflow:auto}
.hres li a{display:flex;justify-content:space-between;gap:12px;padding:9px 16px;color:#263C36;text-decoration:none}
.hres li a small{color:var(--text-muted);text-align:right;flex:none;max-width:45%}
.hres li a.on,.hres li a:hover{background:#E8E5DA}
.hres .none{padding:10px 16px;color:var(--text-muted);font-size:15px}
.hhero .credit{position:absolute;right:12px;bottom:8px;z-index:1;font-size:11px;color:rgba(250,248,241,.75)}
.quick{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));background:var(--surface-muted);border-bottom:1px solid var(--rule)}
.quick a{display:flex;align-items:center;justify-content:center;gap:14px;padding:22px 12px;color:var(--text);text-decoration:none;font-weight:600;font-size:18px;border-right:1px solid var(--rule)}
.quick a:last-child{border-right:0}.quick a svg{color:var(--clay)}.quick a:hover{background:#DFDBCE}
.rightnow{display:grid;grid-template-columns:minmax(200px,1fr) 3fr;gap:24px;align-items:center;margin:36px 0 8px}
.rightnow h2{font-size:clamp(30px,3.4vw,44px);line-height:1.05;margin:6px 0 8px}
.nowg{display:grid;grid-template-columns:repeat(4,1fr);gap:14px}
.nowc{display:block;background:var(--surface);border:1px solid var(--rule);border-radius:4px;overflow:hidden;color:var(--text);text-decoration:none}
.nowc__img{position:relative;aspect-ratio:4/3;background:#E8E5DA}.nowc__img img{width:100%;height:100%;object-fit:cover;display:block}
.nowc__img .score-chip{position:absolute;top:8px;right:8px}
.nowc__name{display:flex;justify-content:space-between;align-items:center;padding:12px 14px;font-size:17px}
.nowc:hover .nowc__name span{color:var(--clay)}
@media (max-width:900px){.rightnow{grid-template-columns:1fr}.nowg{grid-template-columns:repeat(2,1fr)}.quick a{border-right:0;border-bottom:1px solid var(--rule);justify-content:flex-start;padding:16px var(--gutter)}}
@media (max-width:600px){.hhero:after{background:linear-gradient(180deg,rgba(20,30,27,.55),rgba(20,30,27,.7))}.hhero{min-height:500px}.hhero .in{padding:40px 20px}.hhero .sub{font-size:17px}.hsearch input{font-size:16px;padding:15px 8px}.hsearch button{width:58px}.quick{grid-template-columns:1fr 1fr}.quick a{font-size:15px;gap:10px;padding:14px 16px}.quick a svg{width:24px;height:24px}}
</style>"""
home_body = f"""{HOME_CSS}<section class="hhero"><img fetchpriority="high" src="{esc(hero_pick["image"])}"{hero_srcset} alt="{esc(hero_pick["name"])}">
<div class="in"><div class="eyebrow">The American Park Almanac · every place has its season</div><h1>Plan your next park trip.</h1>
<p class="sub">The best month to visit {total_parks:,} state and national parks, with real drive times from your door.</p>
<div class="hsearch"><form id="hs" role="search" action="/" autocomplete="off"><svg class="pin" width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 21s-6.5-6-6.5-11a6.5 6.5 0 0 1 13 0c0 5-6.5 11-6.5 11z"/><circle cx="12" cy="10" r="2.3"/></svg><input id="hs-q" type="search" placeholder="Find a park, state or activity…" aria-label="Find a park, state or activity" aria-autocomplete="list" aria-controls="hs-res"><button type="submit" aria-label="Search"><svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5"/><path d="m15.5 15.5 5 5"/></svg></button></form><ul class="hres" id="hs-res" role="listbox" hidden></ul></div></div>
<div class="credit">{esc(hero_pick["name"])} · best this month ({MONTH_FULL[m_now]} {hero_pick["months"]["overall"][m_now]:.1f}){" · Photo: " + esc(hero_pick.get("image_credit","")) if hero_pick.get("image_credit") else ""}</div></section>
<nav class="quick" aria-label="Quick links">{"".join(f'<a href="{u}">{ICON[i]}<span>{esc(t)}</span></a>' for i, t, u in quick)}</nav>
<div class="wrap">
<section class="rightnow" id="edit"><div><div class="eyebrow" style="color:var(--clay)">The seasonal edit · {MONTH_FULL[m_now]}</div><h2 id="edit-h">Best parks right now</h2><p class="note">Scored for {MONTH_FULL[m_now]}: weather, bugs, crowds and what each park is famous for.</p></div>
<div class="nowg" id="edit-grid">{"".join(now_card(p) for p in right_now)}</div></section>
<a id="explore"></a>
<h2 style="margin-top:36px">Trip planner: what's good near you</h2>
<div class="card engine"><form id="eng">
<div class="g3">
<label>Where are you starting from?<div class="row"><input id="eng-home" placeholder="City or ZIP" autocomplete="postal-code"><button type="button" id="eng-loc" title="Use my location" aria-label="Use my location"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="7"/><circle cx="12" cy="12" r="2.2" fill="currentColor" stroke="none"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3"/></svg></button></div></label>
<label>When?<select id="eng-month"><option value="">Any month</option>{"".join(f'<option value="{i}"{" selected" if i == m_now else ""}>{MONTH_FULL[i]}</option>' for i in range(12))}</select></label>
<label>Maximum drive<select id="eng-tier"><option value="day">90 minutes</option><option value="long" selected>3 hours</option><option value="weekend">5 hours</option><option value="">Any distance</option></select></label>
</div>
<div class="moods" id="eng-mood"><span class="chip on" data-m="">Anything</span><span class="chip" data-m="hike">Hiking &amp; wildlife</span><span class="chip" data-m="water">Swimming &amp; paddling</span><span class="chip" data-m="history">History &amp; culture</span><span class="chip" data-m="camp">Camping &amp; cabins</span><span class="chip" data-m="family">Family outing</span><span class="chip" data-m="access">Wheelchair access</span></div>
<div class="row" style="margin-top:12px"><button class="cta" type="submit" style="margin:0">Show me parks →</button><span id="eng-msg" class="note"></span></div>
</form></div>
<p id="resume" class="note"></p>
<h2 id="states" style="margin-top:40px">Or browse by state</h2>
<div class="states">{cards}</div>
<div class="card"><h2>How it works</h2><p>Official park pages tell you what a park has. They don't tell you when it's worth the drive. Which Park When scores every park for every month — comfort, biting insects, crowds, and whether the thing the park is famous for is actually happening — using its climate zone and its features. Then it measures the drive from wherever you live. <a href="/about/">More on the data and the scoring.</a></p></div>
</div>
<script>
(function(){{var q=document.getElementById('hs-q'),ul=document.getElementById('hs-res'),IDX=null,cur=[],sel=0;
function norm(t){{return String(t||'').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/&/g,' and ').replace(/[^a-z0-9 ]+/g,' ');}}
function esc(t){{return String(t||'').replace(/[&<>"]/g,function(c){{return {{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}}[c];}});}}
function load(){{if(IDX)return Promise.resolve(IDX);return fetch('/data/search.json').then(function(r){{return r.json();}}).then(function(a){{IDX=a.map(function(e){{return {{l:e[0],s:e[1],u:e[2],t:e[3],n:norm(e[0]),k:norm(e[0]+' '+e[1]+' '+(e[4]||''))}};}});return IDX;}});}}
var SYN={{kayak:'kayaking paddling',canoe:'paddling kayaking',paddle:'paddling',swim:'swimming',camp:'camping',cabin:'cabins',dog:'dogs pet',dogs:'dog pet',hike:'hiking trails',hiking:'trails',fish:'fishing',bike:'biking',beach:'beaches',waterfall:'waterfalls',cave:'caves',spring:'springs',lighthouse:'lighthouses',wheelchair:'accessible',ada:'accessible',horse:'horseback',stars:'dark skies',stargazing:'dark skies'}};
var STOP={{near:1,in:1,the:1,of:1,and:1,for:1,with:1,friendly:1,to:1,a:1,best:1,around:1}};
function find(raw){{var w0=norm(raw).split(' ').filter(Boolean),w=w0.filter(function(t){{return !STOP[t];}});if(!w.length)w=w0;if(!w.length)return [];var out=[];IDX.forEach(function(e){{var sc=0;for(var i=0;i<w.length;i++){{var t=w[i],hit=new RegExp('(^| )'+t).test(e.k);if(!hit&&SYN[t]){{hit=SYN[t].split(' ').some(function(x){{return new RegExp('(^| )'+x).test(e.k);}});}}if(!hit)return;}}
 var nm=w.every(function(t){{return new RegExp('(^| )'+t).test(e.n)||(SYN[t]&&SYN[t].split(' ').some(function(x){{return new RegExp('(^| )'+x).test(e.n);}}));}});
 sc=(nm?15:0)+(e.n.indexOf(w.join(' '))===0?40:0)+(new RegExp('(^| )'+w[0]).test(e.n)?20:0)+(e.t==='s'?25:e.t==='l'?12:10)-e.l.length/40;out.push([sc,e]);}});
 out.sort(function(a,b){{return b[0]-a[0];}});return out.slice(0,8).map(function(x){{return x[1];}});}}
function show(){{var v=q.value.trim();if(!v){{ul.hidden=true;return;}}load().then(function(){{cur=find(v);sel=0;ul.innerHTML=cur.length?cur.map(function(e,i){{return '<li role="option"><a href="'+e.u+'"'+(i===0?' class="on"':'')+'><span>'+esc(e.l)+'</span><small>'+esc(e.s)+'</small></a></li>';}}).join(''):'<li class="none">No match. Try a park name, a state, or an activity like kayaking or camping.</li>';ul.hidden=false;}});}}
var T;q.addEventListener('input',function(){{clearTimeout(T);T=setTimeout(show,80);}});q.addEventListener('focus',function(){{load();if(q.value)show();}});
q.addEventListener('keydown',function(e){{var as=ul.querySelectorAll('a');if(e.key==='ArrowDown'||e.key==='ArrowUp'){{if(!as.length)return;e.preventDefault();as[sel]&&as[sel].classList.remove('on');sel=(sel+(e.key==='ArrowDown'?1:-1)+as.length)%as.length;as[sel].classList.add('on');}}else if(e.key==='Escape'){{ul.hidden=true;}}}});
document.getElementById('hs').addEventListener('submit',function(e){{e.preventDefault();load().then(function(){{var r=cur.length&&ul.hidden===false?cur:find(q.value);var i=Math.min(sel,r.length-1);if(r.length){{if(window.wpwTrack)wpwTrack('search',{{kind:'site',q:q.value.slice(0,60),value:r[i].u.slice(0,80)}});location.href=r[i].u;}}else show();}});}});
document.addEventListener('click',function(e){{if(!e.target.closest('.hsearch'))ul.hidden=true;}});
ul.addEventListener('click',function(e){{var a=e.target.closest('a');if(a&&window.wpwTrack)wpwTrack('search',{{kind:'site',q:q.value.slice(0,60),value:a.getAttribute('href').slice(0,80)}});}});
}})();
(function(){{var SL={json.dumps(slug_map)};var mood="";var mc=document.getElementById('eng-mood');mc.addEventListener('click',function(e){{var c=e.target.closest('.chip');if(!c)return;mc.querySelectorAll('.chip').forEach(function(x){{x.classList.remove('on');}});c.classList.add('on');mood=c.dataset.m;}});
var msg=document.getElementById('eng-msg');function go(stateName,homeText){{var slug=SL[stateName];if(!slug){{msg.textContent="We cover the 50 states — try a US city or ZIP.";return;}}var q=new URLSearchParams();if(homeText)q.set('home',homeText);var m=document.getElementById('eng-month').value;if(m!=='')q.set('month',m);var t=document.getElementById('eng-tier').value;if(t)q.set('tier',t);if(mood)q.set('mood',mood);location.href='/'+slug+'/map/?'+q.toString();}}
function geocode(q){{return fetch('https://nominatim.openstreetmap.org/search?format=json&limit=1&countrycodes=us&addressdetails=1&q='+encodeURIComponent(q)).then(function(r){{return r.json();}});}}
document.getElementById('eng').addEventListener('submit',function(e){{e.preventDefault();var h=document.getElementById('eng-home').value.trim();if(!h){{msg.textContent="Tell us where you're starting from.";document.getElementById('eng-home').focus();return;}}msg.textContent='Finding you…';geocode(h).then(function(r){{if(!r.length){{msg.textContent="Couldn't find that place — try a city and state.";return;}}var st=(r[0].address&&r[0].address.state)||'';go(st,h);}}).catch(function(){{msg.textContent='Could not look that up right now.';}});}});
document.getElementById('eng-loc').onclick=function(){{if(!navigator.geolocation){{msg.textContent='Location not available.';return;}}msg.textContent='Locating…';navigator.geolocation.getCurrentPosition(function(p){{fetch('https://nominatim.openstreetmap.org/reverse?format=json&lat='+p.coords.latitude+'&lon='+p.coords.longitude).then(function(r){{return r.json();}}).then(function(j){{var a=j.address||{{}};var town=a.city||a.town||a.village||a.county||'';var st=a.state||'';document.getElementById('eng-home').value=town?(town+', '+st):st;go(st,town?(town+', '+st):st);}}).catch(function(){{msg.textContent='Could not look up your location.';}});}},function(){{msg.textContent='Location permission denied — type a city instead.';}});}};
try{{var s=JSON.parse(localStorage.getItem('wpw.state')||'null');var hm=JSON.parse(localStorage.getItem('wpw.home')||'null');if(hm&&hm.name)document.getElementById('eng-home').value=hm.name;if(s){{document.getElementById('resume').innerHTML='<a href="/'+s.slug+'/map/">Back to your '+s.name+' map →</a>';
  var AB={json.dumps({s["slug"]: s["abbr"].lower() for s in summaries})};var ab=AB[s.slug];if(ab&&ab!=='np'){{fetch('/data/'+ab+'.json').then(function(r){{return r.json();}}).then(function(parks){{var m=new Date().getMonth();var ps=parks.filter(function(p){{return p.image&&p.counts;}}).sort(function(a,b){{return b.months.overall[m]-a.months.overall[m];}}).slice(0,4);if(ps.length<4)return;var MO=["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];function band(v){{return Math.max(1,Math.min(5,Math.round(v)));}}function esc(t){{return String(t||'').replace(/[&<>"]/g,function(c){{return {{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}}[c];}});}}
  document.getElementById('edit-h').textContent="Best in "+s.name+" right now";document.getElementById('edit-grid').innerHTML=ps.map(function(p){{var sc=p.months.overall[m];return '<a class="nowc" href="/'+s.slug+'/'+p.slug+'/"><div class="nowc__img"><img src="'+esc(p.image)+'" alt="'+esc(p.name)+'" loading="lazy"><span class="score-chip" data-score-band="'+band(sc)+'">'+MO[m]+' '+sc.toFixed(1)+'</span></div><div class="nowc__name"><b>'+esc(p.name.replace(/ State Park$/,''))+'</b><span aria-hidden="true">→</span></div></a>';}}).join('');}}).catch(function(){{}});}}}}}}catch(e){{}}
}})();
</script>"""
# the root is the national landing; old links to /#slug and /?home= are forwarded to the Florida map
site_ld = ldjson({"@context":"https://schema.org","@graph":[
    {"@type":"Organization","@id":DOMAIN+"/#org","name":"Which Park When","alternateName":"The American Park Almanac","url":DOMAIN,"logo":DOMAIN+"/assets/og-home.jpg","email":"hello@whichparkwhen.com"},
    {"@type":"WebSite","@id":DOMAIN+"/#site","url":DOMAIN,"name":"Which Park When","publisher":{"@id":DOMAIN+"/#org"},"potentialAction":{"@type":"SearchAction","target":{"@type":"EntryPoint","urlTemplate":DOMAIN+"/florida/map/?home={search_term_string}"},"query-input":"required name=search_term_string"}}]})
redirect_js = site_ld + """<script>(function(){var h=location.hash,q=location.search;if((h&&h.length>1)||/[?&]home=/.test(q)){location.replace('/florida/map/'+q+h);}})();</script>"""
nst = len([s for s in summaries if s["abbr"] != "NP"])
page("/", f"Which Park When — every state park and national park in the US, and the best month to visit each", f"Interactive maps of {total_parks:,} state parks across all {nst} states plus every National Park Service site, with the best month to visit each one, real drive times from your home, and filters for camping, water, trails and more.", home_body, extra=redirect_js, st={"slug":"florida","name":"Florida"}, og_image=DOMAIN + "/assets/og-home.jpg")


# ---------------- partners ----------------
# Founding rate = 40% off standard for the first 12 months (then standard). Empty link = apply first.
STRIPE_PARTNER = "https://buy.stripe.com/aFa7sNfKzbpD468cMP48002"    # Partner $49/mo
STRIPE_FEATURED = "https://buy.stripe.com/9B67sNeGv9hvcCE00348003"   # Featured $99/mo
# founding codes, prefilled at checkout: FOUNDING29 = $20 off Partner, FOUNDING59 = $40 off Featured, each for 12 months
STRIPE_FOUNDING = STRIPE_PARTNER + "?prefilled_promo_code=FOUNDING29" if STRIPE_PARTNER else "#apply"
STRIPE_FOUNDING_FEATURED = STRIPE_FEATURED + "?prefilled_promo_code=FOUNDING59" if STRIPE_FEATURED else "#apply"
partners_body = f"""<div class="wrap"><section class="hero"><h1>Be the local partner on the page people read before they visit the park</h1>
<div class="tagline">Every one of our {total_parks:,} park pages answers one question: when is this park worth the drive? The business listed on that page is the one they call next.</div></section>
<div class="card"><h2>Who this is for</h2><p>Outfitters, kayak and bike rentals, guides, campgrounds and RV parks, cabins and lodges, bait shops, restaurants, breweries, gear stores — any business within a short drive of a state or national park whose customers are the people planning a visit.</p>
<p>Our visitors arrive with intent: they have picked a park and a month and are deciding what to do there. A partner listing puts your name, a one-line pitch, your phone and your website on that park's page, on the list pages that feature it, and in the map planner.</p></div>
<div class="card"><h2>Plans</h2>
<p class="reading">Two ways to work with us. If you take bookings online, you can pay only when we send you a customer. If you'd rather have a listing, pick a plan below. <b>Founding partners get 40% off for their first 12 months.</b></p>
<h3 style="margin-top:14px">Pay per booking</h3>
<p class="note">For tour and rental operators that book through FareHarbor. Your "Book" button on the park page sends people straight to your booking page, and you pay the standard FareHarbor referral commission only on bookings we send. Nothing up front, nothing if we send nobody. Apply below and we'll check that your listings are eligible.</p>
<h3 style="margin-top:14px">Listings</h3>
<div class="facts" style="grid-template-columns:repeat(auto-fit,minmax(240px,1fr))">
<div><b>Basic</b><span style="font-size:22px;font-family:Fraunces,serif">Free</span> <span class="note">(one park per business)</span><br><span class="note">Name, category, town and phone on the page for the park you serve, in exchange for a link to that park page from your website or a pinned social post. We send you a <a href="/partners/badge/">badge</a> that does it in one paste.</span></div>
<div><b>Partner</b><span style="font-size:22px;font-family:Fraunces,serif">$49/mo per park</span><br><span class="note"><b>Founding: $29/mo for 12 months.</b> Your pitch, a link to your website or booking page, a place above the free listings, and a monthly click report.</span></div>
<div><b>Featured</b><span style="font-size:22px;font-family:Fraunces,serif">$99/mo per park</span><br><span class="note"><b>Founding: $59/mo for 12 months.</b> The top spot in the box, and <b>only one featured business per category per park</b>: one kayak rental, one campground, one restaurant. Plus a mention in that park's best-month lists.</span></div>
<div><b>Regional</b><span style="font-size:22px;font-family:Fraunces,serif">$399/mo</span><br><span class="note"><b>Founding: $239/mo for 12 months.</b> For operators at several parks: featured at every park you run in a region, named on those parks' best-month lists, one combined click report.</span></div>
<div><b>Sponsor</b><span style="font-size:22px;font-family:Fraunces,serif">from $1,500/mo</span><br><span class="note"><b>Founding: from $899/mo for 12 months.</b> Your brand across a whole region's pages or a statewide month list, whether or not you operate there. One sponsor per region or month. Built for chains, franchises and tourism boards.</span></div>
</div>
<p style="margin-top:10px"><a class="cta" href="{STRIPE_FOUNDING}" rel="nofollow" id="pay-founding">{'Start Partner at the founding rate — $29/mo' if STRIPE_PARTNER else 'Apply for the founding rate'}</a>{f' <a class="cta alt" href="{STRIPE_FOUNDING_FEATURED}" rel="nofollow" id="pay-featured">Featured at the founding rate — $59/mo</a>' if STRIPE_FEATURED else ''}</p><p class="note">{'Secure checkout by Stripe, one park per subscription; the founding discount is applied at checkout. ' if STRIPE_PARTNER else ''}For a free listing, pay-per-booking, Regional or Sponsor, apply below and we'll set it up with you.</span></p>
<p class="note">No contracts. Cancel any month. After the founding year, plans move to the standard price. Paid listings are labeled "sponsored" and never change a park's scores or rankings.</p></div>
<div class="card" id="apply"><h2>Apply</h2><p class="note">Takes two minutes. We reply within one business day with your park page preview (and a payment link if you chose a paid plan).</p>
<form id="pf" class="pform">
<div class="g2"><label>Business name<input name="business" required maxlength="120"></label><label>Your name<input name="contact" required maxlength="120"></label></div>
<div class="g2"><label>Email<input name="email" type="email" required></label><label>Phone<input name="phone" maxlength="40"></label></div>
<label>Website<input name="site" maxlength="200" placeholder="https://"></label>
<div class="g2"><label>Category<select name="category"><option>Outfitter / rentals</option><option>Guide or tour</option><option>Campground / RV park</option><option>Cabins / lodging</option><option>Restaurant / brewery</option><option>Gear or bait shop</option><option>Other</option></select></label>
<label>Plan<select name="tier"><option>Free basic listing, one park (I will link to my park page)</option><option>Pay per booking (I book through FareHarbor)</option><option>Partner ($29/mo founding, per park)</option><option>Featured ($59/mo founding, per park)</option><option>Regional ($239/mo founding)</option><option>Sponsor (from $899/mo founding)</option><option>Not sure yet</option></select></label></div>
<label>Park(s) you serve<input name="parks" id="pf-parks" maxlength="300" placeholder="e.g. Blue Spring State Park"></label>
<input type="hidden" name="state" id="pf-state"><input type="hidden" name="source" id="pf-source"><input type="hidden" name="ref"><input name="website_url" tabindex="-1" autocomplete="off" style="position:absolute;left:-9999px">
<label>Anything else<textarea name="message" rows="3" maxlength="2000"></textarea></label>
<button class="cta" type="submit">Send application</button> <span id="pf-msg" class="note"></span>
</form></div>
<div class="card"><h2>Questions</h2><p>Email <a href="mailto:hello@whichparkwhen.com">hello@whichparkwhen.com</a>. If you run a park, a friends-of-the-park group or a tourism board, write to us too — public bodies and nonprofits get listed free.</p></div></div>
<script>
(function(){{var q=new URLSearchParams(location.search),r=(q.get('ref')||'').toLowerCase().replace(/[^a-z0-9-]/g,'').slice(0,24);try{{if(r)localStorage.setItem('wpw.ref',JSON.stringify({{r:r,t:Date.now()}}));else{{var o=JSON.parse(localStorage.getItem('wpw.ref')||'null');if(o&&Date.now()-o.t<5184e6)r=o.r;}}}}catch(e){{}}if(!r)return;window.WPW_REF=r;document.querySelectorAll('input[name=ref]').forEach(function(i){{i.value=r;}});document.querySelectorAll('a[href^="https://buy.stripe.com/"]').forEach(function(a){{if(a.href.indexOf('client_reference_id')<0)a.href+=(a.href.indexOf('?')<0?'?':'&')+'client_reference_id=ref-'+r;}});}})();(function(){{var q=new URLSearchParams(location.search);var pk=q.get('park'),st=q.get('state');if(pk){{document.getElementById('pf-parks').value=pk;}}if(st){{document.getElementById('pf-state').value=st;}}document.getElementById('pf-source').value=document.referrer||'';
var f=document.getElementById('pf'),m=document.getElementById('pf-msg');f.addEventListener('submit',function(e){{e.preventDefault();m.textContent='Sending…';var d={{}};new FormData(f).forEach(function(v,k){{d[k]=v;}});
fetch('/api/partner-apply',{{method:'POST',headers:{{'content-type':'application/json'}},body:JSON.stringify(d)}}).then(function(r){{return r.json();}}).then(function(j){{if(j.ok){{f.innerHTML='<p><b>Thanks — got it.</b> We will email you within one business day with a preview of your listing.</p>';}}else{{m.textContent=j.error||'Something went wrong.';}}}}).catch(function(){{m.textContent='Could not send. Email hello@whichparkwhen.com instead.';}});}});}})();
</script>"""
page("/partners/", "Partner with Which Park When — reach people planning a trip to the park next to your business", f"Local partner listings on {total_parks:,} state and national park pages. Outfitters, campgrounds, cabins, guides and restaurants: get in front of visitors at the moment they plan. From $39/month; founding partners half price for life.", partners_body, st={"slug":"florida","name":"Florida"})

# partner listing preview: /partners/preview/?state=florida&park=jonathan-dickinson&name=...&kind=...&blurb=...&phone=...&url=...
preview_body = """<div class="wrap"><section class="hero"><div class="eyebrow" style="color:var(--clay)">Partner preview</div><h1 id="pv-h1">Your listing, as it will appear</h1>
<p class="reading" style="color:var(--text-secondary)">This is how the "Near the park" box looks on the park page with your business in it. Nothing here is live until you confirm.</p></section>
<div class="card partner" id="pv"><h2 id="pv-park">Near the park <span class="sponsored-label">Sponsored</span></h2>
<div class="pt feat"><b id="pv-name">Your Business</b> <span class="note" id="pv-kind">What you do</span><p id="pv-blurb">Your one-line pitch goes here.</p><p class="note"><a id="pv-url" href="#" rel="sponsored noopener">Website ↗</a><span id="pv-phone"></span></p></div>
<p class="note">Listed on <a id="pv-link" href="#">the park page</a>, its list pages and in the map planner.</p></div>
<div class="card"><h2>Founding Partner plan</h2><p><b>$29/month for your first 12 months</b> (40% off the standard $49), then $49. No contract, cancel any month. A click report arrives on the first of each month. Want the top spot instead? Featured is $59/month founding, one business per category per park.</p><p><a class="cta" id="pv-pay" href="__PAY__" rel="nofollow">__PAYLABEL__</a></p><p class="note">Your listing goes live within one business day. Questions: hello@whichparkwhen.com</p></div></div>
<script>(function(){var q=new URLSearchParams(location.search);function g(k,d){return q.get(k)||d;}var st=g('state','florida'),pk=g('park','');var t=document.getElementById.bind(document);
t('pv-name').textContent=g('name','Your Business');t('pv-kind').textContent=g('kind','');t('pv-blurb').textContent=g('blurb','Your one-line pitch goes here.');
var u=g('url','');var a=t('pv-url');if(u){a.href=u;}else{a.style.display='none';}var ph=g('phone','');t('pv-phone').textContent=ph?(u?' · ':'')+ph:'';
var pn=g('parkname',pk.replace(/-/g,' ').replace(/\b\w/g,function(c){return c.toUpperCase();}));t('pv-park').firstChild.textContent='Near '+pn+' ';t('pv-link').href='/'+st+'/'+pk+'/';t('pv-h1').textContent=g('name','Your listing')+' on the '+pn+' page';var pay=t('pv-pay');if(pay){var rr=(g('ref','')||'').toLowerCase().replace(/[^a-z0-9-]/g,'').slice(0,24);if(rr){try{localStorage.setItem('wpw.ref',JSON.stringify({r:rr,t:Date.now()}));}catch(e){}}var ref=(st+'__'+pk+'__'+g('name','')+(rr?'__ref-'+rr:'')).replace(/[^A-Za-z0-9_-]/g,'-').slice(0,200);pay.href=pay.href+(pay.href.indexOf('?')<0?'?':'&')+'client_reference_id='+encodeURIComponent(ref);}})();</script>"""

welcome_body = """<div class="wrap"><section class="hero"><div class="eyebrow" style="color:var(--clay)">Welcome, partner</div><h1>You're in. Tell us what to put on the page.</h1>
<p class="reading" style="color:var(--text-secondary)">Payment received — thank you. Fill this in once and your listing goes live within one business day. We'll email you the link.</p></section>
<div class="card" id="apply"><form id="pf" class="pform">
<div class="g2"><label>Business name<input name="business" required maxlength="120"></label><label>Your name<input name="contact" required maxlength="120"></label></div>
<div class="g2"><label>Email (same as checkout)<input name="email" type="email" required></label><label>Phone to show on the listing<input name="phone" maxlength="40"></label></div>
<label>Website<input name="site" maxlength="200" placeholder="https://"></label>
<label>Category<select name="category"><option>Outfitter / rentals</option><option>Guide or tour</option><option>Campground / RV park</option><option>Cabins / lodging</option><option>Restaurant / brewery</option><option>Gear or bait shop</option><option>Other</option></select></label>
<label>Park(s) you serve<input name="parks" id="pf-parks" required maxlength="300" placeholder="e.g. Jonathan Dickinson State Park"></label>
<label>Your one-line pitch (150 characters)<input name="pitch" maxlength="150" placeholder="e.g. Kayak and paddleboard rentals two minutes from the park entrance. Open 7 days."></label>
<input type="hidden" name="tier" value="PAID — founding partner"><input type="hidden" name="state" id="pf-state"><input type="hidden" name="source" id="pf-source"><input type="hidden" name="ref"><input name="website_url" tabindex="-1" autocomplete="off" style="position:absolute;left:-9999px">
<label>Anything else<textarea name="message" rows="3" maxlength="2000"></textarea></label>
<button class="cta" type="submit">Send listing details</button> <span id="pf-msg" class="note"></span>
</form></div>
<div class="card"><h2>What happens next</h2><p>We build the listing, send you a preview link, and publish within one business day. Your first click report arrives on the 1st of next month. Cancel any time from the receipt Stripe emailed you. Questions: <a href="mailto:hello@whichparkwhen.com">hello@whichparkwhen.com</a>.</p></div></div>
<script>(function(){var q=new URLSearchParams(location.search),r=(q.get('ref')||'').toLowerCase().replace(/[^a-z0-9-]/g,'').slice(0,24);try{if(r)localStorage.setItem('wpw.ref',JSON.stringify({r:r,t:Date.now()}));else{var o=JSON.parse(localStorage.getItem('wpw.ref')||'null');if(o&&Date.now()-o.t<5184e6)r=o.r;}}catch(e){}if(!r)return;window.WPW_REF=r;document.querySelectorAll('input[name=ref]').forEach(function(i){i.value=r;});document.querySelectorAll('a[href^="https://buy.stripe.com/"]').forEach(function(a){if(a.href.indexOf('client_reference_id')<0)a.href+=(a.href.indexOf('?')<0?'?':'&')+'client_reference_id=ref-'+r;});})();(function(){var q=new URLSearchParams(location.search);var ref=q.get('ref')||q.get('client_reference_id')||'';document.getElementById('pf-source').value='stripe:'+(q.get('session_id')||'')+' ref:'+ref;if(ref){var parts=ref.split('__');if(parts[0])document.getElementById('pf-state').value=parts[0];if(parts[1])document.getElementById('pf-parks').value=parts[1].replace(/-/g,' ');}
var f=document.getElementById('pf'),m=document.getElementById('pf-msg');f.addEventListener('submit',function(e){e.preventDefault();m.textContent='Sending…';var d={};new FormData(f).forEach(function(v,k){d[k]=v;});
fetch('/api/partner-apply',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify(d)}).then(function(r){return r.json();}).then(function(j){if(j.ok){f.innerHTML='<p><b>Got it — thank you.</b> Watch your inbox for the preview link.</p>';}else{m.textContent=j.error||'Something went wrong.';}}).catch(function(){m.textContent='Could not send. Email hello@whichparkwhen.com instead.';});});})();</script>"""
badge_body = """<div class="wrap"><section class="hero"><div class="eyebrow" style="color:var(--clay)">For businesses, parks and friends groups</div><h1>Put the park's best months on your own site</h1>
<p class="reading" style="color:var(--text-secondary)">A small badge that shows when the park next to you is at its best, with a link to the full month-by-month page. Free to use. Pick the park, copy the code, paste it into your site, newsletter or Facebook page.</p></section>
<div class="card"><label>Park page URL on whichparkwhen.com<input id="bd-url" placeholder="https://whichparkwhen.com/florida/jonathan-dickinson/" style="width:100%"></label>
<p class="note">Paste the address of the park's page here (open the park on this site and copy it from your browser).</p>
<div id="bd-out" hidden><h2>Preview</h2><p id="bd-prev"></p><h2>Embed code</h2><textarea id="bd-code" rows="4" readonly style="width:100%;font-family:monospace;font-size:12px"></textarea><p><button class="cta" id="bd-copy" type="button">Copy code</button> <span class="note" id="bd-msg"></span></p>
<p class="note">The badge updates itself when the scores change. If you'd also like a free basic listing on that park page, <a id="bd-apply" href="/partners/">apply here</a>.</p></div></div></div>
<script>(function(){var u=document.getElementById('bd-url'),out=document.getElementById('bd-out'),prev=document.getElementById('bd-prev'),code=document.getElementById('bd-code'),msg=document.getElementById('bd-msg');
function go(){var m=(u.value||'').match(/whichparkwhen\.com\/([a-z-]+)\/([a-z0-9-]+)\/?/);if(!m){out.hidden=true;return;}var st=m[1],pk=m[2];if(['partners','phenomena','accessible','about','privacy','terms','national-parks-lists'].indexOf(st)>=0||pk==='map'||pk==='lists'){out.hidden=true;return;}
var page='https://whichparkwhen.com/'+st+'/'+pk+'/',img='https://whichparkwhen.com/badge/'+st+'/'+pk+'.svg';prev.innerHTML='<a href="'+page+'"><img src="'+img+'" width="300" height="88" alt="Best time to visit"></a>';
code.value='<a href="'+page+'"><img src="'+img+'" width="300" height="88" alt="Best time to visit — Which Park When" style="border:0"></a>';document.getElementById('bd-apply').href='/partners/?state='+st;out.hidden=false;}
u.addEventListener('input',go);var q=new URLSearchParams(location.search);if(q.get('state')&&q.get('park')){u.value='https://whichparkwhen.com/'+q.get('state')+'/'+q.get('park')+'/';go();}
document.getElementById('bd-copy').onclick=function(){code.select();try{navigator.clipboard.writeText(code.value);msg.textContent='Copied.';}catch(e){document.execCommand('copy');msg.textContent='Copied.';}};})();</script>"""
page("/partners/badge/", "Best-time-to-visit badge for your website — Which Park When", "A free embeddable badge showing the best months to visit the park near your business, linking to its month-by-month page.", badge_body, st={"slug":"florida","name":"Florida"}, index=True)

page("/partners/welcome/", "Welcome, partner — Which Park When", "Post-payment listing details for Which Park When partners.", welcome_body, st={"slug":"florida","name":"Florida"}, index=False, extra='<meta name="robots" content="noindex">')

page("/partners/preview/", "Partner listing preview — Which Park When", "Preview of a local partner listing on a Which Park When park page.", preview_body.replace("__PAY__", STRIPE_FOUNDING if STRIPE_PARTNER else "/partners/#apply").replace("__PAYLABEL__", "Confirm and start — $29/mo" if STRIPE_PARTNER else "Confirm — we'll send your payment link"), st={"slug":"florida","name":"Florida"}, index=False, extra='<meta name="robots" content="noindex">')

# ---------------- about / privacy / terms ----------------
zone_rows = "".join(f"<li><b>{esc(z['label'])}:</b> {esc(z['why'])}</li>" for z in ZONES.values())
about = f"""<div class="wrap"><section class="hero"><h1>About Which Park When</h1><div class="tagline">A planning tool built by someone trying to visit every state park in Florida — now covering all 50 states and the National Park Service.</div></section>
<div class="card"><h2>What this is</h2><p>Official park websites tell you what a park has. They don't tell you <em>when</em> it's worth the drive. Which Park When scores every park for every month — comfort, bugs, crowds, and whether the thing the park is famous for is actually happening — and measures the drive from wherever you live. It started as a personal checklist for Florida's 175 state parks and now covers {total_parks:,} parks nationwide.</p></div>
<div class="card"><h2>Where the data comes from</h2><ul class="plain">
<li><b>Florida:</b> park list, boundaries, entrances, acreage and counties from the Florida Department of Environmental Protection's public GIS data; hours, fees, amenities, alerts and descriptions from each park's official page at floridastateparks.org.</li>
<li><b>Other states:</b> the park list, coordinates, acreage and official links from Wikidata; features and fees extracted from each park's official state-agency page; short descriptions adapted from Wikipedia (CC BY-SA, linked on each page). Where a park's official page couldn't be read, the page says so and links to it.</li>
<li><b>Drive times:</b> road routing via OSRM / OpenStreetMap, from the home base you set (default: the state's largest city). Island parks route to the nearest launch point; add the ferry.</li>
<li><b>Month scores:</b> our own model. Each park is assigned a climate zone and a base curve for comfort, biting insects and crowds, then adjusted for what the park offers (swimming pushes summer up in cold states; waterfalls peak with snowmelt; winter sports flip the curve; hot springs favor cold months). Overall = comfort 35%, bugs 25%, activity fit 25%, crowds 15%. Rules of thumb, not forecasts.</li>
<li><b>Map:</b> OpenFreeMap tiles, © OpenStreetMap contributors.</li></ul></div>
<div class="card"><h2>The climate zones</h2><ul class="plain">{zone_rows}</ul></div>
<div class="card"><h2>Corrections</h2><p>Found something wrong or out of date? Email hello@whichparkwhen.com and it'll be fixed in the next data refresh.</p></div></div>"""
page("/about/", "About Which Park When — data sources and how the month scores work", "How Which Park When scores every state park by month, where the park data comes from, and how drive times are computed.", about, st={"slug":"florida","name":"Florida"})
privacy = """<div class="wrap"><section class="hero"><h1>Privacy policy</h1><div class="tagline">Last updated 2026-12-09</div></section><div class="card">
<h2>What we collect</h2><p>Which Park When does not require an account. Parks you mark as visited, your ratings and notes are stored only in your own browser (localStorage) and are never sent to our servers. Your chosen home base is stored there too; our analytics receive the town or ZIP you searched for and its location rounded to about 10 km (0.1°), never a street address.</p>
<h2>Third-party services</h2><p>When you set a home base, the place name you type is sent to OpenStreetMap's Nominatim geocoder and the resulting coordinates to the OSRM routing service, to compute drive times. Map tiles load from OpenFreeMap; fonts from Google Fonts; some park photos load from Wikimedia Commons. These services receive your IP address as part of a normal web request.</p>
<h2>Cookies, analytics and advertising</h2><p>We may use Google AdSense to show advertising. Google and its partners use cookies to serve ads based on your prior visits to this and other websites; you can opt out of personalized advertising at <a href="https://www.google.com/settings/ads" rel="noopener">Google Ads Settings</a> or <a href="https://www.aboutads.info" rel="noopener">aboutads.info</a>. If you choose "Essential only" in our cookie banner, ads are requested in non-personalized mode. Our own analytics use no cookies. We record which pages are viewed, the site you came from, your device type, a coarse location (country and state, from your network connection) and how the map is used (months, filters and parks picked, links clicked). Your IP address is not stored: to count unique visitors, it is combined with your browser type into a one-way code that changes every day, so a visitor cannot be followed from one day to the next. Third-party vendors' use of cookies is governed by their own privacy policies, including <a href="https://policies.google.com/technologies/partner-sites" rel="noopener">Google's</a>.</p>
<h2>Your choices</h2><p>You can clear everything we store by clearing your browser's site data for whichparkwhen.com. You can change your cookie choice by clearing that data, which brings the banner back.</p>
<h2>Children</h2><p>This site is not directed at children under 13 and we do not knowingly collect information from them.</p>
<h2>Contact</h2><p>hello@whichparkwhen.com</p></div></div>"""
terms = """<div class="wrap"><section class="hero"><h1>Terms of use</h1><div class="tagline">Last updated 2026-12-06</div></section><div class="card">
<p>Which Park When is a planning aid. Park hours, fees, closures, conditions and drive times change and can be wrong here; confirm with the park before you travel. Month scores are opinions generated from climate and park data, not forecasts or guarantees. Use the site at your own risk; we are not liable for trips planned with it.</p>
<p>Park names, official descriptions and data belong to their respective agencies. Short descriptions adapted from Wikipedia are available under CC BY-SA and linked to their source. Our original text, scores and design are © Which Park When; you may link to and quote briefly with attribution, but not republish pages wholesale.</p>
<p>Some links may be affiliate links, meaning we may earn a commission if you book or buy through them at no extra cost to you. Sponsored listings, where present, are labeled.</p>
<p>Contact: hello@whichparkwhen.com</p></div></div>"""
page("/terms/", "Terms of use — Which Park When", "Terms of use for whichparkwhen.com.", terms, st={"slug":"florida","name":"Florida"})
page("/privacy/", "Privacy — Which Park When", "Privacy policy for whichparkwhen.com.", privacy, st={"slug":"florida","name":"Florida"})

# ---------------- assets / sitemap / robots / headers ----------------
shutil.copytree(os.path.join(ROOT, "gen", "assets"), os.path.join(SITE, "assets"), dirs_exist_ok=True)
# legacy FL app at /map/ no longer needed; keep /data/fl.json
seen = []; [seen.append(u) for u in urls if u not in seen]
# Sitemap index: one child sitemap per state (first path segment), plus "site" for everything else.
# Search Console / Bing then report indexing per state instead of one 11k-URL blob.
groups = {}
for u in seen:
    seg = u[len(DOMAIN):].strip("/").split("/")[0] if u != DOMAIN + "/" else ""
    key = seg if seg and os.path.isdir(os.path.join(SITE, seg)) and os.path.exists(os.path.join(SITE, seg, "map", "index.html")) else "site"
    groups.setdefault(key, []).append(u)
os.makedirs(os.path.join(SITE, "sitemaps"), exist_ok=True)
# lastmod = the last date a page's *content* changed (gen/fingerprint.py), not the build date.
# gen/lastmod.json carries {path: [fingerprint, date]} between builds and is committed with the site;
# gen/changed.txt lists this build's changed URLs for scripts/indexnow_changed.py.
LM_PATH = os.path.join(ROOT, "gen", "lastmod.json")
LM = json.load(open(LM_PATH)) if os.path.exists(LM_PATH) else {}
changed = []
lastmod = {}
for u in seen:
    path = u[len(DOMAIN):] or "/"
    f = os.path.join(SITE, path.strip("/"), "index.html")
    if not os.path.exists(f): lastmod[u] = TODAY; continue
    fp = fingerprint(open(f, encoding="utf-8").read(), path)
    old = LM.get(path)
    if not old or old[0] != fp:
        LM[path] = [fp, TODAY]; changed.append(u)
    lastmod[u] = LM[path][1]
if not want:  # partial builds (one state) must not drop the other states' records
    LM = {k: v for k, v in LM.items() if DOMAIN + k in lastmod}
json.dump(dict(sorted(LM.items())), open(LM_PATH, "w"), separators=(",", ":"))
open(os.path.join(ROOT, "gen", "changed.txt"), "w").write("".join(u + "\n" for u in changed))
print(f"lastmod: {len(changed)} pages changed content this build")
def _urlset(us): return '<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(f"<url><loc>{u}</loc><lastmod>{lastmod[u]}</lastmod></url>" for u in us) + "</urlset>"
for key, us in groups.items():
    open(os.path.join(SITE, "sitemaps", f"{key}.xml"), "w").write(_urlset(us))
open(os.path.join(SITE, "sitemap.xml"), "w").write('<?xml version="1.0" encoding="UTF-8"?><sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(f"<sitemap><loc>{DOMAIN}/sitemaps/{k}.xml</loc><lastmod>{max(lastmod[u] for u in groups[k])}</lastmod></sitemap>" for k in sorted(groups)) + "</sitemapindex>")
print(f"sitemap index: {len(groups)} child sitemaps, {len(seen)} urls")
if os.path.exists(os.path.join(ROOT, "gen", "404.html")): open(os.path.join(SITE, "404.html"), "w").write(open(os.path.join(ROOT, "gen", "404.html")).read())
# IndexNow key file (Bing/Yandex/etc. verify ownership by fetching /<key>.txt)
_IK = open(os.path.join(os.path.dirname(__file__), "indexnow_key.txt")).read().strip()
open(os.path.join(SITE, _IK + ".txt"), "w").write(_IK)
open(os.path.join(SITE, "ads.txt"), "w").write(("google.com, " + ADSENSE_CLIENT.replace("ca-", "") + ", DIRECT, f08c47fec0942fa0\n") if ADSENSE_CLIENT else "")
open(os.path.join(SITE, "robots.txt"), "w").write(f"User-agent: *\nAllow: /\nDisallow: /admin/\nSitemap: {DOMAIN}/sitemap.xml\n")
# private analytics dashboard (served by the Worker behind ADMIN_KEY; never in the sitemap)
os.makedirs(os.path.join(SITE, "admin"), exist_ok=True)
shutil.copy(os.path.join(ROOT, "gen", "admin_dashboard.html"), os.path.join(SITE, "admin", "index.html"))
# build id: lets scripts/indexnow_changed.py wait until this build is live before pinging IndexNow
import hashlib
open(os.path.join(SITE, "build.txt"), "w").write(hashlib.sha1(open(LM_PATH, "rb").read()).hexdigest()[:12] + "\n")
open(os.path.join(SITE, "_headers"), "w").write("/*\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: strict-origin-when-cross-origin\n/data/*\n  Cache-Control: public, max-age=3600\n/badge/*\n  Cache-Control: public, max-age=86400\n  Access-Control-Allow-Origin: *\n/assets/img/*\n  Cache-Control: public, max-age=2592000\n")
REPS = ["cruz"]
open(os.path.join(SITE, "_redirects"), "w").write("/map/ /florida/map/ 301\n/map /florida/map/ 301\n" + "".join(f"/join/{r} /partners/?ref={r} 302\n/join/{r}/ /partners/?ref={r} 302\n" for r in REPS))
print(f"built {len(seen)} pages for {len(summaries)} states ({total_parks} parks) → {SITE}")
for s in summaries: print(f"  {s['abbr']}: {s['n']} parks, {s['cols']} lists")
