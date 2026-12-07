import csv, json, re, math

E = ["Bicycling","Birding","Geo-Seeking","Hiking","Paddling","Picnicking","Weddings","Wildlife Viewing","Boating","Camping, Primitive Group","Fishing","Scuba Diving","Snorkeling","Swimming","Tours","Walking and Running","Reunions and Gatherings","Horseback Riding","Roller Blading","Camping","Star Gazing","Camping Equestrian","Camping Primitive","Glamping","Shelling","Surfing","Tubing","Mountain Biking","Camping Boat","Boat Tours","Camping, Devel. Group"]
A = ["Accessible Amenities","Historic Site","Interpretive Exhibit","Nature Trail","Picnic Pavilion","Restroom Facilities","Cabins","Canoe Kayak Launch","Parking","Pets","Playground","Water Fountain","Gardens","Meetings and Retreats","Visitor Center","Equestrian Trail","Campgrounds","Boat Ramp","Campfire Circles","Dump Station","Recycling","RV","Shower Station","Beach","Laundry","Museum","Wheelchair Accessible","Concession and Restaurant","Mountain Bike Trail","Amphitheater","Fort","Lighthouse","Lodge"]

PANHANDLE = {"Escambia","Santa Rosa","Okaloosa","Walton","Holmes","Washington","Bay","Jackson","Calhoun","Gulf","Liberty","Franklin","Gadsden","Leon","Wakulla","Jefferson"}
NORTH = {"Madison","Taylor","Hamilton","Suwannee","Lafayette","Dixie","Columbia","Baker","Nassau","Duval","Clay","St. Johns","Putnam","Bradford","Union","Alachua","Gilchrist","Levy","Marion","Flagler"}
CENTRAL = {"Volusia","Lake","Seminole","Orange","Osceola","Polk","Sumter","Citrus","Hernando","Pasco","Pinellas","Hillsborough","Manatee","Sarasota","Hardee","Highlands","Brevard"}
TREASURE = {"Indian River","St. Lucie","Martin","Okeechobee"}
SOUTH = {"Palm Beach","Broward","Miami-Dade","Collier","Lee","Charlotte","Glades","Hendry","DeSoto"}

def region(county):
    c = county.split(",")[0].strip()
    if c == "Monroe": return "Florida Keys"
    if c in PANHANDLE: return "Panhandle"
    if c in NORTH: return "North Florida"
    if c in CENTRAL: return "Central Florida"
    if c in TREASURE: return "Treasure Coast"
    if c in SOUTH: return "South Florida"
    return "Other"

rows = list(csv.DictReader(open("data/parks_fdep.tsv"), delimiter="\t"))
scr = {}
for i in (1,2,3,4):
    for line in open(f"data/scrape_{i}.txt"):
        line = line.rstrip("\n")
        if not line: continue
        p = line.split("|")
        assert len(p) == 8, (i, p[0], len(p))
        scr[p[0]] = dict(sub=p[1], hours=p[2], fees=p[3],
                         exp=[E[int(x)] for x in p[4].split(",") if x != ""],
                         am=[A[int(x)] for x in p[5].split(",") if x != ""],
                         alert=p[6], intro=p[7])
drive = json.load(open("data/drive.json"))

HOME = (27.2542, -80.2298)
def hav(a, b):
    R = 3958.8
    la1, lo1, la2, lo2 = map(math.radians, [a[0], a[1], b[0], b[1]])
    d = math.sin((la2-la1)/2)**2 + math.cos(la1)*math.cos(la2)*math.sin((lo2-lo1)/2)**2
    return 2*R*math.asin(math.sqrt(d))

MONTHS = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
COMFORT = {
    "south":   [5,5,5,4,3,2,1,1,2,3,4,5],
    "central": [4,5,5,5,3,2,1,1,2,4,5,4],
    "north":   [3,4,5,5,4,2,1,1,3,5,5,3],
}
BUGS_BASE = [5,5,4,4,3,2,1,1,1,3,4,5]

def fee_num(s):
    # entrance fee first; 'no entrance fee' wins over pavilion/boat/other prices mentioned later
    if re.search(r"no (entrance |park entry |entry |admission )?fee|free (admission|entry|entrance)", s, re.I): return 0.0
    m = re.search(r"\$(\d+(?:\.\d+)?)\s*(?:per|/)\s*(vehicle|car|person|adult|pedestrian|bicyclist|single)", s, re.I) or re.search(r"\$(\d+(?:\.\d+)?)", s)
    if m: return float(m.group(1))
    return None

