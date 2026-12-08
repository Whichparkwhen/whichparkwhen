"""Climate-zone season model: comfort / bugs / crowds / activity per month (1-5), for any US state park.
Zones are assigned from state + lat/lon. Curves are rules of thumb, documented on /about/.
"""
ZONES = {
    #                 J  F  M  A  M  J  J  A  S  O  N  D
    "tropical":          {"comfort":[5,5,5,4,3,2,1,1,2,3,4,5], "bugs":[5,5,4,4,2,1,1,1,1,2,4,5], "crowds":[3,3,3,4,5,5,5,5,5,5,4,4],
                          "label":"South Florida / tropical", "why":"Dry-season winters are the prize; summers are hot, wet and buggy."},
    "humid_subtropical":{"comfort":[3,4,5,5,4,2,1,1,3,5,5,4], "bugs":[5,5,4,3,2,1,1,1,2,3,5,5], "crowds":[5,5,4,3,3,3,3,3,4,3,4,5],
                          "label":"Southeast / humid subtropical", "why":"Spring and fall are ideal; July–August bring serious heat and humidity: early starts and water."},
    "humid_continental":{"comfort":[1,1,2,3,4,5,5,5,5,4,2,1], "bugs":[5,5,5,4,2,1,2,3,4,5,5,5], "crowds":[5,5,5,4,3,2,1,1,3,3,5,5],
                          "label":"Northeast / Midwest / continental", "why":"Late summer and early fall are the sweet spot; black flies and mosquitoes own late spring and June."},
    "semi_arid_plains": {"comfort":[1,1,2,3,4,5,4,4,5,4,2,1], "bugs":[5,5,5,4,3,3,3,3,4,5,5,5], "crowds":[5,5,5,4,3,2,2,2,3,4,5,5],
                          "label":"Great Plains / semi-arid", "why":"Wind and cold rule the winter; June and September are the calm, comfortable months."},
    "hot_desert":       {"comfort":[5,5,5,4,2,1,1,1,2,4,5,5], "bugs":[5,5,5,5,5,5,4,4,5,5,5,5], "crowds":[2,2,2,3,4,5,5,5,4,3,2,2],
                          "label":"Desert Southwest", "why":"Winter and early spring are the season; summer hiking is a dawn-only affair."},
    "high_desert":      {"comfort":[2,2,4,5,4,3,2,2,4,5,4,2], "bugs":[5,5,5,5,5,4,4,4,5,5,5,5], "crowds":[5,5,3,2,2,2,1,1,2,2,4,5],
                          "label":"High desert / Colorado Plateau", "why":"Spring and fall are the window; summer afternoons top 100°F and winter nights drop well below freezing."},
    "mountain_west":    {"comfort":[1,1,1,2,3,5,5,5,5,3,1,1], "bugs":[5,5,5,5,4,2,2,3,5,5,5,5], "crowds":[5,5,5,4,3,2,1,1,3,4,5,5],
                          "label":"Rocky Mountains / high country", "why":"Snow lingers into June; July–September is the window, with mosquitoes early in it."},
    "marine_west":      {"comfort":[1,2,2,3,4,5,5,5,5,3,2,1], "bugs":[5,5,5,5,4,3,3,3,4,5,5,5], "crowds":[5,5,5,4,3,2,1,1,3,4,5,5],
                          "label":"Pacific Northwest coast", "why":"July–September is dry and mild; the rest of the year bring rain gear and expect solitude."},
    "mediterranean":    {"comfort":[3,4,5,5,5,4,3,3,4,5,4,3], "bugs":[5,5,5,5,4,4,4,4,4,5,5,5], "crowds":[4,4,4,3,3,2,1,1,3,4,4,4],
                          "label":"California / Mediterranean", "why":"Spring is green and mild; inland summers bake while the coast stays cool and crowded."},
    "alaska":           {"comfort":[1,1,1,1,3,5,5,5,3,1,1,1], "bugs":[5,5,5,5,3,1,1,2,4,5,5,5], "crowds":[5,5,5,5,4,2,1,1,3,5,5,5],
                          "label":"Alaska", "why":"June–August is the season; mosquitoes peak in June and July."},
    "hawaii":           {"comfort":[5,5,5,5,4,4,4,4,4,5,5,5], "bugs":[4,4,4,4,4,4,4,4,4,4,4,4], "crowds":[2,3,4,4,4,2,1,2,4,4,4,2],
                          "label":"Hawaii", "why":"Good year-round; shoulder months (Apr–May, Sep–Oct) have fewer people and calmer prices."},
}
SUBTROPICAL = {"AL","AR","GA","LA","MS","SC","TN","KY","VA","MD","DE","NC"}
CONTINENTAL = {"CT","IL","IN","IA","ME","MA","MI","MN","NH","NJ","NY","OH","PA","RI","VT","WI","WV","MO"}

