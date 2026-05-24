"""MCP server: CREA HPI + CMHC bulletins. Stub."""
from mcp.server.fastmcp import FastMCP
mcp = FastMCP("housing")

@mcp.tool()
async def crea_hpi_releases(limit: int = 10) -> list[dict]:
    return []  # TODO: https://www.crea.ca/housing-market-stats/

@mcp.tool()
async def cmhc_bulletins(limit: int = 10) -> list[dict]:
    return []  # TODO

if __name__ == "__main__":
    mcp.run(transport="stdio")
