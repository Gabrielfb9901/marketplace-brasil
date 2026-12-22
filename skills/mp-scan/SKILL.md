---
name: mp-scan
description: "The house scanner: from photos of a room, closet, garage or attic, lists everything worth selling on Facebook Marketplace and roughly what each is worth, what to bundle, what to give away, and what Marketplace doesn't allow, with the three to list first. Use for /mp-scan, \"what can I sell\", \"what's worth selling in my house\", \"scan my garage\", \"declutter\", \"what's this stuff worth\", or photos of a room."
argument-hint: "[photos of a room, closet or garage]"
---

# /mp-scan

Most homes have a few hundred dollars sitting in the garage and the back of the closet. People
don't sell it because they don't know what's worth the hassle. This skill looks at the photos,
names everything sellable, and sorts it into sell, bundle, give away and don't.

```bash
python3 -I "${CLAUDE_SKILL_DIR}/../negotiator/market.py" worth ~/.claude/marketplace/runs/scan.txt --room "Garage"
```

If `${CLAUDE_SKILL_DIR}` isn't filled in, the tool is `~/.claude/skills/negotiator/market.py`.

## 1. Get the photos

Attached in the chat, or a folder (read every image). Wide shots of each room, plus open closets
and shelves. iPhone `.HEIC` photos that won't open: on a Mac, convert them first with
`sips -s format jpeg photo.HEIC --out photo.jpg`.

## 2. Look at every photo

List every thing that could sell. Read brands and models off labels and logos when you can; when
you can't, say what it looks like ("looks like a Dyson stick vacuum"). Note the condition you can
see, and whether it's **small** (fits in a car), **medium**, or **big** (needs a truck or two
people).

## 3. Rough values

Give each a used price range from what you know about the brand, the kind of thing and its
condition. These are rough, and the report says so: the real number comes from /mp-price when
the seller lists it. Leave the price blank if you really don't know.

Write one line per thing to `~/.claude/marketplace/runs/scan.txt`:
`name | low | high | size | note` (for example `Peloton bike | 350 | 600 | big |`). Put "safety"
in the note for anything with a recall or an expiry date to check (car seats, cribs, helmets), and
"unsure" when you can't tell what it is: those go to CHECK. Other notes are just notes.

## 4. Sort it

Run `worth`. It sorts everything into:

- **SELL:** worth listing on its own (about 25 dollars and up; 30 for big things, which take
  more effort).
- **BUNDLE:** small things worth more together (/mp-bundle).
- **GIVE AWAY or DONATE:** big things worth too little to bother selling, and odds and ends.
- **CHECK:** values you don't know, and anything that needs a safety check first.

## Don't sell

Marketplace doesn't allow some things, whatever the condition: animals, weapons and ammunition,
alcohol, tobacco and vapes, prescription drugs and medical items, supplements, recalled products,
gift cards, and digital subscriptions. Drop-side cribs can't legally be sold in the US, and car
seats past their expiry date shouldn't be. Point these out kindly and leave them off the totals.

## Hand back

The `worth` panel as it prints, then the next step: "The three to list first: ..." with a
one-line reason each, and an offer to start: "Want me to write the listings for these three?"
(/mp-list, then /mp-price for the real prices.)

## The gate

Nothing is posted or listed. It's a list of what's worth selling; the seller decides what goes.
