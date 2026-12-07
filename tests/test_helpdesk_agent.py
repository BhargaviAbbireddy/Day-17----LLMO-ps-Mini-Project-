
import os
import sys
import unittest

from pathlib import Path
from dotenv import load_dotenv

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from client.mcp_helpdesk_agent import build_agent


class TestHelpdeskAgent(unittest.IsolatedAsyncioTestCase):

    async def asyncSetUp(self):

        self.project_root = Path(__file__).resolve().parent.parent

        env_file = self.project_root / ".env"
        load_dotenv(env_file, override=True)

        self.server_env = os.environ.copy()

        self.server_env["MCP_READ_TOKEN"] = os.getenv(
            "MCP_READ_TOKEN", ""
        )

        self.server_env["MCP_WRITE_TOKEN"] = os.getenv(
            "MCP_WRITE_TOKEN", ""
        )

        self.server_params = StdioServerParameters(
            command=sys.executable,
            args=["-m", "server.mcp_server"],
            env=self.server_env
        )

    async def run_agent(self, request, approved=False):

        async with stdio_client(self.server_params) as (read, write):

            async with ClientSession(read, write) as session:

                await session.initialize()

                # build_agent returns exactly TWO values
                agent, cache_stats = build_agent(session)

                result = await agent.ainvoke({
                    "request": request,
                    "approved": approved,
                    "action": "",
                    "result": ""
                })

                return result

    async def test_ticket_retrieval(self):

        result = await self.run_agent("Check ticket 101")

        self.assertEqual(result["action"], "get_ticket")
        self.assertIn('"ticket_id": "101"', result["result"])
        self.assertIn('"status": "Open"', result["result"])

    async def test_invalid_ticket_retrieval(self):

        result = await self.run_agent("Check ticket 999")

        self.assertEqual(result["action"], "get_ticket")

        self.assertTrue(
            "not found" in result["result"].lower()
            or "error" in result["result"].lower()
        )

    async def test_knowledge_base_search(self):

        result = await self.run_agent(
            "How many casual leaves are allowed per year?"
        )

        self.assertEqual(result["action"], "search_kb")

        self.assertIn(
            "12 casual leaves per year",
            result["result"]
        )

    async def test_ticket_creation_without_approval(self):

        result = await self.run_agent(
            "Create ticket for laptop network problem",
            approved=False
        )

        self.assertEqual(result["action"], "create_ticket")

        self.assertIn(
            "Approval required",
            result["result"]
        )

    async def test_ticket_creation_with_approval(self):

        result = await self.run_agent(
            "Create ticket for laptop network problem",
            approved=True
        )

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

    async def test_routing_to_knowledge_base(self):

        result = await self.run_agent(
            "What is the leave policy?"
        )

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
