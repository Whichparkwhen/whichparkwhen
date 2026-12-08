"""Pull monthly Recreation Visits for every NPS unit from IRMA Stats (SSRS Query Builder).
Writes data/national/nps_visits_raw.csv. Standard library only."""
import re, sys, html, time, http.cookiejar, urllib.request, urllib.parse

BASE = "https://irma.nps.gov"
VIEWER = ("/Stats/MvcReportViewer.aspx?_id=35aa0c49-6bd5-482a-8e98-b4a41a3fb2d6&_m=Remote&_r=%2fIRMA+Prod%2fSTATS%2fNational+Reports%2f"
          "Query+Builder+for+Public+Use+Statistics+(1979+-+Last+Calendar+Year)&_15=True&_16=True&_18=True&_19=True&_34=False&_35=False&_39=880px")
YEARS = {"2023", "2024", "2025"}
OUT = sys.argv[1] if len(sys.argv) > 1 else "data/national/nps_visits_raw.csv"

cj = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
op.addheaders = [("User-Agent", "Mozilla/5.0 (X11; Linux x86_64) whichparkwhen.com data pull")]

def get(url):
    return op.open(url, timeout=180).read().decode("utf-8", "replace")

def post(url, data):
    body = urllib.parse.urlencode(data, doseq=True).encode()
    return op.open(urllib.request.Request(url, body, {"Content-Type": "application/x-www-form-urlencoded"}), timeout=300).read().decode("utf-8", "replace")

def hidden(page):
    return {m.group(1): html.unescape(m.group(2)) for m in re.finditer(r'<input type="hidden" name="([^"]+)"(?: id="[^"]*")? value="([^"]*)"', page)}

def params(page):
    """ctlNN -> {'prompt':..., 'enabled':bool, 'options':[(name,label)], 'kind':'multi'|'bool'}"""
    out = {}
    for m in re.finditer(r'<label for="ReportViewer_ctl04_(ctl\d+)_txtValue"><span[^>]*>(?:<font[^>]*>)?([^<]*)', page):
        c, prompt = m.group(1), html.unescape(m.group(2)).strip()
        opts = [(f"ReportViewer$ctl04${c}$divDropDown${o.group(1)}", html.unescape(o.group(2)).replace("\xa0", " ").strip())
                for o in re.finditer(rf'<input id="ReportViewer_ctl04_{c}_divDropDown_(ctl\d+)" type="checkbox"[^>]*/><label for="[^"]*">([^<]*)</label>', page)]
        out[c] = {"prompt": prompt, "enabled": bool(opts), "options": opts}
    return out

def choose(c, p):
    """indices (0-based, excluding '(Select All)') to select"""
    pr = p["prompt"].lower()
    opts = [l for n, l in p["options"] if l != "(Select All)"]
    if "year" in pr: return [i for i, l in enumerate(opts) if l in YEARS]
    if "field name" in pr: return [i for i, l in enumerate(opts) if l == "Recreation Visits"]
    if "additional" in pr: return [i for i, l in enumerate(opts) if l == "None"]
    return list(range(len(opts)))

page = get(BASE + VIEWER)
url = BASE + "/Stats/MvcReportViewer.aspx?" + VIEWER.split("?", 1)[1]
form_action = re.search(r'<form[^>]*action="([^"]*)"', page)
if form_action: url = urllib.parse.urljoin(BASE + VIEWER, html.unescape(form_action.group(1)))
chosen = {}
for step in range(12):
    ps = params(page)
    pending = [(c, p) for c, p in sorted(ps.items()) if p["enabled"] and c not in chosen and p["options"]]
    print(f"step {step}: enabled={[ (c,p['prompt'],len(p['options'])) for c,p in ps.items() if p['enabled']]}", file=sys.stderr)
    data = hidden(page)
    for c, idx in chosen.items(): data[f"ReportViewer$ctl04${c}$divDropDown$ctl01$HiddenIndices"] = ",".join(map(str, idx))
    if not pending:
        break
    c, p = pending[0]
    idx = choose(c, p)
    if not idx: print("no choice for", p["prompt"], file=sys.stderr); break
    chosen[c] = idx
    data[f"ReportViewer$ctl04${c}$divDropDown$ctl01$HiddenIndices"] = ",".join(map(str, idx))
    data["__EVENTTARGET"] = f"ReportViewer$ctl04${c}$divDropDown$ctl01$HiddenIndices"
    data["__EVENTARGUMENT"] = ""
    data.pop("ReportViewer$ctl04$ctl00", None)
    page = post(url, data)
    time.sleep(1)

# View report
data = hidden(page)
for c, idx in chosen.items(): data[f"ReportViewer$ctl04${c}$divDropDown$ctl01$HiddenIndices"] = ",".join(map(str, idx))
data["__EVENTTARGET"] = ""; data["__EVENTARGUMENT"] = ""
data["ReportViewer$ctl04$ctl00"] = "View Report"
page = post(url, data)
m = re.search(r'ExportUrlBase":"([^"]*)"', page)
if not m:
    open("/tmp/qb_fail.html", "w").write(page); sys.exit("no ExportUrlBase; saved /tmp/qb_fail.html")
exp = m.group(1).encode().decode("unicode_escape")
for attempt in range(20):
    csv = get(BASE + exp + "CSV")
    if csv.count("\n") > 50: break
    time.sleep(5)
open(OUT, "w").write(csv)
print("rows", csv.count("\n"), "->", OUT, file=sys.stderr)
