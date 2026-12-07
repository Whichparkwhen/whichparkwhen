"""Unified feature/amenity extraction for any state park from official-site text + Wikipedia extract + name.
Returns (tags, experiences, amenities) using the same tag vocabulary the Florida app uses, plus national additions.
"""
import re

# tag -> regex over lowercased combined text. Order matters only for display (handled in app).
FEATURE_RX = {
    "camping":        r"\bcamp(ing|ground|sites?)\b|\btent sites?\b|\bprimitive camp",
    "RV":             r"\brv\b|\bfull[- ]hookups?\b|\belectric(al)? (hook|sites)|\bmotorhome|\bpull[- ]through",
    "cabins":         r"\bcabins?\b|\byurts?\b|\bcottages?\b|\bglamping\b",
    "lodge":          r"\blodge\b|\binn\b(?! the)|\bresort\b|\bhotel rooms?\b",
    "beach":          r"\bbeach(es)?\b|\bswim(ming)? beach\b|\bsandy shore",
    "swimming":       r"\bswim(ming|mers)?\b|\bswimming (area|pool|hole|beach)\b|\bpool\b",
    "boat ramp":      r"\bboat (ramp|launch|launches)\b|\blaunch ramp\b",
    "marina":         r"\bmarina\b|\bboat slips?\b|\bboat rentals?\b",
    "paddling":       r"\bkayak|\bcanoe|\bpaddl(e|ing)|\bpaddleboard|\bsup\b|\bstand[- ]up paddle",
    "fishing":        r"\bfish(ing|ermen)?\b|\bangl(er|ing)\b|\btrout\b|\bbass\b|\bfishing pier",
    "hiking":         r"\bhik(e|ing|ers)\b|\btrails?\b|\bbackpack",
    "biking":         r"\bbik(e|ing)\b|\bbicycl|\bcycling\b",
    "mountain biking":r"\bmountain bik|\bmtb\b|\bsingletrack",
    "equestrian":     r"\bequestrian|\bhorse(back)?\b|\bhorse trail",
    "playground":     r"\bplayground",
    "picnicking":     r"\bpicnic",
    "visitor center": r"\bvisitor('?s)? cent(er|re)|\bnature cent(er|re)|\binterpretive cent",
    "historic":       r"(?<!pre)historic(al)? (site|park|district|home|house|town|village|building|landmark|fort|mill|cabin|church|battlefield|trail|bridge|school|lighthouse|ruins?)\b|\bhistory\b.{0,40}\b(tour|museum|exhibit|interpret)|\bheritage\b|\bbattlefield|\bfort\b|\bmansion|\bplantation|\bmission\b|\bruins?\b|\bpetroglyph|\bmound(s)?\b|\bmemorial\b|\bmonument\b",
    "museum":         r"\bmuseum\b.{0,40}\b(open|hours|exhibit|admission|features|houses|display)|\b(the|a|our|park|history|visitor)\s+museum\b",
    "waterfall":      r"\bwaterfalls?\b|\bfalls\b|\bcascade",
    "cave":           r"\bcaves?\b|\bcaverns?\b|\bgrotto",
    "hot springs":    r"\bhot springs?\b|\bthermal (pool|spring|water)|\bmineral (spring|bath|pool)",
    "springs":        r"\bsprings?\b.{0,40}(swim|spring[- ]fed|crystal|clear|flow|gallons)|\bspring[- ]fed\b",
    "winter sports":  r"\bcross[- ]country ski|\bsnowshoe|\bski(ing)?\b|\bsnowmobil|\bsledding|\bice fishing|\bice skating|\btubing hill|\bnordic",
    "hunting":        r"\bhunting (is|season|permit|allowed|permitted|opportunit)|\bopen to hunt|\barchery (hunt|season)|\bgame (land|management)",
    "OHV":            r"\bohv\b|\batv\b|\boff[- ]highway|\boff[- ]road vehicle|\bdune bugg|\bdirt bik",
    "climbing":       r"\brock climb|\bclimbing (area|routes?|wall)|\bbouldering|\brappel",
    "lighthouse":     r"\blighthouse",
    "pet friendly":   r"\bpets? (are )?(welcome|allowed|permitted)|\bdog[- ]friendly|\bleashed (pets|dogs)|\bdog park|\bdogs? (are )?(welcome|allowed|permitted)",
    "disc golf":      r"\bdisc golf|\bfrisbee golf",
    "golf":           r"(?<!disc )golf course|\b18[- ]hole|\b9[- ]hole golf",
    "snorkel/dive":   r"\bsnorkel|\bscuba|\bdiv(e|ing) (site|area|platform)",
    "tubing":         r"\btubing\b|\briver float|\bfloat trips?",
    "scenic drive":   r"\bscenic (drive|byway|overlook)|\boverlooks?\b|\bvista",
    "wildlife viewing":r"\bwildlife (viewing|watching|observation)|\bbird(ing|watching| watching)|\belk\b|\bbison\b|\bmoose\b|\bbald eagles?\b|\bmanatee|\balligator",
    "boat tours":     r"\bboat tours?|\bcruises?\b|\bferry\b",
    "dark skies":     r"\bdark sky|\bstargaz|\bastronomy|\bnight sky",
    "fall foliage":   r"\bfall (color|foliage)|\bautumn (color|foliage|leaves)|\bleaf[- ]peep",
    "wildflowers":    r"\bwildflower|\bbluebonnet|\bsuperbloom|\bpoppies|\bpoppy",
    "boat access only": r"\baccessible only by (private )?boat|\bonly by boat|\bboat[- ]in only|\baccess(ible)? by (boat|ferry|water) only|\bno road access",
}
NAME_RX = {
    "beach": r"\bbeach\b|\bseashore\b",
    "waterfall": r"\bfalls\b",
    "cave": r"\bcaves?\b|\bcaverns?\b",
    "historic": r"\bhistoric|\bbattlefield|\bfort\b|\bmemorial\b|\bmonument\b|\bmansion|\bmission\b|\bplantation|\bmuseum|\bheritage|\bhomestead|\bmill\b",
    "lighthouse": r"\blighthouse",
    "hot springs": r"\bhot springs?\b",
    "springs": r"\bsprings?\b",
    "lodge": r"\bresort\b|\blodge\b",
    "equestrian": r"\bhorse\b",
}
WATER_NAME = r"\b(river|lake|bay|lagoon|gulf|ocean|coast|creek|inlet|harbor|harbour|sound|bayou|shore|island|key|pier|waterfall|falls|reservoir|pond|beach|seashore|dunes?|cove|point|delta|cape|strait|canyon)s?\b"

