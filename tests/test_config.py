from pathlib import Path

from dotenv import dotenv_values

import config


def test_defaults_are_the_slow_bot(monkeypatch):
    for var in (
        "STREAM_STT",
        "STREAM_LLM",
        "STREAM_TTS",
        "ENABLE_FAQ_TOOL",
        "PERSONA",
        "LLM_PROVIDER",
    ):
        monkeypatch.delenv(var, raising=False)
    s = config.load_settings()
    assert (s.stream_stt, s.stream_llm, s.stream_tts) == (False, False, False)
    assert s.persona == "receptionist" and s.llm_provider == "gemini"


def test_flags_accept_human_words(monkeypatch):
    monkeypatch.setenv("STREAM_LLM", "Yes")
    monkeypatch.setenv("STREAM_TTS", "1")
    monkeypatch.setenv("STREAM_STT", "nope")
    s = config.load_settings()
    assert s.stream_llm and s.stream_tts and not s.stream_stt


def test_env_example_inline_comments_are_ignored():
    values = dotenv_values(Path(config.ROOT) / ".env.example")
    assert values["STT_PROVIDER"] == "deepgram"
    assert values["TTS_PROVIDER"] == "sarvam"
    assert values["FAQ_LOOKUP_DELAY"] == "1.5"
    assert values["STREAM_STT"] == "false"
