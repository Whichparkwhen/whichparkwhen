"""Ping IndexNow (Bing, Yandex, Seznam, Naver share the index) with every URL in the sitemap.
Usage: python3 pipeline/indexnow.py [--all | url ...]   (default: URLs changed in the last build, falling back to all)"""
import json, os, re, sys, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEY = open(f"{ROOT}/gen/indexnow_key.txt").read().strip()
HOST = "whichparkwhen.com"
import glob
urls = []
for f in sorted(glob.glob(f"{ROOT}/site/sitemaps/*.xml")) or [f"{ROOT}/site/sitemap.xml"]:
    urls += re.findall(r"<loc>([^<]+)</loc>", open(f).read())
args = [a for a in sys.argv[1:] if not a.startswith("--")]
if args: urls = args
print(len(urls), "urls", file=sys.stderr)
ok = 0
for i in range(0, len(urls), 10000):   # IndexNow accepts up to 10,000 per POST
    body = json.dumps({"host": HOST, "key": KEY, "keyLocation": f"https://{HOST}/{KEY}.txt", "urlList": urls[i:i+10000]}).encode()
    req = urllib.request.Request("https://api.indexnow.org/indexnow", body, {"Content-Type": "application/json; charset=utf-8"})
    try:
        r = urllib.request.urlopen(req, timeout=60); print("batch", i//10000, r.status, file=sys.stderr); ok += 1
    except urllib.error.HTTPError as e:
        print("batch", i//10000, "HTTP", e.code, e.read()[:200], file=sys.stderr)
sys.exit(0 if ok else 1)
