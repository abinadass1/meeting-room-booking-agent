
import asyncio
import os
import sys

from contextlib import AsyncExitStack
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


PROJECT_ROOT = Path(__file__).resolve().parent.parent


class MCPBookingClient:

    def __init__(self):
        self.exit_stack = AsyncExitStack()
        self.session = None

    async def connect(self):
        """Start the MCP server and establish a stdio connection."""

        server_params = StdioServerParameters(
            command=sys.executable,
            args=["-m", "server.server"],
            env={
                **os.environ,
                "PYTHONPATH": str(PROJECT_ROOT)
            },
            cwd=str(PROJECT_ROOT)
        )

        read_stream, write_stream = await self.exit_stack.enter_async_context(
            stdio_client(server_params)
        )

        self.session = await self.exit_stack.enter_async_context(
            ClientSession(read_stream, write_stream)
        )

        await self.session.initialize()

        print("Connected to Meeting Room MCP Server.")

    async def get_tools(self):
        """Retrieve all tools registered by the MCP server."""

        response = await self.session.list_tools()
        return response.tools

    def convert_to_claude_tools(self, mcp_tools):
        """Convert MCP tool definitions into Claude tool format."""

        claude_tools = []

        for tool in mcp_tools:
            claude_tools.append({
                "name": tool.name,
                "description": tool.description or "",
                "input_schema": tool.inputSchema
            })

        return claude_tools

    async def call_tool(self, tool_name, arguments):
        """Execute an MCP tool."""

        return await self.session.call_tool(
            tool_name,
            arguments=arguments
        )

    async def close(self):
        """Close the MCP connection and server process."""

        await self.exit_stack.aclose()
        self.session = None
        print("MCP connection closed.")


async def main():
    client = MCPBookingClient()

    try:
        await client.connect()

        tools = await client.get_tools()

        print("\n========== MCP TOOLS ==========")

        for tool in tools:
            print(f"Tool: {tool.name}")
            print(f"Description: {tool.description}")

        claude_tools = client.convert_to_claude_tools(tools)

        print("\n========== CLAUDE TOOL CONVERSION ==========")
        print(f"Total MCP tools: {len(tools)}")
        print(f"Total Claude tools: {len(claude_tools)}")

        for tool in claude_tools:
            print(f"- {tool['name']}")

    except Exception as error:
        print(f"MCP client error: {type(error).__name__}: {error}")
        raise

    finally:
        await client.close()


if __name__ == "__main__":
    asyncio.run(main())
