import asyncio
import os
import sys
import re
from pathlib import Path
from typing import TypedDict

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from langgraph.graph import StateGraph, END

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SERVER_FILE = PROJECT_ROOT / "server" / "mcp_server.py"

sys.path.insert(0, str(PROJECT_ROOT))
from memory.memory_manager import MemoryManager

# Load environment variables
env_file = PROJECT_ROOT / ".env"

if env_file.exists():
    for line in env_file.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ[key.strip()] = value.strip()

READ_TOKEN = os.getenv("MCP_READ_TOKEN")
WRITE_TOKEN = os.getenv("MCP_WRITE_TOKEN")


class HelpdeskState(TypedDict):
    request: str
    approved: bool
    action: str
    result: str


def get_tool_text(tool_result):
    if tool_result.structuredContent:
        return str(tool_result.structuredContent)

    if tool_result.content:
        return "\n".join(
            item.text for item in tool_result.content
            if hasattr(item, "text")
        )

    return "No result returned."


def build_agent(session):

    async def agent_node(state: HelpdeskState):
        request = state["request"].strip()
        text = request.lower()

        if "create ticket" in text:
            action = "create_ticket"
        elif "ticket" in text and re.search(r"\d+", text):
            action = "get_ticket"
        else:
            action = "search_kb"

        print("Agent selected action:", action)
        return {"action": action}

    async def tool_node(state: HelpdeskState):
        action = state["action"]
        request = state["request"]

        if action == "search_kb":
            result = await session.call_tool(
                "search_kb",
                arguments={
                    "query": request,
                    "auth_token": READ_TOKEN,
                },
            )

        elif action == "get_ticket":
            match = re.search(r"\d+", request)
            if not match:
                return {"result": "Ticket ID is missing."}

            result = await session.call_tool(
                "get_ticket",
                arguments={
                    "ticket_id": match.group(),
                    "auth_token": READ_TOKEN,
                },
            )

        elif action == "create_ticket":
            if not state["approved"]:
                return {
                    "result": "Approval required. Action was not performed."
                }

            issue = re.sub(
                r"^\s*create\s+ticket\s+(?:for\s+)?",
                "",
                request,
                flags=re.IGNORECASE
            ).strip()

            result = await session.call_tool(
                "create_ticket",
                arguments={
                    "issue": issue,
                    "approved": True,
                    "auth_token": WRITE_TOKEN,
                },
            )

        else:
            return {"result": "Unknown action."}

        return {"result": get_tool_text(result)}

    graph = StateGraph(HelpdeskState)
    graph.add_node("agent", agent_node)
    graph.add_node("tool", tool_node)
    graph.set_entry_point("agent")
    graph.add_edge("agent", "tool")
    graph.add_edge("tool", END)

    return graph.compile()


async def main():
    if not READ_TOKEN or not WRITE_TOKEN:
        print("Error: MCP read/write tokens are missing.")
        return

    server_params = StdioServerParameters(
        command=sys.executable,
        args=[str(SERVER_FILE)],
        env=os.environ.copy(),
    )

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            print("Connected to MCP Server.")

            agent = build_agent(session)
            memory_manager = MemoryManager()

            test_requests = [
                ("Check ticket 101", False),
                ("How many casual leaves are allowed per year?", False),
                ("Create ticket for laptop network problem", False),
                ("Create ticket for laptop network problem", True),
            ]

            for request, approved in test_requests:
                print("\n------------------------------")
                print("Request:", request)
                print("Approved:", approved)
                memory_manager.add_conversation("user", request)

                result = await agent.ainvoke({
                    "request": request,
                    "approved": approved,
                    "action": "",
                    "result": "",
                })

                print("Action:", result["action"])
                print("Observation:", result["result"])

                memory_manager.add_conversation(
                    "assistant", result["result"]
                )

                if result["action"] == "get_ticket" and "error" not in result["result"].lower():
                    match = re.search(r"\d+", request)
                    if match:
                        memory_manager.save_important_fact(
                            f"agent_ticket_{match.group()}",
                            f"Ticket {match.group()} details: {result['result']}"
                        )

            print("\n--- Agent Short-Term Memory ---")
            memory_manager.show_context()

            print("\n--- Agent Long-Term Memory Recall ---")
            memory_manager.recall_memory("internet connection ticket")

if __name__ == "__main__":
    asyncio.run(main())




