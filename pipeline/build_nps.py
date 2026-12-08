"""Build the National Park Service dataset in the state schema: data/states/np.json (slug national-parks)."""
import json, os, re, sys, math, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from features import extract
from seasons import zone_for, score, ZONES
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MONTHS = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
raw = json.load(open(f"{ROOT}/data/national/nps_parks.json"))["data"]
cities = json.load(open(f"{ROOT}/data/national/cities.json"))
ABBR = {"Alabama":"AL","Alaska":"AK","Arizona":"AZ","Arkansas":"AR","California":"CA","Colorado":"CO","Connecticut":"CT","Delaware":"DE","Florida":"FL","Georgia":"GA","Hawaii":"HI","Idaho":"ID","Illinois":"IL","Indiana":"IN","Iowa":"IA","Kansas":"KS","Kentucky":"KY","Louisiana":"LA","Maine":"ME","Maryland":"MD","Massachusetts":"MA","Michigan":"MI","Minnesota":"MN","Mississippi":"MS","Missouri":"MO","Montana":"MT","Nebraska":"NE","Nevada":"NV","New Hampshire":"NH","New Jersey":"NJ","New Mexico":"NM","New York":"NY","North Carolina":"NC","North Dakota":"ND","Ohio":"OH","Oklahoma":"OK","Oregon":"OR","Pennsylvania":"PA","Rhode Island":"RI","South Carolina":"SC","South Dakota":"SD","Tennessee":"TN","Texas":"TX","Utah":"UT","Vermont":"VT","Virginia":"VA","Washington":"WA","West Virginia":"WV","Wisconsin":"WI","Wyoming":"WY","District of Columbia":"DC"}
NAME = {v: k for k, v in ABBR.items()}
# top US metros for "near a city" lists
allc = [dict(c, state=s) for s, cs in cities.items() for c in cs]
top = sorted(allc, key=lambda c: -c["pop"])[:25]
ACT_TAG = {"Hiking":"hiking","Front-Country Hiking":"hiking","Backcountry Hiking":"hiking","Biking":"biking","Road Biking":"biking","Mountain Biking":"mountain biking",
           "Camping":"camping","Backcountry Camping":"camping","Car or Front Country Camping":"camping","RV Camping":"RV","Group Camping":"camping","Canoe or Kayak Camping":"camping",
           "Fishing":"fishing","Freshwater Fishing":"fishing","Fly Fishing":"fishing","Saltwater Fishing":"fishing","Paddling":"paddling","Kayaking":"paddling","Canoeing":"paddling","Stand Up Paddleboarding":"paddling",
           "Boating":"boat ramp","Boat Tour":"boat tours","Swimming":"swimming","Snorkeling":"snorkel/dive","SCUBA Diving":"snorkel/dive","Tubing":"tubing",
           "Horseback Riding":"equestrian","Horse Trekking":"equestrian","Skiing":"winter sports","Cross-Country Skiing":"winter sports","Snowshoeing":"winter sports","Snowmobiling":"winter sports","Sledding":"winter sports","Ice Skating":"winter sports",
           "Climbing":"climbing","Rock Climbing":"climbing","Hunting":"hunting","Hunting and Gathering":"hunting","Auto and ATV":"scenic drive","Scenic Driving":"scenic drive","Self-Guided Tours - Auto":"scenic drive","Off-Road Driving":"OHV",
           "Astronomy":"dark skies","Stargazing":"dark skies","Wildlife Watching":"wildlife viewing","Birdwatching":"wildlife viewing","Museum Exhibits":"museum","Living History":"historic","Picnicking":"picnicking",
           "Playground":"playground","Caving":"cave","Hot Springs":"hot springs","Beachcombing":"beach","Surfing":"beach","Lodging":"lodge","Dog Sledding":"winter sports"}
