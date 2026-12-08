"""The three "ears, brain, mouth" factories.

    STT  = ears   (speech  -> text)
    LLM  = brain  (text    -> reply text, maybe a tool call)
    TTS  = mouth  (text    -> speech)

Each function looks at your .env (via Settings) and returns a ready-to-use plugin.
Swapping a provider is one line in .env, no code changes.
"""

from __future__ import annotations

import os

# Plugins must be imported on the main thread when the worker starts (a LiveKit rule),
# so we import all of them here, not inside the functions.
from livekit.plugins import cartesia, deepgram, elevenlabs, google, groq, murf, sarvam

from config import Settings

# provider name -> environment variable that must hold its API key
KEY_FOR = {
    "sarvam": "SARVAM_API_KEY",
    "deepgram": "DEEPGRAM_API_KEY",
    "gemini": "GOOGLE_API_KEY",
    "groq": "GROQ_API_KEY",
    "elevenlabs": "ELEVEN_API_KEY",
    "cartesia": "CARTESIA_API_KEY",
    "murf": "MURF_API_KEY",
}

STT_CHOICES = ("sarvam", "deepgram")
LLM_CHOICES = ("gemini", "groq")
TTS_CHOICES = ("sarvam", "elevenlabs", "cartesia", "murf")

DEFAULT_LLM_MODEL = {
    "gemini": "gemini-3.5-flash-lite",
    "groq": "openai/gpt-oss-20b",
}


class SetupError(RuntimeError):
    """A mistake in .env. The message always says how to fix it."""


def require_key(provider: str) -> str:
    var = KEY_FOR[provider]
    value = os.getenv(var, "").strip()
    if not value or value.startswith("your_"):
        raise SetupError(
            f"{provider} needs an API key. Put it in .env as {var}=...  "
            f"(see challenges/00-setup/README.md for where to get one)"
        )
    return value


def _check_choice(kind: str, name: str, choices: tuple[str, ...]) -> None:
    if name not in choices:
        raise SetupError(f"{kind}_PROVIDER={name!r} is not supported. Pick one of: {choices}")


def build_stt(s: Settings, streaming: bool = True):
    """Deepgram Flux is the default: a streaming model built for voice agents that also decides
    when you have finished your turn. Flux is streaming-only, so the slow (batch) lesson uses
    Deepgram's nova-3 batch endpoint with the same key."""
    _check_choice("STT", s.stt_provider, STT_CHOICES)
    key = require_key(s.stt_provider)
    if s.stt_provider == "sarvam":
        # saaras understands Indian English and Hinglish well
        return sarvam.STT(language="en-IN", api_key=key)
    if streaming:
        return deepgram.STTv2(model="flux-general-en", api_key=key, eot_threshold=0.7)
    return deepgram.STT(model="nova-3", language="en-IN", api_key=key)


def stt_does_turn_detection(s: Settings, streaming: bool) -> bool:
    """Flux tells us when the user's turn is over (from the words AND the pause)."""
    return s.stt_provider == "deepgram" and streaming


def build_llm(s: Settings):
    _check_choice("LLM", s.llm_provider, LLM_CHOICES)
    key = require_key(s.llm_provider)
    model = s.llm_model or DEFAULT_LLM_MODEL[s.llm_provider]
    if s.llm_provider == "gemini":
        return google.LLM(model=model, api_key=key, temperature=0.6)
    # gpt-oss is a reasoning model: "low" keeps its hidden thinking short, so the first word comes fast.
    return groq.LLM(model=model, api_key=key, temperature=0.6, reasoning_effort="low")


def build_tts(s: Settings):
    _check_choice("TTS", s.tts_provider, TTS_CHOICES)
    key = require_key(s.tts_provider)
    voice = s.tts_voice
    if s.tts_provider == "sarvam":
        kwargs = {"speaker": voice} if voice else {}
        return sarvam.TTS(target_language_code="en-IN", model="bulbul:v3", api_key=key, **kwargs)
    if s.tts_provider == "elevenlabs":
        kwargs = {"voice_id": voice} if voice else {}
        return elevenlabs.TTS(model="eleven_flash_v2_5", api_key=key, **kwargs)
    if s.tts_provider == "cartesia":
        kwargs = {"voice": voice} if voice else {}
        return cartesia.TTS(model="sonic-3", api_key=key, **kwargs)
    kwargs = {"voice": voice} if voice else {}
    return murf.TTS(model="falcon-2.1", api_key=key, **kwargs)


def check_all(s: Settings) -> None:
    """Validate provider names and keys without opening any network connection."""
    _check_choice("STT", s.stt_provider, STT_CHOICES)
    _check_choice("LLM", s.llm_provider, LLM_CHOICES)
    _check_choice("TTS", s.tts_provider, TTS_CHOICES)
    for provider in {s.stt_provider, s.llm_provider, s.tts_provider}:
        require_key(provider)
