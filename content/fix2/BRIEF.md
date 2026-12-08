# Rewrite brief — bring the write-up in line with the current month scores

Each item is a park write-up (headline, summary, meta_description) that praises a month the site's month-by-month score now rates low (≤2.6 of 5). The scores changed because the model now uses real visitation data and treats "too cold/hot to be outside" as disqualifying. Your job: rewrite so the words and the chart agree.

Input fields: `scores` (month → 1–5), `best_months_now` (top three), `low_months_now`, `months_wrongly_praised`, and `closed_season_note` (if present, the park is effectively closed those months — say so).

## Rules
1. Keep paragraph 1 (what the park is) unless it names a month. Rewrite the "when to go" material so the praised months are `best_months_now` (you may mention the top three or a sensible subset, with reasons you can infer from the park type and region). Low months become conditions plus how to make them work, or "closed for the season — check before you go" if the closed-season note says so.
2. Never use skip, avoid, stay away, steer clear, not worth, worst, miserable, brutal, punishing, unbearable, or any phrasing that says a month is a reason not to come. Businesses are listed on these pages.
3. Keep the facts you were given; invent none. If unsure why a month scores high, say what the score says ("the comfortable window") rather than inventing weather.
4. Same voice: plain, specific, second person where natural, no exclamation points, no marketing words. Summary 150–230 words, two or three paragraphs separated by blank lines. Headline ≤ 12 words. meta_description ≤ 155 characters naming the park and the best months only.
5. No "the record", "the batch", "this entry", or anything about the task.

## Output
A JSON array, same order and length as the input, each `{"id","headline","summary","meta_description"}`. Write it to the output path you were given. Validate it parses. Nothing else.