# tags that flag 'overnight' and 'water views'
def extract(name, text, wiki="", types=None):
    lo = f"{name}\n{wiki}\n{text}".lower()
    nlo = name.lower()
    tags = []
    for tag, rx in FEATURE_RX.items():
        if tag == "boat access only":
            # agency pages list *nearby* parks with blurbs; only trust a match in the park's own lead text, in Wikipedia, or for island-named parks
            lead = f"{name}\n{wiki}\n{text[:2500]}".lower()
            if re.search(rx, lead) and (re.search(r"\b(island|islands|key|cay|marine|reef)\b", nlo) or re.search(rx, wiki.lower()) or re.search(rx, text[:1200].lower())):
                tags.append(tag)
            continue
        if re.search(rx, lo): tags.append(tag)
    for tag, rx in NAME_RX.items():
        if tag not in tags and re.search(rx, nlo): tags.append(tag)
    # type hints from Wikidata (state historic site, state forest, state beach, recreation area, natural area)
    for t in (types or []):
        tl = t.lower()
        if ("historic" in tl or "monument" in tl) and "historic" not in tags: tags.append("historic")
        if "beach" in tl and "beach" not in tags: tags.append("beach")
        if ("natural area" in tl or "preserve" in tl or "reserve" in tl or "wilderness" in tl) and "preserve" not in tags: tags.append("preserve")
    if re.search(r"\bpreserve\b|\bnatural area\b|\bnature reserve\b|\bwilderness\b", nlo) and "preserve" not in tags: tags.append("preserve")
    if "hiking" in tags and re.search(r"\btrail\b", nlo) and "trail" not in tags: tags.append("trail")
    # no-text fallback: Wikidata-only parks still get hiking/picnicking as reasonable defaults? No — keep honest; empty tags allowed.
    # springs: suppress if only 'hot springs'
    if "springs" in tags and "hot springs" in tags: tags.remove("springs")
    # derived
    water = bool({"beach","swimming","boat ramp","marina","paddling","waterfall","snorkel/dive","tubing","lighthouse","springs","hot springs"} & set(tags)) or bool(re.search(WATER_NAME, nlo))
    if water: tags.append("water views")
    family = bool({"playground","beach","swimming","visitor center","museum"} & set(tags)) or ("picnicking" in tags and "camping" in tags)
    if family: tags.append("family friendly")
    stroller = bool(re.search(r"\bpaved\b|\bboardwalk|\bwheelchair|\bada\b|\baccessible (trail|path|boardwalk)", lo)) or "visitor center" in tags or "museum" in tags
    if stroller: tags.append("stroller friendly")
    return tags

if __name__ == "__main__":
    import json, sys, os, collections
    ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    master = json.load(open(f"{ROOT}/data/national/master.json"))
    want = set(a.upper() for a in sys.argv[1:])
    cnt = collections.Counter(); n = 0
    for p in master:
        if want and p["state_abbr"] not in want: continue
        f = f"{ROOT}/data/national/enrich/{p['qid']}.json"
        e = json.load(open(f)) if os.path.exists(f) else {}
        tags = extract(p["name"], e.get("site_text") or "", e.get("wiki_extract") or "", p.get("types"))
        cnt.update(tags); n += 1
        if n <= 12: print(p["name"], "→", tags)
    print(n, "parks"); print(cnt.most_common())
