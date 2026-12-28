"""Connect via the actual MCP stdio protocol and read fictional benchmark contract."""
import asyncio
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    params = StdioServerParameters(command=sys.executable, args=["-m", "govflow.mcp_server"])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            assert {t.name for t in tools.tools} == {"permit_contract"}
            result = await session.call_tool("permit_contract")
            if result.isError:
                raise RuntimeError("MCP contract request failed")
            print("MCP tools:", [t.name for t in tools.tools])
            print("MCP read-only contract request passed")


if __name__ == "__main__":
    asyncio.run(main())
