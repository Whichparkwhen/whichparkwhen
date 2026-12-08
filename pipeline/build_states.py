"""Build per-state park datasets in the Florida schema: data/states/<ab>.json
Usage: python3 pipeline/build_states.py [ST ...]   (no args = all states except FL, which has its own richer builder)
"""
import json, os, re, sys, math, collections, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from features import extract
from seasons import zone_for, score, ZONES

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MONTHS = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
master = json.load(open(f"{ROOT}/data/national/master.json"))
ACCESS = json.load(open(f"{ROOT}/data/national/access.json")) if os.path.exists(f"{ROOT}/data/national/access.json") else {}
OVR = {k: v for k, v in json.load(open(f"{ROOT}/data/overrides.json")).items() if not k.startswith("_")}
for p in master:
    o = OVR.get(p["qid"])
    if o:
        for k in ("state_abbr", "state", "name", "website"):
            if k in o: p[k] = o[k]
cities = json.load(open(f"{ROOT}/data/national/cities.json"))
STATES = {p["state_abbr"]: p["state"] for p in master if p["state_abbr"]}
want = set(a.upper() for a in sys.argv[1:]) or (set(STATES) - {"FL"})
os.makedirs(f"{ROOT}/data/states", exist_ok=True)

def slugify(s): return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", s.lower())).strip("-")
def hav(a, b, c, d):
    p = math.pi/180; x = 0.5 - math.cos((c-a)*p)/2 + math.cos(a*p)*math.cos(c*p)*(1-math.cos((d-b)*p))/2
    return 3958.8*2*math.asin(math.sqrt(x))

# ---- load enrichment, strip per-host boilerplate (8-grams shared by >=40% of that host's pages) ----
enrich = {}
for p in master:
    f = f"{ROOT}/data/national/enrich/{p['qid']}.json"
    if os.path.exists(f): enrich[p["qid"]] = json.load(open(f))
byhost = collections.defaultdict(list)
for p in master:
    e = enrich.get(p["qid"]);
    if e and e.get("site_text") and p.get("website"):
        byhost[urllib.parse.urlparse(p["website"]).netloc.lower().removeprefix("www.")].append(p["qid"])
BOILER = {}
for host, qids in byhost.items():
    if len(qids) < 4: continue
    df = collections.Counter()
    for q in qids:
        w = enrich[q]["site_text"].split()
        df.update(set(" ".join(w[i:i+8]) for i in range(max(0, len(w)-7))))
    BOILER[host] = {g for g, c in df.items() if c >= max(3, 0.4*len(qids))}
def clean_text(p):
    e = enrich.get(p["qid"]) or {}
    t = e.get("site_text") or ""
    if not t or not p.get("website"): return t
    host = urllib.parse.urlparse(p["website"]).netloc.lower().removeprefix("www.")
    bl = BOILER.get(host)
    if not bl: return t
    w = t.split(); keep = [True]*len(w)
    for i in range(max(0, len(w)-7)):
        if " ".join(w[i:i+8]) in bl:
            for j in range(i, i+8): keep[j] = False
    return " ".join(x for x, k in zip(w, keep) if k)

from fees import fee_for
FEE_RX = re.compile(r"\$\s?(\d{1,3}(?:\.\d\d)?)\s*(?:per|/)\s*(vehicle|car|person|adult|day|carload)", re.I)
def fee_of(text):
    m = FEE_RX.search(text)
    if not m:
        if re.search(r"\bfree\b.{0,30}\b(admission|entry|entrance|day use)|\b(admission|entry|entrance|day use)\b.{0,30}\bfree\b|no (entrance|entry|day[- ]use) fee", text, re.I): return "Free", 0.0
        return "", None
    return f"${m.group(1)} per {m.group(2).lower()}", float(m.group(1))

def first_sentences(t, n=2, maxlen=360):
    if not t: return ""
    s = re.split(r"(?<=[.!?])\s+", t.strip())
    out = " ".join(s[:n])
    return out if len(out) <= maxlen else out[:maxlen].rsplit(" ", 1)[0] + "…"

DISPLAY = {"RV":"RV sites","OHV":"OHV / ATV trails","snorkel/dive":"Snorkeling / diving","boat ramp":"Boat ramp","visitor center":"Visitor center",
           "winter sports":"Winter sports","hot springs":"Hot springs","pet friendly":"Pets allowed","disc golf":"Disc golf","boat tours":"Boat tours",
           "dark skies":"Dark skies","fall foliage":"Fall color","mountain biking":"Mountain biking","scenic drive":"Scenic drive / overlooks","wildlife viewing":"Wildlife viewing"}
EXP_TAGS = ["hiking","biking","mountain biking","paddling","fishing","swimming","snorkel/dive","tubing","equestrian","climbing","hunting","OHV","winter sports","boat tours","wildlife viewing","scenic drive","dark skies","disc golf","golf","picnicking"]
AM_TAGS = ["camping","RV","cabins","lodge","beach","boat ramp","marina","playground","visitor center","museum","lighthouse","hot springs","springs","cave","waterfall"]

