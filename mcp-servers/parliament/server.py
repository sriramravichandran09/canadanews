"""MCP server: Open Parliament + LEGISinfo. Stub."""
from mcp.server.fastmcp import FastMCP
mcp = FastMCP("parliament")

@mcp.tool()
async def recent_bills(limit: int = 20) -> list[dict]:
    return []  # TODO: https://openparliament.ca/api/

@mcp.tool()
async def hansard_today() -> list[dict]:
    return []  # TODO

if __name__ == "__main__":
    mcp.run(transport="stdio")
