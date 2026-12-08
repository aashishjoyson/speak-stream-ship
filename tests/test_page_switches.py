import json

from config import load_settings, with_page_switches


def test_page_switches_override_env(monkeypatch):
    monkeypatch.setenv("STREAM_LLM", "false")
    monkeypatch.setenv("PERSONA", "receptionist")
    base = load_settings()
    meta = json.dumps({"switches": {"stream_llm": True, "enable_faq_tool": True, "persona": "barista"}})
    s = with_page_switches(base, meta)
    assert s.stream_llm and s.enable_faq_tool and s.persona == "barista"
    assert s.llm_provider == base.llm_provider  # providers never come from the page


def test_missing_or_bad_metadata_keeps_env():
    base = load_settings()
    assert with_page_switches(base, None) == base
    assert with_page_switches(base, "not json") == base
    assert (
        with_page_switches(base, json.dumps({"switches": {"persona": "hacker", "llm_provider": "x"}})) == base
    )
