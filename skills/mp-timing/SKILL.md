---
name: mp-timing
description: "Tells the seller exactly when to post a Facebook Marketplace listing: the best day and time for the item, the season and their time zone, when to be around for the first messages, and what to do if it sits, with calendar reminders. Gets sharper once their own buyers' message times are logged by the negotiator. Use for /mp-timing, \"when should I post this\", \"best time to sell\", \"best time to post on Marketplace\", \"when do people buy\"."
argument-hint: "[the item, and its price if you have one]"
---

# /mp-timing

A new listing gets its best shot in its first few hours, while it's new. Post it when buyers are
scrolling and the seller is around to answer, and it sells that week. Post it at 11 pm on a
Tuesday and it starts life already buried.

```bash
python3 -I "${CLAUDE_SKILL_DIR}/when.py" --item "Beats Studio3" --price 70 --lowest 50 --ics beats-reminders.ics
python3 -I "${CLAUDE_SKILL_DIR}/when.py" --item "oak dresser" --free "weekday evenings, Sat 9am-1pm"
```

If `${CLAUDE_SKILL_DIR}` isn't filled in, the folder is `~/.claude/skills/mp-timing/`. Python 3,
nothing else. It uses this computer's time zone unless you pass `--tz America/Chicago`, and it
reads the logged buyer times in `~/.claude/marketplace/buyer-times.csv` on its own (`--times`
points it at another file).

## Be straight about what it knows

Facebook doesn't publish when Marketplace buyers browse, and there's no solid study of it. So the
plan starts from three things that hold everywhere, and says so:

1. **People browse in their free time:** weekday evenings after work and weekend mornings.
2. **They pick up when they can:** big things (anything that needs a truck) mostly go on the
   weekend, so post them Thursday or Friday evening, fresh for it.
3. **You have to be there:** the first messages come soon after posting, and buyers often go with
   whoever answers first. Only post when the seller can answer for the next couple of hours (or
   has the negotiator on autopilot).

It also skips holidays (fewer pickups), checks the item's season (patio sets in spring, heaters in
fall, gifts before Christmas, gym gear in January), and once about 15 buyer messages are logged in
`~/.claude/marketplace/buyer-times.csv` (the negotiator logs when buyers wrote, without names), it
plans from the seller's own buyers instead.

## Before you run it

1. Know the item, and its price and lowest price if `/mp-price` set them
   (`market.py items` in the negotiator's folder shows them). Big or small is worked out from the
   item; pass `--kind big` or `--kind small` if it guesses wrong.
2. Ask when the seller can answer messages, if they haven't said, and pass it as `--free` in plain
   words ("weekday evenings, Saturday mornings" or "weekdays 18-21, sat 9-13"). If they say
   "whenever", leave it out.
3. If the seller has a price-drop plan (`Price drops` in seller.md), leave out `--price` and
   `--lowest`: /mp-relist makes the drops on their plan.
4. Write the reminders to the seller's current folder with `--ics`, named after the item.

## What to hand back

The tool's panel, as it prints it (WHEN TO POST, POST IT, BACKUP, FIRST HOURS, SEASON, HOLIDAYS,
IF IT SITS, YOUR BUYERS, REMINDERS). Then one line on what would change the plan (a storm coming
for a snowblower, a move-out deadline, payday). Don't add the reminders to anyone's calendar
yourself: the seller opens the file.

## It's not selling

If the seller says a listing is sitting, ask how long it's been up, how many messages and offers
it's had, and the price. Then:
- **Messages but no sale:** the price is close; the listing or the replies are the problem. Look
  at the description and the last few chats (/negotiator).
- **No messages in 3 days:** buyers aren't clicking. A drop (/mp-relist, never under the lowest)
  or a better first photo and title (/mp-photos, /mp-list). Then renew at the next good time.
- **Nothing after two weeks at the lowest price:** it's the photos, the title or the season, not
  the price. Bundle it (/mp-bundle) or list it on other sites too (/mp-crosspost).

## When it's part of "Sell this"

Use the item and prices from `/mp-list` and `/mp-price`, ask nothing you can find there, add the
plan to the listing block, and skip the closing question (the listing asks it once at the end).

## The gate

Nothing here posts, renews or changes a listing. It plans, and makes a reminders file the seller
opens. The last line of every run is the question: **use this plan, or change it?**
