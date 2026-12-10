"""Park-vs-park comparison pages and national phenomenon pages."""
import math, html
MONTH_FULL = ["January","February","March","April","May","June","July","August","September","October","November","December"]
MONTHS = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
SIG = ["springs","beach","waterfall","cave","hot springs","lighthouse","historic","winter sports","camping","cabins","paddling","hiking"]
def esc(s): return html.escape(str(s or ""))
def hav(a, b, c, d):
    p = math.pi/180; x = 0.5 - math.cos((c-a)*p)/2 + math.cos(a*p)*math.cos(c*p)*(1-math.cos((d-b)*p))/2
    return 3958.8*2*math.asin(math.sqrt(x))

def pairs_for(parks, content, max_miles=70):
    """Unique pairs: each park matched with its nearest peer sharing a signature tag; both need editorial copy."""
    good = [p for p in parks if p["counts"] and p["id"] in content]
    seen = set(); out = []
    for p in good:
        sig = next((t for t in SIG if t in p["tags"]), None)
        if not sig: continue
        cands = [(hav(p["lat"], p["lon"], q["lat"], q["lon"]), q) for q in good if q is not p and sig in q["tags"]]
        cands = [c for c in cands if c[0] <= max_miles]
        if not cands: continue
        d, q = min(cands, key=lambda x: x[0])
        key = tuple(sorted([p["id"], q["id"]]))
        if key in seen: continue
        seen.add(key); out.append((p, q, sig, d))
    return out

def diff_lines(a, b):
    """'Choose A if…' bullets from differences."""
    ta, tb = set(a["tags"]), set(b["tags"])
    only_a = [t for t in ("cabins","camping","RV","swimming","beach","springs","paddling","boat ramp","hiking","biking","historic","museum","playground","pet friendly","waterfall","cave","lighthouse","dark skies","snorkel/dive","tubing","manatees") if t in ta and t not in tb][:3]
    only_b = [t for t in ("cabins","camping","RV","swimming","beach","springs","paddling","boat ramp","hiking","biking","historic","museum","playground","pet friendly","waterfall","cave","lighthouse","dark skies","snorkel/dive","tubing","manatees") if t in tb and t not in ta][:3]
    oa, ob = a["months"]["overall"], b["months"]["overall"]
    a_wins = [MONTHS[i] for i in range(12) if oa[i] - ob[i] >= 0.3]; b_wins = [MONTHS[i] for i in range(12) if ob[i] - oa[i] >= 0.3]
    la, lb = [], []
    if only_a: la.append("you want " + ", ".join(only_a) + (" — " + b["name"] + " doesn't list " + ("them" if len(only_a) > 1 else "it")))
    if only_b: lb.append("you want " + ", ".join(only_b) + (" — " + a["name"] + " doesn't list " + ("them" if len(only_b) > 1 else "it")))
    if a_wins: la.append(f"you're going in {', '.join(a_wins)} (it scores higher those months)")
    if b_wins: lb.append(f"you're going in {', '.join(b_wins)} (it scores higher those months)")
    fa, fb = a.get("fee_num"), b.get("fee_num")
    if fa is not None and fb is not None and fa != fb:
        (la if fa < fb else lb).append(f"you'd rather pay {'nothing' if min(fa,fb)==0 else '$%g' % min(fa,fb)} than ${max(fa,fb):g}")
    aa, ab = a.get("acres") or 0, b.get("acres") or 0
    if aa and ab and max(aa, ab) > 2 * min(aa, ab):
        (la if aa > ab else lb).append(f"you want room to roam ({int(round(max(aa,ab))):,} acres vs {int(round(min(aa,ab))):,})")
        (lb if aa > ab else la).append("you want something you can see in a morning")
    ca, cb = sum(a["months"]["crowds"]), sum(b["months"]["crowds"])
    if abs(ca - cb) >= 6: (la if ca > cb else lb).append("you want the quieter of the two")
    return la[:4], lb[:4]