parks = []
for r in rows:
    u = r["unit"]
    s = scr.get(u, dict(sub="", hours="", fees="", exp=[], am=[], alert="", intro=""))
    name = r["name"]; county = r["county"]; intro = s["intro"]; lo = (name + " " + intro + " " + s["sub"]).lower()
    exp, am = set(s["exp"]), set(s["am"])
    lat, lon = float(r["lat"]), float(r["lon"])
    reg = region(county)
    zone = "south" if lat < 27.6 else ("central" if lat < 29.4 else "north")

    is_beach = "Beach" in am or bool(re.search(r"\bbeach", name.lower()))
    is_spring = bool(re.search(r"\bsprings?\b", name.lower())) or bool(re.search(r"spring-fed|magnitude spring|spring run|springs? (bubbl|flow|produc|feed)|degree[s]? (water|spring)|swimming hole", lo))
    is_spring = is_spring and bool(exp & {"Swimming","Tours","Boat Tours","Snorkeling","Scuba Diving","Tubing"})
    is_trail = bool(re.search(r"\b(trail|greenway)\b", name.lower()))
    is_historic = ("Historic Site" in am or "Museum" in am or "Fort" in am) and len(exp & {"Camping","Swimming","Paddling","Hiking","Bicycling"}) <= 2
    is_preserve = bool(re.search(r"preserve|reserve", name.lower()))
    boat_only = bool(re.search(r"accessible only by (private )?boat|only by boat|by boat or (park )?ferry|accessible only by water|offshore", lo + " " + r["address"].lower())) and not (re.search(r"\$\d+ per vehicle", s["fees"]) and "Parking" in am)
    is_keys = reg == "Florida Keys"
    is_swamp = bool(re.search(r"mangrove|swamp|marsh|prairie|everglade|strand|bayou", lo))
    manatee = bool(re.search(r"manatee(?!s? (county|river|springs state))", re.sub(r"manatee county|manatee river|lake manatee", "", lo))) and u not in ("S00088","S00115","S00035","S00279","S00280")
    snorkel = "Snorkeling" in exp or "Scuba Diving" in exp
    camping = bool(exp & {"Camping","Camping Primitive","Camping Equestrian","Glamping","Camping Boat","Camping, Primitive Group","Camping, Devel. Group"}) or "Campgrounds" in am
    cabins = "Cabins" in am or "Lodge" in am
    rv = "RV" in am
    pets = "Pets" in am
    closed = r["access"] == "Closed" or "not open to the public" in s["hours"]
    restricted = "Prior Arrangement" in r["access"]

    # seasonal scoring
    comfort = COMFORT[zone][:]
    if is_spring:
        comfort = [max(c, 4) if 5 <= i <= 7 else (max(c, 3) if i in (4, 8) else c) for i, c in enumerate(comfort)]
    bugs = BUGS_BASE[:]
    if is_swamp or is_keys or is_preserve:
        bugs = [max(1, b - (1 if 4 <= i <= 9 else 0)) for i, b in enumerate(bugs)]
    if (is_beach and not is_swamp) or is_spring:
        bugs = [min(5, b + (1 if 4 <= i <= 9 else 0)) for i, b in enumerate(bugs)]
    if is_spring:
        crowds = [5,5,4,4,3,1,1,1,3,4,5,5]
    elif is_beach and reg == "Panhandle":
        crowds = [5,5,2,4,3,1,1,2,4,4,5,5]
    elif is_beach or is_keys:
        crowds = [2,2,2,3,4,4,4,4,5,4,3,3] if zone == "south" else [4,4,3,4,3,2,2,3,5,5,5,4]
    elif is_historic or is_trail:
        crowds = [4,4,4,5,5,5,5,5,5,5,5,4] if zone != "south" else [3,3,3,4,5,5,5,5,5,5,4,4]
    else:
        crowds = [3,3,3,4,5,5,5,5,5,5,4,4] if zone == "south" else [4,4,4,5,5,5,5,5,5,5,5,4]
    act = [3]*12; notes = []
    if is_spring:
        for i in (5,6,7): act[i] += 2
        for i in (4,8): act[i] += 1
        notes.append("Spring water is ~72°F year-round: best for swimming Jun–Aug when the air is hot")
    if manatee:
        for i in (10,11,0,1,2): act[i] += 2
        notes.append("Manatee season: Nov–Mar (peak Dec–Feb cold snaps)")
    if is_beach:
        for i in (4,5,6,7,8,9): act[i] += 1
        if zone == "north":
            for i in (11,0,1): act[i] -= 1
            notes.append("Gulf/North Atlantic water is chilly Dec–Feb")
        if reg in ("Treasure Coast","South Florida","Central Florida","Panhandle") and lon > -83:
            notes.append("Sea turtle nesting Mar–Oct (peak Jun–Jul); some beaches restrict lights/access at night")
    if snorkel and (is_keys or zone == "south"):
        for i in (4,5,6,7): act[i] += 1
        notes.append("Calmest, clearest water for snorkel/dive May–Aug")
    if exp & {"Hiking","Bicycling","Horseback Riding","Mountain Biking","Walking and Running"} and not is_spring:
        for i in (10,11,0,1,2): act[i] += 1
    if "Birding" in exp:
        for i in (2,3,8,9): act[i] += 1
        notes.append("Spring (Mar–Apr) and fall (Sep–Oct) bird migration")
    if "Camping" in exp or "Campgrounds" in am:
        notes.append("Campgrounds book up ~11 months out for Jan–Mar; reserve early")
    if is_beach or is_keys or "Boating" in exp or boat_only:
        act[8] -= 1; act[9] -= 0
        notes.append("Peak hurricane season Aug–Oct; check forecasts for coastal trips")
    if is_keys:
        notes.append("Keys are packed and pricey Dec–Apr; summer is hot, buggy but quiet")
    if "Star Gazing" in exp:
        notes.append("Dark skies: best in the dry, clear winter months")
    act = [max(1, min(5, a)) for a in act]
    overall = [round(0.35*comfort[i] + 0.25*bugs[i] + 0.15*crowds[i] + 0.25*act[i], 2) for i in range(12)]
    best = sorted(range(12), key=lambda i: -overall[i])[:3]
    best_months = [MONTHS[i] for i in sorted(best)]

    d = drive.get(u, [None, None])
    gc = round(hav(HOME, (lat, lon)))
    mins = d[1]
    if mins is None: tier = "Unknown"
    elif mins <= 90: tier = "Day trip"
    elif mins <= 180: tier = "Long day / overnight"
    elif mins <= 300: tier = "Weekend"
    else: tier = "Road trip"

    tags = []
    if is_beach: tags.append("beach")
    if is_spring: tags.append("springs")
    if is_historic: tags.append("historic")
    if is_trail: tags.append("trail")
    if is_preserve: tags.append("preserve")
    if boat_only: tags.append("boat access only")
    if is_keys: tags.append("keys")
    if manatee: tags.append("manatees")
    if camping: tags.append("camping")
    if cabins: tags.append("cabins")
    if rv: tags.append("RV")
    if pets: tags.append("pet friendly")
    if snorkel: tags.append("snorkel/dive")
    if "Paddling" in exp or "Canoe Kayak Launch" in am: tags.append("paddling")
    if "Fishing" in exp: tags.append("fishing")
    if "Hiking" in exp: tags.append("hiking")
    if "Bicycling" in exp or "Mountain Biking" in exp: tags.append("biking")
    if "Horseback Riding" in exp: tags.append("equestrian")
    if "Swimming" in exp: tags.append("swimming")
    if "Tubing" in exp: tags.append("tubing")
    if "Boat Tours" in exp or "Tours" in exp: tags.append("tours")
    family = "Playground" in am or (("Swimming" in exp or is_beach) and "Restroom Facilities" in am and "Picnic Pavilion" in am)
    stroller = "Wheelchair Accessible" in am or "Roller Blading" in exp or is_trail or bool(re.search(r"boardwalk|paved", lo))
    water = is_beach or is_spring or bool(am & {"Boat Ramp","Canoe Kayak Launch"}) or bool(re.search(r"\b(river|lake|bay|lagoon|gulf|ocean|coast|creek|inlet|harbor|sound|bayou|shore|island|key|pier|waterfall|cavern)s?\b", (name + " " + s["sub"]).lower()))
    if family: tags.append("family friendly")
    if stroller: tags.append("stroller friendly")
    if water: tags.append("water views")
    if closed: tags.append("CLOSED")
    if restricted: tags.append("call ahead / restricted")

    parks.append(dict(
        id=u, name=name, county=county, region=reg, lat=lat, lon=lon,
        address=r["address"], url=r["url"] or None, acres=float(r["acres"]), access=r["access"],
        tagline=s["sub"], hours=s["hours"].replace("sunset365", "sunset; 365").replace("year365","year; 365"),
        fees=s["fees"], fee_num=fee_num(s["fees"]), alert=s["alert"], intro=s["intro"],
        experiences=sorted(exp), amenities=sorted(am), tags=tags,
        drive_miles=d[0], drive_min=mins, straight_miles=gc, tier=tier,
        months=dict(overall=overall, comfort=comfort, bugs=bugs, crowds=crowds, activity=act),
        best_months=best_months, season_notes=notes,
        counts_toward_175=(u != "S00282"),
    ))

parks.sort(key=lambda p: (p["drive_min"] is None, p["drive_min"] or 0))
json.dump(parks, open("data/parks.json", "w"), indent=1)
print(len(parks), "parks;", sum(p["counts_toward_175"] for p in parks), "count toward goal")
from collections import Counter
print(Counter(p["region"] for p in parks))
print(Counter(p["tier"] for p in parks))
for p in parks[:12]: print(p["drive_min"], p["drive_miles"], p["name"], p["best_months"])
