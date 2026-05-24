"""Build a real demo feed: fetch live Canadian news, summarize through the agent
pipeline, write JSON the HTML preview page can render.

  python scripts/build_demo_feed.py            # default: 5 articles
  python scripts/build_demo_feed.py 8          # 8 articles
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "agents"))

from dotenv import load_dotenv
load_dotenv()

import httpx
import trafilatura
from defusedxml import ElementTree as ET

from canbrief_agents import compliance, tone
from canbrief_agents.contracts import ClusteredArticle, EnrichedArticle, RawArticle, Topic
from canbrief_agents.summarizer import summarize

FEEDS: list[tuple[str, str, str, Topic]] = [
    # (source_name, source_logo, feed_url, topic)
    ("Global News",        "https://globalnews.ca/favicon.ico",                          "https://globalnews.ca/feed/",                                        Topic.general),
    ("CTV News",           "https://www.ctvnews.ca/favicon.ico",                         "https://www.ctvnews.ca/rss/Canada-1.822284",                         Topic.general),
    ("The Globe and Mail", "https://www.theglobeandmail.com/favicon.ico",                "https://www.theglobeandmail.com/arc/outboundfeeds/rss/category/canada/?outputType=xml", Topic.general),
]

UA = "Mozilla/5.0 (compatible; CanBriefBot/1.0)"


def src_id_for(name: str) -> int:
    return {"Global News": 3, "CTV News": 2, "The Globe and Mail": 4}.get(name, 1)


async def feed_urls(client: httpx.AsyncClient, feed_url: str, n: int) -> list[str]:
    r = await client.get(feed_url)
    r.raise_for_status()
    root = ET.fromstring(r.content)
    out: list[str] = []
    for item in root.iter():
        if item.tag.endswith("item") and len(out) < n:
            link = item.findtext("link")
            if link:
                out.append(link.strip())
    return out


async def extract(client: httpx.AsyncClient, url: str, source_id: int, topic: Topic) -> RawArticle | None:
    try:
        r = await client.get(url)
        r.raise_for_status()
    except Exception as e:
        print(f"  ! fetch failed {url}: {type(e).__name__}")
        return None
    text = trafilatura.extract(r.text, favor_precision=True, include_comments=False)
    if not text or len(text) < 300:
        print(f"  ! extraction too short for {url}")
        return None
    meta = trafilatura.extract_metadata(r.text)
    title = (meta.title if meta else None) or url
    return RawArticle(
        source_id=source_id,
        topic=topic,
        url=url,
        url_hash=hashlib.sha256(url.encode()).hexdigest(),
        title=title.strip()[:200],
        body_text=text,
        published_at=datetime.now(timezone.utc),
        image_url=(meta.image if meta else None),
    )


async def process_one(client: httpx.AsyncClient, url: str, source_name: str, source_logo: str, topic: Topic) -> dict | None:
    raw = await extract(client, url, src_id_for(source_name), topic)
    if not raw:
        return None
    enriched = EnrichedArticle(
        cluster=ClusteredArticle(master_event_id=uuid4(), primary=raw),
        final_image_url=raw.image_url,
        image_provenance="og" if raw.image_url else "none",
    )
    try:
        draft = await summarize(enriched)
    except Exception as e:
        print(f"  ! summarize failed: {type(e).__name__}: {e}")
        return None

    comp = compliance.check(draft)
    t = tone.classify(draft)
    return {
        "id": str(draft.master_event_id),
        "headline": draft.headline,
        "body": draft.body,
        "word_count": draft.word_count,
        "image_url": str(draft.image_url) if draft.image_url else None,
        "original_url": str(raw.url),
        "source_name": source_name,
        "source_logo": source_logo,
        "topic": draft.topic.value,
        "published_at": raw.published_at.isoformat(),
        "compliance_passed": comp.passed,
        "compliance_failures": comp.failures,
        "tone_passed": t.passed,
        "tone_failures": t.failures,
    }


async def main() -> int:
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    per_feed = max(1, (n + len(FEEDS) - 1) // len(FEEDS))

    print(f"Building demo feed: {n} cards target, {per_feed}/feed")
    async with httpx.AsyncClient(timeout=30, follow_redirects=True, headers={"User-Agent": UA}) as client:
        urls: list[tuple[str, str, str, Topic]] = []
        for source_name, source_logo, feed_url, topic in FEEDS:
            try:
                links = await feed_urls(client, feed_url, per_feed)
                print(f"  {source_name}: {len(links)} urls")
                for u in links:
                    urls.append((u, source_name, source_logo, topic))
            except Exception as e:
                print(f"  ! {source_name} feed failed: {type(e).__name__}")

        urls = urls[:n]
        print(f"\nProcessing {len(urls)} articles through the pipeline…\n")
        results = await asyncio.gather(*(
            process_one(client, u, s, lg, t) for u, s, lg, t in urls
        ))

    cards = [r for r in results if r]
    out_path = ROOT / "scripts" / "preview" / "feed.json"
    out_path.write_text(json.dumps({"cards": cards, "generated_at": datetime.now(timezone.utc).isoformat()}, indent=2))
    print(f"\nWrote {len(cards)} cards → {out_path.relative_to(ROOT)}")
    print(f"  passing all gates: {sum(1 for c in cards if c['compliance_passed'] and c['tone_passed'])}")
    print(f"  needing rework:    {sum(1 for c in cards if not (c['compliance_passed'] and c['tone_passed']))}")
    print(f"\nOpen scripts/preview/index.html in your browser.")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
