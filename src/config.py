"""Every knob in the workshop lives here, read from your .env file.

You should never need to edit this file. Change .env instead and restart the agent.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, replace
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

# Sensible defaults for the local `livekit-server --dev` (Path B), so nothing breaks if a line is missing.
os.environ.setdefault("LIVEKIT_URL", "ws://localhost:7880")
os.environ.setdefault("LIVEKIT_API_KEY", "devkey")
os.environ.setdefault("LIVEKIT_API_SECRET", "secret")

TRUE_WORDS = {"1", "true", "yes", "on"}


def flag(name: str, default: bool) -> bool:
    """Read a true/false switch from the environment."""
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    return raw.strip().lower() in TRUE_WORDS


def text(name: str, default: str) -> str:
    raw = os.getenv(name)
    return raw.strip() if raw and raw.strip() else default


@dataclass(frozen=True)
class Settings:
    # Which company does each job?
    stt_provider: str
    llm_provider: str
    tts_provider: str
    llm_model: str
    tts_voice: str

    # Challenge 01-02: streaming switches
    stream_stt: bool
    stream_llm: bool
    stream_tts: bool
    preemptive_generation: bool

    # Challenge 03-04: knowledge + fillers
    enable_faq_tool: bool
    enable_fillers: bool

    # Challenge 05: which personality to load (receptionist | barista)
    persona: str


def load_settings() -> Settings:
    return Settings(
        stt_provider=text("STT_PROVIDER", "deepgram").lower(),
        llm_provider=text("LLM_PROVIDER", "groq").lower(),
        tts_provider=text("TTS_PROVIDER", "sarvam").lower(),
        llm_model=text("LLM_MODEL", ""),
        tts_voice=text("TTS_VOICE", ""),
        stream_stt=flag("STREAM_STT", False),
        stream_llm=flag("STREAM_LLM", False),
        stream_tts=flag("STREAM_TTS", False),
        preemptive_generation=flag("PREEMPTIVE_GENERATION", False),
        enable_faq_tool=flag("ENABLE_FAQ_TOOL", False),
        enable_fillers=flag("ENABLE_FILLERS", False),
        persona=text("PERSONA", "receptionist").lower(),
    )


def describe(s: Settings) -> str:
    """One line for the terminal so you always know which mode you are in."""

    def on(x: bool) -> str:
        return "ON " if x else "off"

    return (
        f"STT={s.stt_provider}  LLM={s.llm_provider}  TTS={s.tts_provider}  |  "
        f"stream: stt {on(s.stream_stt)} llm {on(s.stream_llm)} tts {on(s.stream_tts)}  "
        f"preemptive {on(s.preemptive_generation)}  |  faq {on(s.enable_faq_tool)} "
        f"fillers {on(s.enable_fillers)}  |  persona={s.persona}"
    )


# Switches the web page may flip for one conversation (no .env edit, no restart needed).
PAGE_SWITCHES = (
    "stream_stt",
    "stream_llm",
    "stream_tts",
    "preemptive_generation",
    "enable_faq_tool",
    "enable_fillers",
)
PERSONAS = ("receptionist", "barista")


def with_page_switches(s: Settings, metadata: str | None) -> Settings:
    """Apply the switches the web page sent in the participant's metadata (JSON)."""
    try:
        sent = json.loads(metadata or "{}").get("switches", {})
    except (ValueError, AttributeError):
        return s
    changes = {k: bool(sent[k]) for k in PAGE_SWITCHES if k in sent}
    if sent.get("persona") in PERSONAS:
        changes["persona"] = sent["persona"]
    return replace(s, **changes)
