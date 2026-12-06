"""Enrich master parks with Wikipedia extracts and official-site text (facts only; never republished verbatim).
Usage: python3 pipeline/enrich.py [STATE_ABBR ...]   (no args = all)
Writes data/national/enrich/<qid>.json ; skips ones already present.
"""
import json, os, re, sys, time, html, concurrent.futures as cf, urllib.parse
import requests
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = f"{ROOT}/data/national/enrich"; os.makedirs(OUT, exist_ok=True)
UA = {"User-Agent": "WhichParkWhen/1.0 (+https://whichparkwhen.com; hello@whichparkwhen.com)"}
master = json.load(open(f"{ROOT}/data/national/master.json"))
want = set(a.upper() for a in sys.argv[1:])
todo = [p for p in master if (not want or p["state_abbr"] in want) and not os.path.exists(f"{OUT}/{p['qid']}.json")]
print(len(todo), "to enrich")
S = requests.Session(); S.headers.update(UA); S.headers.update({"Api-User-Agent":"WhichParkWhen/1.0 (hello@whichparkwhen.com)"})

WIKI_CACHE = f"{ROOT}/data/national/wiki_extracts.json"
wiki = json.load(open(WIKI_CACHE)) if os.path.exists(WIKI_CACHE) else {}
def title_of(article): return urllib.parse.unquote(article.rsplit("/wiki/",1)[-1]).replace("_"," ")
def wiki_batch(parks):
    """REST summary endpoint, sequential, ~4/sec; cached to disk."""
    need = [p for p in parks if p.get("article") and title_of(p["article"]) not in wiki]
    strikes = 0
    for i, p in enumerate(need):
        t = title_of(p["article"]); slug = urllib.parse.quote(t.replace(" ","_"))
        try:
            r = S.get(f"https://en.wikipedia.org/api/rest_v1/page/summary/{slug}", timeout=20)
            if r.status_code == 429:
                strikes += 1; print(f"wiki 429 (#{strikes}) at {i}/{len(need)}", flush=True)
                if strikes >= 3: print("wiki: rate-limited, deferring the rest to a later run", flush=True); break
                time.sleep(30); continue
            if r.status_code == 200:
                j = r.json(); wiki[t] = {"extract": (j.get("extract") or "")[:3000], "image": (j.get("originalimage") or j.get("thumbnail") or {}).get("source")}
            else: wiki[t] = {"extract": None, "image": None}
        except Exception: pass
        time.sleep(0.6)
        if i % 25 == 24: json.dump(wiki, open(WIKI_CACHE,"w")); print(f"wiki {i+1}/{len(need)}", flush=True)
    json.dump(wiki, open(WIKI_CACHE,"w"))
def wiki_extract(article):
    if not article: return None, None
    w = wiki.get(title_of(article)); return (w["extract"], w["image"]) if w else (None, None)

def site_text(url):
    if not url: return None, None
    try:
        r = S.get(url, timeout=15, allow_redirects=True)
        if r.status_code != 200 or "text/html" not in r.headers.get("content-type",""): return None, r.status_code
        t = re.sub(r"(?is)<(script|style|nav|footer|header|noscript)[^>]*>.*?</\1>", " ", r.text)
        t = re.sub(r"(?s)<[^>]+>", " ", t); t = html.unescape(re.sub(r"\s+", " ", t)).strip()
        return t[:12000], 200
    except Exception as e:
        return None, str(e)[:60]

def work(p):
    ex, img = wiki_extract(p.get("article"))
    st, code = site_text(p.get("website"))
    rec = {"qid": p["qid"], "wiki_extract": ex, "wiki_image": img, "site_text": st, "site_status": code, "fetched": time.strftime("%Y-%m-%d")}
    json.dump(rec, open(f"{OUT}/{p['qid']}.json","w"))
    return p["qid"], bool(ex), bool(st)

wiki_batch(todo)
done = 0; t0 = time.time(); okw = oks = 0
with cf.ThreadPoolExecutor(max_workers=8) as ex:
    for qid, w, s in ex.map(work, todo):
        done += 1; okw += w; oks += s
        if done % 100 == 0: print(f"{done}/{len(todo)} wiki={okw} site={oks} {time.time()-t0:.0f}s", flush=True)
print(f"done {done}: wiki={okw} site={oks}")
