"""One-off: seed gen/lastmod.json from git history.

Walks every commit oldest-first, fingerprints each version of each built page (gen/fingerprint.py)
and records the date of the last commit in which the page's *content* changed. Template-only
commits (favicon, scripts, styles) don't move a page's date.

usage: python3 scripts/seed_lastmod.py"""
import json, os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "gen"))
from fingerprint import fingerprint

log = subprocess.run(["git", "-C", ROOT, "log", "--reverse", "--no-renames", "--format=C %cs", "--raw", "--no-abbrev", "--", "site/"],
                     capture_output=True, text=True, check=True).stdout
todo = []  # (date, path, blob)
date = None
for line in log.splitlines():
    if line.startswith("C "): date = line[2:]; continue
    if not line.startswith(":"): continue
    meta, path = line.split("\t", 1)
    parts = meta.split()
    blob, status = parts[3], parts[4]
    if status == "D" or not path.endswith("/index.html"): continue
    url = "/" + path[len("site/"):-len("index.html")]
    todo.append((date, url, blob))
print(len(todo), "page versions", file=sys.stderr)

cat = subprocess.Popen(["git", "-C", ROOT, "cat-file", "--batch"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
state = {}  # url -> [fp, date]
for i, (d, url, blob) in enumerate(todo):
    cat.stdin.write((blob + "\n").encode()); cat.stdin.flush()
    hdr = cat.stdout.readline().split()
    size = int(hdr[2]); data = cat.stdout.read(size); cat.stdout.read(1)
    fp = fingerprint(data.decode("utf-8", "ignore"), url)
    if url not in state or state[url][0] != fp: state[url] = [fp, d]
    if i % 20000 == 0: print(i, file=sys.stderr)
cat.stdin.close()
json.dump(dict(sorted(state.items())), open(os.path.join(ROOT, "gen", "lastmod.json"), "w"), separators=(",", ":"))
print(len(state), "pages seeded", file=sys.stderr)
