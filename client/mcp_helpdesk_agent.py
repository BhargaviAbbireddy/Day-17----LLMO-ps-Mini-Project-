
import asyncio
import os
import sys
import re
import time
import math
import statistics

from pathlib import Path
from typing import TypedDict

from dotenv import load_dotenv

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from langgraph.graph import StateGraph, END
from langfuse import get_client

from memory.memory_manager import MemoryManager


# ==========================================
# PROJECT CONFIGURATION
# ==========================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


# ==========================================
# LOAD ENVIRONMENT VARIABLES
# ==========================================

ENV_FILE = PROJECT_ROOT / ".env"

if ENV_FILE.exists():

    load_dotenv(ENV_FILE, override=False)

    print(".env file loaded successfully.")

else:

    print(
        "No .env file found. "
        "Using system environment variables."
    )


# ==========================================
# AUTHENTICATION TOKEN HELPERS
# ==========================================

def get_read_token():

    return os.getenv("MCP_READ_TOKEN")


def get_write_token():

    return os.getenv("MCP_WRITE_TOKEN")


def validate_tokens():

    read_token = get_read_token()
    write_token = get_write_token()

    if not read_token or not write_token:

        raise ValueError(
            "MCP_READ_TOKEN or MCP_WRITE_TOKEN is missing. "
            "Configure them in .env or environment variables."
        )

    return read_token, write_token


# ==========================================
# LANGFUSE INITIALIZATION
# ==========================================

langfuse = get_client()


# ==========================================
# HELPDESK STATE
# ==========================================

class HelpdeskState(TypedDict):
    request: str
    approved: bool
    action: str
    result: str


# ==========================================
# EXTRACT MCP TOOL RESPONSE
# ==========================================

def get_tool_text(tool_result):

    structured_content = getattr(
        tool_result,
        "structuredContent",
        None
    )

    if structured_content:

        return str(structured_content)

    content = getattr(
        tool_result,
        "content",
        None
    )

    if content:

        return "\n".join(
            item.text
            for item in content
            if hasattr(item, "text")
        )

    return "No result returned."


# ==========================================
# CHECK TOOL RESPONSE
# ==========================================

def is_tool_error(result_text):

    error_indicators = [
        "unauthorized:",
        "knowledge base search failed:",
        "invalid query.",
        "invalid ticket id.",
        "ticket not found."
    ]

    return any(
        indicator in result_text.lower()
        for indicator in error_indicators
    )


# ==========================================
# BUILD HELPDESK AGENT
# ==========================================

