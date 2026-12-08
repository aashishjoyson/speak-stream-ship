# 02 · Make it fast

**Goal:** go from ~4 s to ~1 s, one switch at a time, and explain what each switch changed.

## The concept in 5 lines
1. **Streaming** = start the next stage on *partial* results instead of waiting for complete ones.
2. Streaming STT transcribes **while you speak**, so the text is ready right as you stop.
3. Streaming LLM sends tokens as they are generated. **TTFT** (time to first token) is what matters, not total time.
4. Streaming TTS speaks sentence 1 while sentence 2 is still being generated. **TTFB** (time to first byte) is what matters.
5. The stages now **overlap** like an assembly line: total latency ≈ the *first piece* of each stage, not the sum of everything.

## Do this: one switch at a time
Restart the agent after each change (Ctrl+C, then run it again) and ask the **same question** each time.
Write your TOTAL numbers down:

| Step | Change in `.env` | Your TOTAL |
|------|------------------|-----------|
| 0 | all `false` (from challenge 01) | ____ s |
| 1 | `STREAM_LLM=true` | ____ s |
| 2 | `STREAM_TTS=true` | ____ s |
| 3 | `STREAM_STT=true` | ____ s |
| 4 | `PREEMPTIVE_GENERATION=true` | ____ s |

Tip: ask for something long, like *"Explain how a rocket works in four sentences."*,
to really see LLM and TTS streaming pay off.

## Where the change happens in code
- `STREAM_LLM` → [`pipeline.py`](../../src/pipeline.py) `llm_node`: with streaming, chunks flow straight through;
  without it, `buffered_llm` collects everything first.
- `STREAM_TTS` → `pipeline.py` `tts_node`: LiveKit's default node splits the text into sentences
  and streams each one over a WebSocket to the TTS provider.
- `STREAM_STT` → [`agent.py`](../../src/agent.py) `entrypoint`: without it, Deepgram's batch model (nova-3)
  is wrapped in a `StreamAdapter`: VAD waits for silence, then uploads the whole clip. With it, audio streams
  to **Deepgram Flux** over a WebSocket and words arrive while you are still speaking.
- **Flux also decides when your turn is over** (`turn_detection="stt"`). It listens to *what* you said, not only
  to the silence, so "I'd like a..." keeps waiting while "That's all, thanks." ends the turn at once. That is
  why the **end-of-turn** column drops when you switch `STREAM_STT` on.
- `PREEMPTIVE_GENERATION` → the LLM starts on your *interim* transcript before your turn is confirmed.
  If you keep talking, that draft is thrown away. It trades a few wasted tokens for speed.

## More speed tricks real teams use
- **Prompt caching:** providers cache the start of a prompt they've seen before, so keep the system prompt
  identical between turns and put changing stuff at the end. The LLM metrics report `prompt_cached_tokens`.
- **Shorter replies:** the prompt says "one or two sentences". Fewer tokens means faster TTS too.
- **Smaller / faster models:** Flash-Lite and Groq-hosted gpt-oss-20b (first token in about 0.1 s) exist for exactly this.
- **Region:** pick servers close to your users. Every round trip to another continent costs 150–250 ms.
- **Turn detection models:** a small model that predicts "is the user done?" from the words, not only from silence.

## Why it works
Without streaming: `latency = STT_all + LLM_all + TTS_all`.
With streaming: `latency ≈ endpointing + LLM_TTFT + TTS_TTFB`, because everything else happens *while audio is already playing*.

✅ **Done when:** your TOTAL is around or below 1.5 s and you can explain which switch saved the most.
**Keep all streaming switches ON for the rest of the workshop.**
