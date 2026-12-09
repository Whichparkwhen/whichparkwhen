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
todo = [(p["id"], p["image"]) for p in parks if p.get("image") and "nps.gov" in p["image"] and not os.path.exists(os.path.join(OUT, p["id"] + ".jpg"))]
print(len(todo), "to fetch", file=sys.stderr)

def one(item):
    pid, url = item
    try:
        raw = urllib.request.urlopen(urllib.request.Request(url, headers={"user-agent": "whichparkwhen.com image cache (hello@whichparkwhen.com)"}), timeout=60).read()
        im = ImageOps.exif_transpose(Image.open(io.BytesIO(raw))).convert("RGB")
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