def build_agent(session):

    # Knowledge Base Cache
    kb_cache = {}

    # Cache Statistics
    cache_stats = {
        "hits": 0,
        "misses": 0,
        "mcp_calls_saved": 0
    }

    # --------------------------------------
    # AGENT NODE
    # --------------------------------------

    async def agent_node(state: HelpdeskState):

        with langfuse.start_as_current_observation(
            as_type="span",
            name="helpdesk-agent-decision",
            input={
                "request": state["request"]
            }
        ) as span:

            request = state["request"].strip()
            text = request.lower()

            if "create ticket" in text:

                action = "create_ticket"

            elif "ticket" in text and re.search(r"\d+", text):

                action = "get_ticket"

            else:

                action = "search_kb"

            print(
                "Agent selected action:",
                action
            )

            output = {
                "action": action
            }

            span.update(output=output)

            return output

    # --------------------------------------
    # TOOL NODE
    # --------------------------------------

    async def tool_node(state: HelpdeskState):

        with langfuse.start_as_current_observation(
            as_type="span",
            name="mcp-tool-execution",
            input={
                "action": state["action"],
                "approved": state["approved"]
            }
        ) as span:

            action = state["action"]
            request = state["request"]

            # Get current tokens dynamically
            read_token = get_read_token()
            write_token = get_write_token()

            # ==================================
            # KNOWLEDGE BASE SEARCH WITH CACHE
            # ==================================

            if action == "search_kb":

                if not read_token:

                    output = {
                        "result": "Unauthorized: Read token missing."
                    }

                    span.update(output=output)

                    return output

                cache_key = " ".join(
                    request.lower().split()
                )

                # CACHE HIT
                if cache_key in kb_cache:

                    cache_stats["hits"] += 1
                    cache_stats["mcp_calls_saved"] += 1

                    print("KB Cache: HIT")

                    output = {
                        "result": kb_cache[cache_key]
                    }

                    span.update(
                        output={
                            "cache_status": "HIT",
                            "result": output["result"]
                        }
                    )

                    return output

                # CACHE MISS
                cache_stats["misses"] += 1

                print("KB Cache: MISS")

                result = await session.call_tool(
                    "search_kb",
                    arguments={
                        "query": request,
                        "auth_token": read_token
                    }
                )

                result_text = get_tool_text(result)

                # DO NOT CACHE ERRORS
                if is_tool_error(result_text):

                    output = {
                        "result": result_text
                    }

                    span.update(
                        output={
                            "cache_status": "NOT_STORED",
                            "result": result_text
                        }
                    )

                    return output

                # STORE SUCCESSFUL RESULT
                kb_cache[cache_key] = result_text

                print("KB Cache: STORED")

                output = {
                    "result": result_text
                }

                span.update(
                    output={
                        "cache_status": "MISS",
                        "result": result_text
                    }
                )

                return output

            # ==================================
            # TICKET RETRIEVAL
            # ==================================

            elif action == "get_ticket":

                if not read_token:

                    output = {
                        "result": "Unauthorized: Read token missing."
                    }

                    span.update(output=output)

                    return output

                match = re.search(
                    r"\d+",
                    request
                )

                if not match:

                    output = {
                        "result": "Ticket ID is missing."
                    }

                    span.update(output=output)

                    return output

                result = await session.call_tool(
                    "get_ticket",
                    arguments={
                        "ticket_id": match.group(),
                        "auth_token": read_token
                    }
                )

            # ==================================
            # TICKET CREATION
            # ==================================

            elif action == "create_ticket":

                if not state["approved"]:

                    output = {
                        "result": (
                            "Approval required. "
                            "Action was not performed."
                        )
                    }

                    span.update(output=output)

                    return output

                if not write_token:

                    output = {
                        "result": "Unauthorized: Write token missing."
                    }

                    span.update(output=output)

                    return output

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
                        "auth_token": write_token
                    }
                )

            else:

                output = {
                    "result": "Unknown action."
                }

                span.update(output=output)

                return output

            # ==================================
            # COMMON MCP RESPONSE
            # ==================================

            output = {
                "result": get_tool_text(result)
            }

            span.update(output=output)

            return output

    # ======================================
    # LANGGRAPH CONFIGURATION
    # ======================================

    graph = StateGraph(HelpdeskState)

    graph.add_node(
        "agent",
        agent_node
    )

    graph.add_node(
        "tool",
        tool_node
    )

    graph.set_entry_point("agent")

    graph.add_edge(
        "agent",
        "tool"
    )

    graph.add_edge(
        "tool",
        END
    )

    return graph.compile(), cache_stats


# ==========================================
# MAIN EXECUTION
# ==========================================