def compare_page(st, a, b, sig, dist, content, band, ramp, park_card):
    S = st["name"]; slug = st["slug"]
    ca, cb = content.get(a["id"]), content.get(b["id"])
    la, lb = diff_lines(a, b)
    oa, ob = a["months"]["overall"], b["months"]["overall"]
    def row(p, o):
        return f'<div class="lbl"><a href="/{slug}/{p["slug"]}/">{esc(p["name"].split(" State")[0])}</a></div>' + "".join(f'<div class="c" data-score-band="{band(v)}">{v:.1f}</div>' for v in o)
    heat = '<div class="heat"><div></div>' + "".join(f'<div class="m">{m}</div>' for m in MONTHS) + row(a, oa) + row(b, ob) + "</div>"
    def facts(p):
        fee = "Free" if p.get("fee_num") == 0 else (f"${p['fee_num']:g}" if p.get("fee_num") is not None else "Not listed")
        return (f'<div class="card"><h3><a href="/{slug}/{p["slug"]}/">{esc(p["name"])}</a></h3>'
                + (f'<div class="media" style="aspect-ratio:16/10;overflow:hidden;border-radius:2px;margin:8px 0"><img src="{esc(p["image"])}" alt="" loading="lazy" style="width:100%;height:100%;object-fit:cover"></div>' if p.get("image") else "")
                + f'<p style="font-family:var(--font-display);font-style:italic;color:var(--text-secondary)">{esc((content.get(p["id"]) or {}).get("headline",""))}</p>'
                + f'<div class="facts"><div><b>Best months</b>{", ".join(p["best_months"])}</div><div><b>Fee</b>{esc(fee)}</div><div><b>Size</b>{f"{int(round(p["acres"])):,} acres" if p.get("acres") else "—"}</div><div><b>Region</b>{esc(p["region"])}</div></div>'
                + f'<div class="tags" style="margin-top:10px">{"".join(f"<span class=tag>{esc(t)}</span>" for t in p["tags"][:10])}</div></div>')
    sumA = (ca or {}).get("summary","").split("\n\n")[0]; sumB = (cb or {}).get("summary","").split("\n\n")[0]
    winner = a if sum(oa) >= sum(ob) else b
    best_m = max(range(12), key=lambda i: max(oa[i], ob[i]))
    body = f"""<div class="wrap"><section class="hero"><div class="eyebrow"><a href="/{slug}/lists/" style="color:inherit;text-decoration:none">Lists &amp; guides</a> · {esc(S)} · Compare</div>
<h1>{esc(a['name'])} vs {esc(b['name'])}</h1>
<p class="reading" style="font-size:17px;line-height:1.6;color:var(--text-secondary)">Two {esc(S)} parks about {dist:.0f} miles apart that both offer {esc(sig)}. Across the year {esc(winner['name'])} scores slightly higher ({sum(winner['months']['overall'])/12:.1f} vs {sum((b if winner is a else a)['months']['overall'])/12:.1f} average), but the right answer depends on the month and what you're after — {MONTH_FULL[best_m]} is the strongest month for the pair.</p></section>
<div class="grid" style="grid-template-columns:1fr 1fr">{facts(a)}{facts(b)}</div>
<div class="card"><h2>Month by month</h2>{heat}<p class="note">Overall score, 1 = off-season to 5 = ideal. Scores blend comfort, bugs, activity fit and crowds; see <a href="/about/">how they work</a>.</p></div>
<div class="grid" style="grid-template-columns:1fr 1fr"><div class="card"><h3>Choose {esc(a['name'].split(' State')[0])} if…</h3><ul class="plain">{"".join(f"<li>{esc(x)}</li>" for x in la) or "<li>you prefer its region or it's the closer drive</li>"}</ul></div>
<div class="card"><h3>Choose {esc(b['name'].split(' State')[0])} if…</h3><ul class="plain">{"".join(f"<li>{esc(x)}</li>" for x in lb) or "<li>you prefer its region or it's the closer drive</li>"}</ul></div></div>
{f'<div class="card"><h2>In brief</h2><p><b>{esc(a["name"])}.</b> {esc(sumA)}</p><p><b>{esc(b["name"])}.</b> {esc(sumB)}</p></div>' if sumA or sumB else ''}
<div class="card"><p><a class="cta" href="/{slug}/map/#{a['slug']}">See both on the map with your drive times →</a></p></div>
</div>"""
    title = f"{a['name']} vs {b['name']}: which to visit, and when"
    desc = f"{a['name']} or {b['name']}? Side-by-side month scores, fees, size and what each has, with a plain answer for each month."
    return f"/{slug}/compare/{a['slug']}-vs-{b['slug']}/", title, desc, body

