"""Parse free-text park hours into a weekly schedule the planner can act on.

parse(text) -> {"closed_days": [0..6 (Mon=0)], "open": "HH:MM" or None, "close": "HH:MM" or None,
                "daylight": True if sunrise/sunset wording, "label": short human summary} or None
"""
import re

DAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
ABBR = {d[:3]: i for i, d in enumerate(DAYS)}
DAY_RX = r"(mon|tue|wed|thu|fri|sat|sun)(?:day|sday|nesday|rsday|urday|\.)?"
RANGE_RX = re.compile(rf"\b{DAY_RX}\s*(?:–|-|—|through|thru|to)\s*{DAY_RX}\b", re.I)
CLOSED_RX = re.compile(rf"\bclosed\b[^.;]*?((?:(?:on\s+)?{DAY_RX}s?(?:\s*(?:,|and|&)\s*)?)+)", re.I)
TIME_RX = re.compile(r"(\d{1,2})(?::(\d{2}))?\s*(a\.?m\.?|p\.?m\.?)", re.I)
DAYLIGHT_RX = re.compile(r"sunrise|sunset|dawn|dusk|daylight", re.I)

def _day(tok):
    return ABBR[tok[:3].lower()]

def _span(a, b):
    out = []; i = a
    while True:
        out.append(i)
        if i == b: break
        i = (i + 1) % 7
    return out

def _time(m):
    h = int(m.group(1)); mi = int(m.group(2) or 0); ap = m.group(3).lower().replace(".", "")
    if ap == "pm" and h != 12: h += 12
    if ap == "am" and h == 12: h = 0
    return f"{h:02d}:{mi:02d}"

def parse(text):
    if not text: return None
    t = " ".join(text.split())
    closed = set()
    # explicit "closed Monday and Tuesday" / "closed Mondays"
    for m in CLOSED_RX.finditer(t):
        for d in re.finditer(DAY_RX, m.group(1), re.I): closed.add(_day(d.group(1)))
    # "Wednesday through Sunday" => the other days are closed, only if no explicit list contradicts
    open_days = None
    for m in RANGE_RX.finditer(t):
        a, b = _day(m.group(1)), _day(m.group(2))
        if a == b: continue
        span = _span(a, b)
        if len(span) < 7:
            open_days = set(span) if open_days is None else open_days | set(span)
    if open_days is not None and not closed:
        closed = set(range(7)) - open_days
    # "365 days a year" / "daily" means the park itself is open; any day range is a facility inside it
    if re.search(r"365 days|\bdaily\b|every day|7 days a week|seven days", t, re.I):
        closed = set()
    times = TIME_RX.findall(t)
    tm = [_time(m) for m in TIME_RX.finditer(t)]
    daylight = bool(DAYLIGHT_RX.search(t))
    op = tm[0] if len(tm) >= 2 else None; cl = tm[1] if len(tm) >= 2 else None
    if daylight: op = tm[0] if tm and re.match(r"\s*(?:open\s+)?\d", t, re.I) else None; cl = None
    if not closed and not daylight and not op: return None
    label = ""
    if closed:
        cd = sorted(closed)
        names = [DAYS[i].title() + "s" for i in cd]
        label = "Closed " + (names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1])
    return {"closed_days": sorted(closed), "open": op, "close": cl, "daylight": daylight, "label": label}

if __name__ == "__main__":
    for s in ["Wednesday through Sunday, 8 a.m. to 5 p.m.Closed Monday and Tuesday", "Sunrise to sunset", "8 a.m. until sundown, 365 days a year",
              "Thursday–Monday, 9 a.m.–5 p.m. Closed Tuesdays and Wednesdays.", "Open daily 8 a.m. to 5 p.m.", "Mon-Fri 8am-4:30pm"]:
        print(s, "->", parse(s))
