# 03 · Give it knowledge (tool calling)

**Goal:** the agent answers questions about the hackathon from real data, not from its imagination.

## The concept in 5 lines
1. An LLM only knows its training data. Ask it about *our* event and it will **guess** (hallucinate).
2. **Tool calling** lets the LLM say "call `lookup_faq(question='what are the prizes')`" instead of answering.
3. Our code runs that function and hands the result back. The LLM then phrases the answer.
4. The LLM decides *when* to call a tool by reading the tool's **name, docstring and argument types**.
5. LiveKit turns your Python function into a **JSON schema** automatically. That schema is what the model actually sees.

## First, see the problem
With `ENABLE_FAQ_TOOL=false`, ask *"What are the prizes at VoiceHack?"*
The agent either admits it doesn't know or makes something up.

## Do this
1. Set `ENABLE_FAQ_TOOL=true` in `.env` and restart the agent.
2. Ask: *"What are the prizes?"* · *"Is food free?"* · *"What's the wifi password?"* · *"Who won the 1983 world cup?"*
3. Watch the agent terminal for `lookup_faq('...') -> ...`.

## Read the code
In [`src/agent.py`](../../src/agent.py):

```python
@function_tool
async def lookup_faq(context: RunContext, question: str) -> str:
    """Look up official facts about the VoiceHack 2026 hackathon: dates, timings, venue, ...

    Args:
        question: the user's question, in their own words
    """
```

The model receives roughly this:
```json
{"name": "lookup_faq",
 "description": "Look up official facts about the VoiceHack 2026 hackathon: ...",
 "parameters": {"type": "object",
   "properties": {"question": {"type": "string", "description": "the user's question, in their own words"}},
   "required": ["question"]}}
```

The data lives in [`data/faq.json`](../../data/faq.json), and [`src/tools/faq.py`](../../src/tools/faq.py) does a fuzzy text match.

## Mini tasks
1. Add a new FAQ entry to `data/faq.json` (e.g. parking or the dress code), restart, and ask about it.
2. Notice the pause before the answer: the tool pretends to be a slow database (`FAQ_LOOKUP_DELAY=1.5`).
   That awkward silence is challenge 04.
3. Bonus: write a second tool, `get_current_time()`, that returns the time, and pass it in `build_agent`'s `tools` list.

## Why it works
The flow in one turn: **user text → LLM → tool call → your code → tool result → LLM → reply text → TTS**.
That is two LLM round trips instead of one, which is why tools add latency.

✅ **Done when:** the agent answers event questions correctly and says "not sure" for unknown ones.
