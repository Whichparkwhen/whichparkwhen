"""Merge rewritten sentences back into content/<st>.json. Exact-match replacement only."""
import json, glob, re, os, sys
RX = re.compile(r"\b(skip|avoid|stay away|steer clear|not worth|don'?t (?:go|bother|come|visit)|worst|miserable|brutal|unbearable|punishing|give it a miss)\b", re.I)
META = re.compile(r"\b(the record|the batch|this entry|rewrite|original)\b", re.I)
items = json.load(open("content/fix/all.json"))
key = {(i["id"], i["field"], i["text"]): i["state"] for i in items}
new = {}
bad = []
for f in sorted(glob.glob("content/fix/out_*.json")):
    for o in json.load(open(f)):
        k = (o["id"], o["field"], o["text"])
        if k not in key: bad.append(("nokey", f, o["id"])); continue
        n = o["new"].strip()
        if RX.search(n) or META.search(n) or not n: bad.append(("banned", o["id"], n)); continue
        if o["field"] == "meta_description" and len(n) > 160: bad.append(("long", o["id"], n)); continue
        new[k] = n
print("rewrites accepted", len(new), "of", len(items), "rejected", len(bad))
for b in bad[:15]: print(b)
by_state = {}
for (pid, field, text), st in key.items():
    by_state.setdefault(st, []).append((pid, field, text))
changed = 0; missed = 0
for st, ks in by_state.items():
    p = f"content/{st}.json"; data = json.load(open(p)); byid = {e["id"]: e for e in data}
    for pid, field, text in ks:
        if (pid, field, text) not in new: missed += 1; continue
        e = byid[pid]
        if text in e[field]: e[field] = e[field].replace(text, new[(pid, field, text)], 1); changed += 1
        else: missed += 1
    json.dump(data, open(p, "w"), ensure_ascii=False, indent=1)
print("applied", changed, "missed", missed)
# residual scan
left = 0
for f in glob.glob("content/[a-z][a-z].json"):
    for e in json.load(open(f)):
        for fk in ("summary", "meta_description", "headline"):
            if isinstance(e.get(fk), str) and RX.search(e[fk]): left += 1
print("entries still flagged", left)