PHENOMENA = [
    ("manatees", "manatees", "Where to see manatees", "Florida's springs fill with manatees when the Gulf and the rivers turn cold. Cold snaps in December through February bring the most animals; by April most have left.", [10,11,0,1,2]),
    ("fall-color", "fall foliage", "Where to see fall color in state parks", "Peak color runs north to south and high to low from late September into early November. These parks are known for it, ranked by how good their peak month is.", [8,9,10]),
    ("wildflowers", "wildflowers", "Where to see wildflowers in state parks", "Desert and California blooms come first in March, mountain meadows last in July. Ranked by each park's bloom-season score.", [2,3,4,5,6]),
    ("dark-skies", "dark skies", "Darkest skies in state and national parks", "Parks that promote stargazing, ranked by their best clear-season month. New-moon weeks are the ones to book.", [0,1,2,8,9,10,11]),
    ("waterfalls", "waterfall", "State parks with waterfalls, ranked by flow season", "Waterfalls run hardest with snowmelt and spring rain. These parks are ranked by their March–May score, the months the falls are worth the hike.", [2,3,4,5]),
    ("hot-springs", "hot springs", "Hot springs you can visit in a park", "Developed and natural hot springs inside state and national parks, ranked for the cold months when they're best.", [10,11,0,1,2]),
    ("caves", "cave", "Show caves and caverns in state and national parks", "Underground it is the same temperature all year, so these are the best hot-day and rainy-day parks in the country.", list(range(12))),
    ("winter-sports", "winter sports", "State parks for cross-country skiing, snowshoeing and sledding", "Parks that groom or promote winter trails, ranked by their December–March score.", [11,0,1,2]),
]
import json as _json, os as _os
_PI = _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), "data", "phenomena_images.json")
PHEN_META = {}
PHEN_IMAGES = _json.load(open(_PI)) if _os.path.exists(_PI) else {}
PHERO_CSS = ".phero{margin:20px 0 0;position:relative;border-radius:4px;overflow:hidden;background:#263C36}.phero img{display:block;width:100%;height:clamp(220px,38vw,440px);object-fit:cover}.phero figcaption{position:absolute;right:0;bottom:0;background:rgba(20,30,27,.6);color:#F2EFE5;font-size:11px;padding:3px 8px}.ptiles{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:16px;margin:20px 0}.ptile{display:block;background:var(--surface);border:1px solid var(--rule);border-radius:4px;overflow:hidden;color:var(--text);text-decoration:none}.ptile img{display:block;width:100%;aspect-ratio:3/2;object-fit:cover}.ptile b{display:block;font-family:var(--font-display);font-size:20px;line-height:1.2;padding:12px 14px 2px}.ptile span{display:block;padding:0 14px 14px;color:var(--text-secondary);font-size:14px}.ptile:hover b{color:var(--clay)}.ptile small{display:block;padding:0 14px 10px;color:var(--text-muted);font-size:11px}"
def season_label(months):
    ms = sorted(set(months))
    if len(ms) >= 12: return "any time of year"
    # start = first month whose previous month is not in the set
    start = next(m for m in ms if (m - 1) % 12 not in ms)
    end = (start + len(ms) - 1) % 12
    return MONTH_FULL[start] if len(ms) == 1 else f"{MONTH_FULL[start]} to {MONTH_FULL[end]}"
def phenomenon_pages(summaries, band, park_card_fn):
    out = []
    for slug, tag, h1, intro, months in PHENOMENA:
        rows = []
        for s in summaries:
            for p in s["parks"]:
                if tag in p["tags"] and p.get("counts"):
                    peak = max(months, key=lambda i: p["months"]["overall"][i])
                    rows.append((p["months"]["overall"][peak], peak, s, p))
        rows.sort(key=lambda r: -r[0])
        top = rows[:48]
        if len(top) < 4: continue
        by_state = {}
        for sc, pk, s, p in rows: by_state[s["name"]] = by_state.get(s["name"], 0) + 1
        states_txt = ", ".join(f"{k} ({v})" for k, v in sorted(by_state.items(), key=lambda x: -x[1])[:8])
        cards = "".join(park_card_fn(s["st"], p, month=pk, reason=f"Peak month {MONTH_FULL[pk]} · {s['name']}") for sc, pk, s, p in top)
        im = PHEN_IMAGES.get(slug)
        fig = (f'<figure class="phero"><img src="{esc(im["img"])}" alt="{esc(im["alt"])}" fetchpriority="high"><figcaption>{esc(im["park"])} · Photo: {esc(im["credit"])}</figcaption></figure>') if im else ""
        body = f"""<style>{PHERO_CSS}</style><div class="wrap">{fig}<section class="hero"><div class="eyebrow" style="color:var(--clay)">Natural phenomena · best {season_label(months)}</div><h1>{esc(h1)}</h1>
<p class="reading" style="font-size:17px;line-height:1.6;color:var(--text-secondary)">{esc(intro)} {len(rows)} parks across the country carry this feature; the most by state: {esc(states_txt)}.</p></section>
<div class="card"><div class="grid">{cards}</div></div>
<p class="note">Each card shows the park's score in its own peak month for this phenomenon. Scores blend comfort, bugs, crowds and activity fit (1 = off-season, 5 = ideal); see <a href="/about/">how they work</a>.</p></div>"""
        out.append((f"/phenomena/{slug}/", f"{h1} ({len(rows)} parks, ranked by season)", intro[:150], body))
        PHEN_META[f"/phenomena/{slug}/"] = {"slug": slug, "n": len(rows), "season": season_label(months), "h1": h1}
    return out
