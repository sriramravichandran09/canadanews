"""A2 — Ingestion Agent. Calls topic-specific MCP servers and normalizes results."""

import hashlib
from datetime import datetime, timezone

from canbrief_agents.contracts import IngestionPlan, RawArticle, Topic


async def ingest(plan: IngestionPlan) -> list[RawArticle]:
    """Stub: returns an empty list. Wire MCP clients here.

    Production flow:
      for source_id in plan.sources:
          articles = await mcp_client_for_topic(topic).fetch(source_id)
          yield from articles
    """
    # TODO: replace with real MCP client calls (mcp.ClientSession over streamable-http)
    _ = plan
    return []


def fingerprint(url: str) -> str:
    return hashlib.sha256(url.encode()).hexdigest()


def stub_article(source_id: int, topic: Topic, url: str, title: str, body: str) -> RawArticle:
    return RawArticle(
        source_id=source_id,
        topic=topic,
        url=url,
        url_hash=fingerprint(url),
        title=title,
        body_text=body,
        published_at=datetime.now(timezone.utc),
    )
