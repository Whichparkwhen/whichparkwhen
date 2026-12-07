"""Make writer batches for a state: python3 content/make_batches.py TX [batch_size]"""
import json, os, sys, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, f"{ROOT}/pipeline")
ab = sys.argv[1].upper(); size = int(sys.argv[2]) if len(sys.argv) > 2 else 25
d = json.load(open(f"{ROOT}/data/states/{ab.lower()}.json"))
MONTHS = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
# cleaned site text comes from build_states' clean_text; re-derive quickly
import importlib.util
spec = importlib.util.spec_from_file_location("bs", f"{ROOT}/pipeline/build_states.py")
src = open(f"{ROOT}/pipeline/build_states.py").read().split("FEE_RX")[0].replace("want = set(a.upper() for a in sys.argv[1:])", "want = set()")
ns = {"__file__": f"{ROOT}/pipeline/build_states.py"}; exec(src, ns)
master_by = {p["qid"]: p for p in ns["master"]}
def facts(p):
    t = ns["clean_text"](master_by[p["id"]]) if p["id"] in master_by else ""
    # keep sentences that carry facts; drop menu-ish fragments
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", t) if 40 < len(s.strip()) < 400 and s.count(" ") > 5]
    out = " ".join(sents)[:2800]
    if len(out) < 300:
        e = json.load(open(f"{ROOT}/data/national/enrich/{p['id']}.json")) if os.path.exists(f"{ROOT}/data/national/enrich/{p['id']}.json") else {}
        full = (e.get("wiki_full") or "")
        if full: out = (out + " " + full)[:2800].strip()
    return out
recs = []
for p in d["parks"]:
    o = p["months"]["overall"]; worst = [MONTHS[i] for i in sorted(sorted(range(12), key=lambda i: o[i])[:2])]
    recs.append({"id": p["id"], "name": p["name"], "state": d["name"], "region": p["region"], "acres": p["acres"], "zone": p["zone_label"],
                 "intro": p["intro"], "site_facts": facts(p), "hours": p["hours"], "fees": p["fees"], "experiences": p["experiences"], "amenities": p["amenities"],
                 "tags": p["tags"], "best_months": p["best_months"], "worst_months": worst, "season_notes": p["season_notes"],
                 "month_scores": {k: p["months"][k] for k in ("overall","comfort","bugs","crowds","activity")}, "established": p.get("inception")})
os.makedirs(f"{ROOT}/content/batches", exist_ok=True)
n = 0
for i in range(0, len(recs), size):
    n += 1; json.dump(recs[i:i+size], open(f"{ROOT}/content/batches/{ab.lower()}_{n}.json", "w"), ensure_ascii=False)
print(f"{ab}: {len(recs)} parks → {n} batches; with intro {sum(1 for r in recs if r['intro'])}, with site facts {sum(1 for r in recs if len(r['site_facts'])>200)}")
