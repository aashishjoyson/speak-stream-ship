"""Speak, Stream, Ship - a real-time voice agent in one file.

    you speak -> VAD -> STT (ears) -> LLM (brain) -> TTS (mouth) -> you hear it
                 ^ "is someone talking?"        ^ may call tools (challenge 03)

Run it (see README.md):
    uv run src/agent.py console     talk in the terminal, no server needed
    uv run src/agent.py dev         join rooms on your LiveKit server (open the web page)

Everything you toggle during the workshop lives in .env, not here.
"""

from __future__ import annotations

import asyncio
import logging
import os
import sys
from pathlib import Path

from livekit.agents import (
    AgentServer,
    AgentSession,
    JobContext,
    JobProcess,
    RunContext,
    cli,
    function_tool,
)
from livekit.plugins import silero

import providers
import slow_mode
from config import ROOT, describe, load_settings, with_page_switches
from latency import LatencyTracker
from pipeline import PipelineAgent
from tools.faq import search_faq

if sys.platform == "win32":  # emojis and colours in the Windows terminal
    sys.stdout.reconfigure(encoding="utf-8")
    os.system("")

log = logging.getLogger("agent")
PROMPTS = Path(__file__).parent / "prompts"


# ---------------------------------------------------------------------------------------
# CHALLENGE 03: a tool the LLM can call. The docstring IS the instruction manual the LLM
# reads: LiveKit turns the name, docstring and type hints into a JSON schema for the model.
# ---------------------------------------------------------------------------------------
@function_tool
async def lookup_faq(context: RunContext, question: str) -> str:
    """Look up official facts about the VoiceHack 2026 hackathon: dates, timings, venue,
    team size, prizes, food, wifi, registration, what to bring, judges, rules, help.

    Args:
        question: the user's question, in their own words
    """
    # Pretend this is a slow database / API call so the filler in challenge 04 has a job.
    await asyncio.sleep(float(os.getenv("FAQ_LOOKUP_DELAY", "1.5")))
    answer = search_faq(question)
    log.info("lookup_faq(%r) -> %s", question, answer[:80])
    return answer


WITH_FAQ_TOOL = """
What you know:
- ALWAYS use the lookup_faq tool for questions about the event (dates, venue, prizes, food,
  wifi, registration, rules). Never guess event facts.
- If the tool says NOT_FOUND, say you are not sure and suggest asking a volunteer.
- Do not say "let me check" yourself before using the tool; the system handles that.
"""

WITHOUT_TOOLS = """
What you know:
- You have no tools and no event details yet. Never try to call a function or tool.
- Chat generally, and if asked about the event, say you don't have those details yet.
"""


class Receptionist(PipelineAgent):
    """The default persona. All the streaming / filler behaviour comes from PipelineAgent."""


def build_agent(settings) -> PipelineAgent:
    if settings.persona == "barista":
        from barista import Barista

        return Barista(instructions=(PROMPTS / "barista.md").read_text("utf-8"), settings=settings)

    # Only tell the LLM about a tool it really has. Mentioning a missing tool makes some models
    # try to call it anyway, and the provider rejects the reply (no answer at all).
    tools = [lookup_faq] if settings.enable_faq_tool else []
    instructions = (PROMPTS / "receptionist.md").read_text("utf-8")
    instructions += WITH_FAQ_TOOL if tools else WITHOUT_TOOLS
    return Receptionist(
        instructions=instructions,
        settings=settings,
        tools=tools,
    )


GREETINGS = {
    "receptionist": "Greet the user in one short sentence as Echo from the AI Club "
    "and ask how you can help with VoiceHack.",
    "barista": "Greet the customer warmly as a Starbucks barista in one short sentence "
    "and ask what you can get started for them.",
}


# ---------------------------------------------------------------------------------------
# The server: LiveKit calls `entrypoint` once per room (one per conversation).
# ---------------------------------------------------------------------------------------
server = AgentServer()


def is_local_server() -> bool:
    url = os.getenv("LIVEKIT_URL", "")
    return "localhost" in url or "127.0.0.1" in url


def prewarm(proc: JobProcess) -> None:
    """Load the VAD model once per process, before any call arrives (saves ~1 s per call)."""
    proc.userdata["vad"] = silero.VAD.load()


server.setup_fnc = prewarm


@server.rtc_session()
async def entrypoint(ctx: JobContext) -> None:
    settings = load_settings()  # the defaults from .env
    # The web page can flip switches for this one conversation: they arrive with the user.
    await ctx.connect()
    user = await ctx.wait_for_participant()
    settings = with_page_switches(settings, user.metadata)
    print(f"\n  >> {describe(settings)}\n")

    vad = ctx.proc.userdata["vad"]
    stt = providers.build_stt(settings, streaming=settings.stream_stt)
    if not settings.stream_stt:
        stt = slow_mode.batch_stt(stt, vad)  # CHALLENGE 01/02: VAD waits for silence, then one upload

    # CHALLENGE 02: with streaming Flux, the STT itself decides when your turn is over
    # (it listens to your words, not only the silence). Otherwise VAD's silence timer decides.
    turn_detection = "stt" if providers.stt_does_turn_detection(settings, settings.stream_stt) else "vad"

    turn_handling = {
        "turn_detection": turn_detection,
        # CHALLENGE 02: start thinking before we are 100% sure the user finished speaking
        "preemptive_generation": {"enabled": settings.preemptive_generation},
    }
    if is_local_server():
        # "Adaptive" interruption (telling a real interruption from an "mm-hmm") is a model hosted
        # on LiveKit Cloud. On a local server we use plain VAD: if you talk, the agent stops.
        turn_handling["interruption"] = {"mode": "vad"}

    session = AgentSession(
        vad=vad,  # "is someone speaking right now?" - runs locally, ~1 ms per 30 ms of audio
        stt=stt,
        llm=providers.build_llm(settings),
        tts=providers.build_tts(settings),
        turn_handling=turn_handling,
    )

    room = ctx.room if ctx.room and ctx.room.name else None
    mode = "streaming" if settings.stream_llm and settings.stream_tts else "slow"
    LatencyTracker(session, room, mode)

    await session.start(agent=build_agent(settings), room=ctx.room)
    await session.generate_reply(instructions=GREETINGS.get(settings.persona, GREETINGS["receptionist"]))


if __name__ == "__main__":
    os.chdir(ROOT)
    try:
        cli.run_app(server)
    except providers.SetupError as err:
        print(f"\n  Setup problem: {err}\n")
        sys.exit(1)
