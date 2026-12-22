---
name: mp-list
description: "The listing writer: writes a whole Facebook Marketplace listing just from photos of the item: the title buyers actually search for, the price (from real sold prices), the category, the condition and an honest description, plus which photo goes first. Say \"sell this\" and it also checks the price, offers studio photos and plans when to post. Use for /mp-list, \"sell this\", \"list this\", \"write my listing\", \"help me sell my...\", or photos of something to sell."
argument-hint: "[photos, a folder of photos, or \"sell this\"]"
---

# /mp-list

A Marketplace buyer decides in two seconds, from the first photo and the title. Then they read
the description looking for a reason not to message. So the title has to be what they type into
search, and the description has to answer their questions before they ask.

**The seller posts it.** This skill writes the listing; they paste it into Facebook and press
Publish themselves.

## Before you write

1. **Get the photos.** Attached in the chat, or a folder (read every image in it). iPhone photos
   in `.HEIC` that won't open: on a Mac, convert them first with
   `sips -s format jpeg photo.HEIC --out photo.jpg`. No photos? Ask for 3 to 6: the whole thing,
   the label, the details, any damage.
2. **Read the seller's setup** with
   `python3 -I "${CLAUDE_SKILL_DIR}/../negotiator/market.py" status` (the folder is
   `~/.claude/skills/negotiator/` if `${CLAUDE_SKILL_DIR}` isn't filled in). If the pickup spot,
   free times or payment are missing, ask once, in one message, and save each answer with
   `market.py rule` (see /negotiator step 1): where buyers meet (a public spot, never a home
   address in a listing), when they're free for pickups, how they take payment (cash is simplest),
   and whether they hold items (most say first come, first served). If they say "just go", use the
   general area only, cash, first come first served.
3. **Never invent anything.** Not a model, a size, "barely used", "works perfectly", "smoke-free
   home" or "authentic". If the photos don't show it and the seller didn't say it, it doesn't go in.

## Look at every photo

Write down what you can actually see:
- What it is, the brand and the exact model. A logo or label you can read counts. A shape that
  looks like a model doesn't: say "looks like a Beats Studio3, check the label inside the
  headband" and ask. The price depends on the exact model, so ask before the price check. If
  the seller still isn't sure, leave the model out of the title and description, price it as the
  closest match, and say plainly that the price assumes that model.
- Color, size clues, what's included (case, cables, box, manual, parts).
- Wear and damage, photo by photo. Buyers forgive flaws you mention and fight about flaws you didn't.

Then ask, in one short list, only what a photo can't show (the ones that apply, four at most):
- Does it work, and how do you know? (turned on today, tested, or not tested)
- The model number, if it isn't readable (say where it usually is).
- What comes with it, if the photos don't show it.
- Measurements, for furniture and anything that has to fit somewhere.
- Anything wrong that isn't in the photos.

Don't ask for a price in that list: the price check comes next, unless they already have one.

## The price

Run `/mp-price` for the item (real sold prices) unless the seller already gave a price. If they
want the listing right now, write it with `[PRICE]` and say the price check comes next. Never put
the lowest price in the listing.

## Write the listing

- **Title:** what a buyer types into search. Brand, model, the thing, one key detail
  ("Beats Studio3 Wireless Headphones, Black, with Case"). About 60 characters, so it reads on a
  phone. No ALL CAPS, no emoji, no "L@@K", no price in the title.
- **Price:** from `/mp-price`.
- **Category:** the closest one in Facebook's menu (say which to look for, like "Electronics").
- **Condition:** from Facebook's list (New, Used - Like New, Used - Good, Used - Fair), with the
  one-line reason from the photos.
- **Description:** short lines, in the seller's own way of writing.
  1. What it is, in one line, with the best reason to buy it.
  2. Condition, honestly: what works, and each flaw with the photo it's in. A flaw the seller told
     you about that no photo shows still goes in, plainly; suggest a close-up of it.
  3. What's included.
  4. Measurements, if it's furniture.
  5. Pickup and payment from seller.md: the general area, when they're free, how they take
     payment. Never a home address, phone number or email.
- **Photos:** which photo goes first (the clearest shot of the whole thing, in good light), one
  worth adding if something's missing (the label, the flaw, a size reference), and, if they'd like
  a cleaner first photo, an offer of `/mp-photos` (it uses their Higgsfield credits, quoted first).

## Save it

Save the listing to `~/.claude/marketplace/listings/<item>.md` (one file per item, like
`beats-studio3-wireless.md`) holding the block you hand back, plus a last line
`Posted on: Facebook` once they've posted it (/mp-crosspost adds other sites to that line). Add
the item for the negotiator, with its private lowest from `/mp-price`:

```bash
python3 -I "${CLAUDE_SKILL_DIR}/../negotiator/market.py" item "Beats Studio3 Wireless" --list <price> --lowest <lowest> --status ready
```

When they've posted it: `market.py item "Beats Studio3 Wireless" --status listed` (that records
today as the listed date, which /mp-relist and /mp-timing use).

## What to hand back

```
LISTING     Beats Studio3 Wireless (from 3 photos)
TITLE       Beats Studio3 Wireless Headphones, Black, with Case
PRICE       <from /mp-price>
CATEGORY    Electronics
CONDITION   Used - Good   (light scuffs on the right ear cup, photo 3)
DESCRIPTION
  ...the description, ready to paste...
PHOTOS      Lead with photo 2. Add one of the label inside the headband.
LOWEST      <the lowest>   private: for you and the negotiator, never in the listing
```

Then: "To post it: Facebook > Marketplace > Create new listing > Item for sale, add the photos,
paste each part, and press Publish."

## "Sell this"

When the seller says "sell this" with photos, run the whole thing without stopping to ask anything
you can work out:

1. This skill writes the listing (ask the one-list questions only if the answers change it).
2. `/mp-price` finds what it sold for and sets the price and the lowest price.
3. `/mp-timing` picks when to post and makes the reminders.

Then hand back one block: what each step did, the listing ready to paste, and "When buyers write,
say: go through my Marketplace messages (that's /negotiator)." Add one line offering a studio
first photo: "Want a clean studio first photo? It uses a few of your Higgsfield credits, and I'll
tell you the exact cost first." If they asked for studio photos up front, run `/mp-photos` before
the timing step (it asks before spending credits).

## The gate

Nothing here posts. This skill writes and the seller posts. Every run ends with the listing in one
block they can copy, and the last line is the question: **post it, or change it?**