async def main():

    print("Loading Helpdesk Agent...")

    # Validate tokens only when running application
    read_token, write_token = validate_tokens()

    print(
        "Read token loaded:",
        bool(read_token)
    )

    print(
        "Write token loaded:",
        bool(write_token)
    )

    # Pass tokens to MCP Server
    server_env = os.environ.copy()

    server_env["MCP_READ_TOKEN"] = read_token
    server_env["MCP_WRITE_TOKEN"] = write_token

    server_params = StdioServerParameters(
        command=sys.executable,
        args=[
            "-m",
            "server.mcp_server"
        ],
        env=server_env
    )

    async with stdio_client(server_params) as (read, write):

        async with ClientSession(read, write) as session:

            await session.initialize()

            print("\nConnected to MCP Server.")

            agent, cache_stats = build_agent(session)

            memory_manager = MemoryManager()

            # Store request latencies
            request_latencies = []

            # Track request results
            successful_requests = 0
            failed_requests = 0

            test_requests = [

                ("Check ticket 101", False),

                (
                    "How many casual leaves are allowed per year?",
                    False
                ),

                (
                    "Create ticket for laptop network problem",
                    False
                ),

                (
                    "Create ticket for laptop network problem",
                    True
                ),

                ("What is the leave policy?", False),

                ("What is the leave policy?", False),

            ]

            # ==================================
            # PROCESS REQUESTS
            # ==================================

            for request, approved in test_requests:

                print("\n------------------------------")

                print("Request:", request)
                print("Approved:", approved)

                memory_manager.add_conversation(
                    "user",
                    request
                )

                with langfuse.start_as_current_observation(
                    as_type="span",
                    name="helpdesk-request",
                    input={
                        "request": request,
                        "approved": approved
                    }
                ) as root_span:

                    # START LATENCY TIMER
                    start_time = time.perf_counter()

                    result = await agent.ainvoke({

                        "request": request,
                        "approved": approved,
                        "action": "",
                        "result": ""

                    })

                    # END LATENCY TIMER
                    end_time = time.perf_counter()

                    latency_ms = (
                        end_time - start_time
                    ) * 1000

                    request_latencies.append(
                        latency_ms
                    )

                    action = result["action"]
                    observation = result["result"]

                    # Determine request success
                    request_failed = is_tool_error(
                        observation
                    )

                    # Approval rejection is expected behavior
                    if (
                        action == "create_ticket"
                        and not approved
                        and "Approval required" in observation
                    ):

                        request_failed = False

                    if request_failed:

                        failed_requests += 1

                    else:

                        successful_requests += 1

                    root_span.update(
                        output={
                            "action": action,
                            "result": observation,
                            "success": not request_failed,
                            "latency_ms": latency_ms
                        }
                    )

                print("Action:", action)

                print("Observation:", observation)

                print(
                    f"Request Latency: {latency_ms:.2f} ms"
                )

                # ==================================
                # ROUTING VALIDATION
                # ==================================

                if request == "What is the leave policy?":

                    assert action == "search_kb", (
                        "Routing failed! Expected search_kb, "
                        f"but got {action}"
                    )

                    print("Routing Validation: PASSED")

                # ==================================
                # MEMORY UPDATE
                # ==================================

                memory_manager.add_conversation(
                    "assistant",
                    observation
                )

                # SAVE SUCCESSFUL TICKET INFORMATION
                if (
                    action == "get_ticket"
                    and not request_failed
                ):

                    match = re.search(
                        r"\d+",
                        request
                    )

                    if match:

                        memory_manager.save_important_fact(
                            f"agent_ticket_{match.group()}",
                            (
                                f"Ticket {match.group()} details: "
                                f"{observation}"
                            )
                        )

            # ==================================
            # LATENCY PERFORMANCE REPORT
            # ==================================

            sorted_latencies = sorted(
                request_latencies
            )

            total_requests = len(
                sorted_latencies
            )

            if total_requests > 0:

                average_latency = statistics.mean(
                    sorted_latencies
                )

                p95_index = math.ceil(
                    0.95 * total_requests
                ) - 1

                p95_latency = sorted_latencies[
                    p95_index
                ]

                print(
                    "\n========== HELPDESK LATENCY REPORT =========="
                )

                print(
                    "Total Requests:",
                    total_requests
                )

                print(
                    "Successful Requests:",
                    successful_requests
                )

                print(
                    "Failed Requests:",
                    failed_requests
                )

                print(
                    f"Average Latency: {average_latency:.2f} ms"
                )

                print(
                    f"P95 Latency: {p95_latency:.2f} ms"
                )

                print(
                    f"Minimum Latency: {min(sorted_latencies):.2f} ms"
                )

                print(
                    f"Maximum Latency: {max(sorted_latencies):.2f} ms"
                )

                print(
                    "=============================================="
                )

            # ==================================
            # CACHE PERFORMANCE REPORT
            # ==================================

            print(
                "\n========== CACHE PERFORMANCE =========="
            )

            print(
                "Cache Hits:",
                cache_stats["hits"]
            )

            print(
                "Cache Misses:",
                cache_stats["misses"]
            )

            print(
                "MCP Calls Saved:",
                cache_stats["mcp_calls_saved"]
            )

            total_queries = (
                cache_stats["hits"]
                + cache_stats["misses"]
            )

            if total_queries > 0:

                hit_rate = (
                    cache_stats["hits"]
                    / total_queries
                ) * 100

                print(
                    f"Cache Hit Rate: {hit_rate:.2f}%"
                )

            print(
                "======================================="
            )

            # ==================================
            # MEMORY REPORT
            # ==================================

            print(
                "\n--- Agent Short-Term Memory ---"
            )

            memory_manager.show_context()

            print(
                "\n--- Agent Long-Term Memory Recall ---"
            )

            memory_manager.recall_memory(
                "internet connection ticket"
            )

            # ==================================
            # FLUSH LANGFUSE TRACES
            # ==================================

            langfuse.flush()


# ==========================================
# APPLICATION ENTRY POINT
# ==========================================

if __name__ == "__main__":

    asyncio.run(main())
