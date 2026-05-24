"""MCP server: OEM press wires + DesRosiers Automotive reports. Stub."""
from mcp.server.fastmcp import FastMCP
mcp = FastMCP("automotive")

@mcp.tool()
async def oem_press(brand: str, limit: int = 10) -> list[dict]:
    return []  # TODO: per-OEM press URL registry

@mcp.tool()
async def desrosiers_reports(limit: int = 10) -> list[dict]:
    return []  # TODO

if __name__ == "__main__":
    mcp.run(transport="stdio")
