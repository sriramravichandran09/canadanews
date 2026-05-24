"""MCP server: IRCC newsroom + Express Entry draws.

Stubs return the canonical endpoint shape. Wire real URLs and parsers as the
immigration vertical comes online.
"""

from __future__ import annotations

import os

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("ircc")


@mcp.tool()
async def list_announcements(since_iso: str, limit: int = 20) -> list[dict]:
    """Return IRCC newsroom items published after `since_iso` (ISO-8601)."""
    # TODO: parse https://www.canada.ca/en/immigration-refugees-citizenship/news.html RSS
    return []


@mcp.tool()
async def get_express_entry_draws(limit: int = 5) -> list[dict]:
    """Most recent Express Entry rounds with CRS cutoffs and ITA counts."""
    # TODO: scrape https://www.canada.ca/en/immigration-refugees-citizenship/services/immigrate-canada/express-entry/submit-profile/rounds-invitations.html
    return []


if __name__ == "__main__":
    transport = os.environ.get("MCP_TRANSPORT", "stdio")
    mcp.run(transport="stdio" if transport == "stdio" else "streamable-http")
