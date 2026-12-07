# Partner outreach kit — Florida, Treasure Coast first

The first partner comes from a conversation. Walk in with your phone open to the park page for the park next to them, show the empty "Near [park]" box, and say the line below. Email is for the follow-up.

## The 20-second pitch (in person or phone)

> I run Which Park When — it's the site people use to decide which park to go to and which month. Every park has its own page; here's the one for Jonathan Dickinson. See this box, "Near Jonathan Dickinson"? It's empty. The first local business on it is on that page for every person planning a trip there. It's $39 a month, but the first hundred founding partners pay half that for as long as they stay, and you can cancel any month. Want me to put you on it?

If they hesitate: "I'll put you on for the first month free and send you the click count. If nobody clicks, you've lost nothing."

## Email — cold, to a business near a specific park

Subject: The page people read before they visit {PARK}

Hi {FIRST NAME},

I run Which Park When (whichparkwhen.com), a free planner that tells people which park to visit and which month to go. Every park has its own page, including {PARK}: {PARK_URL}

On that page there's a box called "Near {PARK}" for local businesses — outfitters, rentals, campgrounds, places to eat. Right now it's empty. The first business listed is the one that shows up for everyone planning a trip there, with your name, a one-line pitch, your phone and a link to your site.

The listing is $39 a month, no contract. The first hundred businesses to sign up are founding partners at half price for as long as they stay, and I'll send a click report every month so you can see whether it's working.

If you'd like to be the one on the {PARK} page, reply to this email or apply here (two minutes): https://whichparkwhen.com/partners/?park={PARK_ENC}&state=FL

Thanks,
Trevor
Which Park When — The American Park Almanac
hello@whichparkwhen.com

## Email — follow-up (5 days later, if no reply)

Subject: Re: The page people read before they visit {PARK}

Hi {FIRST NAME} — quick one. The {PARK} listing is still open. If it's easier, reply with your business name, a sentence about what you offer, and your phone, and I'll build the listing and send you a preview before anything is charged.

Trevor

## Email — after they say yes

Subject: Your Which Park When listing — preview

Hi {FIRST NAME},

Here's your listing as it will appear on the {PARK} page: {PREVIEW_URL}

If it looks right, this link sets up the founding-partner plan ($19.50/month, half price for life, cancel any time): https://buy.stripe.com/00w14pfKz3XbbyAbIL48000

The listing goes live within a day of payment and you'll get your first click report at the start of next month.

Trevor

## Who to approach first (in this order)

1. Kayak/paddleboard rentals and guides — their customer is literally our visitor.
2. Bait and tackle, dive and surf shops near coastal parks.
3. Private campgrounds and RV parks within 10 miles of parks whose campgrounds fill.
4. Breakfast places and breweries at the park's gate.
5. Chambers of commerce and friends-of-the-park groups — free listing, in exchange for a link and an intro to their members.

## What to track

Keep a sheet: business, park, date contacted, channel (in person / phone / email), response, listing live, plan. The first ten conversations will tell us the price is right or wrong; don't change the price before ten.

## Payment links (live, Stripe)

- Founding partner, $19.50/month, locked for life: https://buy.stripe.com/00w14pfKz3XbbyAbIL48000
- Local partner at full price ($39/month): https://buy.stripe.com/28E8wR1TJ65j4689AD48001 (use after the founding 100)

The checkout collects email and business name, so a payment tells us who to list. Build the listing from their application form or the preview link you already sent them.

## How a payment flows (set up Dec 7)

1. Partner pays via a Stripe link (founding $19.50/mo or local $39/mo). Checkout collects email + business name.
2. Stripe redirects them to https://whichparkwhen.com/partners/welcome/ — a form for park, pitch, phone, website. It emails you with subject "PAID partner — listing details: <business>".
3. Stripe emails you a successful-payment receipt (turned on in Communication preferences → Transactions and Balances).
4. You add the business to data/partners.json (or ask Claude), push; live within the hour. Send them the park page link.
5. Cancel/refund: Stripe dashboard → Customers.

If a preview link was sent first, its "Confirm and start" button carries `client_reference_id=<state>__<park>__<name>` into Stripe, so the receipt tells you which page they bought.