for ab in sorted(want):
    st_name = STATES[ab]
    top = cities.get(st_name, [])
    home = top[0] if top else None
    seen = set(); parks = []
    for p in master:
        if p["state_abbr"] != ab: continue
        key = re.sub(r"\W+", "", p["name"].lower())
        if key in seen: continue
        seen.add(key)
        e = enrich.get(p["qid"]) or {}
        text = clean_text(p); wiki = e.get("wiki_extract") or ""
        full = e.get("wiki_full") or ""
        tags = extract(p["name"], text + ("\n" + full if len(text) < 600 else ""), wiki, p.get("types"))
        o = OVR.get(p["qid"], {})
        tags = [t for t in tags if t not in o.get("tags_remove", [])] + [t for t in o.get("tags_add", []) if t not in tags]
        acc = ACCESS.get(p["qid"])
        if acc and (acc.get("features") or acc.get("note")) and "accessible" not in tags: tags.append("accessible")
        zone = zone_for(ab, p["lat"], p["lon"])
        months, notes = score(zone, tags, p["lat"])
        ov = months["overall"]; order = sorted(range(12), key=lambda i: -ov[i])
        best = [MONTHS[i] for i in sorted(order[:3])]
        fee_txt, fee_num, fee_src = fee_for(ab, text)
        # region = nearest big city area (<= 90 mi) else compass quadrant of the state
        reg = None; dist = None
        if top:
            dcity = min(((hav(p["lat"], p["lon"], c["lat"], c["lon"]), c) for c in top), key=lambda x: x[0])
            if dcity[0] <= 90: reg = f"{dcity[1]['name']} area"
        if home: dist = hav(p["lat"], p["lon"], home["lat"], home["lon"])
        if not reg:
            lats = [q["lat"] for q in master if q["state_abbr"] == ab]; lons = [q["lon"] for q in master if q["state_abbr"] == ab]
            la0, la1 = min(lats), max(lats); lo0, lo1 = min(lons), max(lons)
            ns = ["South","Central","North"][min(2, int(3*(p["lat"]-la0)/max(1e-6, la1-la0)))]
            ew = ["west","central","east"][min(2, int(3*(p["lon"]-lo0)/max(1e-6, lo1-lo0)))]
            if ns == "Central" and ew == "central": reg = f"Central {ab}"
            elif ns == "Central": reg = f"{ew.capitalize()} {ab}"
            elif ew == "central": reg = f"{ns} {ab}"
            else: reg = f"{ns}{ew} {ab}"
        acres = p.get("area_acres")
        status = e.get("site_status")
        hours = ""
        hm = re.search(r"((?:open )?(?:daily|year[- ]round|dawn to dusk|sunrise to sunset|\d{1,2}(?::\d\d)?\s?(?:a\.?m\.?|am)\s?(?:to|-|–)\s?(?:\d{1,2}(?::\d\d)?\s?(?:p\.?m\.?|pm)|sunset|dusk)))", text, re.I)
        if hm: hours = hm.group(1).strip().capitalize()
        rec = {
            "id": p["qid"], "slug": slugify(p["name"]), "name": p["name"], "county": "", "region": reg,
            "lat": p["lat"], "lon": p["lon"], "address": "", "url": p.get("website") or p.get("article") or "",
            "acres": acres, "access": "Open" if str(status) == "200" or not p.get("website") else "Open (site check pending)",
            "tagline": "", "hours": hours, "fees": fee_txt, "fee_num": fee_num, "fee_source": fee_src, "alert": "",
            "intro": first_sentences(wiki), "intro_src": "wikipedia" if wiki else "",
            "image": e.get("wiki_image") or "",
            "experiences": [DISPLAY.get(t, t.capitalize()) for t in EXP_TAGS if t in tags],
            "amenities": [DISPLAY.get(t, t.capitalize()) for t in AM_TAGS if t in tags],
            "tags": tags, "zone": zone, "zone_label": ZONES[zone]["label"],
            "months": months, "best_months": best, "season_notes": notes,
            "straight_miles": round(dist) if dist is not None else None,
            "drive_miles": round(dist*1.25) if dist is not None else None,
            "drive_min": round(dist*1.25/48*60) if dist is not None else None,
            "tier": ("Day trip" if dist is not None and dist*1.25 <= 90 else "Long day" if dist is not None and dist*1.25 <= 160 else "Overnight"),
            "counts": True, "wikipedia": p.get("article") or "", "inception": p.get("inception"),
            "accessibility": ACCESS.get(p["qid"]),
        }
        parks.append(rec)
    parks.sort(key=lambda r: r["name"])
    out = {"abbr": ab, "name": st_name, "slug": slugify(st_name), "default_home": home["name"] if home else "", "default_home_ll": [home["lat"], home["lon"]] if home else None,
           "cities": top, "parks": parks}
    json.dump(out, open(f"{ROOT}/data/states/{ab.lower()}.json", "w"), separators=(",", ":"))
    n_site = sum(1 for p in parks if enrich.get(p["id"], {}).get("site_text"))
    n_wiki = sum(1 for p in parks if p["intro"])
    print(f"{ab}: {len(parks)} parks, site text {n_site}, wiki {n_wiki}, fees {sum(1 for p in parks if p['fee_num'] is not None)}, zones {collections.Counter(p['zone'] for p in parks).most_common(3)}")
