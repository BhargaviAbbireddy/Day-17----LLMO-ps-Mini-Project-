
import unittest
import os
import sys

from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from client.mcp_helpdesk_agent import build_agent


class TestHelpdeskAgent(unittest.IsolatedAsyncioTestCase):

    async def test_ticket_retrieval(self):

        project_root = Path(__file__).resolve().parent.parent
        server_file = project_root / "server" / "mcp_server.py"

        server_params = StdioServerParameters(
            command=sys.executable,
            args=[str(server_file)],
            env=os.environ.copy()
        )

        async with stdio_client(server_params) as (read, write):
            async with ClientSession(read, write) as session:

                await session.initialize()
                agent = build_agent(session)

                result = await agent.ainvoke({
                    "request": "Check ticket 101",
                    "approved": False,
                    "action": "",
                    "result": ""
                })

                self.assertEqual(result["action"], "get_ticket")
                self.assertIn('"ticket_id": "101"', result["result"])
                self.assertIn('"status": "Open"', result["result"])

    async def test_invalid_ticket_retrieval(self):

        project_root = Path(__file__).resolve().parent.parent
        server_file = project_root / "server" / "mcp_server.py"

        server_params = StdioServerParameters(
            command=sys.executable,
            args=[str(server_file)],
            env=os.environ.copy()
        )

        async with stdio_client(server_params) as (read, write):
            async with ClientSession(read, write) as session:

                await session.initialize()
                agent = build_agent(session)

                result = await agent.ainvoke({
                    "request": "Check ticket 999",
                    "approved": False,
                    "action": "",
                    "result": ""
                })

                self.assertEqual(result["action"], "get_ticket")

                self.assertTrue(
                    "not found" in result["result"].lower()
                    or "error" in result["result"].lower()
                )

    async def test_knowledge_base_search(self):

        project_root = Path(__file__).resolve().parent.parent
        server_file = project_root / "server" / "mcp_server.py"

        server_params = StdioServerParameters(
            command=sys.executable,
            args=[str(server_file)],
            env=os.environ.copy()
        )

        async with stdio_client(server_params) as (read, write):
            async with ClientSession(read, write) as session:

                await session.initialize()
                agent = build_agent(session)

                result = await agent.ainvoke({
                    "request": "How many casual leaves are allowed per year?",
                    "approved": False,
                    "action": "",
                    "result": ""
                })

                self.assertEqual(result["action"], "search_kb")
                self.assertIn(
                    "12 casual leaves per year",
                    result["result"]
                )

    async def test_ticket_creation_without_approval(self):

        project_root = Path(__file__).resolve().parent.parent
        server_file = project_root / "server" / "mcp_server.py"

        server_params = StdioServerParameters(
            command=sys.executable,
            args=[str(server_file)],
            env=os.environ.copy()
        )

        async with stdio_client(server_params) as (read, write):
            async with ClientSession(read, write) as session:

                await session.initialize()
                agent = build_agent(session)

                result = await agent.ainvoke({
                    "request": "Create ticket for laptop network problem",
                    "approved": False,
                    "action": "",
                    "result": ""
                })

                self.assertEqual(result["action"], "create_ticket")
                self.assertIn(
                    "Approval required",
                    result["result"]
                )

    async def test_ticket_creation_with_approval(self):

        project_root = Path(__file__).resolve().parent.parent
        server_file = project_root / "server" / "mcp_server.py"

        server_params = StdioServerParameters(
            command=sys.executable,
            args=[str(server_file)],
            env=os.environ.copy()
        )

        async with stdio_client(server_params) as (read, write):
            async with ClientSession(read, write) as session:

                await session.initialize()
                agent = build_agent(session)

                result = await agent.ainvoke({
                    "request": "Create ticket for laptop network problem",
                    "approved": True,
                    "action": "",
                    "result": ""
                })

                self.assertEqual(result["action"], "create_ticket")

                self.assertIn(
                    '"ticket_id": "102"',
                    result["result"]
                )

                self.assertIn(
                    '"issue": "laptop network problem"',
                    result["result"]
                )

                self.assertIn(
                    '"status": "open"',
                    result["result"].lower()
                )

    # NEW TEST: Routing Evaluation

    async def test_routing_to_knowledge_base(self):

        project_root = Path(__file__).resolve().parent.parent
        server_file = project_root / "server" / "mcp_server.py"

        server_params = StdioServerParameters(
            command=sys.executable,
            args=[str(server_file)],
            env=os.environ.copy()
        )

        async with stdio_client(server_params) as (read, write):
            async with ClientSession(read, write) as session:

                await session.initialize()
                agent = build_agent(session)

                result = await agent.ainvoke({
                    "request": "What is the leave policy?",
                    "approved": False,
                    "action": "",
                    "result": ""
                })

                self.assertEqual(
                    result["action"],
                    "search_kb",
                    "Routing failed! Expected search_kb"
                )

                self.assertTrue(
                    len(result["result"]) > 0,
                    "Knowledge base returned an empty result"
                )


if __name__ == "__main__":
    unittest.main()
