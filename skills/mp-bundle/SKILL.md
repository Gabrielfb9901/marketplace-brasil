---
name: mp-bundle
description: "Group small things into Facebook Marketplace bundles that sell faster: works out which items go together for the same buyer (kids' books, kitchen gadgets, games for one console, baby clothes by size), prices the bundle so buyers save and the seller never goes under their lowest prices, and writes the bundle's listing. Use for /mp-bundle, \"bundle these\", \"sell as a lot\", \"too many small things\", \"nobody wants my small stuff\", \"make a bundle\"."
argument-hint: "[the items, photos of them, or nothing to look at everything unsold]"
---

# /mp-bundle

Nobody drives across town for one paperback, but they will for a box of 20. Small things sell
faster together: one listing, one pickup, one price that feels like a deal.

```bash
python3 -I "${CLAUDE_SKILL_DIR}/../negotiator/market.py" bundle "Kids books, lot of 12" --items "Magic Tree House set" "Dr Seuss books"
python3 -I "${CLAUDE_SKILL_DIR}/../negotiator/market.py" bundle "Kitchen lot" --prices "Instant Pot=40/30" "Knife block=25/15" "Mixing bowls=10"
python3 -I "${CLAUDE_SKILL_DIR}/../negotiator/market.py" bundle "Kids books, lot of 12" --items ... --add
```

If `${CLAUDE_SKILL_DIR}` isn't filled in, the tool is `~/.claude/skills/negotiator/market.py`.
`--items` uses items already in `~/.claude/marketplace/items.md`; `--prices` takes
"name=price/lowest" for things that aren't (the lowest is optional).

## 1. What goes together

Start from what's unsold in `items.md` (anything listed a while, or under about 25 dollars), the
photos the seller sends, or a /mp-scan. Group by **who buys it**, not by what it is:

- Same person, same need: kids' books by age, a console with its games, baby clothes by size,
  a camera with its lenses, craft supplies, kitchen basics for a first apartment.
- Same pickup: things that fit in one car together.
- Don't bury a good item: anything that sells well on its own (about 40 dollars and up) stays
  on its own, unless the seller wants it gone fast.

Suggest the groups in one short list and let the seller move things around.

## 2. Price it

Run `bundle`. Bundles take about 10% off for 2-3 things, 20% for 4-9 and 25% for 10 or more, and
never go under the sum of the lowest prices. Things without a price get one from /mp-price first,
or the seller's own guess.

## 3. Write the listing

Write it like /mp-list does, from the photos: a title that says what and how many ("Lot of 12
Kids Chapter Books, Ages 6-9"), one photo of everything together first, then close-ups. The
description lists every piece, its condition, and "sold together". Price from the tool.

## 4. Save it

When the seller says yes, run it again with `--add`. That adds the bundle to `items.md` with its
price and private lowest, and marks the things in it that were already in `items.md` as
bundled, so the negotiator asks before selling one on its own. If some of them are already listed alone, remind the seller to take those
listings down once the bundle is up.

## The gate

Nothing is posted. It suggests, prices and writes; the seller posts the bundle (or /mp-list hands
it over ready to paste). The last line is the question: **bundle these, or change them?**
