"""MCP server: generic article body extraction (Trafilatura)."""

from __future__ import annotations

import os

import httpx
import trafilatura
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("extractor")


@mcp.tool()
async def extract_main_text(url: str) -> dict | None:
    """Fetch `url`, strip chrome, return {title, text, image_url}."""
    async with httpx.AsyncClient(timeout=10, follow_redirects=True) as c:
        r = await c.get(url)
        r.raise_for_status()
    text = trafilatura.extract(r.text, favor_precision=True, include_comments=False)
    if not text or len(text) < 200:
        return None
    meta = trafilatura.extract_metadata(r.text)
    return {
        "title": (meta.title if meta else None) or url,
        "text": text,
        "image_url": (meta.image if meta else None),
    }


if __name__ == "__main__":
    transport = os.environ.get("MCP_TRANSPORT", "stdio")
    mcp.run(transport="stdio" if transport == "stdio" else "streamable-http")
