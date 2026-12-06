"""Merge writer batches into content/fl.json and run quality checks."""
import json, glob, re, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
parks = {p["id"]: p for p in json.load(open(f"{ROOT}/data/parks.json"))}
out = []
for f in sorted(glob.glob(f"{ROOT}/content/out/batch_*.json")):
    out += json.load(open(f))
by = {c["id"]: c for c in out}
BANNED = ["breathtaking","nestled","hidden gem","paradise","oasis","unforgettable","jensen"]
def ngrams(t, n=9):
    w = re.findall(r"[a-z']+", t.lower()); return {" ".join(w[i:i+n]) for i in range(len(w)-n+1)}
problems = []
for pid, p in parks.items():
    c = by.get(pid)
    if not c: problems.append((pid, p["name"], "MISSING")); continue
    for k in ("headline","summary","why_go","good_to_know","meta_description"):
        if k not in c or not c[k]: problems.append((pid, p["name"], f"empty {k}"))
    md = c.get("meta_description","")
    if len(md) > 160: problems.append((pid, p["name"], f"meta too long ({len(md)})"))
    if p["name"].split(" State")[0].lower() not in md.lower(): problems.append((pid, p["name"], "meta lacks park name"))
    wc = len(c.get("summary","").split())
    if wc < 70 or wc > 230: problems.append((pid, p["name"], f"summary {wc} words"))
    txt = " ".join([c.get("headline",""), c.get("summary",""), " ".join(c.get("why_go",[])), " ".join(c.get("good_to_know",[]))])
    for b in BANNED:
        if b in txt.lower(): problems.append((pid, p["name"], f"banned word: {b}"))
    if "!" in c.get("summary",""): problems.append((pid, p["name"], "exclamation"))
    overlap = ngrams(c.get("summary","")) & (ngrams(p["intro"]) | ngrams(p["tagline"]))
    if overlap: problems.append((pid, p["name"], f"copied phrase: '{sorted(overlap)[0]}'"))
    if len(c.get("headline","").split()) > 12: problems.append((pid, p["name"], "headline too long"))
json.dump([by[pid] for pid in parks if pid in by], open(f"{ROOT}/content/fl.json","w"), indent=1, ensure_ascii=False)
print(f"{len(by)} entries merged; {len(problems)} problems")
for pr in problems: print(" ", *pr)
