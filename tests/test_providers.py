import pytest

import config
import providers


def settings(**over):
    base = dict(
        stt_provider="sarvam",
        llm_provider="gemini",
        tts_provider="sarvam",
        llm_model="",
        tts_voice="",
        stream_stt=True,
        stream_llm=True,
        stream_tts=True,
        preemptive_generation=False,
        enable_faq_tool=False,
        enable_fillers=False,
        persona="receptionist",
    )
    base.update(over)
    return config.Settings(**base)


def test_missing_key_message_says_how_to_fix(monkeypatch):
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.setenv("SARVAM_API_KEY", "x")
    with pytest.raises(providers.SetupError, match="GOOGLE_API_KEY"):
        providers.check_all(settings())


def test_placeholder_key_counts_as_missing(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "your_groq_key")
    with pytest.raises(providers.SetupError):
        providers.require_key("groq")


def test_unknown_provider(monkeypatch):
    with pytest.raises(providers.SetupError, match="not supported"):
        providers.check_all(settings(tts_provider="siri"))


@pytest.mark.parametrize(
    "stt,llm,tts",
    [
        ("sarvam", "gemini", "sarvam"),
        ("deepgram", "groq", "elevenlabs"),
        ("sarvam", "groq", "cartesia"),
        ("deepgram", "gemini", "murf"),
    ],
)
def test_every_provider_builds(monkeypatch, stt, llm, tts):
    for var in providers.KEY_FOR.values():
        monkeypatch.setenv(var, "test-key")
    s = settings(stt_provider=stt, llm_provider=llm, tts_provider=tts)
    assert providers.build_stt(s) is not None
    assert providers.build_llm(s) is not None
    assert providers.build_tts(s) is not None


def test_deepgram_streams_with_flux_and_batches_with_nova(monkeypatch):
    from livekit.plugins import deepgram

    monkeypatch.setenv("DEEPGRAM_API_KEY", "test-key")
    s = settings(stt_provider="deepgram")
    assert isinstance(providers.build_stt(s, streaming=True), deepgram.STTv2)
    batch = providers.build_stt(s, streaming=False)
    assert not isinstance(batch, deepgram.STTv2) and batch.capabilities.offline_recognize
    assert providers.stt_does_turn_detection(s, True) and not providers.stt_does_turn_detection(s, False)
    assert not providers.stt_does_turn_detection(settings(stt_provider="sarvam"), True)
