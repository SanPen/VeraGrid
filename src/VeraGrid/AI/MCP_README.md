# Connect an AI agent to VeraGrid

In VeraGrid, open **Settings → AI connection**, select **Enable connection**, read the access prompt, and confirm. Select **Copy instructions**. Paste the copied instructions into your coding agent. No MCP server configuration is required in the agent: it can run the indicated local command and send Python code on stdin.

Each window has its own session identifier. The copied instructions first direct the agent to read the live service's guide, which explains how to execute code and make simulation results visible. Agent code runs in a persistent Python namespace with `app`, `circuit`, `vg`, `np`, and `pd`. Use `print(...)` to return results. Access ends when VeraGrid closes. To copy the instructions again, select **Copy instructions**.

The local bridge allows arbitrary Python with your user permissions, including changes to the open project and files. Only share the copied instructions with an agent you trust. Long-running code on the GUI thread makes the interface unresponsive until it returns.

For clients already configured to use MCP, the optional stdio server is `VeraGrid.AI.mcp_external_server`. Existing registrations using `VeraGridMcp.mcp_server` must be removed or updated because the separate package has been removed.
