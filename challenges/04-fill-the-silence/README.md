# 04 · Fill the silence (filler phrases)

**Goal:** while the tool is working, the agent says *"One sec, let me check that for you"*,
so the user never sits in dead air.

## The concept in 5 lines
1. A tool call costs two LLM round trips plus the tool itself. That's easily 2–3 seconds of silence.
2. On a call, **silence feels broken**. People say "hello? are you there?"
3. Humans solve this with fillers: "hmm", "let me see", "good question".
4. We detect the moment the LLM **decides** to call a slow tool and speak a filler **in parallel** with the tool.
5. The total time is the same, but the **perceived** latency drops to almost zero.

## Do this
1. Keep `ENABLE_FAQ_TOOL=true` and set `ENABLE_FILLERS=true`. Restart.
2. Ask *"What should I bring to the hackathon?"* and listen to the order: filler → (tool runs) → answer.
3. Turn it off and on again, and compare how each one *feels*.

## Read the code
[`src/pipeline.py`](../../src/pipeline.py):

```python
async def _with_fillers(self, stream):
    said = False
    async for chunk in stream:
        if not said and any(name in SLOW_TOOLS for name in _tool_names(chunk)):
            said = True
            yield " " + random.choice(FILLERS) + " "   # goes straight to TTS
        yield chunk                                     # the tool call continues as normal
```

## What happens in the backend: a timeline

```
t=0.0  you stop talking
t=0.4  end of turn detected        -> LLM request #1 sent
t=0.9  LLM streams a TOOL CALL     -> we inject the filler text
t=0.9  ├── TTS starts speaking "One sec, let me check..."   (audio plays ~1.2 s)
t=0.9  └── lookup_faq() starts running                       (takes ~1.5 s)
t=2.4  tool result ready           -> LLM request #2 (with the result)
t=2.9  first tokens of the answer  -> TTS -> you hear the answer
```

The filler and the tool run **at the same time**: that's the trick.

## Design questions to discuss
- Why only for `SLOW_TOOLS`? (A filler before an instant tool just sounds chatty.)
- Why random fillers? (Hearing the same sentence five times sounds robotic.)
- Production systems often **pre-record** fillers as audio files, so they skip the TTS call entirely.
- The prompt tells the LLM *not* to say "let me check" itself. Why? (Otherwise you'd get two fillers.)

✅ **Done when:** you hear the filler before every FAQ answer and can draw the timeline above from memory.
