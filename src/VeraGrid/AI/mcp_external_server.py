# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any
from urllib.error import URLError
from urllib.request import Request, urlopen

from VeraGrid.__version__ import __VeraGrid_VERSION__ as __VeraGridMcp_VERSION__
from VeraGridEngine.__version__ import __VeraGridEngine_VERSION__

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError




def veragrid_status() -> str:
    """
    Return a generic availability message for this MCP server.

    :returns: Server availability statement.
    """
    return "VeraGrid MCP server is connected."


def veragrid_stack_status() -> str:
    """
    Return the VeraGridEngine version available to this MCP server.

    :returns: Newline separated stack status text.
    """
    output_lines: list[str] = list()
    output_lines.append("VeraGridMcp: " + __VeraGridMcp_VERSION__)

    output_lines.append("VeraGridEngine: " + __VeraGridEngine_VERSION__)

    return "\n".join(output_lines)


def request_session(code: str, process_id: int = 0, session_id: str = "", instructions: bool = False) -> tuple[bool, str]:
    """Run Python in an open VeraGrid window's persistent session.

    The session provides app, circuit, vg, np and pd. Use print to return values.

    :param code: Python statements to execute with full application permissions.
    :param process_id: VeraGrid process ID, or zero when only one session exists.
    :param session_id: Exact session identifier when multiple windows are open.
    :param instructions: Retrieve the session guide instead of executing code.
    :returns: Success flag and captured output or error.
    """
    directory: Path = Path.home() / ".VeraGrid" / "agent-sessions"
    paths: list[Path] = list()
    for candidate in directory.glob("*.json"):
        try:
            candidate_pid: int = int(candidate.stem.split("-", 1)[0])
            os.kill(candidate_pid, 0)
            if (not process_id or process_id == candidate_pid) and (not session_id or session_id == candidate.stem):
                paths.append(candidate)
            else:
                pass
        except (ValueError, ProcessLookupError):
            pass
        except PermissionError:
            pass
    else:
        pass
    if len(paths) != 1:
        return False, "Choose one running VeraGrid session_id: " + ", ".join(path.stem for path in paths)
    else:
        pass
    try:
        session: dict[str, Any] = json.loads(paths[0].read_text(encoding="utf-8"))
        data: bytes = json.dumps(dict(code=code)).encode("utf-8")
        headers: dict[str, str] = dict()
        headers["Authorization"] = "Bearer " + session["token"]
        headers["Content-Type"] = "application/json"
        if instructions:
            request: Request = Request("http://127.0.0.1:" + str(session["port"]) + "/instructions", headers=headers)
        else:
            request = Request("http://127.0.0.1:" + str(session["port"]) + "/execute", data=data, headers=headers, method="POST")
        with urlopen(request, timeout=300) as response:
            result: dict[str, Any] = json.load(response)
        error: str = str(result.get("error", ""))
        return not bool(error), str(result.get("output", "")) + error
    except (OSError, ValueError, KeyError, URLError) as exc:
        return False, "Could not reach VeraGrid session: " + str(exc)


def execute_python(code: str, process_id: int = 0, session_id: str = "") -> tuple[bool, str]:
    """Execute Python against a live session.

    :param code: Python source.
    :param process_id: Optional process identifier.
    :param session_id: Optional session identifier.
    :returns: Success flag and output or error.
    """
    return request_session(code, process_id, session_id)


def run_python(code: str, process_id: int = 0, session_id: str = "") -> str:
    """Run Python through MCP against an open VeraGrid window.

    :param code: Python statements to execute with full application permissions.
    :param process_id: VeraGrid process ID, or zero when only one session exists.
    :param session_id: Exact session identifier when multiple windows are open.
    :returns: Captured output and any traceback.
    """
    success: bool
    output: str
    success, output = execute_python(code, process_id, session_id)
    if not success:
        raise ToolError(output)
    else:
        return output


def _register_tools(server: Any) -> None:
    """
    Register all MCP tools on the provided MCP server instance.

    :param server: MCP server object.
    :returns: Nothing.
    """
    _ = server.tool(name="veragrid_status", description="Report whether the VeraGrid MCP server is reachable.")(veragrid_status)
    _ = server.tool(
        name="veragrid_stack_status",
        description="Report the VeraGridMcp and VeraGridEngine versions available to this MCP server.",
    )(veragrid_stack_status)
    server.add_tool(run_python, name="run_python", description="Run Python in a live VeraGrid session. Full local code execution; use only with trusted clients.")


def build_server() -> MCPServer:
    """
    Build and configure the MCP server.

    :returns: Configured MCP server instance.
    """
    mcp_server: MCPServer = MCPServer(
        "VeraGridMcp",
        version=__VeraGridMcp_VERSION__,
        instructions=(
            "Use run_python to work with the live VeraGrid session. Prefer GUI study actions such as "
            "app.run_power_flow() so results are registered and displayed. For manually completed drivers, "
            "use app.session.register_driver(driver) and app.update_available_results(). "
            "Do not block the GUI thread while waiting for simulations."
        ),
    )
    _register_tools(server=mcp_server)
    return mcp_server


def run_server() -> int:
    """
    Run the MCP server on stdio.

    :returns: Exit code.
    """
    server: MCPServer = build_server()
    server.run(transport="stdio")
    return 0


if __name__ == "__main__":
    raise SystemExit(run_server())
