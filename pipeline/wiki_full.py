"""Full Wikipedia article plaintext for parks whose official site text is unusable. Stores wiki_full in enrich files."""
import json, os, re, sys, time, urllib.parse, requests
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
master = json.load(open(f"{ROOT}/data/national/master.json"))
want = set(a.upper() for a in sys.argv[1:])
S = requests.Session(); S.headers.update({"User-Agent": "WhichParkWhen/1.0 (+https://whichparkwhen.com; hello@whichparkwhen.com)"})
def title_of(a): return urllib.parse.unquote(a.rsplit("/wiki/", 1)[-1]).replace("_", " ")
todo = []
for p in master:
    if p["state_abbr"] not in want or not p.get("article"): continue
    f = f"{ROOT}/data/national/enrich/{p['qid']}.json"
    if not os.path.exists(f): continue
    e = json.load(open(f))
    if e.get("wiki_full"): continue
    todo.append((p, e, f))
print(len(todo), "articles", flush=True)
i = 0; ok = 0
while i < len(todo):
    p, e, f = todo[i]
    try:
        r = S.get("https://en.wikipedia.org/w/api.php", params={"action":"query","prop":"extracts","explaintext":1,"titles":title_of(p["article"]),"format":"json","redirects":1}, timeout=30)
    except Exception as ex:
        print("err", ex, flush=True); time.sleep(10); continue
    if r.status_code == 429:
        w = int(r.headers.get("retry-after", "60")) + 3; print(f"429 sleep {w}", flush=True); time.sleep(w); continue
    if r.status_code == 200:
        pages = r.json().get("query", {}).get("pages", {})
        txt = next(iter(pages.values()), {}).get("extract", "") or ""
        txt = re.split(r"\n==\s*(References|External links|See also|Notes|Gallery)\s*==", txt)[0]
        txt = re.sub(r"\n==+\s*([^=]+?)\s*==+\n", r"\n\1: ", txt)
        e["wiki_full"] = txt[:8000]; json.dump(e, open(f, "w")); ok += bool(txt)
    i += 1
    if i % 25 == 0: print(f"{i}/{len(todo)} ok={ok}", flush=True)
    time.sleep(1.2)
print("done", ok, "of", len(todo))
