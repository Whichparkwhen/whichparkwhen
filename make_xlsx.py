import json
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.formatting.rule import ColorScaleRule, CellIsRule
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo
from openpyxl.comments import Comment

P = json.load(open("data/parks.json"))
P = [p for p in P if p["counts_toward_175"]] + [p for p in P if not p["counts_toward_175"]]
MONTHS = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
F = "Arial"
hdr_font = Font(name=F, bold=True, color="FFFFFF"); hdr_fill = PatternFill("solid", fgColor="0F766E")
inp_fill = PatternFill("solid", fgColor="FFF2CC"); inp_font = Font(name=F, color="0000FF")
body = Font(name=F)
thin = Side(style="thin", color="D9D0BF")

wb = Workbook()
# ---------------- README ----------------
ws0 = wb.active; ws0.title = "README"
lines = [
 ("Florida State Parks Quest — tracker", Font(name=F, bold=True, size=16)),
 ("Home base: Jensen Beach, FL. 175 official state parks + 1 restricted sub-unit (Ichetucknee Trace, not counted).", body),
 ("", body),
 ("HOW TO USE", Font(name=F, bold=True)),
 ("1. On the 'Parks' sheet, fill in the yellow columns only: Visited (Y), Date visited, Rating (1-5), Notes.", body),
 ("2. The 'Summary' sheet counts your progress automatically (by region and by trip tier).", body),
 ("3. 'By month' scores every park 1-5 for each month (comfort, bugs, crowds, activity). Green = go, red = skip.", body),
 ("4. Sort/filter the Parks table by drive time, region, tier, or any feature column.", body),
 ("", body),
 ("WHERE THE DATA CAME FROM", Font(name=F, bold=True)),
 ("Park list, counties, acreage, addresses, entrance coordinates: Florida DEP Division of Recreation and Parks GIS (ags.dep.state.fl.us PARKS_BOUNDARIES service), Nov 2026.", body),
 ("Hours, fees, experiences, amenities, alerts, descriptions: each park's page on floridastateparks.org, scraped Nov 1 2026. Fees/hours change — confirm before you go.", body),
 ("Drive distance & time: OSRM road routing from Jensen Beach (27.2542, -80.2298) to each park's main entrance. Island parks route to the nearest road point; add ferry time.", body),
 ("Month scores: rule-of-thumb model built from region/latitude, park type and features. Weights: comfort 35%, bugs 25%, activity fit 25%, crowds 15%. Not a forecast.", body),
 ("Trip tiers: Day trip <= 90 min, Long day/overnight <= 3 h, Weekend <= 5 h, Road trip > 5 h (one-way).", body),
 ("", body),
 ("Example row: the first park (Savannas Preserve) is pre-filled as an example of the input format — clear it if you haven't been.", Font(name=F, italic=True)),
]
for i, (t, f) in enumerate(lines, 1):
    c = ws0.cell(row=i, column=1, value=t); c.font = f; c.alignment = Alignment(wrap_text=True, vertical="top")
ws0.column_dimensions["A"].width = 120

# ---------------- Parks ----------------
ws = wb.active if False else wb.create_sheet("Parks")
cols = ["#","Park","Region","County","Trip tier","Drive (min)","Drive (h:mm)","Drive (mi)","Straight-line (mi)",
        "Entry fee ($)","Fee detail","Hours","Acres","Access","Beach","Springs","Camping","Cabins/Lodge","RV","Pets","Paddling","Swimming",
        "Snorkel/Dive","Fishing","Hiking","Biking","Equestrian","Historic","Boat-only","Best months","Season notes","Tagline","Alert","Experiences","Amenities",
        "Address","Lat","Lon","Official page","Directions from Jensen","Visited (Y)","Date visited","Rating (1-5)","Notes"]
ws.append(cols)
for j, c in enumerate(ws[1], 1):
    c.font = hdr_font; c.fill = hdr_fill; c.alignment = Alignment(wrap_text=True, vertical="center")
    if cols[j-1] in ("Visited (Y)","Date visited","Rating (1-5)","Notes"):
        c.fill = PatternFill("solid", fgColor="B45309")
