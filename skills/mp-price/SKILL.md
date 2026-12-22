---
name: mp-price
description: "The price checker: finds what that exact item actually sold for recently (eBay sold listings, not asking prices) and what the same thing is listed for on Facebook Marketplace nearby, in the user's own Chrome (Claude in Chrome), then sets a list price and a private lowest price so they never price it too low. The negotiator holds out for that price. Use for /mp-price, \"what's this worth\", \"how much should I sell this for\", \"price check\", \"what did it sell for\", \"am I pricing this too low\"."
argument-hint: "[the item, as exact as you can: brand, model, condition]"
---

# /mp-price

What people are asking means nothing: anyone can ask 200 dollars for anything. What the same thing
actually sold for is the price. This skill only counts real sales, checks what buyers nearby can
get instead, and says so when it can't find enough.

```bash
python3 -I "${CLAUDE_SKILL_DIR}/comps.py" --item "Beats Studio3 Wireless" --sold 55 60 62 70 75 80 --asking 65 90
python3 -I "${CLAUDE_SKILL_DIR}/comps.py" sales.txt --item "Beats Studio3 Wireless" --sources "eBay, Mercari"
```

If `${CLAUDE_SKILL_DIR}` isn't filled in, the folder is `~/.claude/skills/mp-price/`. Python 3,
nothing else. A sales file has one sale per line, price first:
`62 | 2026-12-03 | eBay | black, with case`.

## 1. Pin down the exact item

Brand, model, version, size or storage, color if it matters, condition, what's included. If the
model isn't known, ask, or read it from the photos (`/mp-list` may already have it in
`~/.claude/marketplace/listings/`). The version is the price: a Studio3 and a Studio Pro are
different numbers.

## 2. What it actually sold for

Aim for 8 or more matching sales, the newer the better. Use the user's own Chrome (tools named
`mcp__claude-in-chrome__*`; load them with ToolSearch). Open a new tab for each search and close
your tabs when you're done.

1. **eBay sold listings:** `https://www.ebay.com/sch/i.html?_nkw=WORDS&LH_Sold=1&LH_Complete=1`.
   A price in green is a sale. A crossed-out price means a Best Offer was accepted and the real
   price is hidden: don't count it. eBay may ask the user to sign in or prove they're human before
   it shows sold items: never sign in for them, type a password or do the check yourself. Ask
   them to do it in that tab, then carry on.
2. **Mercari sold, for more sales:** `https://www.mercari.com/search/?keyword=WORDS&itemStatuses=2`.
   Each result says SOLD; the first price is what it sold for.
3. **Specialist sites, when they fit:** video games, consoles, LEGO and trading cards on
   PriceCharting; phones and laptops on Swappa; sneakers on StockX. Only count what sold.

## 3. What it's listed for nearby

Search Facebook Marketplace for the same item (`https://www.facebook.com/marketplace/search/?query=WORDS`;
Facebook uses the user's location). These are asking prices, not sales: they show what buyers
near the user can get instead. If Facebook says "Pages can't use Marketplace", the user switches
to their personal profile (their picture at the top right). If it wants a login, they log in.

**No Chrome?** Ask the user to open the eBay app, search the item, filter to Sold, and paste or
screenshot the results. Or use web search, and label any number you can't tie to one real sale as
an estimate.

## 4. Keep only true matches

Same model and version, similar condition, one item (not a lot, unless theirs is), working (not
"for parts"). Note anything that changes the value either way (case included, special edition,
damage). Write each kept sale on its own line, price first, with the date and where it sold. Say
how many you left out and why.

## 5. Run the numbers

Pass the kept sales with `--sold` (or a file), the nearby asking prices with `--asking`, and where
the sales came from with `--sources`. The tool drops any price far outside the rest, then gives:

- **It sells for:** the typical real sale price, and the middle half of sales.
- **List it at:** about 10% above typical, rounded to a price people like, so there's room to haggle.
- **Lowest to take:** the low end of what it really sells for. Below this, the user is pricing it
  too low. It's private: it never goes in a listing or a message, and the negotiator never goes
  under it.
- **Confidence:** HIGH with 8+ sales, MEDIUM 4-7, LOW under 4 (and it says so).

If something nearby is listed for less, the tool says whether to match it or let theirs sell first.

## Hand back

The tool's panel as it prints, then the 3 to 5 sales closest to theirs, each with where it sold, so
the user can check them. Save the prices for the negotiator:

```bash
python3 -I "${CLAUDE_SKILL_DIR}/../negotiator/market.py" item "Beats Studio3 Wireless" --list <list it at> --lowest <lowest to take>
```

The user can change the lowest any time; the same number as the price means firm.

## When it's part of "Sell this"

Use the item `/mp-list` worked out from the photos, ask nothing you can find there, put the price
into the listing, and skip the closing question (the listing asks it once at the end).

## If Python is missing

If `python3` isn't found, or a Mac offers to install developer tools, ask the user to click
**Install**, wait, then run it again. Or work out the typical price (the middle sale) by hand and
say you did.

## The gate

Nothing here posts or messages anyone. It reads public listings and does the math. Every run ends
with the price panel, and the last line is the question: **use this price, or change it?**
