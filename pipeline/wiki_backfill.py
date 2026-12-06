"""Backfill Wikipedia intro extracts + lead images via the action API, 20 titles per request, sequential and polite.
Writes into data/national/wiki_extracts.json (same cache enrich.py uses) and patches data/national/enrich/<qid>.json.
"""
import json, os, time, urllib.parse, requests, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = f"{ROOT}/data/national/wiki_extracts.json"
master = json.load(open(f"{ROOT}/data/national/master.json"))
wiki = json.load(open(CACHE)) if os.path.exists(CACHE) else {}
S = requests.Session(); S.headers.update({"User-Agent": "WhichParkWhen/1.0 (+https://whichparkwhen.com; hello@whichparkwhen.com)"})
def title_of(a): return urllib.parse.unquote(a.rsplit("/wiki/", 1)[-1]).replace("_", " ")
need = sorted({title_of(p["article"]) for p in master if p.get("article") and not (wiki.get(title_of(p["article"])) or {}).get("extract")})
print(len(need), "titles to fetch", flush=True)
i = 0; strikes = 0
while i < len(need):
    batch = need[i:i+20]
    try:
        r = S.get("https://en.wikipedia.org/w/api.php", params={"action":"query","prop":"extracts|pageimages","exintro":1,"explaintext":1,"exlimit":20,
                   "titles":"|".join(batch),"format":"json","pithumbsize":960,"redirects":1}, timeout=30)
    except Exception as e:
        print("err", e); time.sleep(10); continue
    if r.status_code == 429:
        strikes += 1; wait = int(r.headers.get("retry-after", "60")) + 5
        print(f"429, sleeping {wait}s (strike {strikes})", flush=True); time.sleep(wait)
        if strikes > 20: break
        continue
    if r.status_code != 200:
        print("status", r.status_code); time.sleep(10); continue
    j = r.json(); norm = {}
    for n in j.get("query", {}).get("normalized", []) + j.get("query", {}).get("redirects", []): norm[n["to"]] = norm.get(n["from"], n["from"])
    for pg in j.get("query", {}).get("pages", {}).values():
        t = pg.get("title"); orig = norm.get(t, t)
        ext = (pg.get("extract") or "").strip()
        wiki[orig] = {"extract": ext[:3000] or None, "image": (pg.get("thumbnail") or {}).get("source")}
        if orig != t: wiki[t] = wiki[orig]
    for t in batch: wiki.setdefault(t, {"extract": None, "image": None})
    i += 20
    if (i // 20) % 5 == 0:
        json.dump(wiki, open(CACHE, "w")); print(f"{i}/{len(need)} cached {sum(1 for v in wiki.values() if v.get('extract'))}", flush=True)
    time.sleep(1.5)
json.dump(wiki, open(CACHE, "w"))
# patch enrich files
n = 0
for p in master:
    f = f"{ROOT}/data/national/enrich/{p['qid']}.json"
    if not p.get("article") or not os.path.exists(f): continue
    w = wiki.get(title_of(p["article"]))
    if not w or not w.get("extract"): continue
    e = json.load(open(f))
    if e.get("wiki_extract"): continue
    e["wiki_extract"] = w["extract"]; e["wiki_image"] = w.get("image"); json.dump(e, open(f, "w")); n += 1
print("patched", n, "enrich files; total with extract:", sum(1 for v in wiki.values() if v.get("extract")))
