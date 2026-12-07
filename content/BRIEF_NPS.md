# Writer brief — Which Park When park pages

You are writing the editorial text for park pages on whichparkwhen.com, a site that tells people WHEN to visit each state park and why. Read your batch file (JSON array of park records) and write one entry per park. Output a single JSON file.

## Hard rules
0. **Never tell the reader not to come.** Local businesses are listed on these pages. Do not use "skip", "avoid", "stay away", "not worth", "worst", "miserable", "brutal", "punishing" or any phrasing that says a month is a reason not to visit. Describe the off-season as conditions plus a way to make it work: "July is hot and buggy — go at dawn, stick to the shaded loop, and plan on the river by ten." Low-scoring months are "the quietest months", never "the months to avoid". Meta descriptions name the best months only.
1. **Only facts from the record.** The record's `intro` (Wikipedia summary), `site_facts` (official page text), `tagline`, `experiences`, `amenities`, `tags`, `fees`, `hours`, `alert`, `acres`, `region`, `state`, `established`, `season_notes`, `best_months`, `worst_months`, `month_scores` are your entire universe of facts. Do NOT add trail names, mileages, species, prices, history, dates or anything not in the record. If the record is thin, write less — a short honest page beats an invented one.
2. **Do not copy the official text.** Paraphrase completely; no sentence may share more than ~5 consecutive words with `intro` or `tagline`. You may quote nothing.
3. **Voice:** practical, warm, second person, specific. Like a well-travelled friend who has been to every park and tells you plainly whether it's worth the drive. No marketing fluff ("breathtaking", "nestled", "hidden gem", "paradise", "oasis", "unforgettable"). No exclamation points. Short sentences are fine.
4. **Seasonality is the point.** Every entry explains when to go, and what the off-months are like, grounded in `best_months`, `worst_months`, `season_notes` and the `month_scores`. Explain the *why* (heat, mosquitoes, crowds, what the park is for). Never say "year-round destination" unless the scores are flat.
5. **Neutral about where the reader lives.** Don't mention Jensen Beach or drive times; the page computes those live.
6. Parks tagged `CLOSED` or `call ahead / restricted`: say so plainly up front and keep the entry short.
7. Parks tagged `boat access only`: say so in the first paragraph.
8. These are National Park Service units (national parks, monuments, historic sites, seashores, etc.). Say "the park" or use its designation; `intro` here is the official NPS description (public domain) — paraphrase it anyway. `season_notes` may include an NPS weather summary: use it. The record also has `site_facts` (cleaned text from the official page, may be fragmentary) and `zone` (climate zone label) — both are valid fact sources. `intro` is from Wikipedia: paraphrase it, never copy.

## Output format
A JSON array, one object per park, same order as input:
```json
{
  "id": "S00043",
  "headline": "a 6–10 word, specific, non-clickbait hook (not the park name)",
  "summary": "2 short paragraphs separated by \n\n. ~120–180 words total. Para 1: what this park actually is and who it's for. Para 2: the best months and why, then what the low-scoring months are like and how to make them work.",
  "why_go": ["3–5 bullets, each ≤ 12 words, concrete things to do here drawn from experiences/amenities/intro"],
  "good_to_know": ["2–4 bullets: fees, hours quirks, access notes, the alert if any, reservation advice if camping"],
  "meta_description": "≤155 characters, includes the park name and the best months, written for a Google result"
}
```
Write to the output path you were given. Validate it parses as JSON before you finish. Do not write anything else.
