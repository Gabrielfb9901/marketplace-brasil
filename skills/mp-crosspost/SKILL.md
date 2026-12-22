---
name: mp-crosspost
description: "Put the same listing on eBay, OfferUp and Craigslist as well as Facebook Marketplace: rewrites it for each site (eBay's 80-character search title and item details, OfferUp's and Craigslist's formats), fills in each site's form in the seller's own Chrome, and stops before the final button. Keeps track of where each item is posted so it comes down everywhere once it sells. Use for /mp-crosspost, \"post it on eBay too\", \"cross-post\", \"list it on OfferUp\", \"put it on Craigslist\", \"sell it everywhere\"."
argument-hint: "[the item, or its listing]"
---

# /mp-crosspost

More eyes, faster sale. The same buyer pool doesn't shop every app: some people only check
OfferUp, some only Craigslist, and eBay reaches the whole country for things worth shipping.
One listing, written once, goes on all of them.

## 1. Start from the listing

Use the item's listing in `~/.claude/marketplace/listings/` (from /mp-list) and its price in
`~/.claude/marketplace/items.md` (that's the current one, after any price drops). No listing yet?
Run /mp-list first.

## 2. Write each site's version

Add each version to the item's listing file, under its own heading, so it's all in one place:

- **eBay:** a title up to 80 characters packed with what buyers type (brand, model, the thing,
  size or color, key detail: "Beats Studio3 Wireless Noise Cancelling Headphones Black w/ Case").
  eBay's condition (Used, Open box, For parts) and the item details it asks for (brand, model,
  color). Shipping or local pickup: for big or heavy things, local pickup only. eBay takes about
  13.6% plus a small per-order fee in most categories, so suggest pricing about 15% above the
  Marketplace price if it ships, and say so.
- **OfferUp:** a short title (keep it under about 70 characters), the condition, the
  description, and local pickup (or OfferUp's shipping, if the seller wants it).
- **Craigslist:** a title under 70 characters with the price and the area in the body, posted by
  owner in the right "for sale" category. Plain text, no emoji. Never put a phone number or
  email in it: Craigslist can relay replies by email.

Keep the facts identical everywhere: same condition, same flaws, same photos (lead with the same
first photo).

## 3. Fill in the forms

With the seller's own Chrome (tools `mcp__claude-in-chrome__*`), open each site's new-listing
page (`https://www.ebay.com/sl/sell`, `https://offerup.com/post`,
`https://post.craigslist.org`), signed in as the seller. If a site wants a login or a
"prove you're human" check, the seller does it. Fill in the title, price, category, condition,
description and photos (upload the seller's photo files with the browser's file upload tool).

**Stop before the final button** (List it, Post, Publish) and show the seller a one-line summary
per site, with anything that costs money (eBay's fees, a Craigslist category fee, a paid boost:
never pick a paid option). They press it, or say "post it" and you press it. Then update the
listing file's line `Posted on: Facebook, eBay, OfferUp` so /mp-sales can remind them to take it
down everywhere when it sells.

No Chrome? Hand back each version in its own block to paste, with the site's steps.

## The gate

Nothing goes live without the seller's yes for that site. Messages from buyers on other sites are
the seller's to answer (the negotiator works in Facebook's inbox). The last line is the question:
**post these, or change them?**
