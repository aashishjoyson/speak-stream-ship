from tools.faq import load_faqs, search_faq


def test_finds_prizes():
    assert "50,000" in search_faq("what are the prizes")


def test_finds_wifi_with_different_words():
    assert "VoiceHack" in search_faq("what's the wifi password?")


def test_unknown_question_says_not_found():
    assert search_faq("who won the cricket world cup in 1983").startswith("NOT_FOUND")


def test_faq_file_is_valid():
    faqs = load_faqs()
    assert len(faqs) >= 10 and all(f["question"] and f["answer"] for f in faqs)