def zone_for(st, lat, lon):
    if st == "HI": return "hawaii"
    if st == "AK": return "alaska"
    if st == "FL": return "tropical" if lat < 27.6 else "humid_subtropical"
    if st in SUBTROPICAL: return "humid_subtropical"
    if st == "TX":
        if lon < -103 and lat < 32: return "hot_desert"
        if lon < -100 and lat > 32: return "semi_arid_plains"
        if lon < -99: return "semi_arid_plains"
        return "humid_subtropical"
    if st == "OK": return "semi_arid_plains" if lon < -98 else "humid_subtropical"
    if st == "KS": return "semi_arid_plains" if lon < -97 else "humid_continental"
    if st in {"ND","SD","NE"}: return "semi_arid_plains"
    if st in CONTINENTAL: return "humid_continental"
    if st == "MT": return "semi_arid_plains" if lon > -110 else "mountain_west"
    if st == "WY": return "semi_arid_plains" if lon > -105.5 and lat < 43.5 else "mountain_west"
    if st == "CO": return "semi_arid_plains" if lon > -104.8 else ("high_desert" if lon < -107.6 and lat < 39.8 else "mountain_west")
    if st == "NM": return "hot_desert" if lat < 33.5 else ("high_desert" if lat < 36 and lon < -105.3 else "mountain_west")
    if st == "AZ": return "hot_desert" if lat < 34.3 else ("high_desert" if lat < 36.6 else "mountain_west")
    if st == "NV": return "hot_desert" if lat < 36.8 else ("high_desert" if lat < 39.2 else "mountain_west")
    if st == "UT": return "high_desert" if lat < 38.6 or (lon < -109.3 and lat < 40.2) else "mountain_west"
    if st == "ID": return "mountain_west"
    if st in {"WA","OR"}: return "mountain_west" if lon > -121.3 else "marine_west"
    if st == "CA":
        if lon > -117.2 and lat < 36: return "hot_desert"
        if lat > 39.3 and lon < -122.2: return "marine_west"
        if lon > -118.5 and lat > 36.5 and lat < 42: return "mountain_west" if lon < -119.5 or lat > 39.5 else "high_desert"
        return "mediterranean"
    return "humid_continental"

def clamp(v): return max(1, min(5, v))

def score(zone, tags, lat):
    z = ZONES[zone]
    comfort = list(z["comfort"]); bugs = list(z["bugs"]); crowds = list(z["crowds"])
    act = [3]*12; notes = []
    T = set(tags)
    warm_summer = zone in ("humid_continental","semi_arid_plains","mountain_west","marine_west","alaska")
    if T & {"beach","swimming","tubing","snorkel/dive"}:
        if zone in ("tropical","hawaii","hot_desert","mediterranean","humid_subtropical"):
            for i in (4,5,6,7,8): act[i] += 1
            if zone == "hot_desert":
                for i in (5,6,7): act[i] += 1  # water is the only reason to go in summer
            notes.append("Swimming season runs roughly May–September")
        else:
            for i in (5,6,7): act[i] += 2
            act[4] += 1; act[8] += 1
            notes.append("Water is warm enough for swimming mid-June through August")
    if "winter sports" in T:
        for i in (0,1,2,11): act[i] += 1
        for i in (0,1,2,11): comfort[i] = max(comfort[i], 2)
        notes.append("Groomed for skiing, snowshoeing or sledding in winter")
    if "waterfall" in T:
        for i in (2,3,4): act[i] += 1
        if zone in ("mountain_west","marine_west"): act[5] += 1
        notes.append("Waterfalls run strongest with snowmelt and spring rain (Mar–May)")
    if "fall foliage" in T or (zone in ("humid_continental",) and T & {"hiking","scenic drive"}) or (zone == "humid_subtropical" and lat > 34.5 and "hiking" in T):
        act[9] += 2; act[8] += 1; act[10] += 1
        notes.append("Peak fall color is usually early-to-mid October")
    if "wildflowers" in T or (zone in ("hot_desert","mediterranean","high_desert") and "hiking" in T):
        act[2] += 1; act[3] += 1
        notes.append("Wildflower bloom peaks March–April in a wet year")
    if "hot springs" in T:
        for i in (0,1,2,10,11): act[i] += 1
        notes.append("Hot springs are best in cold months")
    if "wildlife viewing" in T and zone in ("humid_continental","mountain_west","semi_arid_plains"):
        act[8] += 1; act[9] += 1  # elk rut, migration
    if "hunting" in T and zone != "tropical":
        for i in (9,10): crowds[i] = min(crowds[i], 3)
    if "cave" in T:
        for i in range(12): act[i] = max(act[i], 3)
        notes.append("Caves hold the same cool temperature all year — a good hot-day or rainy-day pick")
    if "dark skies" in T:
        notes.append("New-moon nights in fall and winter give the clearest skies")
    if zone in ("humid_continental","mountain_west","alaska","semi_arid_plains") and not ("winter sports" in T):
        for i in (0,1,11): act[i] = min(act[i], 2)   # many facilities closed / snow access
        notes.append("Many facilities and some roads close in winter; check before you go")
    act = [clamp(a) for a in act]
    overall = [round(0.35*comfort[i] + 0.25*bugs[i] + 0.25*act[i] + 0.15*crowds[i], 2) for i in range(12)]
    # Comfort is a gate, not just a weight: no bugs and no people can't make a month you can't
    # stand to be outside in a good month. Winter-sports parks keep a little more headroom.
    cap = {1: 2.6, 2: 3.4} if "winter sports" not in T else {1: 3.0, 2: 3.8}
    overall = [min(overall[i], cap.get(comfort[i], 5)) for i in range(12)]
    return {"overall": overall, "comfort": comfort, "bugs": bugs, "crowds": crowds, "activity": act}, notes
