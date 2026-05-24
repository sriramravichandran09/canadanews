"""MCP server: OpenGraph image fetch + Stability AI fallback.

Hard-coded refusals: never generate images of identifiable real people,
government officials, or active crime scenes (Enrichment Agent contract).
"""
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("image")

@mcp.tool()
async def fetch_og_image(url: str) -> str | None:
    return None  # TODO: HEAD + OG meta parse

@mcp.tool()
async def generate(prompt: str, style: str = "editorial_photo") -> str | None:
    banned = ("prime minister", "premier", "minister", "police", "crime scene", "victim")
    if any(b in prompt.lower() for b in banned):
        return None
    return None  # TODO: Stability AI call, upload to S3, return URL

if __name__ == "__main__":
    mcp.run(transport="stdio")
