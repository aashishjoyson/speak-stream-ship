"""Checks your whole setup in ~10 seconds and tells you how to fix anything broken.

    uv run src/doctor.py

It uses the SAME plugins as the agent:
  mouth: TTS says a sentence   -> ears: STT transcribes that audio   -> brain: LLM answers
so if the doctor is happy, the agent will be too.
"""

from __future__ import annotations

import asyncio
import os
import socket
import sys
import time
from urllib.parse import urlparse

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")
    os.system("")

OK, BAD, WARN, RESET = "\033[92m  OK \033[0m", "\033[91m FAIL\033[0m", "\033[93m WARN\033[0m", ""
problems = 0


def report(status: str, what: str, fix: str = "") -> None:
    global problems
    if status == BAD:
        problems += 1
    print(f"{status}  {what}")
    if fix:
        print(f"         -> {fix}")


def explain(err: Exception, provider: str) -> str:
    """Turn scary API errors into one-line fixes."""
    m = f"{type(err).__name__}: {err}"
    low = m.lower()
    if "401" in m or "403" in m or "unauthor" in low or "invalid api key" in low or "permission" in low:
        return f"{provider} rejected the key. Re-copy it into .env (no quotes, no spaces)."
    if "429" in m or "quota" in low or "rate" in low or "resource_exhausted" in low:
        tip = " Switch to LLM_PROVIDER=groq in .env." if provider == "gemini" else ""
        return f"{provider} quota / rate limit hit. Wait a minute or use another key.{tip}"
    if "402" in m or "credit" in low or "insufficient" in low:
        return f"{provider} is out of free credits. Use a different provider or a new account."
    if "404" in m and provider in ("gemini", "groq"):
        return "Model name not found. Remove LLM_MODEL from .env to use the default."
    if "timeout" in low or "connect" in low or "getaddrinfo" in low:
        return "Network problem reaching the provider. Check wifi / proxy / VPN."
    return m[:300]


def check_python() -> None:
    v = sys.version_info
    if v >= (3, 11):
        report(OK, f"Python {v.major}.{v.minor}")
    else:
        report(BAD, f"Python {v.major}.{v.minor} is too old", "uv will install 3.12: run `uv sync`")


def check_env_file() -> bool:
    from config import ROOT

    if (ROOT / ".env").exists():
        report(OK, ".env file found")
        return True
    report(BAD, ".env file missing", "copy .env.example .env   (Windows)  |  cp .env.example .env")
    return False


def check_livekit() -> None:
    url = os.getenv("LIVEKIT_URL", "ws://localhost:7880")
    parsed = urlparse(url)
    host, port = (
        parsed.hostname or "localhost",
        parsed.port or (443 if parsed.scheme == "wss" else 7880),
    )
    try:
        with socket.create_connection((host, port), timeout=3):
            report(OK, f"LiveKit server reachable at {url}")
    except OSError:
        if host in ("localhost", "127.0.0.1"):
            report(
                BAD,
                f"No LiveKit server on {url}",
                "start it in another terminal: livekit-server --dev   (or use LiveKit Cloud, "
                "see challenges/00-setup). Console mode works without it.",
            )
        else:
            report(BAD, f"Cannot reach {url}", "check LIVEKIT_URL in .env and your internet")


async def check_providers() -> None:
    from livekit.agents import llm as lk_llm
    from livekit.agents import utils

    import providers
    from config import load_settings

    s = load_settings()
    try:
        providers.check_all(s)
        report(OK, f"Provider config: STT={s.stt_provider} LLM={s.llm_provider} TTS={s.tts_provider}")
    except providers.SetupError as err:
        report(BAD, "Provider config", str(err))
        return

    async with utils.http_context.open():
        # 1) mouth
        audio = None
        try:
            t0 = time.perf_counter()
            tts = providers.build_tts(s)
            async with tts.synthesize("Hello! I would like one cold coffee please.") as stream:
                audio = await stream.collect()
            report(
                OK,
                f"TTS ({s.tts_provider}) spoke {audio.duration:.1f}s of audio in "
                f"{time.perf_counter() - t0:.2f}s",
            )
        except Exception as err:  # noqa: BLE001
            report(BAD, f"TTS ({s.tts_provider})", explain(err, s.tts_provider))

        # 2) ears (we feed it the audio the mouth just made)
        if audio is not None:
            try:
                t0 = time.perf_counter()
                # Flux only streams, so we check the key with Deepgram's batch model (same key).
                stt = providers.build_stt(s, streaming=False)
                event = await stt.recognize(audio)
                heard = event.alternatives[0].text if event.alternatives else ""
                report(
                    OK,
                    f'STT ({s.stt_provider}) heard: "{heard}" in {time.perf_counter() - t0:.2f}s',
                )
            except Exception as err:  # noqa: BLE001
                report(BAD, f"STT ({s.stt_provider})", explain(err, s.stt_provider))
        else:
            report(WARN, "STT skipped (TTS failed, so there was no audio to test with)")

        # 3) brain
        try:
            t0 = time.perf_counter()
            model = providers.build_llm(s)
            ctx = lk_llm.ChatContext()
            ctx.add_message(role="user", content="Reply with exactly: ready")
            first, reply = None, ""
            async with model.chat(chat_ctx=ctx) as stream:
                async for chunk in stream:
                    if chunk.delta and chunk.delta.content:
                        first = first or time.perf_counter() - t0
                        reply += chunk.delta.content
            report(
                OK,
                f'LLM ({s.llm_provider}/{model.model}) said "{reply.strip()[:40]}" '
                f"- first token in {first or 0:.2f}s",
            )
        except Exception as err:  # noqa: BLE001
            report(BAD, f"LLM ({s.llm_provider})", explain(err, s.llm_provider))


def main() -> None:
    print("\n  Speak, Stream, Ship - doctor\n")
    check_python()
    if check_env_file():
        check_livekit()
        asyncio.run(check_providers())
    print()
    if problems:
        print(f"  {problems} problem(s). Fix the FAIL lines above, then run the doctor again.\n")
        sys.exit(1)
    print("  All good! Start the agent:  uv run src/agent.py dev   (or: console)\n")


if __name__ == "__main__":
    main()
