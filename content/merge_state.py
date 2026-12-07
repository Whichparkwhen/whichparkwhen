"""Merge writer output for a state into content/<st>.json with QA: python3 content/merge_state.py TX"""
import json, glob, re, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ab = sys.argv[1].lower()
parks = {p["id"]: p for p in json.load(open(f"{ROOT}/data/states/{ab}.json"))["parks"]}
out = []
for f in sorted(glob.glob(f"{ROOT}/content/out/*.json")):
    if os.path.basename(f).startswith("batch_"): continue
    try: out += json.load(open(f))
    except Exception as e: print("BAD FILE", f, e)
by = {c["id"]: c for c in out if isinstance(c, dict) and "id" in c}
BANNED = ["breathtaking","nestled","hidden gem","paradise","oasis","unforgettable","jensen"]
def ngrams(t, n=9):
    w = re.findall(r"[a-z']+", (t or "").lower()); return {" ".join(w[i:i+n]) for i in range(len(w)-n+1)}
problems = []; good = {}
for pid, p in parks.items():
    c = by.get(pid)
    if not c: problems.append((pid, p["name"], "MISSING")); continue
    bad = False
    for k in ("headline","summary","why_go","good_to_know","meta_description"):
        if k not in c or not c[k]: problems.append((pid, p["name"], f"empty {k}")); bad = True
    md = c.get("meta_description","")
    if len(md) > 160: c["meta_description"] = md[:157].rsplit(" ",1)[0] + "…"
    wc = len(c.get("summary","").split())
    if wc < 50 or wc > 260: problems.append((pid, p["name"], f"summary {wc} words"))
    txt = " ".join([c.get("headline",""), c.get("summary",""), " ".join(c.get("why_go",[])), " ".join(c.get("good_to_know",[]))])
    for b in BANNED:
        if b in txt.lower(): problems.append((pid, p["name"], f"banned word: {b}"))
    n = 14 if p.get("intro_src") == "nps" else 12
    overlap = ngrams(c.get("summary",""), n) & ngrams(p.get("intro",""), n)
    if overlap: problems.append((pid, p["name"], f"copied phrase: '{sorted(overlap)[0]}'")); bad = True
    if not bad: good[pid] = c
json.dump([good[pid] for pid in parks if pid in good], open(f"{ROOT}/content/{ab}.json","w"), indent=1, ensure_ascii=False)
print(f"{ab.upper()}: {len(good)}/{len(parks)} entries accepted; {len(problems)} problems")
for pr in problems[:40]: print(" ", *pr)
