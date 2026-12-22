---
name: mp-photos
description: "The photo studio: turns the seller's own photos of an item into clean, professional product photos with Higgsfield (clean background, better light, square crop) while keeping the real item exactly as it is, scratches and wear included, so the listing never misrepresents it. Checks every result against the original and keeps the real photos in the listing too. Uses the seller's Higgsfield credits, always quoted first; without Higgsfield it gives a free ChatGPT or Gemini route. Use for /mp-photos, \"make my photos look professional\", \"product photos\", \"clean background\", \"photo studio\", \"better listing photos\"."
argument-hint: "[photos of the item, or a folder]"
---

# /mp-photos

The first photo decides whether a buyer stops scrolling. A clean background and good light make a
used thing look cared for. But a photo that makes it look better than it is gets the seller a
no-show or an angry buyer. So this studio changes only the background and the light. The item
stays exactly as it is.

```bash
python3 -I "${CLAUDE_SKILL_DIR}/studio.py" prep ~/Desktop/beats1.HEIC ~/Desktop/beats2.jpg --item "Beats Studio3"
python3 -I "${CLAUDE_SKILL_DIR}/studio.py" prompt --look white
python3 -I "${CLAUDE_SKILL_DIR}/studio.py" check --item "Beats Studio3" --flaws "scuff on the right ear cup"
python3 -I "${CLAUDE_SKILL_DIR}/studio.py" page --item "Beats Studio3" ~/Desktop/beats2.jpg=<studio photo>
```

If `${CLAUDE_SKILL_DIR}` isn't filled in, the folder is `~/.claude/skills/mp-photos/`. Studio
photos are saved in `~/.claude/marketplace/photos/<item>/`. The seller's originals are never
changed or moved.

## 1. Higgsfield connected?

Look for Higgsfield's tools (ToolSearch for `generate_image media_upload models_explore`; the
connector may show under a long ID, so check its name is Higgsfield). If they're there, go on.

If not, set it up once, then come back:

- **In the Claude app:** click **Plugins** (it says **Customize** on some accounts), open
  **Connectors**, click **Add** (or **+**) and choose **Custom connector**. Name it Higgsfield,
  paste `https://mcp.higgsfield.ai/mcp`, click **Connect**, and sign in to Higgsfield in the window
  that opens. Then start a new chat and ask for the photos again.
- **In Claude Code in a terminal:** run
  `claude mcp add --transport http --scope user higgsfield https://mcp.higgsfield.ai/mcp`,
  then type `/mcp`, pick higgsfield and sign in.
- **No Higgsfield account and they'd rather not:** use the free route at the end.

## 2. Get the photos ready

Take the seller's photos (attached, or a folder) and run `prep`: it converts iPhone HEIC photos to
JPEG and lists what's ready. Pick the one to two photos worth turning into studio shots: the
clearest view of the whole item. Write down every flaw you can see in those photos (for the check
in step 5, never for the prompt). A flaw the seller told you about that no photo shows belongs in
the listing's description, not in this check.

## 3. Pick the model, quote, ask

1. `models_explore` with action `list` and type `image`. Use the model whose **purpose** is an
   edit of a supplied image that must keep everything else unchanged (in December 2026 that's
   Seedream 5.5, `seedream_5_5`). `get` it to read its reference role and sizes.
2. `estimate_image_cost` for the whole set: that model, aspect ratio `1:1`, resolution `2k`,
   `use_case` `product`, `count` as many as you'll make.
3. Ask, in one line: "Make 2 studio photos with Higgsfield? It costs about N credits from your
   Higgsfield account." Wait for a yes. If Higgsfield offers a free-trial allowance instead, it
   asks first; pass on that question.

## 4. Make them

For each photo:

1. `media_upload` with the file name, PUT the file to the `upload_url` it returns
   (`curl -sS -X PUT -T "<file>" -H "Content-Type: image/jpeg" "<upload_url>"`), then
   `media_confirm` with type `image`.
2. Generate with that model: the prompt from `studio.py prompt` (white by default; `gray`, `wood`
   for small things on a table, `floor` for furniture), the uploaded photo as the reference in
   `medias` with the model's reference role, `aspect_ratio` `1:1`, resolution `2k`, `use_case`
   `product`, `count` 1. Several photos: `generate_image_batch`, then `jobs_wait`.
3. Download each result into the item's photos folder as `studio-1.jpg`, `studio-2.jpg`.

Never add the item's name, brand or flaws to the prompt: image models add what a prompt names.

## 5. Check every one

Look at each studio photo next to its original, against `studio.py check` with the flaws you
wrote down: same item, same logos and text, every mark still there, nothing added, nothing cut
off, not looking newer than it is. **Any miss: don't use it.** Say what was wrong, keep the
original, and offer one retry (it costs again, so ask).

Then `studio.py page` with each original=studio pair, and open the page for the seller
(`open "<page>"` on a Mac).

## 6. Into the listing

The studio photo goes **first**, then **all** of the seller's real photos, flaw close-ups
included. Suggest one line for the description: "First photo edited for a clean background; the
rest are as taken." /mp-list's PHOTOS line says the order.

## Without Higgsfield (free)

Hand the seller the prompt from `studio.py prompt` and these steps: open ChatGPT (or Gemini),
attach the photo, paste the prompt, download the result. Then check it against the real photo the
same way (same item, every mark still there) before using it.

## The gate

No credits are spent without the seller's yes to the quote. Nothing is posted. A studio photo that
changes the item is never used.
