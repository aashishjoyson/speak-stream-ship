"""The deliberately SLOW versions of the pipeline nodes (challenge 01).

Real voice agents stream everything. To *feel* why that matters, we first build the
naive version, where every stage waits for the previous one to finish completely:

    you stop talking
      -> STT waits for the whole sentence, uploads it, waits for the transcript
      -> LLM writes the ENTIRE reply before showing us a single word
      -> TTS turns the ENTIRE reply into ONE audio file
      -> only then do you hear the first sound

Each STREAM_* switch in .env replaces one of these with the streaming default.
"""

from __future__ import annotations

from collections.abc import AsyncIterable

from livekit import rtc
from livekit.agents import llm, stt, tts


def batch_stt(real_stt: stt.STT, vad) -> stt.STT:
    """Non-streaming ears.

    StreamAdapter listens with VAD (voice activity detection) until you go quiet,
    then sends the whole recording to the provider's normal HTTP endpoint in one go.
    With streaming STT, words are recognised *while* you are still speaking.
    """
    return stt.StreamAdapter(stt=real_stt, vad=vad)


async def buffered_llm(chunks: AsyncIterable[llm.ChatChunk | str]):
    """Non-streaming brain: collect every token, then release them all at once.

    With streaming, the first sentence goes to TTS after ~0.3 s while the model keeps
    writing the rest. Here we wait for the last token first.
    """
    collected = [chunk async for chunk in chunks]
    for chunk in collected:
        yield chunk


async def whole_file_tts(text: AsyncIterable[str], real_tts: tts.TTS) -> AsyncIterable[rtc.AudioFrame]:
    """Non-streaming mouth: one request for the whole reply, play only after ALL audio is back.

    With streaming TTS, sentence 1 is already playing while sentence 3 is being generated.
    """
    full_text = "".join([piece async for piece in text]).strip()
    if not full_text:
        return
    frames = []
    async with real_tts.synthesize(full_text) as stream:
        async for audio in stream:
            frames.append(audio.frame)
    for frame in frames:
        yield frame
