# Rewrite brief — remove "don't come" phrasing

whichparkwhen.com tells people the best month to visit each park. Local businesses pay to be listed on these park pages, so the pages must never tell a reader not to come. The existing copy does, in one sentence per park. Your job: rewrite only those sentences.

Input: a JSON array of items: `{"state","id","park","field","text"}`. `field` is `summary` (one sentence from a longer write-up), `meta_description` (the whole ≤155-character Google description) or `headline`.

## Rules
1. Keep every fact (which months, the reason: heat, bugs, snow, crowds, mud, closures). Change only the framing.
2. Never use: skip, avoid, stay away, steer clear, not worth, worst, miserable, brutal, punishing, unbearable, give it a miss, or any phrasing that says a month is a reason not to visit.
3. Low-scoring months become conditions plus a way to make them work. Pattern: "[Month] is [condition]; [how to handle it]." Examples:
   - "Skip July and August, when heat and mosquitoes are brutal." → "July and August are hot and thick with mosquitoes; go at first light and carry repellent."
   - "Avoid March and April, when the trails are mud." → "March and April are mud season on the trails; boots, not sneakers."
   - "The months to skip are December and January." → "December and January are the quietest months, short days and cold, and you will likely have the place to yourself."
   - "Worst of all is June, with black flies." → "June brings black flies; head nets make it workable."
4. `meta_description`: keep the park name and the best months, drop the off-months entirely, stay ≤155 characters. "Best in September and winter; skip April and November." → "Best in September and winter."
5. Same voice as the rest of the site: plain, second person where natural, no exclamation points, no marketing words.
6. Keep length close to the original. One sentence in, one sentence out (two at most).
7. Do not mention "the record", "the batch", "this entry" or anything about the task.

## Output
A JSON array, same order and length as the input, each `{"id","field","text","new"}` where `text` is the original exactly as given and `new` is your rewrite. Write it to the output path you were given. Validate that it parses as JSON. Write nothing else.
