"""Collection (list) pages generated from the park data: by feature, by city, by month, by region, and feature×city combos."""
import math

CITIES = [
 ("orlando","Orlando",28.5384,-81.3789),("tampa","Tampa",27.9506,-82.4572),("miami","Miami",25.7617,-80.1918),
 ("jacksonville","Jacksonville",30.3322,-81.6557),("tallahassee","Tallahassee",30.4383,-84.2807),("pensacola","Pensacola",30.4213,-87.2169),
 ("fort-myers","Fort Myers",26.6406,-81.8723),("gainesville","Gainesville",29.6516,-82.3248),("ocala","Ocala",29.1872,-82.1401),
 ("daytona-beach","Daytona Beach",29.2108,-81.0228),("west-palm-beach","West Palm Beach",26.7153,-80.0534),("sarasota","Sarasota",27.3364,-82.5307),
 ("st-augustine","St. Augustine",29.9012,-81.3124),("panama-city","Panama City",30.1588,-85.6602),("naples","Naples",26.1420,-81.7948),
 ("fort-lauderdale","Fort Lauderdale",26.1224,-80.1373),("port-st-lucie","Port St. Lucie",27.2730,-80.3582),("lakeland","Lakeland",28.0395,-81.9498),
 ("the-villages","The Villages",28.9005,-81.9959),("key-west","Key West",24.5551,-81.7800),("destin","Destin",30.3935,-86.4958),
]
FEATURES = [
 # slug, title noun, tag test, intro blurb
 ("cabins","with cabins",lambda p:"cabins" in p["tags"],"Cabins and lodges inside Florida state parks are the best-value overnight in the state and the hardest reservation to get. Here is every park that has them, with the months each one is worth the booking."),
 ("camping","with camping",lambda p:"camping" in p["tags"],"Every Florida state park with a campground, primitive sites, glamping or boat-in camping. Winter sites (January to March) book about eleven months ahead; summer is wide open for a reason."),
 ("rv-camping","with RV camping",lambda p:"RV" in p["tags"],"State parks with RV sites, hookups and dump stations. Sorted by how good they are in the current season."),
 ("beaches","with beaches",lambda p:"beach" in p["tags"],"Florida's state park beaches are the undeveloped ones: no condos, no boardwalk bars, often no crowds. Every park with a beach, and when the water, bugs and crowds line up."),
 ("springs","springs",lambda p:"springs" in p["tags"],"The springs stay about 72°F all year, which makes them the only Florida parks that get better in July. Every swimmable or tour-able spring in the state park system."),
 ("dog-friendly","that allow dogs",lambda p:"pet friendly" in p["tags"],"Parks that list pets as welcome (on leash, and usually not on the beach or in buildings). Check the official page for the specific rules before you bring the dog."),
 ("kayaking","for kayaking and paddling",lambda p:"paddling" in p["tags"],"Rivers, spring runs, mangrove tunnels and open bays. Every park with a canoe or kayak launch or a listed paddling trail."),
 ("snorkeling-diving","for snorkeling and diving",lambda p:"snorkel/dive" in p["tags"],"Reefs in the Keys, cave systems in the springs, a 1733 shipwreck. Every park that lists snorkeling or scuba."),
 ("horseback-riding","with horse trails",lambda p:"equestrian" in p["tags"],"Parks with equestrian trails and, in several cases, equestrian camping. Cooler months are the ones to plan around."),
 ("mountain-biking","for mountain biking",lambda p:"Mountain Biking" in p["experiences"] or "Mountain Bike Trail" in p["amenities"],"Florida is flat, but these parks built real mountain bike trails anyway, including some of the best in the Southeast."),
 ("tubing","for tubing",lambda p:"tubing" in p["tags"],"Only a handful of state parks allow tubing, all on spring runs. Summer is the season and weekends fill before noon."),
 ("historic-sites","historic sites and museums",lambda p:"historic" in p["tags"],"Forts, plantations, battlefields, mounds and museums. Most are small and are best as a stop on the way to somewhere else; a few deserve the whole day."),
 ("free","that are free",lambda p:p["fee_num"]==0,"No entrance fee. Many are preserves or trails with minimal facilities, which is exactly why they are quiet."),
 ("island-boat-access","on islands you reach by boat",lambda p:"boat access only" in p["tags"],"No road in. You need a boat, a kayak or a ferry, which is why these are the emptiest beaches in Florida."),
 ("manatees","to see manatees",lambda p:"manatees" in p["tags"],"Manatees crowd into the warm springs when the Gulf and the rivers turn cold, so this is a November-to-March list. Cold snaps in December through February bring the most animals."),
 ("fishing","for fishing",lambda p:"fishing" in p["tags"],"Surf, pier, river, lake and flats fishing. Every park that lists fishing."),
 ("hiking","for hiking",lambda p:"hiking" in p["tags"],"Every park with hiking trails. Winter is the hiking season almost everywhere in the state; the scores show where summer is still tolerable."),
]
REGION_BLURB = {
 "Treasure Coast":"Martin, St. Lucie, Indian River and Okeechobee counties: Atlantic beaches, the Loxahatchee River, and the big prairie preserves inland.",
 "South Florida":"From Palm Beach and Broward down through Miami-Dade, and across to Naples, Fort Myers and Charlotte Harbor. Prime from November to April; brutal in summer.",
 "Florida Keys":"Key Largo to Key West. Snorkeling, beaches and sunsets, plus the worst mosquitoes in the state from June to October.",
 "Central Florida":"Orlando, Tampa Bay, the Nature Coast and the Lake Wales Ridge: this is spring country, with most of the swimmable springs and the Gulf barrier islands.",
 "North Florida":"Gainesville, Jacksonville, St. Augustine, the Suwannee and the Big Bend. More first-magnitude springs, the oldest parks in the system, and real seasons.",
 "Panhandle":"Tallahassee to Pensacola: the whitest beaches, the only caverns, the highest waterfall, and the coolest weather. Great in October and May; packed in June and July.",
}

