"""Data-driven, non-templated prose for collection pages: an intro paragraph per list and a per-park reason per list.
Everything here derives from the park's own fields so the same park says different things on different lists."""
import hashlib, statistics

MONTH_FULL = ["January","February","March","April","May","June","July","August","September","October","November","December"]
MONTHS = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]

def _h(s): return int(hashlib.md5(s.encode()).hexdigest()[:6], 16)
def _join(xs):
    xs = [x for x in xs if x]
    return "" if not xs else xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]
def fee_txt(p):
    if p.get("fee_num") == 0: return "free to enter"
    if p.get("fee_num"): return f"${p['fee_num']:g} to enter"
    return ""
def acres(p):
    a = p.get("acres")
    return f"{int(round(a)):,} acres" if a else ""
def span(idx):
    if not idx: return ""
    idx = sorted(idx); runs = []; cur = [idx[0]]
    for i in idx[1:]:
        if i == cur[-1] + 1: cur.append(i)
        else: runs.append(cur); cur = [i]
    runs.append(cur)
    if len(runs) > 1 and runs[0][0] == 0 and runs[-1][-1] == 11: runs[-1].extend(runs.pop(0))
    return ", ".join(f"{MONTH_FULL[r[0]]}–{MONTH_FULL[r[-1]]}" if len(r) > 1 else MONTH_FULL[r[0]] for r in runs)

FEATURE_FACT = {
    "cabins": lambda p: "cabins" + (" and a campground" if "camping" in p["tags"] else "") + (" on the water" if "water views" in p["tags"] else ""),
    "camping": lambda p: ("RV sites with hookups" if "RV" in p["tags"] else "a campground") + (" plus cabins" if "cabins" in p["tags"] else "") + (" and a swimming area" if "swimming" in p["tags"] else ""),
    "rv-camping": lambda p: "RV sites" + (" and cabins" if "cabins" in p["tags"] else "") + (" near a boat ramp" if "boat ramp" in p["tags"] else ""),
    "beaches": lambda p: "a swimming beach" + (" with camping" if "camping" in p["tags"] else "") + (" and paddling" if "paddling" in p["tags"] else ""),
    "swimming": lambda p: ("a spring-fed swim" if "springs" in p["tags"] else "a beach swim" if "beach" in p["tags"] else "a swimming area") + (" with a campground" if "camping" in p["tags"] else ""),
    "waterfalls": lambda p: "a waterfall on the trail system" + (" and camping" if "camping" in p["tags"] else ""),
    "caves": lambda p: "a cave" + (" with guided tours" if "tours" in p["tags"] or "boat tours" in p["tags"] else "") + " that stays cool all year",
    "hot-springs": lambda p: "hot springs" + (" and lodging" if "lodge" in p["tags"] or "cabins" in p["tags"] else ""),
    "dog-friendly": lambda p: "pets welcome on leash" + (" with hiking trails" if "hiking" in p["tags"] else "") + (" and camping" if "camping" in p["tags"] else ""),
    "kayaking": lambda p: "a paddling launch" + (" on a spring run" if "springs" in p["tags"] else " on open water" if "boat ramp" in p["tags"] else "") + (" and rentals nearby" if "marina" in p["tags"] else ""),
    "boat-ramps": lambda p: "a boat ramp" + (" and marina" if "marina" in p["tags"] else "") + (" with fishing" if "fishing" in p["tags"] else ""),
    "fishing": lambda p: "fishing" + (" from a pier or shore" if "beach" in p["tags"] or "water views" in p["tags"] else "") + (" and a boat ramp" if "boat ramp" in p["tags"] else ""),
    "hiking": lambda p: "hiking trails" + (" with a waterfall" if "waterfall" in p["tags"] else " with overlooks" if "scenic drive" in p["tags"] else "") + (" and backcountry camping" if "camping" in p["tags"] else ""),
    "mountain-biking": lambda p: "singletrack" + (" and camping" if "camping" in p["tags"] else ""),
    "horseback-riding": lambda p: "equestrian trails" + (" and a horse camp" if "camping" in p["tags"] else ""),
    "winter-sports": lambda p: "groomed winter trails" + (" and cabins" if "cabins" in p["tags"] else ""),
    "climbing": lambda p: "established climbing" + (" and camping" if "camping" in p["tags"] else ""),
    "ohv": lambda p: "OHV trails",
    "historic-sites": lambda p: ("a museum and historic grounds" if "museum" in p["tags"] else "a historic site") + (" with a visitor center" if "visitor center" in p["tags"] else ""),
    "lighthouses": lambda p: "a lighthouse" + (" you can climb" if "tours" in p["tags"] else ""),
    "dark-skies": lambda p: "dark skies for stargazing" + (" and camping to stay for it" if "camping" in p["tags"] else ""),
    "fall-color": lambda p: "fall color" + (" along the trails" if "hiking" in p["tags"] else ""),
    "wildflowers": lambda p: "a spring wildflower bloom",
    "free": lambda p: "no entrance fee" + (" and trails" if "hiking" in p["tags"] else ""),
    "family-friendly": lambda p: _join([t for t, ok in (("a playground", "playground" in p["tags"]), ("swimming", "swimming" in p["tags"] or "beach" in p["tags"]), ("a visitor center", "visitor center" in p["tags"]), ("stroller-friendly paths", "stroller friendly" in p["tags"]))if ok][:3]) or "easy family facilities",
    "stroller-friendly": lambda p: "paved or boardwalk trails" + (" and a playground" if "playground" in p["tags"] else ""),
    "island-boat-access": lambda p: "boat-only access" + (" and primitive camping" if "camping" in p["tags"] else ""),
    "springs": lambda p: "a swimmable spring" + (" with manatees in winter" if "manatees" in p["tags"] else "") + (" and tubing" if "tubing" in p["tags"] else ""),
    "snorkeling-diving": lambda p: "snorkeling" + (" and scuba" if "scuba" in " ".join(p.get("experiences", [])).lower() else ""),
    "tubing": lambda p: "tubing on the spring run",
    "manatees": lambda p: "manatees in the spring run from November to March",
}

