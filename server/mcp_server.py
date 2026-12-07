
import rag
import os
import sys
import json
from pathlib import Path
from contextlib import redirect_stdout

from mcp.server.fastmcp import FastMCP


# --------------------------------
# Project Configuration
# --------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


# --------------------------------
# Load Environment Variables
# --------------------------------

env_file = PROJECT_ROOT / ".env"

if env_file.exists():

    for line in env_file.read_text(encoding="utf-8").splitlines():

        line = line.strip()

        if line and not line.startswith("#") and "=" in line:

            key, value = line.split("=", 1)

            os.environ[key.strip()] = value.strip()

else:
    print(
        "WARNING: .env file not found.",
        file=sys.stderr
    )


# --------------------------------
# Validate Authentication Tokens
# --------------------------------

READ_TOKEN = os.getenv("MCP_READ_TOKEN")
WRITE_TOKEN = os.getenv("MCP_WRITE_TOKEN")

if not READ_TOKEN:
    print("WARNING: MCP_READ_TOKEN is missing.", file=sys.stderr)

if not WRITE_TOKEN:
    print("WARNING: MCP_WRITE_TOKEN is missing.", file=sys.stderr)


# --------------------------------
# Initialize RAG
# --------------------------------


with redirect_stdout(sys.stderr):
    rag.ingest()


# --------------------------------
# Initialize MCP Server
# --------------------------------

mcp = FastMCP("IT Helpdesk MCP Server")


# --------------------------------
# Demo Ticket Storage
# --------------------------------

tickets = {
    "101": {
        "ticket_id": "101",
        "issue": "Internet not working",
        "status": "Open"
    }
}

next_ticket_id = 102


# --------------------------------
# Authentication
# --------------------------------

def authenticate(auth_token: str, permission: str) -> bool:

    if permission == "read":
        expected_token = READ_TOKEN

    elif permission == "write":
        expected_token = WRITE_TOKEN

    else:
        return False

    received_token = (
        auth_token.strip()
        if isinstance(auth_token, str)
        else ""
    )

    is_authenticated = (
        bool(expected_token)
        and bool(received_token)
        and expected_token.strip() == received_token
    )

    print(
        f"DEBUG: permission={permission}, "
        f"expected_set={bool(expected_token)}, "
        f"received_set={bool(received_token)}, "
        f"authenticated={is_authenticated}",
        file=sys.stderr
    )

    return is_authenticated


# --------------------------------
# MCP Resource
# --------------------------------

@mcp.resource("helpdesk://tickets")
def get_all_tickets() -> str:
    """Return all helpdesk tickets."""

    return json.dumps(
        list(tickets.values()),
        indent=2
    )


# --------------------------------
# Tool 1: Search Knowledge Base
# --------------------------------

@mcp.tool()
def search_kb(query: str, auth_token: str) -> str:
    """Search the IT knowledge base using RAG."""

    if not authenticate(auth_token, "read"):
        return "Unauthorized: Read access denied."

    if not query or len(query.strip()) < 3 or len(query) > 500:
        return "Invalid query. Enter 3 to 500 characters."

    try:
        return str(rag.answer(query.strip()))

    except Exception as error:
        print(
            f"Knowledge base error: {error}",
            file=sys.stderr
        )

        return f"Knowledge base search failed: {error}"


# --------------------------------
# Tool 2: Get Ticket
# --------------------------------

@mcp.tool()
def get_ticket(ticket_id: str, auth_token: str) -> dict:
    """Read an existing helpdesk ticket."""

    if not authenticate(auth_token, "read"):
        return {"error": "Unauthorized: Read access denied."}

    if not ticket_id or not ticket_id.isdigit():
        return {"error": "Invalid ticket ID."}

    return tickets.get(
        ticket_id,
        {"error": "Ticket not found."}
    )


# --------------------------------
# Tool 3: Create Ticket
# --------------------------------

@mcp.tool()
def create_ticket(
    issue: str,
    approved: bool,
    auth_token: str
) -> dict:
    """Create a ticket only after explicit approval."""

    global next_ticket_id

    if not authenticate(auth_token, "write"):
        return {"error": "Unauthorized: Write access denied."}

    if not issue or len(issue.strip()) < 5 or len(issue) > 500:
        return {
            "error": "Issue must contain 5 to 500 characters."
        }

    if not approved:
        return {
            "error": "Approval required. Action was not performed."
        }

    ticket_id = str(next_ticket_id)
    next_ticket_id += 1

    ticket = {
        "ticket_id": ticket_id,
        "issue": issue.strip(),
        "status": "Open"
    }

    tickets[ticket_id] = ticket

    return ticket


# --------------------------------
# Run MCP Server
# --------------------------------

if __name__ == "__main__":

    print(
        "IT Helpdesk MCP Server starting...",
        file=sys.stderr
    )

    mcp.run(transport="stdio")
