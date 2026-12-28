"""Read-only, fictional MCP contract registry. No filesystem or execution tools."""
from mcp.server.fastmcp import FastMCP

from .providers import GOLDEN

mcp = FastMCP("GovFlow Contract Registry")


@mcp.tool()
def permit_contract() -> dict:
    """Retrieve the fictional permit benchmark contract."""
    return GOLDEN


if __name__ == "__main__":
    mcp.run(transport="stdio")
