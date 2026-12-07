"""Accessibility layer: what each park's own page says about wheelchair / ADA access.
Writes data/national/access.json  {park_id: {"features": [...], "note": "<=2 sentences from the official page>"}}
Covers Wikidata parks (official site text + full Wikipedia) and Florida (FDEP amenities + scraped page text)."""
import json, os, re, glob
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RX = {
    "wheelchair-accessible trails": r"accessible (trail|path|boardwalk|loop|walkway|nature trail)|(trail|path|boardwalk)s? (is|are) (wheelchair[- ]|fully |ada[- ])?accessible|wheelchair[- ]accessible (trail|path|boardwalk)",
    "accessible campsites": r"accessible (camp ?sites?|sites?|campground)|ada (camp ?sites?|sites?)",
    "accessible restrooms": r"accessible (restroom|bathroom|toilet|bathhouse)|ada (restroom|bathroom)",
    "beach or all-terrain wheelchairs": r"beach wheelchair|all[- ]terrain wheelchair|track ?chair|mobi[- ]?mat|mobility mat|beach access mat",
    "accessible fishing pier or dock": r"accessible (fishing|pier|dock|boat ?dock|boardwalk pier)|ada (fishing|pier|dock)",
    "accessible cabins or lodging": r"accessible (cabin|lodge|room|yurt|cottage)|ada (cabin|room|cottage)",
    "accessible overlooks or viewing platforms": r"accessible (overlook|viewing|platform|observation|deck)",
    "accessible picnic areas": r"accessible (picnic|pavilion|shelter)",
    "wheelchair or mobility-device loans": r"wheelchair (rental|loan|available for)|mobility (device|scooter)|loaner wheelchair|borrow a wheelchair",
    "accessible visitor center": r"accessible (visitor|nature|interpretive) cent",
    "accessible swimming or pool lift": r"pool lift|accessible (swimming|pool|beach entry)|zero[- ]entry",
}
GENERIC = r"\bwheelchair|\bada[- ]?(accessible|compliant|approved)?\b|americans with disabilities|\bdisabilit|\bmobility (device|impair|scooter|mat)|accessib(le|ility) (trail|path|boardwalk|restroom|camp|site|pier|dock|cabin|fishing|picnic|pavilion|parking|features|facilities|for (visitors|guests|people)|to (all|everyone|visitors))"
NEG = r"not (wheelchair[- ])?accessible|no accessible|inaccessible|not ada"

def analyze(text):
    lo = (text or "").lower()
    if not re.search(GENERIC, lo): return None
    feats = [k for k, r in RX.items() if re.search(r, lo)]
    # pull up to two sentences that mention access, as the park's own words
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text or "") if re.search(GENERIC, s.lower()) and 30 < len(s.strip()) < 260 and not re.search(r"http|www\.|click|menu|cookie|screen reader|skip photo|crowdriff|symbol as|accommodation to participate", s.lower())]
    note = re.sub(r"^(Accessibility|ADA Accessibility|Access)\s+(?=[A-Z])", "", " ".join(sents[:2]))
    neg = bool(re.search(NEG, lo))
    if not feats and not note: return None
    return {"features": feats, "note": note, "caveat": neg}

out = {}
master = json.load(open(f"{ROOT}/data/national/master.json"))
for p in master:
    f = f"{ROOT}/data/national/enrich/{p['qid']}.json"
    if not os.path.exists(f): continue
    e = json.load(open(f))
    a = analyze((e.get("site_text") or "") + " " + (e.get("wiki_full") or ""))
    if a: out[p["qid"]] = a
# Florida: FDEP amenity flag + scraped page text
fl = json.load(open(f"{ROOT}/data/parks.json"))
scr = {}
for fn in glob.glob(f"{ROOT}/data/scrape_*.txt"):
    try: scr.update({l.split("\t")[0]: l for l in open(fn, encoding="utf-8", errors="ignore") if "\t" in l})
    except Exception: pass
for p in fl:
    txt = " ".join([p.get("intro",""), p.get("fees",""), p.get("hours",""), " ".join(p.get("amenities",[])), scr.get(p["id"], "")])
    a = analyze(txt) or {"features": [], "note": "", "caveat": False}
    if "Wheelchair Accessible" in p.get("amenities", []):
        if "wheelchair-accessible facilities (FDEP)" not in a["features"]: a["features"].insert(0, "wheelchair-accessible facilities (listed by Florida State Parks)")
    if a["features"] or a["note"]: out[p["id"]] = a
json.dump(out, open(f"{ROOT}/data/national/access.json", "w"), indent=0)
from collections import Counter
c = Counter(k for v in out.values() for k in v["features"])
print(len(out), "parks with accessibility info"); print(c.most_common())