# A "national park" is the flagship designation. Two units are oddly named: American Samoa
# (no designation in the NPS feed) and Redwood ("National and State Parks").
# ---- NPS visitor-use statistics (IRMA Stats, monthly Recreation Visits, 3-year average) ----
import csv as _csv, collections as _c
VISITS = {}
try:
    _v = _c.defaultdict(lambda: _c.defaultdict(list)); _yrs = set()
    for _r in _csv.DictReader(open(f"{ROOT}/data/national/nps_visits_raw.csv", encoding="utf-8-sig")):
        _code = _r["UnitCode"].strip().upper(); _m = int(_r["Month"]); _yrs.add(_r["Year"])
        _v[_code][_m].append(int((_r["RecreationVisits"] or "0").replace(",", "") or 0))
    for _code, _mm in _v.items():
        monthly = [round(sum(_mm.get(i, [0])) / max(1, len(_mm.get(i, [0])))) for i in range(1, 13)]
        annual = sum(monthly); peak = max(monthly)
        if annual < 1000 or peak == 0: continue
        pk = monthly.index(peak); qt = min(range(12), key=lambda i: monthly[i])
        VISITS[_code] = {"annual": annual, "monthly": monthly, "peak": pk, "quiet": qt,
                         "years": f"{min(_yrs)}–{max(_yrs)}", "source": "NPS Visitor Use Statistics (IRMA), average of " + f"{min(_yrs)}–{max(_yrs)}"}
except FileNotFoundError:
    pass

def apply_visits(code, months, notes):
    """Replace climate-guessed crowds with real visitation; flag effectively-closed months."""
    d = VISITS.get(code)
    if not d: return None
    peak = max(d["monthly"]); closed = []
    for i in range(12):
        r = d["monthly"][i] / peak
        months["crowds"][i] = 1 if r >= 0.85 else 2 if r >= 0.6 else 3 if r >= 0.4 else 4 if r >= 0.2 else 5
        if r < 0.10 and d["annual"] >= 50000: closed.append(i)
    for i in range(12):
        months["overall"][i] = round(0.35*months["comfort"][i] + 0.25*months["bugs"][i] + 0.25*months["activity"][i] + 0.15*months["crowds"][i], 2)
        cap = {1: 2.6, 2: 3.4}.get(months["comfort"][i], 5)
        months["overall"][i] = min(months["overall"][i], cap)
        if i in closed: months["overall"][i] = min(months["overall"][i], 2.4)
    if closed:
        notes.append("Visitation in " + ", ".join(MONTHS[i] for i in closed) + " is under 10% of the peak month — much of the park is closed, snowed in or running on winter hours then. Check nps.gov before planning a trip in those months.")
    return d

def is_national_park(r):
    d, n = r.get("designation", ""), r.get("fullName", r.get("name", ""))
    if "Parkway" in d or "Parkway" in n: return False
    if "National Park" in d: return True
    return n in ("National Park of American Samoa", "Redwood National and State Parks")

def slugify(s): return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", s.lower())).strip("-")
def hav(a, b, c, d):
    p = math.pi/180; x = 0.5 - math.cos((c-a)*p)/2 + math.cos(a*p)*math.cos(c*p)*(1-math.cos((d-b)*p))/2
    return 3958.8*2*math.asin(math.sqrt(x))
