# 01 · First words (the slow bot)

**Goal:** talk to the agent, *feel* the awkward pause, and find out exactly where the time goes.

## The concept in 5 lines
1. Your mic produces audio in tiny **20 ms frames** (50 per second) that stream to LiveKit.
2. **VAD** (voice activity detection) watches the frames and decides "someone is speaking" or "silence".
3. When you stop, **STT** turns your speech into text, the **LLM** writes a reply, and **TTS** turns it into audio.
4. Right now every stage waits for the previous stage to **completely finish**.
5. Humans expect a reply within about **0.5–1 second**. We are at 3–6 seconds.

## Do this
Your `.env` should still have:
```
STREAM_STT=false
STREAM_LLM=false
STREAM_TTS=false
```
Run the agent and the web page (see challenge 00) and ask 3–4 questions, e.g.
*"What is VoiceHack?"* · *"Tell me a fun fact about coffee."* · *"Explain what an API is in two sentences."*

## Watch the latency table
The agent prints one row per turn (the web page draws the same thing as bars):

```
  turn | transcript | end-of-turn | LLM 1st token | TTS 1st audio |  TOTAL (you stop -> agent speaks)
     1 |  0.92s     |  1.05s      |  1.84s        |  1.37s        |  4.31s
```

| Column | Meaning |
|--------|---------|
| transcript | you stopped speaking → the final text is ready |
| end-of-turn | you stopped speaking → the agent decided you are done |
| LLM 1st token | the request was sent → the first word of the reply came back (in slow mode, the **whole** reply) |
| TTS 1st audio | the text was sent → the first audio came back (in slow mode, the **whole** file) |
| TOTAL | **what you actually feel**: you stopped → you hear the agent |

## Read the code (5 minutes)
Open [`src/agent.py`](../../src/agent.py) and find:
- `AgentSession(vad=..., stt=..., llm=..., tts=...)`: the whole pipeline in one call
- `prewarm()`: loads the VAD model **once**, before any call (a startup cost we pay ahead of time)
- `session.generate_reply(instructions=...)`: why the agent speaks first

Then open [`src/slow_mode.py`](../../src/slow_mode.py) and read the three slow functions.
Each one has a docstring explaining what streaming would do differently.

## Why it works like this
Each stage is a network call to a different company's GPU. Waiting for each one to finish means
the delays **add up**: `STT + LLM (full reply) + TTS (full audio)`. Streaming lets them **overlap**.

✅ **Done when:** you can point at the table and say which stage is the slowest.
