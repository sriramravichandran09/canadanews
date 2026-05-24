"""MCP server: fetches Canadian news RSS feeds and extracts main text per article."""

from __future__ import annotations

import asyncio
import hashlib
from datetime import datetime, timezone
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

import httpx
import trafilatura
from defusedxml import ElementTree as ET
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("news-rss")

_UA = "CanBriefBot/1.0 (+https://canbrief.ca/bot)"
_TRACKING_PARAMS = {"utm_source", "utm_medium", "utm_campaign", "utm_content", "utm_term", "fbclid", "gclid"}


def _canonicalize(url: str) -> str:
    p = urlparse(url)
    clean_qs = urlencode([(k, v) for k, v in parse_qsl(p.query) if k.lower() not in _TRACKING_PARAMS])
    return urlunparse(p._replace(query=clean_qs, fragment=""))


async def _fetch_article(client: httpx.AsyncClient, url: str) -> dict | None:
    try:
        resp = await client.get(url)
        resp.raise_for_status()
    except httpx.HTTPError:
        return None

    extracted = trafilatura.extract(
        resp.text, favor_precision=True, include_comments=False, include_tables=False
    )
    if not extracted or len(extracted) < 200:
        return None

    meta = trafilatura.extract_metadata(resp.text)
    title = (meta.title if meta else None) or url
    pub = (meta.date if meta else None)
    pub_dt = (
        datetime.fromisoformat(pub).astimezone(timezone.utc)
        if pub else datetime.now(timezone.utc)
    )
    canon = _canonicalize(url)

    return {
        "url": canon,
        "url_hash": hashlib.sha256(canon.encode()).hexdigest(),
        "title": title.strip(),
        "body_text": extracted,
        "published_at": pub_dt.isoformat(),
        "image_url": (meta.image if meta else None),
    }


def _extract_links(xml_bytes: bytes) -> list[str]:
    root = ET.fromstring(xml_bytes)
    out: list[str] = []
    for item in root.iter():
        if item.tag.endswith("item") or item.tag.endswith("entry"):
            link = item.findtext("link")
            if link:
                out.append(link.strip())
                continue
            for child in item:
                if child.tag.endswith("link") and child.get("href"):
                    out.append(child.get("href"))
                    break
    return out


@mcp.tool()
async def fetch_feed(feed_url: str, max_items: int = 10) -> list[dict]:
    """Fetch an RSS/Atom feed and return up to `max_items` extracted articles."""
    async with httpx.AsyncClient(
        timeout=httpx.Timeout(10.0), http2=True, follow_redirects=True, headers={"User-Agent": _UA}
    ) as client:
        resp = await client.get(feed_url)
        resp.raise_for_status()
        links = _extract_links(resp.content)[:max_items]
        results = await asyncio.gather(*(_fetch_article(client, u) for u in links))
    return [r for r in results if r is not None]


@mcp.tool()
async def extract_article(url: str) -> dict | None:
    """Fetch a single article URL and return its extracted form."""
    async with httpx.AsyncClient(
        timeout=httpx.Timeout(10.0), http2=True, follow_redirects=True, headers={"User-Agent": _UA}
    ) as client:
        return await _fetch_article(client, url)


if __name__ == "__main__":
    import os
    transport = os.environ.get("MCP_TRANSPORT", "stdio")
    if transport == "stdio":
        mcp.run(transport="stdio")
    else:
        mcp.run(transport="streamable-http")
