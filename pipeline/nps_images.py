"""Download NPS park photos once and store web-sized copies in gen/assets/img/nps/<park id>.jpg.

nps.gov serves 2-5 MB originals with no resizing, which made the home page ~15 MB on mobile.
Copies are 960 px wide (the same width the Wikimedia thumbnails use), progressive JPEG, ~100-150 KB.
The build (gen/build_site.py) swaps a park's nps.gov image URL for the local copy when it exists.
NPS photos on nps.gov are generally public domain; credits stay as recorded in the data.

usage: python3 pipeline/nps_images.py   (skips photos already downloaded)"""
import io, json, os, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageOps
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "gen", "assets", "img", "nps")
os.makedirs(OUT, exist_ok=True)
parks = json.load(open(os.path.join(ROOT, "data", "states", "np.json")))["parks"]
# 960 px for every NPS photo; also a 1600 px copy for the headline national parks, which can be the home-page hero
todo = [(p["id"], p["image"], bool(p.get("counts"))) for p in parks if p.get("image") and "nps.gov" in p["image"]
        and (not os.path.exists(os.path.join(OUT, p["id"] + ".jpg")) or (p.get("counts") and not os.path.exists(os.path.join(OUT, p["id"] + "-1600.jpg"))))]
print(len(todo), "to fetch", file=sys.stderr)

def one(item):
    pid, url, hero = item
    try:
        raw = urllib.request.urlopen(urllib.request.Request(url, headers={"user-agent": "whichparkwhen.com image cache (hello@whichparkwhen.com)"}), timeout=60).read()
        im = ImageOps.exif_transpose(Image.open(io.BytesIO(raw))).convert("RGB")
        if hero:
            big = im.resize((1600, round(im.height * 1600 / im.width)), Image.LANCZOS) if im.width > 1600 else im
            big.save(os.path.join(OUT, pid + "-1600.jpg"), "JPEG", quality=74, optimize=True, progressive=True)
        if im.width > 960: im = im.resize((960, round(im.height * 960 / im.width)), Image.LANCZOS)
        im.save(os.path.join(OUT, pid + ".jpg"), "JPEG", quality=78, optimize=True, progressive=True)
        return pid, len(raw), os.path.getsize(os.path.join(OUT, pid + ".jpg"))
    except Exception as e:
        return pid, -1, str(e)[:80]

with ThreadPoolExecutor(8) as ex:
    res = list(ex.map(one, todo))
bad = [r for r in res if r[1] < 0]
ok = [r for r in res if r[1] >= 0]
print(f"ok {len(ok)}  failed {len(bad)}  original {sum(r[1] for r in ok)/1e6:.0f} MB -> {sum(r[2] for r in ok)/1e6:.1f} MB", file=sys.stderr)
for b in bad[:10]: print("  fail", b, file=sys.stderr)