def hav(a, b, c, d):
    R = 3958.8; t = math.radians
    h = math.sin(t(c-a)/2)**2 + math.cos(t(a))*math.cos(t(c))*math.sin(t(d-b)/2)**2
    return 2*R*math.asin(math.sqrt(h))

def build_collections(parks, MONTH_FULL, MONTH_WHY):
    """Returns list of dicts: slug, title, h1, desc, intro, parks (ordered), extra_html, kind."""
    live = [p for p in parks if p["counts"] and "CLOSED" not in p["tags"] and "call ahead / restricted" not in p["tags"]]
    cols = []
    # features
    for slug, noun, test, blurb in FEATURES:
        ps = [p for p in live if test(p)]
        if len(ps) < 3: continue
        ps.sort(key=lambda p: -sum(p["months"]["overall"])/12)
        cols.append(dict(kind="feature", slug=slug, feature=slug, title=f"Florida State Parks {noun} ({len(ps)}) and when to visit each",
                         h1=f"Florida state parks {noun}", desc=f"All {len(ps)} Florida state parks {noun}, with the best months to visit each one, fees, and what else they offer.",
                         intro=blurb, parks=ps, mode="score"))
    # regions
    for reg, blurb in REGION_BLURB.items():
        ps = sorted([p for p in live if p["region"] == reg], key=lambda p: p["name"])
        cols.append(dict(kind="region", slug="region-"+reg.lower().replace(" ","-"), title=f"{reg} State Parks: all {len(ps)}, with the best time to visit each",
                         h1=f"State parks of the {reg}" if reg in ("Treasure Coast","Panhandle","Florida Keys") else f"{reg} state parks", desc=f"Every state park in {reg} ({len(ps)}), with month-by-month scores, fees and features.",
                         intro=blurb, parks=ps, mode="name"))
    # cities
    city_lists = {}
    for cslug, cname, lat, lon in CITIES:
        ps = []
        for p in live:
            d = hav(lat, lon, p["lat"], p["lon"])
            if d <= 75: ps.append((d, p))
        ps.sort(key=lambda x: x[0])
        city_lists[cslug] = ps
        cols.append(dict(kind="city", slug=f"near-{cslug}", city=cname, title=f"State Parks near {cname}: {len(ps)} within 75 miles, ranked by season",
                         h1=f"State parks near {cname}", desc=f"The {len(ps)} Florida state parks within 75 miles of {cname}, with distance, best months to go, fees and features.",
                         intro=f"Every state park within about 75 miles of {cname} as the crow flies, nearest first. Distances here are straight-line; open any park on the map to get the real drive time from your own address.",
                         parks=[p for d, p in ps], dists={p["id"]: d for d, p in ps}, mode="dist"))
    # feature x city
    combo_feats = [f for f in FEATURES if f[0] in ("springs","beaches","camping","cabins","dog-friendly","kayaking","hiking")]
    for cslug, cname, lat, lon in CITIES:
        for fslug, noun, test, blurb in combo_feats:
            ps = [(d, p) for d, p in city_lists[cslug] if test(p)]
            if len(ps) < 4: continue
            title_noun = {"springs":"Springs","beaches":"State park beaches","camping":"State park camping","cabins":"State park cabins","dog-friendly":"Dog-friendly state parks","kayaking":"Kayaking in state parks","hiking":"State park hiking"}[fslug]
            cols.append(dict(kind="combo", slug=f"{fslug}-near-{cslug}", city=cname, feature=fslug, title=f"{title_noun} near {cname}: {len(ps)} within 75 miles",
                             h1=f"{title_noun} near {cname}", desc=f"{len(ps)} Florida state parks {noun} within 75 miles of {cname}, nearest first, with the best months to visit each.",
                             intro=f"{blurb} This list is limited to parks within about 75 miles of {cname}, nearest first.",
                             parks=[p for d, p in ps], dists={p["id"]: d for d, p in ps}, mode="dist"))
    # months
    for m in range(12):
        ps = sorted(live, key=lambda p: -p["months"]["overall"][m])[:25]
        worst = sorted(live, key=lambda p: p["months"]["overall"][m])[:6]
        cols.append(dict(kind="month", slug=f"best-in-{MONTH_FULL[m].lower()}", month=m, title=f"Best Florida State Parks to Visit in {MONTH_FULL[m]} (ranked)",
                         h1=f"The best Florida state parks in {MONTH_FULL[m]}", desc=f"The 25 Florida state parks that score highest for {MONTH_FULL[m]} on comfort, bugs, crowds and activities, plus the ones to avoid this month.",
                         intro=MONTH_WHY[m], parks=ps, mode="month", worst=worst))
    return cols
