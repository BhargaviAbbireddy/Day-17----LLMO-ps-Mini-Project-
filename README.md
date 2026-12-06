# Day 15 - MCP, Memory and Multi-Agent Systems

## 1. Project Overview
This project demonstrates Model Context Protocol (MCP), conversation memory, long-term memory, and multi-agent systems using Python and LangGraph.

## 2. Technologies Used
- Python
- MCP Python SDK
- LangGraph
- ChromaDB
- Retrieval Augmented Generation (RAG)
- MCP Inspector

## 3. Project Modules

### MCP Server
Created an MCP server with three tools:
- search_kb - Searches the helpdesk knowledge base.
- get_ticket - Retrieves ticket information.
- create_ticket - Creates a ticket after approval.

A resource named helpdesk://tickets is also provided.

### MCP Client
The MCP client connects to the server, lists available tools, and calls them.

### Helpdesk Agent
A LangGraph-based helpdesk agent uses MCP tools to answer questions, retrieve tickets, and create tickets with approval.

### Memory Management
- Short-term memory stores recent conversation messages.
- Conversation compaction moves older messages into a running summary.
- Long-term memory stores important facts in ChromaDB.
- Similarity search retrieves previously stored information.

### Multi-Agent System
A supervisor routes questions to specialized workers:
- Researcher Agent handles research and general questions.
- Math Agent handles mathematical calculations.

### Single-Agent vs Multi-Agent
The comparison module demonstrates the difference in architecture and coordination complexity.

## 4. Security Features
- Separate read and write authentication tokens.
- Input validation.
- Approval required for ticket creation.
- Read and write permissions are separated.
- Environment variables are used for token configuration.

## 5. Testing
Automated tests are available in the tests folder.

Run tests using:

    py -m unittest discover -s tests -v

The multi-agent tests verify research routing, math routing, and calculation results.

## 6. How to Run

Run the MCP client:

    py .\client\mcp_client.py

Run the integrated helpdesk agent:

    py .\client\mcp_helpdesk_agent.py

Run the multi-agent supervisor:

    py .\multi_agent\supervisor.py

Run the single-agent and multi-agent comparison:

    py .\multi_agent\comparison.py

## 7. Conclusion
This project demonstrates how MCP connects AI applications with external tools, how memory helps retain useful conversation information, and how multiple specialized agents can work together through supervisor routing.
