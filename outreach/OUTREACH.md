# Partner outreach kit (v2 — Dec 8)

## The offer, in one breath
"Every park has a page that answers *when* to go. Your business goes on the page for the park next to you — free — if you link to that page from your site. The first hundred who want the full listing (pitch, website link, top of the box, click report) get it at $19.50 a month for life."

Why free-for-a-link first: each link is a backlink from a real business in the right town, which is what gets the park pages ranking. The paid tier sells itself once the page has traffic. Never pitch traffic numbers we don't have yet; pitch *being first* and *being on the page*.

## Cold email (free listing)

Subject: Free listing on the {PARK} page

Hi {FIRST or "there"},

I'm Trevor, I live in Jensen Beach and I run Which Park When (whichparkwhen.com), a free planner that tells people which park to go to and which month to go. Every park has its own page, including {PARK}: {PARK_URL}

There's a "Local businesses" box on that page and it's empty. I'd like to put {BUSINESS} in it — name, what you do, phone — free. The only thing I ask is a link to the {PARK} page from your website or a pinned post, so your customers can see when the park is at its best. I'll send you a badge that does it in one paste.

If you want the full listing (your pitch, a link to your site, top of the box, a monthly click report), the first hundred businesses get it for $19.50 a month locked for life. No contract.

Want the {PARK} page? Reply with your phone number and a line about what you do and I'll have it up within a day.

Thanks,
Trevor
Which Park When — The American Park Almanac
hello@whichparkwhen.com

## Walk-in version (30 seconds)
"I built the site people use to pick which park to visit and when. The {PARK} page has a box for local businesses and it's empty. I'll put you in it for free — all I ask is you link to the page from your site. If you ever want the full listing it's $19.50 a month for the first hundred, forever. Here's the page on my phone."

## Follow-up (5 days later)
Subject: Re: Free listing on the {PARK} page

Quick nudge — the {PARK} listing is still open. Reply with a phone number and a line about what you do and it's up tomorrow. {PARK_URL}

## When they say yes (free)
1. Add them to data/partners.json with "tier": "free" (name, kind, town, phone, park_ids). Push.
2. Reply: "You're live: {PARK_URL}. Here's the badge for your site: https://whichparkwhen.com/partners/badge/?state={STATE_SLUG}&park={PARK_SLUG} — paste the code anywhere. When you want the full listing, this link starts it: https://buy.stripe.com/00w14pfKz3XbbyAbIL48000"
3. Two weeks later check their site for the link; if missing, one friendly reminder.

## When they say yes (founding)
Send the preview link (/partners/preview/?state=…&park=…&name=…&kind=…&blurb=…&phone=…&url=…). Its "Confirm and start" button goes to Stripe. After payment they land on /partners/welcome/ and you get the details by email.

## Payment links (live, Stripe)
- Founding partner, $19.50/month, locked for life: https://buy.stripe.com/00w14pfKz3XbbyAbIL48000
- Local partner at full price ($39/month): https://buy.stripe.com/28E8wR1TJ65j4689AD48001 (after the founding 100)

## Order of approach
1. Businesses you can walk into: Snook Nook, Southern Angler, the kayak rental at Jonathan Dickinson.
2. Friends-of-the-park groups and park concessionaires (always free; they link reliably).
3. The 121 priority leads in Treasure_Coast_Partner_Leads.xlsx by email, ten a day.

## Tracking
Keep a column in the leads sheet: contacted / replied / free listed / link confirmed / paid. The link-confirmed count is the one that moves rankings.

## How a payment flows
1. Partner pays via a Stripe link. Checkout collects email + business name.
2. Stripe redirects to /partners/welcome/ — a form for park, pitch, phone, website. It emails you "PAID partner — listing details: <business>".
3. Stripe emails you a receipt (Communication preferences → Transactions and Balances).
4. Add them to data/partners.json, push; live within the hour. Send them the park page link.
5. Cancel/refund: Stripe dashboard → Customers.
