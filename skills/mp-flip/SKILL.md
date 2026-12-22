---
name: mp-flip
description: "The flip finder: searches Facebook Marketplace near the user (through Claude in Chrome) for things listed far below what they actually sell for, checks each against real sold prices on eBay, and ranks the deals by profit after fees, with the link, a fair offer and what to check before buying. Never messages a seller or buys anything. Use for /mp-flip, \"find me flips\", \"find deals to resell\", \"what can I flip\", \"is this a good flip\", \"underpriced stuff near me\"."
argument-hint: "[what to look for, your budget, or a listing to check]"
---

# /mp-flip

Every day someone near you lists a 400-dollar chair for 75 because they're moving tomorrow. The
trick is spotting it before everyone else, and knowing it's really worth more. This skill does
both: it searches Marketplace nearby, checks each find against what the same thing actually sold
for, and only shows the ones with real profit after fees.

```bash
python3 -I "${CLAUDE_SKILL_DIR}/../negotiator/market.py" flips ~/.claude/marketplace/runs/found.txt
python3 -I "${CLAUDE_SKILL_DIR}/../negotiator/market.py" flips ~/.claude/marketplace/runs/found.txt --where ebay --ship 15
python3 -I "${CLAUDE_SKILL_DIR}/../negotiator/market.py" flip --item "Aeron chair" --buy 75 --sold 420 455 390 510
```

If `${CLAUDE_SKILL_DIR}` isn't filled in, the tool is `~/.claude/skills/negotiator/market.py`.

## 1. Ask once

What to look for (a few things they know, or "anything"), the most they'd spend, how far they'd
drive, and where they'd resell: locally on Marketplace (no fees, the default) or on eBay
(`--where ebay`, about 13.6% plus a small order fee in most categories, plus shipping).

Good flips are things people search for by name and that hold their value: brand-name furniture
(Herman Miller, Steelcase, West Elm), tools (DeWalt, Milwaukee), bikes, game consoles,
cameras and lenses, stand mixers, Dyson, Vitamix, Peloton, LEGO sets, power equipment.

## 2. Search nearby

In the user's Chrome (tools `mcp__claude-in-chrome__*`), open
`https://www.facebook.com/marketplace/search/?query=WORDS` (Facebook uses their location), and
newest first if the page lets you sort. Skim the results for things priced well under what you'd
expect. Open the promising ones and read the listing: the exact model, condition, what's
included, how long it's been up. If Facebook says "Pages can't use Marketplace", they switch to
their personal profile; if it wants a login, they log in.

## 3. Check what it really sells for

For each candidate, find 4 or more real sales of the same model in similar condition: eBay sold
listings, `https://www.ebay.com/sch/i.html?_nkw=WORDS&LH_Sold=1&LH_Complete=1` (green prices are
sales; skip crossed-out Best Offer prices and lots). Asking prices don't count.

Skip anything over their budget or farther than they'd drive. Write one line per find to
`~/.claude/marketplace/runs/found.txt`:
`title | asking price | sold prices | link | note` (for example
`Herman Miller Aeron size B | 150 | 420 455 390 510 | https://www.facebook.com/marketplace/item/... | 3 miles`).

## 4. Rank them

Run `flips`. It drops odd prices, works out the profit after fees, and gives each a verdict:
**GREAT** (75 dollars and up and at least double your money), **GOOD**, **THIN** (small profit)
or **PASS**, best first, with the most to pay that still makes it a good flip ("pay up to"). Hand
back the panel, then for each GOOD or GREAT one:

- what to check in person: it works (plug it in, ride it), the model and size match, nothing's
  missing, and for bikes, that it isn't reported stolen (bikeindex.org);
- a fair offer: a little under the asking price (10 to 15% under is normal on Marketplace),
  never above "pay up to", and a short first message the user can send themselves ("Hi! Is this
  still available? I could pick it up today.");
- red flags if you saw any: a price too good for a new account, stock photos, "shipping only",
  a deposit first.

## The gate

It only reads listings and does the math. It never messages a seller, makes an offer, or buys
anything: the user does that. Profit is an estimate from past sales, not a promise.
