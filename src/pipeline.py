"""The engine room: how text and audio flow between the ears, brain and mouth.

Every agent in this repo inherits from PipelineAgent. It overrides two of LiveKit's
pipeline "nodes" (hooks that sit between the stages):

    audio in -> [stt_node] -> text -> [llm_node] -> reply text -> [tts_node] -> audio out

  * llm_node: challenge 01/02 (buffer vs stream) and challenge 04 (filler phrases)
  * tts_node: challenge 01/02 (one big audio file vs sentence-by-sentence streaming)
  (STT batching is set up in agent.py, because it needs the VAD.)
"""

from __future__ import annotations

import random
from collections.abc import AsyncIterable

from livekit import rtc
from livekit.agents import Agent, ModelSettings, llm

import slow_mode
from config import Settings

FILLERS = [
    "One sec, let me check that for you.",
    "Good question, let me look that up.",
    "Hmm, give me a moment to check.",
    "Let me find that for you.",
]

# Only tools that take real time deserve a filler. Fast local tools would just sound chatty.
SLOW_TOOLS = {"lookup_faq"}


def _tool_names(chunk) -> list[str]:
    delta = getattr(chunk, "delta", None)
    calls = getattr(delta, "tool_calls", None) or []
    return [c.name for c in calls if getattr(c, "name", None)]


class PipelineAgent(Agent):
    def __init__(self, *, instructions: str, settings: Settings, **kwargs) -> None:
        super().__init__(instructions=instructions, **kwargs)
        self.settings = settings

    # ---- the brain -----------------------------------------------------------------------
    async def llm_node(
        self, chat_ctx: llm.ChatContext, tools: list[llm.Tool], model_settings: ModelSettings
    ) -> AsyncIterable[llm.ChatChunk | str]:
        stream = Agent.default.llm_node(self, chat_ctx, tools, model_settings)

        # CHALLENGE 04: say a filler the instant the LLM decides to call a slow tool.
        # The filler text goes straight to TTS, so the user hears it WHILE the tool runs.
        if self.settings.enable_fillers:
            stream = self._with_fillers(stream)

        # CHALLENGE 01/02: STREAM_LLM=false -> wait for the complete reply first.
        if not self.settings.stream_llm:
            stream = slow_mode.buffered_llm(stream)

        async for chunk in stream:
            yield chunk

    async def _with_fillers(self, stream: AsyncIterable[llm.ChatChunk | str]):
        said = False
        async for chunk in stream:
            if not said and any(name in SLOW_TOOLS for name in _tool_names(chunk)):
                said = True
                yield " " + random.choice(FILLERS) + " "
            yield chunk

    # ---- the mouth -----------------------------------------------------------------------
    async def tts_node(
        self, text: AsyncIterable[str], model_settings: ModelSettings
    ) -> AsyncIterable[rtc.AudioFrame]:
        if self.settings.stream_tts:
            # Streaming: LiveKit cuts the text into sentences and plays sentence 1 while
            # sentence 2 is still being synthesised.
            async for frame in Agent.default.tts_node(self, text, model_settings):
                yield frame
        else:
            # CHALLENGE 01: one request for the whole reply, play only when it is all back.
            async for frame in slow_mode.whole_file_tts(text, self.session.tts):
                yield frame