DISPLAY = {"RV":"RV sites","OHV":"OHV / ATV trails","snorkel/dive":"Snorkeling / diving","boat ramp":"Boating","visitor center":"Visitor center","winter sports":"Winter sports","hot springs":"Hot springs","pet friendly":"Pets allowed","boat tours":"Boat tours","dark skies":"Dark skies","fall foliage":"Fall color","mountain biking":"Mountain biking","scenic drive":"Scenic drive / overlooks","wildlife viewing":"Wildlife viewing"}
EXP_TAGS = ["hiking","biking","mountain biking","paddling","fishing","swimming","snorkel/dive","tubing","equestrian","climbing","hunting","OHV","winter sports","boat tours","wildlife viewing","scenic drive","dark skies","picnicking"]
AM_TAGS = ["camping","RV","cabins","lodge","beach","boat ramp","marina","playground","visitor center","museum","lighthouse","hot springs","cave","waterfall"]
parks = []
for r in raw:
    if not r.get("latitude") or not r.get("longitude"): continue
    lat, lon = float(r["latitude"]), float(r["longitude"])
    sts = [s for s in r["states"].split(",") if s]
    st = sts[0] if sts else ""
    acts = [a["name"] for a in r.get("activities", [])]
    text = " ".join([r.get("description",""), r.get("weatherInfo",""), " ".join(acts), " ".join(t["name"] for t in r.get("topics", []))])
    tags = extract(r["fullName"], text, "", [r.get("designation","")])
    for a in acts:
        t = ACT_TAG.get(a)
        if t and t not in tags: tags.append(t)
    if r.get("designation","").startswith("National Park") and "visitor center" not in tags: tags.append("visitor center")
    if "Pets" in " ".join(t["name"] for t in r.get("topics", [])) and "pet friendly" not in tags: pass
    water = bool({"beach","swimming","boat ramp","paddling","waterfall","snorkel/dive","tubing","lighthouse","hot springs"} & set(tags))
    if water and "water views" not in tags: tags.append("water views")
    if ("Junior Ranger Program" in acts or "visitor center" in tags) and "family friendly" not in tags: tags.append("family friendly")
    zone = zone_for(st if st in NAME else "CO", lat, lon) if st not in ("DC","PR","VI","GU","AS","MP") else ("humid_subtropical" if st=="DC" else "tropical")
    months, notes = score(zone, tags, lat)
    visits = apply_visits(r["parkCode"].upper(), months, notes)
    ov = months["overall"]; order = sorted(range(12), key=lambda i: -ov[i]); best = [MONTHS[i] for i in sorted(order[:3])]
    fees = r.get("entranceFees") or []
    fee_num = None; fee_txt = ""
    if fees:
        try: fee_num = float(fees[0]["cost"]); fee_txt = ("Free" if fee_num == 0 else f"${fee_num:g}") + " — " + fees[0].get("title","")
        except Exception: pass
    hours = ""
    oh = r.get("operatingHours") or []
    if oh and oh[0].get("standardHours"):
        sh = oh[0]["standardHours"]; vals = set(sh.values())
        hours = (list(vals)[0] if len(vals) == 1 else "Varies by day; see official page") or ""
    img = (r.get("images") or [{}])[0]
    dcity = min(((hav(lat, lon, c["lat"], c["lon"]), c) for c in top), key=lambda x: x[0])
    region = NAME.get(st, st or "Territories")
    nearest = f"{dcity[1]['name']} area" if dcity[0] <= 90 else None
    parks.append({
        "id": "nps-" + r["parkCode"], "slug": slugify(r["fullName"]), "name": r["fullName"], "county": "", "region": region, "state_list": sts,
        "lat": lat, "lon": lon, "address": ", ".join(x for x in [(r.get("addresses") or [{}])[0].get("city",""), (r.get("addresses") or [{}])[0].get("stateCode","")] if x),
        "url": r["url"], "acres": None, "access": "Open", "tagline": r.get("designation",""), "hours": hours, "fees": fee_txt, "fee_num": fee_num, "alert": "",
        "intro": (r.get("description") or "")[:600], "intro_src": "nps", "image": img.get("url",""), "image_credit": img.get("credit",""),
        "experiences": [DISPLAY.get(t, t.capitalize()) for t in EXP_TAGS if t in tags], "amenities": [DISPLAY.get(t, t.capitalize()) for t in AM_TAGS if t in tags],
        "tags": tags, "zone": zone, "zone_label": ZONES[zone]["label"], "designation": r.get("designation",""), "nearest_city": nearest,
        "months": months, "best_months": best, "season_notes": notes + ([r["weatherInfo"][:300].rsplit(". ",1)[0] + "."] if r.get("weatherInfo") and len(r["weatherInfo"]) > 60 else []),
        "straight_miles": None, "drive_miles": None, "drive_min": None, "tier": "Unknown", "counts": is_national_park(r), "visits": visits, "designation": r.get("designation","") or "National Park",
        "wikipedia": "", "inception": None,
        "accessibility": {"features": [], "note": "", "url": f"https://www.nps.gov/{r['parkCode']}/planyourvisit/accessibility.htm"},
    })
parks.sort(key=lambda p: p["name"])
out = {"abbr": "NP", "name": "National Park Service", "slug": "national-parks", "default_home": "Denver", "default_home_ll": [39.7392, -104.9903],
       "cities": [{"name": c["name"], "lat": c["lat"], "lon": c["lon"], "pop": c["pop"]} for c in top], "parks": parks}
os.makedirs(f"{ROOT}/data/states", exist_ok=True)
json.dump(out, open(f"{ROOT}/data/states/np.json", "w"), separators=(",", ":"))
print(len(parks), "NPS units;", sum(1 for p in parks if p["counts"]), "headline National Parks;", collections.Counter(p["zone"] for p in parks).most_common(4))