ws.row_dimensions[1].height = 32
yn = lambda p, t: "Y" if t in p["tags"] else ""
for i, p in enumerate(P, 2):
    dm = p["drive_min"]
    row = [i-1, p["name"], p["region"], p["county"], p["tier"], dm, None, p["drive_miles"], p["straight_miles"],
           p["fee_num"], p["fees"], p["hours"], round(p["acres"]), p["access"],
           yn(p,"beach"), yn(p,"springs"), yn(p,"camping"), yn(p,"cabins"), yn(p,"RV"), yn(p,"pet friendly"), yn(p,"paddling"), yn(p,"swimming"),
           yn(p,"snorkel/dive"), yn(p,"fishing"), yn(p,"hiking"), yn(p,"biking"), yn(p,"equestrian"), yn(p,"historic"), yn(p,"boat access only"),
           ", ".join(p["best_months"]), " | ".join(p["season_notes"]), p["tagline"], p["alert"], ", ".join(p["experiences"]), ", ".join(p["amenities"]),
           p["address"], p["lat"], p["lon"], p["url"] or "", f"https://www.google.com/maps/dir/?api=1&origin=Jensen+Beach,+FL&destination={p['lat']},{p['lon']}",
           "", None, None, ""]
    ws.append(row)
    ws.cell(row=i, column=7, value=f'=IF(F{i}="","",INT(F{i}/60)&"h "&TEXT(MOD(F{i},60),"00")&"m")')
    for col in (41,42,43,44):
        ws.cell(row=i, column=col).fill = inp_fill; ws.cell(row=i, column=col).font = inp_font
    ws.cell(row=i, column=42).number_format = "yyyy-mm-dd"
    for col in (39,40):
        c = ws.cell(row=i, column=col)
        if c.value: c.hyperlink = c.value; c.font = Font(name=F, color="0563C1", underline="single")
    if not p["counts_toward_175"]:
        ws.cell(row=i, column=2).comment = Comment("Managed sub-unit with restricted access; not counted toward the 175.", "Claude")
# example row
ws["AO2"] = "Y"; ws["AP2"].value = None; ws["AP2"] = "2026-10-15"; ws["AQ2"] = 4; ws["AR2"] = "Example — walked the Hawk's Bluff trail. Clear this row if not visited."
from datetime import date
ws["AP2"] = date(2026,10,15)
widths = {2:38,3:15,4:18,5:18,6:9,7:10,8:9,9:11,10:9,11:28,12:28,13:8,14:20,30:14,31:40,32:36,33:40,34:40,35:40,36:34,37:8,38:9,39:30,40:30,41:9,42:12,43:9,44:40}
for k, v in widths.items(): ws.column_dimensions[get_column_letter(k)].width = v
for k in range(15,30): ws.column_dimensions[get_column_letter(k)].width = 8
for r in ws.iter_rows(min_row=2):
    for c in r:
        if c.font == Font(): c.font = body
        if c.column in (11,12,31,32,33,34,35,44): c.alignment = Alignment(wrap_text=False)
ws.freeze_panes = "C2"
tab = Table(displayName="Parks", ref=f"A1:{get_column_letter(len(cols))}{len(P)+1}")
tab.tableStyleInfo = TableStyleInfo(name="TableStyleLight9", showRowStripes=True)
ws.add_table(tab)
ws.conditional_formatting.add(f"AO2:AO{len(P)+1}", CellIsRule(operator="equal", formula=['"Y"'], fill=PatternFill("solid", fgColor="C6EFCE")))

# ---------------- Summary ----------------
sm = wb.create_sheet("Summary", 1)
sm["A1"] = "Progress"; sm["A1"].font = Font(name=F, bold=True, size=14)
sm["A3"] = "Parks visited"; sm["B3"] = f'=COUNTIF(Parks!AO2:AO{len(P)+1},"Y")'
sm["A4"] = "Parks in the quest"; sm["B4"] = 175
sm["A5"] = "Percent complete"; sm["B5"] = "=B3/B4"; sm["B5"].number_format = "0.0%"
sm["A6"] = "Remaining"; sm["B6"] = "=B4-B3"
sm["A7"] = "Average rating"; sm["B7"] = f'=IFERROR(AVERAGE(Parks!AQ2:AQ{len(P)+1}),"")'; sm["B7"].number_format = "0.0"
sm["A9"] = "By region"; sm["A9"].font = Font(name=F, bold=True)
for c, h in zip("ABCD", ["Region","Parks","Visited","Remaining"]):
    sm[f"{c}10"] = h; sm[f"{c}10"].font = hdr_font; sm[f"{c}10"].fill = hdr_fill
