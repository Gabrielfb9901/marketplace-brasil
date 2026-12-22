---
name: mp-pickup
description: "Agree a pickup time and a public spot with a Facebook Marketplace buyer, confirm it in the chat, and put it in the seller's calendar with reminders. Shows the seller's next free pickup times, catches double bookings, and lists what's coming up. Use for /mp-pickup, \"set up a pickup\", \"when can they come\", \"book Dana for Saturday\", \"add the pickup to my calendar\", \"what pickups do I have\", or \"they didn't show up\"."
argument-hint: "[buyer and item, or nothing to see the pickups coming up]"
---

# /mp-pickup

Most Marketplace deals die between "I'll take it" and the pickup: no time agreed, the wrong
place, a forgotten Saturday. This skill pins down one time and one place, confirms it with the
buyer, and puts it in the seller's calendar with reminders.

```bash
python3 -I "${CLAUDE_SKILL_DIR}/../negotiator/market.py" slots            # next free pickup times
python3 -I "${CLAUDE_SKILL_DIR}/../negotiator/market.py" deals            # every deal and pickup
python3 -I "${CLAUDE_SKILL_DIR}/../negotiator/market.py" pickup --item "Oak dresser" --buyer "Pat Lane" --when "2026-12-19 10:00" --price 140
```

If `${CLAUDE_SKILL_DIR}` isn't filled in, the tool is `~/.claude/skills/negotiator/market.py`.
It uses the seller's pickup spot and free times from `~/.claude/marketplace/seller.md` (/negotiator
step 1 sets them up).

## Booking a pickup with a buyer in the chat

Do it through the negotiator's plan, so the reply is checked before it goes out:

1. Read that buyer's chat in Chrome and write it to `~/.claude/marketplace/runs/inbox.json` with
   `wants` set to `pickup` (or `yes`), the `agreed` price, and the `time` they asked for
   (`YYYY-MM-DD HH:MM`, or just the date if they named a day). See /negotiator step 2.
2. `market.py plan ~/.claude/marketplace/runs/inbox.json`:
   - **PICKUP:** the time fits. Confirm it in one line with the day, the time and the spot.
   - **PICKUP_TIMES:** it doesn't fit (not a free time, or another pickup then). Offer the
     times the plan gives, nearest first.
3. `check N` the reply, send it (autopilot on, or the seller's yes), then `sent N`. For a
   PICKUP, `sent` books it and makes the calendar file.

A seller who agreed a time themselves (in person, on the phone) just needs the booking:
`market.py pickup ...` as above. Use `--where` for a different spot.

## Into the calendar

- **Google Calendar connected?** Add an event on the seller's calendar: "Marketplace pickup:
  item (buyer)", at the spot, 20 minutes, reminders 1 hour and 15 minutes before. No guests:
  never invite the buyer.
- **Otherwise** open the `.ics` file the tool made (`open "<file>"` on a Mac, then click OK in
  Calendar). On Windows, double-click it.

## Big things from home

When the seller's rules say big items are picked up from home, the reply says "I'll send you the
address", and the seller sends it themselves, after the time is agreed. Suggest someone else is
home, and that the item waits by the door or in the garage.

## Safety, in one line each (say them once, the first time)

Meet in daylight somewhere busy (many police stations have a safe exchange spot). Count cash, or
see the payment land in your own app, before handing it over. No checks, no "payment pending",
no codes.

## When it doesn't happen

- **It sold:** `market.py sold --item "Oak dresser" --price 140 --buyer "Pat Lane"` (see /mp-sales).
- **No-show:** `market.py fell-through "Oak dresser"`. It frees the item and lists the backup
  buyers, best offer first. Ask the seller before messaging one.

## The gate

Nothing goes to a buyer that didn't pass `check`, and with autopilot off, nothing goes out until
the seller says yes. Calendar events go only on the seller's own calendar.
