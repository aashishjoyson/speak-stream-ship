# 05 · Capstone: your Starbucks barista ☕

**Goal:** a voice agent that helps a customer choose a drink, builds the order (size, milk, add-ons),
reads back the total, confirms, and places the order, printing a JSON ticket in your terminal.

## The mission
> A customer calls: *"Hi, I want something cold but not too sweet... maybe with oat milk?"*
> Your barista suggests a Cold Brew or an Americano over ice, asks the size, adds the drink,
> offers one add-on, reads back *"one grande cold brew with oat milk, three hundred and ninety rupees"*,
> gets a "yes", asks the name for the cup, and places the order.

## What you get for free
- [`data/menu.json`](../../data/menu.json): 11 drinks, 3 sizes, 5 milks, 7 add-ons, all with prices.
- [`src/tools/menu.py`](../../src/tools/menu.py): `Order.add / remove / summary / place`, already tested.
  It understands sloppy speech ("java chip frapuccino", "large", "almond milk") and rejects off-menu items.

**Why keep prices in code?** LLMs are bad at arithmetic and sometimes invent menu items.
The LLM only *chooses*; deterministic code checks and calculates. This is how production agents stay trustworthy.

## What you build
1. Set `PERSONA=barista` in `.env` (keep streaming, and fillers if you like).
2. **Write the system prompt** in [`src/prompts/barista.md`](../../src/prompts/barista.md):
   personality, the order flow, and the rules.
3. **Finish the three TODO tools** in [`src/barista.py`](../../src/barista.py): `add_drink`, `review_order`, `place_order`.
   Each one is 2–5 lines.
4. Restart and place an order by voice.

## Acceptance checklist
- [ ] Greets you like a barista and asks what you'd like
- [ ] Recommends drinks only from the menu (it calls `get_menu`)
- [ ] Asks for the size and milk if you didn't say them
- [ ] Handles a swap: *"actually make that almond milk"*
- [ ] Rejects something off-menu politely and suggests an alternative
- [ ] Reads back the full order **with the correct total** before placing it
- [ ] Never places the order without your clear "yes"
- [ ] Prints the JSON ticket in the terminal (and saves it in `orders/`)

## Hints
- Prompt structure that works: **who you are → how you speak → the steps → the rules**.
- "Keep replies to one or two short sentences" makes a voice agent feel 10x more natural.
- If the agent reads out the whole menu, tell it in the prompt to suggest at most two drinks.
- Stuck for more than 10 minutes? Compare with [`solutions/05-barista/`](../../solutions/05-barista/).

## Stretch goals
- Add `remove_drink` (the solution has one).
- Suggest a pairing food item (add a `food` section to `menu.json` and a tool).
- Give the barista a Hindi or Hinglish mode (see challenge 06).
- Change the voice: set `TTS_VOICE` (see challenge 06).

✅ **Done when:** a classmate can order a drink from your barista without your help.
