"""Florida park photos from Wikipedia lead images (search by name). Writes data/fl_images.json {unit_id: {image, title}}."""
import json, time, requests, re
S = requests.Session(); S.headers.update({"User-Agent": "WhichParkWhen/1.0 (+https://whichparkwhen.com; hello@whichparkwhen.com)"})
parks = json.load(open("data/parks.json"))
out = {}
try: out = json.load(open("data/fl_images.json"))
except Exception: pass
for p in parks:
    if p["id"] in out: continue
    q = p["name"] + " Florida"
    for attempt in range(6):
        r = S.get("https://en.wikipedia.org/w/api.php", params={"action":"query","generator":"search","gsrsearch":q,"gsrlimit":1,"prop":"pageimages","piprop":"thumbnail","pithumbsize":1200,"format":"json"}, timeout=30)
        if r.status_code == 429: time.sleep(int(r.headers.get("retry-after","30"))+2); continue
        break
    pages = (r.json().get("query") or {}).get("pages") or {}
    pg = next(iter(pages.values()), {})
    title = pg.get("title",""); thumb = (pg.get("thumbnail") or {}).get("source")
    # accept only if the article title shares the park's distinctive first words
    key = re.sub(r"\b(state|park|preserve|trail|historic|site|recreation|area|archaeological|botanical|geological|the|of|and)\b", "", p["name"].lower()).split()
    ok = thumb and key and all(k in title.lower() for k in key[:2])
    out[p["id"]] = {"image": thumb.split("?")[0] if ok else "", "title": title if ok else ""}
    json.dump(out, open("data/fl_images.json","w"), indent=0)
    time.sleep(1.2)
print(sum(1 for v in out.values() if v["image"]), "of", len(parks), "with images")
