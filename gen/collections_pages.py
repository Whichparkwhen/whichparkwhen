"""Collection (list) pages generated from the park data: by feature, by city, by month, by region, and feature×city combos.
Works for any state: pass a `st` dict with name, slug, cities [(slug,name,lat,lon)], region_blurb {region: text}.
"""
import math, re

FL_CITIES = [
 ("orlando","Orlando",28.5384,-81.3789),("tampa","Tampa",27.9506,-82.4572),("miami","Miami",25.7617,-80.1918),
 ("jacksonville","Jacksonville",30.3322,-81.6557),("tallahassee","Tallahassee",30.4383,-84.2807),("pensacola","Pensacola",30.4213,-87.2169),
 ("fort-myers","Fort Myers",26.6406,-81.8723),("gainesville","Gainesville",29.6516,-82.3248),("ocala","Ocala",29.1872,-82.1401),
 ("daytona-beach","Daytona Beach",29.2108,-81.0228),("west-palm-beach","West Palm Beach",26.7153,-80.0534),("sarasota","Sarasota",27.3364,-82.5307),
 ("st-augustine","St. Augustine",29.9012,-81.3124),("panama-city","Panama City",30.1588,-85.6602),("naples","Naples",26.1420,-81.7948),
 ("fort-lauderdale","Fort Lauderdale",26.1224,-80.1373),("port-st-lucie","Port St. Lucie",27.2730,-80.3582),("lakeland","Lakeland",28.0395,-81.9498),
 ("the-villages","The Villages",28.9005,-81.9959),("key-west","Key West",24.5551,-81.7800),("destin","Destin",30.3935,-86.4958),
]
# slug, title noun, tag test, blurb (use {state} placeholder)
GENERIC_FEATURES = [
 ("cabins","with cabins",lambda p:"cabins" in p["tags"] or "lodge" in p["tags"],"Cabins, yurts and lodges inside {state} {noun} are usually the best-value overnight in the state and the hardest reservation to get. Every park that has them, with the months each is worth the booking."),
 ("camping","with camping",lambda p:"camping" in p["tags"],"Every {state} {noun1} with a campground, from full-hookup loops to walk-in tent sites. The month scores show when a site is worth reserving and when the weather or the bugs will send you home early."),
 ("rv-camping","with RV camping",lambda p:"RV" in p["tags"],"{state} {noun} with RV sites, hookups or dump stations, ranked by how good they are across the year."),
 ("beaches","with beaches",lambda p:"beach" in p["tags"],"Every {state} {noun1} with a swimming beach — lake, river or coast — and when the water, bugs and crowds line up."),
 ("swimming","for swimming",lambda p:"swimming" in p["tags"],"Parks that list a swimming area, beach, pool or swimming hole. Summer scores here reflect water season, not just air temperature."),
 ("waterfalls","with waterfalls",lambda p:"waterfall" in p["tags"],"{state} {noun} built around a waterfall. Flow is highest with snowmelt and spring rain, so March to May is usually the show; late summer can be a trickle."),
 ("caves","with caves",lambda p:"cave" in p["tags"],"Caves and caverns in {state} {noun}. Underground it is the same temperature all year, which makes these the best hot-day and rainy-day parks in the state."),
 ("hot-springs","with hot springs",lambda p:"hot springs" in p["tags"],"Developed and natural hot springs inside {state} {noun}. Best in the cold months, when the contrast is the point."),
 ("dog-friendly","that allow dogs",lambda p:"pet friendly" in p["tags"],"Parks whose official pages say pets are welcome (on leash, and usually not on beaches or in buildings). Check the park's rules before you bring the dog."),
 ("kayaking","for kayaking and paddling",lambda p:"paddling" in p["tags"],"Rivers, lakes, reservoirs and coast. Every {state} {noun1} with a canoe or kayak launch, rentals or a listed paddling route."),
 ("boat-ramps","with boat ramps",lambda p:"boat ramp" in p["tags"] or "marina" in p["tags"],"{state} {noun} with a boat ramp or marina, for trailered boats."),
 ("fishing","for fishing",lambda p:"fishing" in p["tags"],"Every {state} {noun1} that lists fishing — lake, river, pier or surf."),
 ("hiking","for hiking",lambda p:"hiking" in p["tags"],"Every {state} {noun1} with hiking trails, scored month by month so you can see where the shoulder seasons are best and where summer is still fine."),
 ("mountain-biking","for mountain biking",lambda p:"mountain biking" in p["tags"],"{state} {noun} with purpose-built mountain bike trails or singletrack."),
 ("horseback-riding","with horse trails",lambda p:"equestrian" in p["tags"],"Parks with equestrian trails and, in some cases, horse camps."),
 ("winter-sports","for winter sports",lambda p:"winter sports" in p["tags"],"Cross-country skiing, snowshoeing, sledding, snowmobiling or ice fishing: the {state} {noun} that are at their best when there is snow on the ground."),
 ("climbing","for rock climbing",lambda p:"climbing" in p["tags"],"{state} {noun} with established climbing or bouldering."),
 ("ohv","with OHV and ATV trails",lambda p:"OHV" in p["tags"],"Off-highway-vehicle areas inside {state} {noun}."),
 ("historic-sites","historic sites and museums",lambda p:"historic" in p["tags"] or "museum" in p["tags"],"Forts, battlefields, homesteads, mills, mounds and museums run by {state} {noun}. Most are a half-day stop; a few deserve the whole day."),
 ("lighthouses","with lighthouses",lambda p:"lighthouse" in p["tags"],"{state} {noun} with a lighthouse on the grounds."),
 ("dark-skies","for stargazing",lambda p:"dark skies" in p["tags"],"Parks that promote dark skies or stargazing programs. New-moon nights in fall and winter are clearest."),
 ("fall-color","for fall color",lambda p:"fall foliage" in p["tags"],"{state} {noun} known for fall foliage. Peak is usually early to mid October; the month scores already factor it in."),
 ("wildflowers","for wildflowers",lambda p:"wildflowers" in p["tags"],"Parks known for a wildflower bloom, typically March to May depending on elevation and rain."),
 ("free","that are free",lambda p:p["fee_num"]==0,"No entrance fee listed. Many are small or lightly developed, which is exactly why they are quiet."),
 ("family-friendly","for families",lambda p:"family friendly" in p["tags"],"Playgrounds, swimming, visitor centers and easy walks: the {state} {noun} that work with small kids."),
 ("stroller-friendly","with stroller-friendly trails",lambda p:"stroller friendly" in p["tags"],"Paved paths, boardwalks or ADA-accessible trails, per the park's own description."),
 ("toddlers","for toddlers and small kids",lambda p:"family friendly" in p["tags"] and "stroller friendly" in p["tags"] and ("playground" in p["tags"] or "swimming" in p["tags"] or "beach" in p["tags"]),"Short paved or boardwalk walks, somewhere to swim or a playground, and restrooms: the {state} {noun} that work with a two-year-old. Go early, before the heat and the crowds."),
 ("wheelchair-accessible","with wheelchair and ADA access",lambda p:"accessible" in p["tags"],"Parks whose own pages describe wheelchair or ADA access — accessible trails, restrooms, campsites, fishing piers, beach wheelchairs. Each park page lists what its agency says and links to the official accessibility information. Call ahead; facilities change."),
 ("seniors","for easy walks and quiet days",lambda p:"stroller friendly" in p["tags"] and ("visitor center" in p["tags"] or "historic" in p["tags"] or "scenic drive" in p["tags"]),"Level paths, overlooks you can drive to, visitor centers and benches. The {state} {noun} that reward a slow morning rather than a long hike."),
 ("island-boat-access","you reach by boat",lambda p:"boat access only" in p["tags"],"No road in. You need a boat, a kayak or a ferry, which is why these are the emptiest parks in the state."),
]
FL_EXTRA = [
 ("springs","springs",lambda p:"springs" in p["tags"],"The springs stay about 72°F all year, which makes them the only Florida parks that get better in July. Every swimmable or tour-able spring in the state park system."),
 ("snorkeling-diving","for snorkeling and diving",lambda p:"snorkel/dive" in p["tags"],"Reefs in the Keys, cave systems in the springs, a 1733 shipwreck. Every park that lists snorkeling or scuba."),
 ("tubing","for tubing",lambda p:"tubing" in p["tags"],"Only a handful of state parks allow tubing, all on spring runs. Summer is the season and weekends fill before noon."),
 ("manatees","to see manatees",lambda p:"manatees" in p["tags"],"Manatees crowd into the warm springs when the Gulf and the rivers turn cold, so this is a November-to-March list. Cold snaps in December through February bring the most animals."),
]
FL_REGION_BLURB = {
 "Treasure Coast":"Martin, St. Lucie, Indian River and Okeechobee counties: Atlantic beaches, the Loxahatchee River, and the big prairie preserves inland.",
 "South Florida":"From Palm Beach and Broward down through Miami-Dade, and across to Naples, Fort Myers and Charlotte Harbor. Prime from November to April; summer is for early mornings and the water.",
 "Florida Keys":"Key Largo to Key West. Snorkeling, beaches and sunsets, with the heaviest mosquito season in the state from June to October — bring repellent and go at dawn.",
 "Central Florida":"Orlando, Tampa Bay, the Nature Coast and the Lake Wales Ridge: this is spring country, with most of the swimmable springs and the Gulf barrier islands.",
 "North Florida":"Gainesville, Jacksonville, St. Augustine, the Suwannee and the Big Bend. More first-magnitude springs, the oldest parks in the system, and real seasons.",
 "Panhandle":"Tallahassee to Pensacola: the whitest beaches, the only caverns, the highest waterfall, and the coolest weather. Great in October and May; packed in June and July.",
}
COMBO_FEATS = ["springs","beaches","camping","cabins","dog-friendly","kayaking","hiking","waterfalls","swimming","family-friendly"]
COMBO_NOUN = {"springs":"Springs","beaches":"State park beaches","camping":"State park camping","cabins":"State park cabins","dog-friendly":"Dog-friendly state parks",
              "kayaking":"Kayaking in state parks","hiking":"State park hiking","waterfalls":"Waterfall state parks","swimming":"State parks for swimming","family-friendly":"Family-friendly state parks"}

