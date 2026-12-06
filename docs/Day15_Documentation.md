# Day 15 Practical Documentation
## MCP, Memory and Multi-Agent Systems

### 1. Objective
The objective of this practical is to understand MCP, connect AI agents with external tools, implement memory, and build a multi-agent system.

### 2. MCP Server Implementation
Created an MCP server using the MCP Python SDK.

Implemented tools:
1. search_kb - Searches information from the knowledge base using RAG.
2. get_ticket - Retrieves helpdesk ticket details.
3. create_ticket - Creates a new ticket after checking approval.

Also created the helpdesk://tickets resource to expose ticket information.

### 3. MCP Client Implementation
Created an MCP client to connect to the helpdesk MCP server.

The client successfully:
- Connected to the MCP server.
- Listed the available tools.
- Searched the knowledge base.
- Retrieved ticket information.
- Checked ticket creation approval.

### 4. MCP Inspector
Used MCP Inspector to test the MCP server.

Verified:
- Available tools.
- Ticket resource.
- Read-token access.
- Write-token access.
- Approval requirement for ticket creation.

### 5. Memory Implementation

#### Short-Term Memory
Implemented conversation memory to retain recent messages.

The system keeps the last four messages and moves older messages into a running summary.

#### Long-Term Memory
Implemented persistent memory using ChromaDB.

Important facts are stored and retrieved using similarity search.

#### Memory Integration
Integrated memory with the MCP helpdesk agent to store conversation messages and recall ticket information.

### 6. Multi-Agent System
Implemented a supervisor using LangGraph.

The supervisor routes questions to two workers:

- Researcher Agent: Handles research and general questions.
- Math Agent: Handles mathematical calculations.

Tested with three questions:
1. Research the benefits of artificial intelligence.
2. Calculate 25 multiplied by 4.
3. Explain cloud computing.

The supervisor selected the expected worker for all three questions. The Math Agent returned 100 for the calculation.

Note: The Researcher Agent currently returns a demonstration response rather than performing live research.

### 7. Single-Agent and Multi-Agent Comparison
Created a comparison program to demonstrate the difference between a single-agent and multi-agent approach.

Single-agent approach:
- Simple architecture.
- Lower coordination overhead.

Multi-agent approach:
- Specialized workers.
- More coordination complexity.

The displayed latency is a local demonstration measurement, not a formal performance benchmark.

### 8. Automated Testing
Created automated tests for multi-agent routing and calculation.

Command used:

    py -m unittest discover -s tests -v

Result:
- Research question routing - Passed.
- Math question routing - Passed.
- Math calculation - Passed.

Total: 3 tests passed.

### 9. Security Measures
- Separate read and write authentication tokens.
- Input validation for MCP tools.
- Approval required before creating tickets.
- Separate permissions for read and write operations.
- Tokens configured through environment variables.

### 10. Conclusion
This practical helped demonstrate MCP server and client communication, conversation memory, long-term memory using ChromaDB, and supervisor-based multi-agent routing.

The implementation shows how AI agents can use external tools, retain useful information, and delegate tasks to specialized workers.