SIG = [("manatees","manatees in the spring run in winter"),("hot springs","hot springs"),("springs","a spring-fed swim at a constant 72°F"),("waterfall","a waterfall"),("cave","a cave that stays cool all year"),("beach","a swimming beach"),("lighthouse","a lighthouse"),("winter sports","groomed winter trails"),("dark skies","dark skies for stargazing"),("tubing","tubing on the run"),("snorkel/dive","snorkeling"),("cabins","cabins to book"),("camping","a campground"),("historic","historic grounds"),("museum","a museum"),("paddling","a paddling launch"),("boat ramp","a boat ramp"),("hiking","hiking trails"),("fishing","fishing"),("playground","a playground")]
def signature(p, skip=()):
    for t, txt in SIG:
        if t in p["tags"] and t not in skip: return txt
    return ""
def _the(reg): return ("the " if any(k in reg for k in ("Coast","Panhandle","Keys","area","Treasure")) else "") + reg

def park_reason(col, p, st, month=None):
    """One sentence, specific to this list, for a park card."""
    m = col.get("month", month)
    o = p["months"]["overall"]; best = [MONTHS[i] for i in sorted(sorted(range(12), key=lambda i: -o[i])[:3])]
    bits = []
    kind = col["kind"]
    if kind == "visits":
        v = p["visits"]; mo = v["monthly"]; pk = max(mo)
        def fn(n): return f"{n/1e6:.1f}M" if n >= 1e6 else (f"{round(n/1000)}k" if n >= 10000 else f"{n:,}")
        if m is None:
            return f"About {fn(v['annual'])} visits a year; busiest in {MONTH_FULL[v['peak']]}, quietest in {MONTH_FULL[v['quiet']]}. Best months: {', '.join(best)}."
        return f"{MONTH_FULL[m]} sees about {fn(mo[m])} visits, {max(1, round(100*mo[m]/pk))}% of its {MONTH_FULL[v['peak']]} peak ({fn(pk)}). Scores {o[m]:.1f} of 5 this month."
    if kind == "month" or (kind in ("city","combo") and m is not None):
        c, b, cr, a = p["months"]["comfort"][m], p["months"]["bugs"][m], p["months"]["crowds"][m], p["months"]["activity"][m]
        good = [t for v, t in ((c, "comfortable weather"), (b, "few bugs"), (cr, "light crowds"), (a, "its main draw in season")) if v >= 4]
        bad = [t for v, t in ((c, "rough weather"), (b, "heavy bugs"), (cr, "peak crowds")) if v <= 2]
        if good: bits.append(_join(good).capitalize())
        if bad: bits.append(("but " if good else "") + _join(bad))
    if kind in ("feature", "combo"):
        f = FEATURE_FACT.get(col["feature"])
        if f: bits.append(f(p).capitalize())
    if kind in ("city", "combo", "hours") and col.get("dists"):
        d = col["dists"][p["id"]]
        bits.append(f"{d:.0f} miles out" if d >= 10 else "right in town")
    if kind == "region":
        tags = [t for t in p["tags"] if t in ("springs","beach","camping","cabins","waterfall","cave","historic","lighthouse","hot springs","winter sports","paddling","hiking")][:2]
        if tags: bits.append(_join(tags).capitalize())
    if kind == "month":
        sig = signature(p)
        if sig: bits.append("Come for " + sig)
    # one rotating extra fact so neighbors differ
    extras = [x for x in (fee_txt(p), acres(p), f"best {', '.join(best)}" if kind not in ("month",) else "") if x]
    if len(extras) < 2 and p.get("zone_label"): extras.append(p["zone_label"])
    if extras: bits.append(extras[_h(p["id"] + col["slug"]) % len(extras)])
    bits = [b[0].upper() + b[1:] for b in bits if b]
    bits = [b.replace("Rv ", "RV ") for b in bits]
    return (". ".join(bits) + ".") if bits else ""

