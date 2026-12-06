"""Retry official-site fetches that failed, with a browser User-Agent and known URL rewrites."""
import json, os, re, html, time, concurrent.futures as cf, requests
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = f"{ROOT}/data/national/enrich"
master = json.load(open(f"{ROOT}/data/national/master.json"))
S = requests.Session()
S.headers.update({"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36",
                  "Accept": "text/html,application/xhtml+xml", "Accept-Language": "en-US,en;q=0.9"})
def rewrite(u):
    u = re.sub(r"ohiodnr\.gov/wps/portal/gov/odnr/", "ohiodnr.gov/", u)
    u = u.replace("http://", "https://")
    return u
def fetch(u):
    try:
        r = S.get(u, timeout=20, allow_redirects=True)
        if r.status_code != 200 or "text/html" not in r.headers.get("content-type", ""): return None, r.status_code
        t = re.sub(r"(?is)<(script|style|nav|footer|header|noscript)[^>]*>.*?</\1>", " ", r.text)
        t = re.sub(r"(?s)<[^>]+>", " ", t); t = html.unescape(re.sub(r"\s+", " ", t)).strip()
        return (t[:12000] if len(t) > 300 else None), 200
    except Exception as e: return None, str(e)[:60]
todo = []
for p in master:
    f = f"{OUT}/{p['qid']}.json"
    if not p.get("website") or not os.path.exists(f): continue
    e = json.load(open(f))
    if not e.get("site_text"): todo.append((p, e, f))
print(len(todo), "to retry", flush=True)
def work(item):
    p, e, f = item
    t, code = fetch(rewrite(p["website"]))
    e["site_text"] = t; e["site_status"] = code; e["retried"] = time.strftime("%Y-%m-%d")
    json.dump(e, open(f, "w")); return bool(t)
ok = 0
with cf.ThreadPoolExecutor(max_workers=4) as ex:
    for i, r in enumerate(ex.map(work, todo)):
        ok += r
        if i % 50 == 49: print(f"{i+1}/{len(todo)} ok={ok}", flush=True)
print("recovered", ok, "of", len(todo))