regions = ["Treasure Coast","South Florida","Florida Keys","Central Florida","North Florida","Panhandle"]
r = 11
for reg in regions:
    sm[f"A{r}"] = reg
    sm[f"B{r}"] = f'=COUNTIFS(Parks!C2:C{len(P)+1},A{r},Parks!N2:N{len(P)+1},"<>Open-Prior Arrangement Required")+COUNTIFS(Parks!C2:C{len(P)+1},A{r},Parks!N2:N{len(P)+1},"Open-Prior Arrangement Required",Parks!A2:A{len(P)+1},"<176")'
    sm[f"C{r}"] = f'=COUNTIFS(Parks!C2:C{len(P)+1},A{r},Parks!AO2:AO{len(P)+1},"Y")'
    sm[f"D{r}"] = f"=B{r}-C{r}"; r += 1
sm[f"A{r}"] = "Total"; sm[f"B{r}"] = f"=SUM(B11:B{r-1})"; sm[f"C{r}"] = f"=SUM(C11:C{r-1})"; sm[f"D{r}"] = f"=SUM(D11:D{r-1})"
for c in "ABCD": sm[f"{c}{r}"].font = Font(name=F, bold=True)
r += 2
sm[f"A{r}"] = "By trip tier (one-way drive from Jensen Beach)"; sm[f"A{r}"].font = Font(name=F, bold=True); r += 1
for c, h in zip("ABCD", ["Tier","Parks","Visited","Remaining"]):
    sm[f"{c}{r}"] = h; sm[f"{c}{r}"].font = hdr_font; sm[f"{c}{r}"].fill = hdr_fill
r += 1
for t in ["Day trip","Long day / overnight","Weekend","Road trip"]:
    sm[f"A{r}"] = t
    sm[f"B{r}"] = f'=COUNTIFS(Parks!E2:E{len(P)+1},A{r},Parks!A2:A{len(P)+1},"<176")'
    sm[f"C{r}"] = f'=COUNTIFS(Parks!E2:E{len(P)+1},A{r},Parks!AO2:AO{len(P)+1},"Y")'
    sm[f"D{r}"] = f"=B{r}-C{r}"; r += 1
sm[f"A{r+1}"] = "Note: Ichetucknee Trace (row 176, restricted access) is excluded from counts."; sm[f"A{r+1}"].font = Font(name=F, italic=True, color="666666")
sm.column_dimensions["A"].width = 44
for c in "BCD": sm.column_dimensions[c].width = 11
for row in sm.iter_rows():
    for c in row:
        if c.font == Font(): c.font = body

# ---------------- By month ----------------
bm = wb.create_sheet("By month")
bm.append(["Park","Region","Trip tier","Drive (h:mm)"] + MONTHS + ["Best months"])
for c in bm[1]: c.font = hdr_font; c.fill = hdr_fill
for i, p in enumerate(P, 2):
    bm.append([p["name"], p["region"], p["tier"], None] + p["months"]["overall"] + [", ".join(p["best_months"])])
    bm.cell(row=i, column=4, value=f"=Parks!G{i}")
    for col in range(5, 17): bm.cell(row=i, column=col).number_format = "0.0"
bm.conditional_formatting.add(f"E2:P{len(P)+1}", ColorScaleRule(start_type="num", start_value=1.5, start_color="F8696B", mid_type="num", mid_value=3.2, mid_color="FFEB84", end_type="num", end_value=5, end_color="63BE7B"))
bm.column_dimensions["A"].width = 44; bm.column_dimensions["B"].width = 16; bm.column_dimensions["C"].width = 20; bm.column_dimensions["D"].width = 11; bm.column_dimensions["Q"].width = 16
for col in range(5, 17): bm.column_dimensions[get_column_letter(col)].width = 6
bm.freeze_panes = "B2"
for row in bm.iter_rows(min_row=2):
    for c in row: c.font = body
bm.cell(row=len(P)+3, column=1, value="Score = 0.35×comfort + 0.25×bugs + 0.25×activity fit + 0.15×crowds, each 1–5. Rules of thumb built from region, park type and features; see README.").font = Font(name=F, italic=True, color="666666")

wb.save("out/Florida_State_Parks_Quest.xlsx")
print("ok", len(P))
