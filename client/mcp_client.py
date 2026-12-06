import asyncio
import os
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SERVER_FILE = PROJECT_ROOT / "server" / "mcp_server.py"

# Load tokens from .env
env_file = PROJECT_ROOT / ".env"

if env_file.exists():
    for line in env_file.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ[key.strip()] = value.strip()

READ_TOKEN = os.getenv("MCP_READ_TOKEN")
WRITE_TOKEN = os.getenv("MCP_WRITE_TOKEN")


async def main():
    if not READ_TOKEN or not WRITE_TOKEN:
        print("Error: Read or Write token is missing.")
        return

    server_params = StdioServerParameters(
        command=sys.executable,
        args=[str(SERVER_FILE)],
        env=os.environ.copy(),
    )

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            print("Connected to MCP Helpdesk Server!")

            tools = await session.list_tools()

            print("\nAvailable MCP Tools:")
            for tool in tools.tools:
                print("-", tool.name)

            print("\nSearching Knowledge Base...")
            search_result = await session.call_tool(
                "search_kb",
                arguments={
                    "query": "How many casual leaves are allowed per year?",
                    "auth_token": READ_TOKEN,
                },
            )
            print(search_result)

            print("\nChecking Ticket 101...")
            ticket_result = await session.call_tool(
                "get_ticket",
                arguments={
                    "ticket_id": "101",
                    "auth_token": READ_TOKEN,
                },
            )
            print(ticket_result)

            print("\nTesting ticket creation without approval...")
            create_result = await session.call_tool(
                "create_ticket",
                arguments={
                    "issue": "Laptop network connection problem",
                    "approved": False,
                    "auth_token": WRITE_TOKEN,
                },
            )
            print(create_result)


if __name__ == "__main__":
    asyncio.run(main())