def hav(a, b, c, d):
    R = 3958.8; t = math.radians
    h = math.sin(t(c-a)/2)**2 + math.cos(t(a))*math.cos(t(c))*math.sin(t(d-b)/2)**2
    return 2*R*math.asin(math.sqrt(h))

def slugify(s): return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", s.lower())).strip("-")

def build_collections(parks, MONTH_FULL, MONTH_WHY, st):
    """Returns list of dicts: slug, title, h1, desc, intro, parks (ordered), kind, mode."""
    S = st["name"]; is_fl = st["abbr"] == "FL"; N = st.get("noun","state parks"); N1 = st.get("noun1","state park"); NT = N.title()
    live = [p for p in parks if p["counts"] and "CLOSED" not in p["tags"] and "call ahead / restricted" not in p["tags"]]
    cols = []
    feats = (FL_EXTRA + GENERIC_FEATURES) if is_fl else GENERIC_FEATURES
    seen = set()
    for slug, noun, test, blurb in feats:
        if slug in seen: continue
        seen.add(slug)
        ps = [p for p in live if test(p)]
        if len(ps) < 3: continue
        ps.sort(key=lambda p: -sum(p["months"]["overall"])/12)
        cols.append(dict(kind="feature", slug=slug, feature=slug, noun=noun, test=test, title=f"{S} {NT} {noun} ({len(ps)}) and when to visit each",
                         h1=f"{S} {N} {noun}", desc=f"All {len(ps)} {S} {N} {noun}, with the best months to visit each one, fees, and what else they offer.",
                         intro=blurb.format(state=S, noun=N, noun1=N1), parks=ps, mode="score"))
    # regions
    regions = {}
    for p in live: regions.setdefault(p["region"], []).append(p)
    blurbs = st.get("region_blurb") or {}
    for reg in (list(blurbs) if blurbs else sorted(regions, key=lambda r: -len(regions[r]))):
        ps = sorted(regions.get(reg, []), key=lambda p: p["name"])
        if len(ps) < 2: continue
        h1 = (f"State parks of the {reg}" if reg in ("Treasure Coast","Panhandle","Florida Keys") else (f"{N.capitalize()} in the {reg}" if reg.endswith(" area") else f"{reg} {N}" if st["abbr"] != "NP" else f"{N.capitalize()} in {reg}"))
        cols.append(dict(kind="region", slug="region-"+slugify(reg), title=f"{reg} State Parks: all {len(ps)}, with the best time to visit each",
                         h1=h1, desc=f"Every {N1} in the {reg} ({len(ps)}), with month-by-month scores, fees and features.",
                         intro=blurbs.get(reg) or f"The {len(ps)} {S} {N} in the {reg}, alphabetically. Open any of them for the month-by-month scores, or use the map for real drive times from your address.", parks=ps, mode="name"))
    # cities
    city_lists = {}
    for cslug, cname, lat, lon in st["cities"]:
        ps = []
        for p in live:
            d = hav(lat, lon, p["lat"], p["lon"])
            if d <= 75: ps.append((d, p))
        ps.sort(key=lambda x: x[0])
        if len(ps) < 2: continue
        city_lists[cslug] = ps
        cols.append(dict(kind="city", slug=f"near-{cslug}", city=cname, title=f"{NT} near {cname}: {len(ps)} within 75 miles, ranked by season",
                         h1=f"{N.capitalize()} near {cname}", desc=f"The {len(ps)} {S} {N} within 75 miles of {cname}, with distance, best months to go, fees and features.",
                         intro=f"Every {N1} within about 75 miles of {cname} as the crow flies, nearest first. Distances here are straight-line; open any park on the map to get the real drive time from your own address.",
                         parks=[p for d, p in ps], dists={p["id"]: d for d, p in ps}, mode="dist"))
    # within N hours of a city (road estimate: straight-line x 1.25 at 48 mph)
    for cslug, cname, lat, lon in st["cities"]:
        for hrs, miles in ((1, 48), (2, 96), (3, 144)):
            ps = sorted([(hav(lat, lon, p["lat"], p["lon"]), p) for p in live if hav(lat, lon, p["lat"], p["lon"]) * 1.25 <= miles], key=lambda x: x[0])
            if len(ps) < 4: continue
            prev = [c for c in cols if c["kind"] == "hours" and c.get("city") == cname]
            if prev and len(prev[-1]["parks"]) == len(ps): continue   # same set as the shorter radius
            cols.append(dict(kind="hours", slug=f"within-{hrs}-hour{'s' if hrs>1 else ''}-of-{cslug}", city=cname, hours=hrs, title=f"{NT} within {hrs} hour{'s' if hrs>1 else ''} of {cname}: {len(ps)} to choose from, ranked by season",
                             h1=f"{N.capitalize()} within {hrs} hour{'s' if hrs>1 else ''} of {cname}", desc=f"The {len(ps)} {S} {N} you can reach from {cname} in about {hrs} hour{'s' if hrs>1 else ''} or less, nearest first, with the best months to visit each.",
                             intro=f"Everything reachable from {cname} in roughly {hrs} hour{'s' if hrs>1 else ''} of driving — an estimate from straight-line distance; the map gives you real routed times from your own address.",
                             parks=[p for d, p in ps], dists={p["id"]: d for d, p in ps}, mode="dist"))
    # feature x city
    ftest = {c["feature"]: (c["noun"], c["test"], c["intro"]) for c in cols if c["kind"] == "feature"}
    for cslug, cname, lat, lon in st["cities"]:
        if cslug not in city_lists: continue
        for fslug in COMBO_FEATS:
            if fslug not in ftest: continue
            noun, test, blurb = ftest[fslug]
            ps = [(d, p) for d, p in city_lists[cslug] if test(p)]
            if len(ps) < 4: continue
            cols.append(dict(kind="combo", slug=f"{fslug}-near-{cslug}", city=cname, feature=fslug, title=f"{COMBO_NOUN[fslug]} near {cname}: {len(ps)} within 75 miles",
                             h1=f"{COMBO_NOUN[fslug]} near {cname}", desc=f"{len(ps)} {S} {N} {noun} within 75 miles of {cname}, nearest first, with the best months to visit each.",
                             intro=f"{blurb} This list is limited to parks within about 75 miles of {cname}, nearest first.",
                             parks=[p for d, p in ps], dists={p["id"]: d for d, p in ps}, mode="dist"))
    # months
    for m in range(12):
        ps = sorted(live, key=lambda p: -p["months"]["overall"][m])[:25]
        worst = sorted(live, key=lambda p: p["months"]["overall"][m])[:6]
        cols.append(dict(kind="month", slug=f"best-in-{MONTH_FULL[m].lower()}", month=m, title=f"Best {S} {NT} to Visit in {MONTH_FULL[m]} (ranked)",
                         h1=f"The best {S} {N} in {MONTH_FULL[m]}", desc=f"The {len(ps)} {S} {N} that score highest for {MONTH_FULL[m]} on comfort, bugs, crowds and activities, plus the quietest parks this month.",
                         intro=MONTH_WHY[m], parks=ps, mode="month", worst=worst))
    # NPS: lists built from real visitation data
    if st["abbr"] == "NP":
        vp = [p for p in live if p.get("visits")]
        if vp:
            top = sorted(vp, key=lambda p: -p["visits"]["annual"])[:30]
            cols.append(dict(kind="visits", slug="most-visited", title=f"The {len(top)} most visited national parks, ranked by annual visits", h1="Most visited national parks",
                             desc=f"The {len(top)} busiest U.S. national parks by annual recreation visits, with each one's peak month, quietest month and best months to go.",
                             intro="Ranked by average annual recreation visits (National Park Service visitor-use statistics, three-year average). Each card shows the best months to go; open a park for its month-by-month crowd chart.", parks=top, mode="name"))
            for m in range(12):
                # quietest relative to the park's own peak, among parks big enough that crowds are a thing
                cand = [p for p in vp if p["visits"]["annual"] >= 150000 and p["months"]["overall"][m] >= 3.0]
                cand.sort(key=lambda p: p["visits"]["monthly"][m] / max(p["visits"]["monthly"]))
                ps = cand[:20]
                if len(ps) < 4: continue
                cols.append(dict(kind="visits", month=m, slug=f"least-crowded-in-{MONTH_FULL[m].lower()}", title=f"Least crowded national parks in {MONTH_FULL[m]}: {len(ps)} that are quiet and still worth it",
                                 h1=f"Least crowded national parks in {MONTH_FULL[m]}",
                                 desc=f"National parks with the lightest {MONTH_FULL[m]} crowds relative to their own peak season, filtered to the ones that score well that month.",
                                 intro=f"Ranked by how empty {MONTH_FULL[m]} is compared with each park's own busiest month, using National Park Service visitor counts (three-year average), and limited to parks that score at least 3 of 5 for {MONTH_FULL[m]}. Low crowds in a closed park don't count.", parks=ps, mode="month"))
    return cols
