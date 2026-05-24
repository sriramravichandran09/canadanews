from datetime import datetime, timezone

from canbrief_agents import compliance
from canbrief_agents.contracts import DraftCard, RawArticle, Topic


def _src(body: str = "x" * 400) -> RawArticle:
    return RawArticle(
        source_id=1,
        topic=Topic.general,
        url="https://example.ca/a",
        url_hash="a" * 64,
        title="t",
        body_text=body,
        published_at=datetime.now(timezone.utc),
    )


def _draft(headline: str, body: str, src_body: str = "x " * 200) -> DraftCard:
    return DraftCard(
        master_event_id="00000000-0000-0000-0000-000000000001",
        headline=headline,
        body=body,
        word_count=len(body.split()),
        topic=Topic.general,
        source_ref=_src(src_body),
        llm_model="test",
    )


def test_passes_clean_draft():
    body = " ".join(["word"] * 60)
    v = compliance.check(_draft("A perfectly factual neutral headline here", body))
    assert v.passed, v.failures


def test_fails_word_count():
    body = " ".join(["word"] * 30)
    v = compliance.check(_draft("Headline within limits", body))
    assert not v.passed
    assert any("word count" in f for f in v.failures)


def test_fails_clickbait():
    body = " ".join(["word"] * 60)
    v = compliance.check(_draft("You won't believe what happened next today", body))
    assert not v.passed


def test_fails_4gram_overlap():
    shared = "the prime minister announced today"
    body = (shared + " " + " ".join(["w"] * 55))
    src_body = (shared + " " + " ".join(["x"] * 200))
    v = compliance.check(_draft("Neutral headline about a policy", body, src_body=src_body))
    assert not v.passed
    assert any("4-word sequences" in f for f in v.failures)
