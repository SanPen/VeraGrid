# SPDX-License-Identifier: MPL-2.0
"""Local bridge between an MCP client and the running VeraGrid session."""

from __future__ import annotations

import contextlib
import io
import json
import os
import secrets
import threading
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, TYPE_CHECKING

import numpy as np
import pandas as pd
from PySide6 import QtCore
import VeraGridEngine.api as vg

if TYPE_CHECKING:
    from VeraGrid.Gui.Main.VeraGridMain import VeraGridMainGUI


class PythonRequest:
    """One code execution and its response.

    :param source: Python source code.
    """

    __slots__ = ("source", "result")

    def __init__(self, source: str) -> None:
        self.source: str = source
        self.result: dict[str, Any] = dict()


class SessionPythonRunner(QtCore.QObject):
    """Execute scripts against the current application on the GUI thread.

    :param app: Active VeraGrid window.
    """

    request = QtCore.Signal(object)

    def __init__(self, app: VeraGridMainGUI) -> None:
        QtCore.QObject.__init__(self, app)
        self._app: VeraGridMainGUI = app
        self._namespace: dict[str, Any] = dict(app=app, np=np, pd=pd, vg=vg)
        self.request.connect(self.execute, QtCore.Qt.ConnectionType.BlockingQueuedConnection)

    @QtCore.Slot(object)
    def execute(self, request: PythonRequest) -> None:
        """Execute one script and capture its output.

        :param request: Source and response holder.
        :returns: Nothing.
        """
        output: io.StringIO = io.StringIO()
        error: str = ""
        # Refresh the circuit binding after the user opens a different project.
        self._namespace["circuit"] = self._app.circuit
        try:
            with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
                exec(compile(request.source, "<veragrid-mcp>", "exec"), self._namespace)
        except BaseException:
            error = traceback.format_exc()
        else:
            pass
        request.result = dict(output=output.getvalue(), error=error)


class BridgeHttpServer(ThreadingHTTPServer):
    """HTTP listener holding the execution bridge and its authentication token.

    :param runner: GUI-thread script executor.
    :param token: Secret for local requests.
    """

    def __init__(self, runner: SessionPythonRunner, token: str) -> None:
        self.runner: SessionPythonRunner = runner
        self.token: str = token
        self.execution_lock: threading.Lock = threading.Lock()
        ThreadingHTTPServer.__init__(self, ("127.0.0.1", 0), BridgeRequestHandler)


class BridgeRequestHandler(BaseHTTPRequestHandler):
    """Authenticated local HTTP endpoint for Python execution."""

    def do_GET(self) -> None:
        """Return the agent guide to authenticated local clients.

        :returns: Nothing.
        """
        server: BridgeHttpServer = self.server
        token: str = self.headers.get("Authorization", "")
        if self.path != "/instructions" or not secrets.compare_digest(token, "Bearer " + server.token):
            self.send_error(403)
        else:
            guide: str = (
                "You are connected to the user's live VeraGrid GUI session. "
                "Use the execute command to send Python on stdin; app, circuit, vg, np and pd are available. "
                "Variables persist between calls and circuit is refreshed when the project changes. "
                "Use print() to return values. Inspect the available source code and objects when needed.\n"
                "When running a study, prefer the existing GUI action so the simulation runs in the background "
                "and its results are registered and shown to the user. For example, app.run_power_flow() "
                "starts the GUI power flow and updates its results when finished. Do not wait for background "
                "studies in a loop on the GUI thread; check their status in a later call. If running a driver "
                "manually, register the completed driver with app.session.register_driver(driver) and call "
                "app.update_available_results() so its results can be seen. Verify the study succeeded.\n"
                "Execution has the user's permissions and runs on the GUI thread; avoid long blocking work. "
                "Respect the user's instructions before changing their project or files.\n"
            )
            encoded: bytes = json.dumps(dict(output=guide, error="")).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(encoded)))
            self.end_headers()
            self.wfile.write(encoded)

    def do_POST(self) -> None:
        """Receive and dispatch one authenticated Python request.

        :returns: Nothing.
        """
        server: BridgeHttpServer = self.server
        token: str = self.headers.get("Authorization", "")
        if self.path != "/execute" or not secrets.compare_digest(token, "Bearer " + server.token):
            self.send_error(403)
        else:
            try:
                length: int = int(self.headers.get("Content-Length", "0"))
                if length <= 0 or length > 1048576:
                    self.send_error(400)
                else:
                    payload: Any = json.loads(self.rfile.read(length))
                    source: Any = payload.get("code", None) if isinstance(payload, dict) else None
                    if isinstance(source, str):
                        request: PythonRequest = PythonRequest(source)
                        # One execution at a time avoids sharing the console state concurrently.
                        with server.execution_lock:
                            server.runner.request.emit(request)
                        encoded: bytes = json.dumps(request.result).encode("utf-8")
                        self.send_response(200)
                        self.send_header("Content-Type", "application/json")
                        self.send_header("Content-Length", str(len(encoded)))
                        self.end_headers()
                        self.wfile.write(encoded)
                    else:
                        self.send_error(400)
            except (ValueError, OSError):
                self.send_error(400)

    def log_message(self, format: str, *args: Any) -> None:
        """Suppress HTTP logs containing local request information.

        :param format: HTTP log template.
        :param args: Template arguments.
        :returns: Nothing.
        """
        pass


class LiveMcpBridge:
    """Own the local listener and the private session discovery file.

    :param app: Active VeraGrid window.
    """

    __slots__ = ("_runner", "_server", "_thread", "_session_file")

    def __init__(self, app: VeraGridMainGUI) -> None:
        self._runner: SessionPythonRunner = SessionPythonRunner(app)
        token: str = secrets.token_urlsafe(32)
        self._server: BridgeHttpServer = BridgeHttpServer(self._runner, token)
        self._thread: threading.Thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        directory: Path = Path.home() / ".VeraGrid" / "agent-sessions"
        directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        self._session_file: Path = directory / (str(os.getpid()) + "-" + secrets.token_hex(4) + ".json")
        descriptor: int = os.open(self._session_file, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, "w", encoding="utf-8") as file_pointer:
            json.dump(dict(port=self._server.server_port, token=token), file_pointer)
        self._thread.start()

    def stop(self) -> None:
        """Stop the listener and remove its session discovery file.

        :returns: Nothing.
        """
        if self._thread.is_alive():
            self._server.shutdown()
            self._server.server_close()
            self._session_file.unlink(missing_ok=True)
        else:
            pass

    def get_session_id(self) -> str:
        """Return the identifier for selecting this particular window.

        :returns: Local session identifier.
        """
        return self._session_file.stem
