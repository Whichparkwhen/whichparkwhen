"""Build the national master list from Wikidata (data/wikidata_state_parks.csv) -> data/national/master.json"""
import csv, json, re, collections
STATES = {"Alabama":"AL","Alaska":"AK","Arizona":"AZ","Arkansas":"AR","California":"CA","Colorado":"CO","Connecticut":"CT","Delaware":"DE","Florida":"FL","Georgia":"GA","Hawaii":"HI","Idaho":"ID","Illinois":"IL","Indiana":"IN","Iowa":"IA","Kansas":"KS","Kentucky":"KY","Louisiana":"LA","Maine":"ME","Maryland":"MD","Massachusetts":"MA","Michigan":"MI","Minnesota":"MN","Mississippi":"MS","Missouri":"MO","Montana":"MT","Nebraska":"NE","Nevada":"NV","New Hampshire":"NH","New Jersey":"NJ","New Mexico":"NM","New York":"NY","North Carolina":"NC","North Dakota":"ND","Ohio":"OH","Oklahoma":"OK","Oregon":"OR","Pennsylvania":"PA","Rhode Island":"RI","South Carolina":"SC","South Dakota":"SD","Tennessee":"TN","Texas":"TX","Utah":"UT","Vermont":"VT","Virginia":"VA","Washington":"WA","West Virginia":"WV","Wisconsin":"WI","Wyoming":"WY"}
rows = list(csv.DictReader(open("data/wikidata_state_parks.csv")))
by = {}
for r in rows:
    q = r["park"].rsplit("/",1)[-1]
    d = by.setdefault(q, {"qid": q, "name": r["parkLabel"], "states": set(), "coord": None, "websites": set(), "area_ha": None, "article": None, "types": set(), "inception": None})
    if r["stateLabel"] in STATES: d["states"].add(r["stateLabel"])
    m = re.match(r"Point\(([-\d.]+) ([-\d.]+)\)", r["coord"] or "")
    if m and not d["coord"]: d["coord"] = (round(float(m.group(2)),5), round(float(m.group(1)),5))
    if r["website"]: d["websites"].add(r["website"])
    try:
        if r["area"]: d["area_ha"] = float(r["area"])
    except ValueError: pass
    if r["article"]: d["article"] = r["article"]
    if r["typeLabel"]: d["types"].add(r["typeLabel"])
    if r["inception"]: d["inception"] = r["inception"][:4]
out = []
for d in by.values():
    if not d["coord"]: continue
    if re.match(r"^Q\d+$", d["name"]): continue  # unlabeled
    st = sorted(d["states"])
    out.append({"qid": d["qid"], "name": d["name"], "state": st[0] if st else None, "state_abbr": STATES.get(st[0]) if st else None,
                "lat": d["coord"][0], "lon": d["coord"][1], "website": sorted(d["websites"])[0] if d["websites"] else None,
                "area_acres": round(d["area_ha"]*2.471) if d["area_ha"] else None, "article": d["article"], "types": sorted(d["types"]), "inception": d["inception"]})
# infer state from coords for the blanks later (needs reverse geocode) — mark for now
json.dump(out, open("data/national/master.json","w"), indent=0)
c = collections.Counter(p["state_abbr"] for p in out)
print(len(out), "parks with coords;", sum(1 for p in out if not p["state"]), "without state")
print(sorted(c.items(), key=lambda kv: -(kv[1] or 0))[:12])
