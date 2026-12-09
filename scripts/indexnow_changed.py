"""Submit to IndexNow only the pages whose content changed in a push.

Compares gen/lastmod.json at two commits (content fingerprints from gen/fingerprint.py):
URLs that are new, or whose fingerprint changed, are submitted. Waits until the live site
serves the pushed build (site/build.txt) so crawlers fetch the new version, not the old one.

usage: python3 scripts/indexnow_changed.py <before_sha> <after_sha> [--dry-run]"""
import json, os, subprocess, sys, time, urllib.request, urllib.error
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOST = "whichparkwhen.com"
KEY = open(os.path.join(ROOT, "gen", "indexnow_key.txt")).read().strip()
before, after = sys.argv[1], sys.argv[2]
dry = "--dry-run" in sys.argv

def manifest(sha):
    try: return json.loads(subprocess.run(["git", "-C", ROOT, "show", f"{sha}:gen/lastmod.json"], capture_output=True, check=True).stdout)
    except Exception: return {}
old, new = (manifest(before) if before.strip("0") else {}), manifest(after)
if old: urls = [f"https://{HOST}{p}" for p, v in new.items() if old.get(p, [None])[0] != v[0]]
else:   # first run, no previous manifest: only pages whose content changed on the newest date
    top = max((v[1] for v in new.values()), default="")
    urls = [f"https://{HOST}{p}" for p, v in new.items() if v[1] == top]
print(f"{len(urls)} changed pages", file=sys.stderr)
if not urls: sys.exit(0)
if len(urls) > 10000: urls = urls[:10000]

want = subprocess.run(["git", "-C", ROOT, "show", f"{after}:site/build.txt"], capture_output=True, text=True).stdout.strip()
if want and not dry:
    for i in range(40):  # up to 20 minutes for Cloudflare to build and deploy
        try:
            live = urllib.request.urlopen(urllib.request.Request(f"https://{HOST}/build.txt?t={time.time()}", headers={"user-agent": "wpw-indexnow/1"}), timeout=20).read().decode().strip()
        except Exception as e: live = f"error {e}"
        if live == want: print("live build matches", want, file=sys.stderr); break
        time.sleep(30)
    else:
        print("live site never showed build", want, "- not submitting", file=sys.stderr); sys.exit(1)
if dry:
    print("\n".join(urls[:20])); sys.exit(0)
body = json.dumps({"host": HOST, "key": KEY, "keyLocation": f"https://{HOST}/{KEY}.txt", "urlList": urls}).encode()
req = urllib.request.Request("https://api.indexnow.org/indexnow", body, {"Content-Type": "application/json; charset=utf-8", "user-agent": "wpw-indexnow/1"})
try:
    r = urllib.request.urlopen(req, timeout=60); print("IndexNow", r.status, len(urls), "urls", file=sys.stderr)
except urllib.error.HTTPError as e:
    print("IndexNow HTTP", e.code, e.read()[:300], file=sys.stderr); sys.exit(1)
