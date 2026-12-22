---
name: mp-relist
description: "Keep Facebook Marketplace listings that aren't selling moving: drop the price on a plan the seller sets once (like 10% every 7 days, never under their lowest), renew stale listings, and say what to change when the price isn't the problem. Makes the changes in the seller's Marketplace through Claude in Chrome. Use for /mp-relist, \"it's not selling\", \"drop my prices\", \"renew my listings\", \"refresh my listings\", \"price drop plan\"."
argument-hint: "[nothing for every listing, or one item]"
---

# /mp-relist

A listing that sits gets buried, and buyers who saved it are waiting for a drop. Small, steady
drops on a schedule sell more than one big panic cut, and they never go under what the seller
decided was the least they'd take.

```bash
python3 -I "${CLAUDE_SKILL_DIR}/../negotiator/market.py" relist                      # what's due today
python3 -I "${CLAUDE_SKILL_DIR}/../negotiator/market.py" relist --done "Oak dresser"  # after changing it
python3 -I "${CLAUDE_SKILL_DIR}/../negotiator/market.py" rule "Price drops" "10% every 7 days, never under the lowest"
```

If `${CLAUDE_SKILL_DIR}` isn't filled in, the tool is `~/.claude/skills/negotiator/market.py`.
It reads the items, prices, lowest prices and listed dates in `~/.claude/marketplace/items.md`.

## The plan (once)

Ask how they want to drop prices, and save it with `rule "Price drops"`. Suggest the default:
**10% every 7 days, never under the lowest.** Other shapes work: "5 dollars every week", "15%
every 10 days", or "no" (then this skill only renews and suggests changes). Every listed item
needs a listed date: `market.py item "Oak dresser" --listed 2026-12-03`.

## Each run

1. `relist` says, per listed item: next drop in N days, **DUE** with the new price, **at your
   lowest**, or **spoken for** (a buyer has it: no drop until that deal is done or falls through).
   One drop per run: the next one comes a full period later.
2. For each DUE item, with autopilot on (seller.md) or after the seller's yes to the list, make
   the change in Chrome (tools `mcp__claude-in-chrome__*`):
   - Open `https://www.facebook.com/marketplace/you/selling`, open the listing, click **Edit**,
     change the price to the new one, and click **Update**. Edit the price on the same listing:
     never delete and repost, because buyers who saved it get told about a price drop.
   - If Facebook shows **Renew listing** (or **Relist**) on it, click it.
   - Check the listing shows the new price, then run `relist --done "<item>"`. That saves the
     new price, and changes the PRICE line of its listing file too.
3. **At the lowest** and still sitting: don't drop. Say what to try instead, in this order: a
   better first photo (/mp-photos), a title with the words buyers search for (/mp-list), bundling
   it with similar things (/mp-bundle), or listing it on other sites too (/mp-crosspost).
4. Hand back the `relist` panel after the changes, plus one line on anything you couldn't change.

Facebook's Marketplace pages change. If a button isn't where this says, look for it on the page,
and if you can't find it, tell the seller the new price and let them change it. No Chrome? Hand
back the new prices as a short list with the steps (the listing > **Edit** > **Price** >
**Update**), and run `relist --done` for each one they changed.

**Keep it running:** `/loop 1d /mp-relist` checks once a day while the computer is on.

## Never

Never go under the lowest price. Never delete a listing, mark it sold or change anything but the
price. Never change a listing that's pending with a buyer (`market.py deals` shows them).

## The gate

With autopilot off, it shows the drops due and changes nothing until the seller says yes. With
it on, it only makes the drops their plan says, and reports each one.
