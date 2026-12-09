# Partner outreach kit (v2 — Dec 8)

## The offer, in one breath
"Every park has a page that answers *when* to go. Your business goes on the page for the park next to you, free, if you link to that page from your site. If you book online, you can pay only when we send you a customer. If you want the full listing, founding partners get 40% off for their first year."

## Pricing (approved Dec 8)
| Plan | Standard | Founding (first 12 months) |
| --- | --- | --- |
| Basic | Free, one park per business, for a link back | Free |
| Pay per booking | FareHarbor's standard referral commission, only on bookings we send | Same |
| Partner | $49/mo per park | $29/mo |
| Featured | $99/mo per park, **one per category per park** | $59/mo |
| Regional | $399/mo, featured at every park they run in a region | $239/mo |
| Sponsor | from $1,500/mo, brand across a region or a statewide month list | from $899/mo |

Rules: one free park per business. Founding discount lasts 12 months, then standard price (no for-life locks). Featured is scarce on purpose: one per category per park.

How to sell it: on relevant customers, not price. "The people on this page are deciding which park to visit and when. You're the kayak rental at that park." Never compare us to Yelp's audience, and never quote traffic numbers we don't have.

## Pay per booking (FareHarbor operators)
Many outfitters book through FareHarbor. Which Park When joins FareHarbor's affiliate network; their "Book" button on our park page becomes a referral link and FareHarbor pays us a commission on each completed booking. The operator pays nothing up front. Before offering this, confirm the operator participates in the FareHarbor Distribution Network (not all do).

## Multi-park operators (concessionaires, chains, franchises)
Lead with: "You're already up at {their first park}, free. Here's what it costs to be featured on every park you run." Offer Regional ($239 founding) for a handful of parks, Sponsor for a chain or franchise. Add pay-per-booking on top if they're on FareHarbor.

## Cold email (free listing)

Subject: Free listing on the {PARK} page

Hi {FIRST or "there"},

I'm Trevor, I live in Jensen Beach and I run Which Park When (whichparkwhen.com), a free planner that tells people which park to go to and which month to go. Every park has its own page, including {PARK}: {PARK_URL}

There's a "Local businesses" box on that page and it's empty. I'd like to put {BUSINESS} in it, with your name, what you do and your phone, free for your first park. The only thing I ask is a link to the {PARK} page from your website or a pinned post, so your customers can see when the park is at its best. I'll send you a badge that does it in one paste.

If you want the full listing (your pitch, a link to your site, a monthly click report), it's $49 a month per park, and founding partners get 40% off for their first year, so $29. No contract.

Want the {PARK} page? Reply with your phone number and a line about what you do and I'll have it up within a day.

Thanks,
Trevor
Which Park When — The American Park Almanac
hello@whichparkwhen.com

## Walk-in version (30 seconds)
"I built the site people use to pick which park to visit and when. The {PARK} page has a box for local businesses and it's empty. I'll put you in it for free — all I ask is you link to the page from your site. If you ever want the full listing, it's $29 a month for the first year as a founding partner. Here's the page on my phone."

## Follow-up (5 days later)
Subject: Re: Free listing on the {PARK} page

Quick nudge — the {PARK} listing is still open. Reply with a phone number and a line about what you do and it's up tomorrow. {PARK_URL}

## When they say yes (free)
1. Add them to data/partners.json with "tier": "free" (name, kind, town, phone, park_ids). Push.
2. Reply: "You're live: {PARK_URL}. Here's the badge for your site: https://whichparkwhen.com/partners/badge/?state={STATE_SLUG}&park={PARK_SLUG} — paste the code anywhere. When you want the full listing, reply and I'll send the founding-rate link ($29/mo for the first year)."
3. Two weeks later check their site for the link; if missing, one friendly reminder.

## When they say yes (founding)
Send the preview link (/partners/preview/?state=…&park=…&name=…&kind=…&blurb=…&phone=…&url=…). Its "Confirm and start" button goes to Stripe. After payment they land on /partners/welcome/ and you get the details by email.

## Payment links
- Partner, founding ($29/mo for 12 months, then $49): https://buy.stripe.com/aFa7sNfKzbpD468cMP48002?prefilled_promo_code=FOUNDING29
- Featured, founding ($59/mo for 12 months, then $99): https://buy.stripe.com/9B67sNeGv9hvcCE00348003?prefilled_promo_code=FOUNDING59
- Without the `?prefilled_promo_code=…` part the same links charge the standard $49 / $99. Codes: FOUNDING29 ($20 off Partner) and FOUNDING59 ($40 off Featured), 12 months, first-time customers only.
- Regional and Sponsor are invoiced by hand (Stripe → Invoices).
- The old $19.50 and $39 links are deactivated.

## Order of approach
1. Businesses you can walk into: Snook Nook, Southern Angler, the kayak rental at Jonathan Dickinson.
2. Friends-of-the-park groups and park concessionaires (always free; they link reliably).
3. The 121 priority leads in Treasure_Coast_Partner_Leads.xlsx by email, ten a day.

## Tracking
Keep a column in the leads sheet: contacted / replied / free listed / link confirmed / paid. The link-confirmed count is the one that moves rankings.

## How a payment flows
1. Partner pays via a Stripe link (Partner or Featured). Checkout collects email + business name.
2. Stripe redirects to /partners/welcome/ — a form for park, pitch, phone, website. It emails you "PAID partner — listing details: <business>".
3. Stripe emails you a receipt (Communication preferences → Transactions and Balances).
4. Add them to data/partners.json, push; live within the hour. Send them the park page link.
5. Cancel/refund: Stripe dashboard → Customers.
