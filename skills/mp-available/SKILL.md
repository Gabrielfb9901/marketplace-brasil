---
name: mp-available
description: "Answer every \"Is this still available?\" in the seller's Facebook Marketplace inbox with a real reply: yes (or sold, or pending), the price, and the next times they can come and where. Reads the inbox through Claude in Chrome and leaves offers and anything trickier to /negotiator. Use for /mp-available, \"answer the is this still available messages\", \"reply to everyone asking if it's available\", or a pile of \"still available?\" chats."
argument-hint: "[nothing for the whole inbox, or one item]"
---

# /mp-available

"Is this still available?" is the button Facebook puts under every listing, so it's most of a
seller's inbox. The buyer who gets a fast, useful answer (yes, the price, when they can come)
is the one who shows up. This skill answers all of them in one pass, and nothing else.

It runs on the negotiator's tool and rules (`~/.claude/marketplace/`), so the price, the pickup
spot and the free times are always the seller's own:

```bash
python3 -I "${CLAUDE_SKILL_DIR}/../negotiator/market.py" status
```

If `${CLAUDE_SKILL_DIR}` isn't filled in, the tool is `~/.claude/skills/negotiator/market.py`.

## How it runs

1. **Setup.** If `status` says the pickup spot, the free times or an item's price is missing, do
   the setup in /negotiator's step 1 (one message, then save the answers). Read
   `${CLAUDE_SKILL_DIR}/../negotiator/SKILL.md` for the details if you haven't this session.
2. **Read the inbox** in the seller's Chrome, exactly as in /negotiator's step 2, but only keep
   the chats where the buyer's last message asks whether it's available (Facebook's "Is this
   still available?" button, "still have it?", "is this sold?") or how much it is. Write them to
   `~/.claude/marketplace/runs/inbox.json` with `wants` set to `available` (or `price`).
   Skip chats where the seller, or Meta AI's automatic "Yes, it's available" reply, already
   answered and the buyer hasn't written since.
3. **Plan:** `market.py plan ~/.claude/marketplace/runs/inbox.json`. Each chat gets AVAILABLE,
   PRICE, SOLD, PENDING, BACKUP or GONE, with the price and the next two pickup windows.
4. **Write, check, send** each reply as in /negotiator's step 3: the seller's own words, under 40
   words, the plan's price and times; `check N` with a quoted heredoc; send only on PASS (with
   autopilot on, or after the seller's yes); then `sent N`.
5. **Report:** `market.py report`, as it prints. Close your tab.

A good answer has three parts, in this order:

- **The answer:** "Yes, it's still available!" (or sold, or pending: never "sold" when it isn't).
- **The price,** the plan's number with a dollar sign.
- **The next step:** the two pickup windows and the spot from the plan, then "What works for
  you?" Only say "today" or "tonight" when the plan's times do.

## Facebook's own auto-reply

Facebook can answer "Is this still available?" for the seller with Meta AI (it's offered when
they create a listing). That reply only says yes. If they use it, this skill still follows up
with the price and times when the buyer writes again. They can keep both on.

## The gate

Same as /negotiator: with autopilot off, nothing goes out until the seller says yes to the exact
replies; with it on, only replies that passed `check` are sent. Offers, holds, trades and
questions are left for /negotiator.
