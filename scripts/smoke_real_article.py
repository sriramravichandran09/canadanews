"""End-to-end smoke test against a REAL Canadian news article.

Flow:  CBC RSS feed -> pick first article -> Trafilatura extract ->
       Summarizer (Groq) -> Compliance + Tone guards -> verdict.

No DB, no Docker. Single command:

  python scripts/smoke_real_article.py
  python scripts/smoke_real_article.py <article_url>     # skip RSS, use direct URL
"""

from __future__ import annotations

import asyncio
import hashlib
import sys
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "agents"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "mcp-servers" / "news-rss"))

from dotenv import load_dotenv
load_dotenv()

import httpx
import trafilatura
from defusedxml import ElementTree as ET

from canbrief_agents import compliance, tone
from canbrief_agents.contracts import ClusteredArticle, EnrichedArticle, RawArticle, Topic
from canbrief_agents.summarizer import summarize

FEEDS = [
    "https://globalnews.ca/feed/",
    "https://www.cbc.ca/webfeed/rss/rss-topstories",
    "https://www.ctvnews.ca/rss/Canada-1.822284",
]
UA = "Mozilla/5.0 (compatible; CanBriefBot/1.0; +https://canbrief.ca/bot)"


async def first_article_url(client: httpx.AsyncClient) -> str:
    last_err: Exception | None = None
    for feed_url in FEEDS:
        try:
            r = await client.get(feed_url)
            r.raise_for_status()
        except Exception as exc:
            print(f"  ! {feed_url} failed: {type(exc).__name__}")
            last_err = exc
            continue
        root = ET.fromstring(r.content)
        for item in root.iter():
            if item.tag.endswith("item"):
                link = item.findtext("link")
                if link:
                    print(f"  feed: {feed_url}")
                    return link.strip()
    raise RuntimeError(f"all feeds failed; last error: {last_err}")


async def extract(client: httpx.AsyncClient, url: str) -> RawArticle:
    r = await client.get(url)
    r.raise_for_status()
    text = trafilatura.extract(r.text, favor_precision=True, include_comments=False)
    if not text or len(text) < 200:
        raise RuntimeError(f"extraction yielded {len(text or '')} chars (need >=200)")
    meta = trafilatura.extract_metadata(r.text)
    title = (meta.title if meta else None) or url
    return RawArticle(
        source_id=1,  # CBC
        topic=Topic.general,
        url=url,
        url_hash=hashlib.sha256(url.encode()).hexdigest(),
        title=title.strip(),
        body_text=text,
        published_at=datetime.now(timezone.utc),
        image_url=(meta.image if meta else None),
    )


async def main() -> int:
    override = sys.argv[1] if len(sys.argv) > 1 else None
    async with httpx.AsyncClient(
        timeout=30, follow_redirects=True, headers={"User-Agent": UA}
    ) as client:
        url = override or await first_article_url(client)
        print(f"Article:   {url}")
        raw = await extract(client, url)

    print(f"Title:     {raw.title}")
    print(f"Source words: {len(raw.body_text.split())}")
    print("-" * 70)

    enriched = EnrichedArticle(
        cluster=ClusteredArticle(master_event_id=uuid4(), primary=raw),
        final_image_url=raw.image_url,
        image_provenance="og" if raw.image_url else "none",
    )

    print("Calling summarizer (Groq Llama 3.3 70B)…")
    draft = await summarize(enriched)
    print()
    print(f"  Headline ({len(draft.headline.split())} words):")
    print(f"    {draft.headline}")
    print(f"  Body ({draft.word_count} words):")
    print(f"    {draft.body}")
    print()

    print("Compliance gates (Fair Dealing + C-18):")
    comp = compliance.check(draft)
    for gate, ok in comp.gate_results.items():
        print(f"  [{'PASS' if ok else 'FAIL'}] {gate}")
    if comp.failures:
        print(f"  Failures: {comp.failures}")
    print()

    print("Tone classifier:")
    t = tone.classify(draft)
    for gate, ok in t.gate_results.items():
        print(f"  [{'PASS' if ok else 'FAIL'}] {gate}")
    if t.failures:
        print(f"  Failures: {t.failures}")
    print()

    overall = comp.passed and t.passed
    print(f"Overall: {'READY FOR EDITOR' if overall else 'NEEDS REWORK (gates working as intended)'}")
    return 0 if overall else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
