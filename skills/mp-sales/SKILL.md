---
name: mp-sales
description: "The sales tracker: logs everything the seller sells on Facebook Marketplace (and eBay, OfferUp or Craigslist), and shows what they've made, by month, how close they got to their asking prices, how fast things sell, and flip profit. Reminds them to take an item down everywhere else once it sells. Use for /mp-sales, \"I sold it\", \"log a sale\", \"how much have I made\", \"what did I sell this month\", \"my sales\", \"flip profit\"."
argument-hint: "[\"sold the bike for 430\", or nothing for the totals]"
---

# /mp-sales

Selling your stuff adds up faster than people think, and seeing the total keeps them going. This
skill keeps one simple file of every sale and turns it into the numbers that matter.

```bash
python3 -I "${CLAUDE_SKILL_DIR}/../negotiator/market.py" sold --item "Trek bike" --price 430 --buyer "Sam Tran"
python3 -I "${CLAUDE_SKILL_DIR}/../negotiator/market.py" sold --item "Aeron chair" --price 420 --paid 150 --where eBay
python3 -I "${CLAUDE_SKILL_DIR}/../negotiator/market.py" sales                 # all time
python3 -I "${CLAUDE_SKILL_DIR}/../negotiator/market.py" sales --month 2026-12
python3 -I "${CLAUDE_SKILL_DIR}/../negotiator/market.py" sales --year 2026
```

If `${CLAUDE_SKILL_DIR}` isn't filled in, the tool is `~/.claude/skills/negotiator/market.py`.
Sales go in `~/.claude/marketplace/sales.csv`, which opens in Numbers, Excel or Google Sheets.

## Logging a sale

- Take what the seller says ("sold the bike to Sam for 430 cash") and run `sold` with the item,
  the price, and the buyer if they said. `--where` if it wasn't Marketplace, `--paid` if they
  bought it to flip, `--date` if it wasn't today.
- `sold` marks the item sold in `items.md`, closes the deal in the negotiator's log, and says
  where else it's listed (from the listing's "Posted on" line) so the seller takes it down there.
- Remind them to mark it sold on Facebook (the listing > **Mark as sold**). Don't do it for them.
- After a pickup the negotiator booked, ask "Did it sell?" the next time you run, and log it.

## The numbers

Hand back the `sales` panel as it prints: total made, how many sold, the average percentage of
asking price, the average days to sell and the fastest, the biggest sale, flip profit, and the
month by month totals. Then one line that's actually useful, from the numbers: which kind of item
sold fastest, or which one is still sitting at the lowest price.

## Keep it honest

Only log sales the seller tells you about, or that you saw marked sold. Never guess a price. This
is a record, not tax advice: if they sell a lot, they can show this file to whoever does their
taxes.

## The gate

It only writes to the seller's own files. Nothing is posted, sent or marked on any site.
