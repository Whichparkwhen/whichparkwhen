"""Entrance-fee extraction.

Two sources, in order:
1. The park's own official-page text (explicit "$7 per vehicle", "no entrance fee", ...).
2. The state's standard day-use fee. Most state systems charge one flat vehicle or per-person
   fee at every park; a few are free statewide. These are typical in-state prices and are labeled
   as the statewide default so the page can say "confirm at the gate".

fee_num is what a typical in-state visitor pays to get in for the day (0 = free, None = unknown).
"""
import re

# ab -> (fee_num, label). None fee_num = varies too much to filter on.
STATE_FEES = {
    "AL": (5, "Day-use fee, typically $3–$5 per person (statewide)"),
    "AK": (5, "$5 day-use parking at developed parks; many smaller units are free"),
    "AZ": (7, "Per-vehicle entrance fee, $7–$30 depending on the park (statewide system)"),
    "AR": (0, "No day-use entrance fee at Arkansas state parks"),
    "CA": (10, "Day-use vehicle fee, typically $10 (ranges $8–$15; a few higher)"),
    "CO": (10, "$10 daily vehicle pass (Colorado Parks & Wildlife)"),
    "CT": (0, "Free for Connecticut-registered vehicles; out-of-state vehicles pay $15–$22 on summer weekends"),
    "DE": (5, "$5 per vehicle with Delaware plates ($10 out-of-state), March–November"),
    "GA": (5, "$5 daily parking per vehicle"),
    "HI": (0, "Most parks are free; a few charge non-residents for entry and parking"),
    "ID": (7, "$7 motor vehicle entry fee at most parks"),
    "IL": (0, "No entrance fee at Illinois state parks"),
    "IN": (7, "$7 per vehicle with Indiana plates ($9 out-of-state)"),
    "IA": (0, "No entrance fee at Iowa state parks"),
    "KS": (5, "$5 daily vehicle permit"),
    "KY": (0, "No day-use entrance fee at Kentucky state parks"),
    "LA": (3, "$3 per person day-use fee (under 3 and over 62 free)"),
    "ME": (6, "Per-person day-use fee, typically $4–$8 for adults"),
    "MD": (None, "Varies: many parks free, waterfront parks charge per person in season"),
    "MA": (8, "Parking fee per vehicle, typically $5–$8 for Massachusetts plates (higher for out-of-state)"),
    "MI": (14, "Recreation Passport: $14 per year with Michigan plates, or $11 per day for out-of-state vehicles"),
    "MN": (7, "$7 daily vehicle permit ($35 annual)"),
    "MS": (2, "Day-use fee of about $2 per vehicle"),
    "MO": (0, "No entrance fee at Missouri state parks"),
    "MT": (0, "Free for Montana-registered vehicles; $8 per vehicle for out-of-state"),
    "NE": (6, "$6 daily park entry permit with Nebraska plates ($12 out-of-state)"),
    "NV": (10, "Per-vehicle entrance fee, typically $5–$15 ($5 more for out-of-state)"),
    "NH": (4, "$4 per adult day-use fee ($2 ages 6–11)"),
    "NJ": (0, "Most parks free; swimming parks charge a per-vehicle fee on summer days"),
    "NM": (5, "$5 per vehicle day-use fee"),
    "NY": (8, "Vehicle use fee, typically $6–$10 per vehicle in season (Empire Pass accepted)"),
    "NC": (0, "No entrance fee at North Carolina state parks"),
    "ND": (7, "$7 daily vehicle entrance fee"),
    "OH": (0, "No entrance fee at Ohio state parks"),
    "OK": (10, "$10 per vehicle day-use parking at most parks"),
    "OR": (0, "Most parks free; about 25 of the busiest charge a day-use parking fee"),
    "PA": (0, "No entrance fee at Pennsylvania state parks"),
    "RI": (0, "Free day use; state beaches charge for parking in season"),
    "SC": (6, "Per-adult admission, typically $3–$8 depending on the park"),
    "SD": (8, "$8 daily vehicle entrance license ($36 annual)"),
    "TN": (0, "No entrance fee at Tennessee state parks"),
    "TX": (5, "Per-adult entrance fee, typically $3–$8 depending on the park (under 13 free)"),
    "UT": (15, "Per-vehicle day-use fee, typically $10–$20 depending on the park"),
    "VT": (5, "$5 per adult day-use fee ($2 ages 4–13)"),
    "VA": (7, "Per-vehicle parking fee, about $7 weekdays and $10 weekends"),
    "WA": (10, "Discover Pass: $10 per vehicle per day or $30 per year"),
    "WV": (0, "No entrance fee at West Virginia state parks"),
    "WI": (8, "$8 daily vehicle admission with Wisconsin plates ($13 out-of-state)"),
    "WY": (7, "Daily vehicle fee, about $7 with Wyoming plates ($12 out-of-state)"),
}

FREE_RX = re.compile(r"\b(no (?:entrance|entry|admission|day[- ]use|park(?:ing)?|gate) fees?|free (?:admission|entry|entrance|to enter|to visit|day[- ]use)|(?:admission|entry|entrance|day[- ]use) (?:is|are) free|no fee to enter|no charge (?:for|to) (?:enter|entry|admission)|free of charge to enter)\b", re.I)
# "$7 per vehicle", "$7/car", "Vehicle entrance fee: $7", "Day use fee $5", "Parking fee: $6 per vehicle"
PER_RX = re.compile(r"\$\s?(\d{1,3}(?:\.\d\d)?)\s*(?:per|/|a|each)\s*(vehicle|car|carload|auto|person|adult|visitor|pedestrian|entry|entrance|admission)\b", re.I)
LBL_RX = re.compile(r"(?:vehicle|day[- ]use|entrance|entry|admission|gate|parking)\s+(?:fee|pass|permit|charge)s?\s*(?:is|are|of|:|-|–)?\s*(?:adults?\s*(?:\(\d+\+?\))?\s*:?\s*)?\$\s?(\d{1,3}(?:\.\d\d)?)", re.I)
UNIT = {"car":"vehicle","carload":"vehicle","auto":"vehicle","visitor":"person","pedestrian":"person","daily":"day","visit":"day","entry":"vehicle","entrance":"vehicle","admission":"person"}

def parse_fee(text):
    """Return (label, fee_num, source) from official text, or ("", None, None)."""
    if not text: return "", None, None
    # explicit free beats any later dollar figure (pavilions, camping, tours)
    if FREE_RX.search(text): return "Free", 0.0, "park"
    m = PER_RX.search(text)
    if m:
        n = float(m.group(1)); u = UNIT.get(m.group(2).lower(), m.group(2).lower())
        if n <= 40: return f"${n:g} per {u}", n, "park"
    m = LBL_RX.search(text)
    if m:
        n = float(m.group(1))
        if n <= 40: return f"${n:g} entrance fee", n, "park"
    return "", None, None

def fee_for(ab, text):
    """Park text first, then the state default. Returns (label, fee_num, source)."""
    lbl, n, src = parse_fee(text)
    if src: return lbl, n, src
    d = STATE_FEES.get(ab)
    if d: return d[1], d[0], "state"
    return "", None, None