def list_intro(col, st, parks_all):
    """2–3 data-derived sentences appended to the hand-written blurb."""
    ps = col["parks"]; n = len(ps); S = st["name"]; kind = col["kind"]
    if not ps: return col["intro"]
    out = [col["intro"]]
    regions = {}
    for p in ps: regions[p["region"]] = regions.get(p["region"], 0) + 1
    top_reg = sorted(regions.items(), key=lambda x: -x[1])[:2]
    free = sum(1 for p in ps if p.get("fee_num") == 0); camp = sum(1 for p in ps if "camping" in p["tags"]); cab = sum(1 for p in ps if "cabins" in p["tags"])
    if kind == "month":
        m = col["month"]; avg = statistics.mean(p["months"]["overall"][m] for p in parks_all) if parks_all else 0
        top = statistics.mean(p["months"]["overall"][m] for p in ps)
        lead = ps[0]
        out.append(f"Across all {len(parks_all)} {S} parks the {MONTH_FULL[m]} average is {avg:.1f} out of 5; these {n} score {top:.1f} or better, led by {lead['name']} at {lead['months']['overall'][m]:.1f}.")
        good_months = [i for i in range(12) if statistics.mean(p['months']['overall'][i] for p in parks_all) >= avg + 0.3]
        if good_months: out.append(f"If you can move the trip, {span(good_months)} score higher statewide.")
        if top_reg and len(regions) > 1: out.append(f"Most of this month's picks sit in {_the(top_reg[0][0])}" + (f" and {_the(top_reg[1][0])}" if len(top_reg) > 1 else "") + ".")
    elif kind == "feature":
        o = [sum(p["months"]["overall"])/12 for p in ps]
        bestm = max(range(12), key=lambda i: statistics.mean(p["months"]["overall"][i] for p in ps))
        worstm = min(range(12), key=lambda i: statistics.mean(p["months"]["overall"][i] for p in ps))
        out.append(f"{n} of {S}'s {len(parks_all)} parks qualify. As a group they score best in {MONTH_FULL[bestm]} and are quietest in {MONTH_FULL[worstm]}; {ps[0]['name']} ranks first across the year.")
        facts = [f"{free} are free to enter" if free else "", f"{camp} have camping" if camp and col["feature"] not in ("camping","rv-camping") else "", f"{cab} have cabins" if cab and col["feature"] != "cabins" else ""]
        facts = [f for f in facts if f]
        if facts: out.append(_join(facts).capitalize() + ".")
    elif kind == "city":
        d = col["dists"]; near = sum(1 for p in ps if d[p["id"]] <= 30);
        m = col.get("month");
        out.append(f"{near} of the {n} are within 30 miles; the farthest, {ps[-1]['name']}, is {d[ps[-1]['id']]:.0f} miles out." if n > 1 else "")
        facts = [f"{camp} have camping" if camp else "", f"{free} are free" if free else "", f"{sum(1 for p in ps if 'swimming' in p['tags'] or 'beach' in p['tags'])} have swimming" if any('swimming' in p['tags'] or 'beach' in p['tags'] for p in ps) else ""]
        facts = [f for f in facts if f]
        if facts: out.append(_join(facts).capitalize() + ".")
        import datetime; mnow = datetime.date.today().month - 1
        lead = max(ps, key=lambda p: p["months"]["overall"][mnow])
        out.append(f"This month the strongest pick near {col['city']} is {lead['name']} ({MONTHS[mnow]} {lead['months']['overall'][mnow]:.1f}).")
    elif kind == "hours":
        d = col["dists"]
        out.append(f"{n} parks; the nearest is {ps[0]['name']} ({d[ps[0]['id']]:.0f} miles) and the farthest {ps[-1]['name']} ({d[ps[-1]['id']]:.0f} miles).")
        import datetime; mnow = datetime.date.today().month - 1
        lead = max(ps, key=lambda p: p["months"]["overall"][mnow])
        facts = [f"{camp} have camping" if camp else "", f"{free} are free" if free else "", f"{cab} have cabins" if cab else ""]
        facts = [x for x in facts if x]
        if facts: out.append(_join(facts).capitalize() + ".")
        out.append(f"This month the best of them is {lead['name']} ({MONTHS[mnow]} {lead['months']['overall'][mnow]:.1f}).")
    elif kind == "combo":
        d = col["dists"]
        out.append(f"{n} within 75 miles of {col['city']}; the closest is {ps[0]['name']} at {d[ps[0]['id']]:.0f} miles.")
        bestm = max(range(12), key=lambda i: statistics.mean(p["months"]["overall"][i] for p in ps))
        out.append(f"For this group {MONTH_FULL[bestm]} is the strongest month.")
    elif kind == "region":
        bestm = max(range(12), key=lambda i: statistics.mean(p["months"]["overall"][i] for p in ps))
        worstm = min(range(12), key=lambda i: statistics.mean(p["months"]["overall"][i] for p in ps))
        facts = [f"{camp} with camping" if camp else "", f"{cab} with cabins" if cab else "", f"{free} free to enter" if free else ""]
        facts = [f for f in facts if f]
        out.append(f"{n} parks, " + _join(facts) + "." if facts else f"{n} parks.")
        out.append(f"The region as a whole peaks in {MONTH_FULL[bestm]} and is quietest in {MONTH_FULL[worstm]}.")
    return " ".join(x for x in out if x)
