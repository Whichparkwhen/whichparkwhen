import requests,json,time,math,csv,re,os,sys
fl=json.load(open('data/parks.json'))
fl=[p for p in fl if p.get('drive_min') is not None and p.get('counts_toward_175',True)]
fl.sort(key=lambda p:p['drive_min']); top=fl[:int(sys.argv[1]) if len(sys.argv)>1 else 16]
def fslug(n):
    s=re.sub(r"[^a-z0-9]+","-",n.lower()).strip("-"); return re.sub(r"-state-(park|trail|reserve|recreation-area.*|archaeological-site|preserve)$","",s) or s
U="https://maps.mail.ru/osm/tools/overpass/api/interpreter"
def hav(a,b,c,d):
    p=math.pi/180; x=0.5-math.cos((c-a)*p)/2+math.cos(a*p)*math.cos(c*p)*(1-math.cos((d-b)*p))/2; return 3958.8*2*math.asin(math.sqrt(x))
OUT='outreach/fl_treasure_coast_leads.json'
rows={}; done=set()
if os.path.exists(OUT):
    for r in json.load(open(OUT)): rows[(r['business'],r['lat'],r['lon'])]=r
    done=set(json.load(open(OUT+'.done'))) if os.path.exists(OUT+'.done') else set()
def save():
    out=sorted(rows.values(),key=lambda r:(r['nearest_park'],r['miles'])); json.dump(out,open(OUT,'w'),indent=1); json.dump(sorted(done),open(OUT+'.done','w'))
    with open('outreach/fl_treasure_coast_leads.csv','w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['nearest_park','miles','business','category','phone','website','address','park_url']); w.writeheader(); [w.writerow({k:r[k] for k in w.fieldnames}) for r in out]
for p in top:
    if p['name'] in done: continue
    q=f'[out:json][timeout:60];(nwr["shop"~"^(boat|fishing|outdoor|bicycle|sports|scuba|surf)$"]["name"](around:10000,{p["lat"]},{p["lon"]});nwr["tourism"~"^(camp_site|caravan_site|guest_house|motel|chalet)$"]["name"](around:10000,{p["lat"]},{p["lon"]});nwr["amenity"~"^(restaurant|cafe|bar|pub|ice_cream|boat_rental|bicycle_rental)$"]["name"](around:6000,{p["lat"]},{p["lon"]});nwr["leisure"="marina"]["name"](around:10000,{p["lat"]},{p["lon"]}););out center 150;'
    ok=False
    for attempt in range(4):
        try:
            r=requests.post(U,data={"data":q},timeout=120,headers={"User-Agent":"WhichParkWhen/1.0 (hello@whichparkwhen.com)"})
            if r.text.startswith('{'): ok=True; break
        except Exception as e: print('err',str(e)[:60],flush=True)
        time.sleep(8)
    if not ok: print('fail',p['name'],flush=True); continue
    for e in r.json().get('elements',[]):
        t=e.get('tags',{}); lat=e.get('lat') or e.get('center',{}).get('lat'); lon=e.get('lon') or e.get('center',{}).get('lon')
        if not lat: continue
        lat=round(lat,4); lon=round(lon,4); key=(t.get('name'),lat,lon); d=hav(lat,lon,p['lat'],p['lon'])
        cat=next((f"{k}={t[k]}" for k in ('shop','tourism','amenity','leisure') if k in t),'')
        addr=" ".join(x for x in [t.get('addr:housenumber'),t.get('addr:street'),t.get('addr:city')] if x)
        rec=rows.get(key)
        if rec is None or d<rec['miles']:
            rows[key]={'business':t.get('name'),'category':cat,'phone':t.get('phone') or t.get('contact:phone') or '','website':t.get('website') or t.get('contact:website') or '','address':addr,'nearest_park':p['name'],'miles':round(d,1),'park_url':f"https://whichparkwhen.com/florida/{fslug(p['name'])}/",'lat':lat,'lon':lon}
    done.add(p['name']); save(); print(p['name'],len(rows),flush=True); time.sleep(2)
print('done',len(rows))
