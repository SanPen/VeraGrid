# SPDX-License-Identifier: MPL-2.0
"""Exercise the MCP client against a live Qt session."""

import asyncio
import os
import sys
import threading

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from PySide6 import QtCore, QtWidgets

from VeraGrid.AI.live_mcp_bridge import LiveMcpBridge
from VeraGrid.Gui.Main.VeraGridMain import VeraGridMainGUI


class SessionWindow(QtWidgets.QWidget):
    """Minimal live window containing a circuit binding."""

    def __init__(self) -> None:
        QtWidgets.QWidget.__init__(self)
        self.circuit: str = "live grid"


async def exercise_client(session_id: str) -> None:
    """Execute scripts through the real stdio MCP transport.

    :param session_id: Identifier of the active window.
    :returns: Nothing.
    """
    parameters: StdioServerParameters = StdioServerParameters(
        command=sys.executable,
        args=["-m", "VeraGrid.AI.mcp_external_server"],
    )
    async with stdio_client(parameters) as (reader, writer):
        async with ClientSession(reader, writer) as session:
            initialization = await session.initialize()
            assert "app.session.register_driver(driver)" in initialization.instructions
            first = await session.call_tool("run_python", dict(code="x = 42\nprint(circuit)", process_id=os.getpid()))
            second = await session.call_tool("run_python", dict(code="print(x)", process_id=os.getpid()))
            failure = await session.call_tool("run_python", dict(code="raise ValueError('bad')", process_id=os.getpid()))
            assert first.content[0].text.strip() == "live grid"
            assert second.content[0].text.strip() == "42"
            assert "ValueError: bad" in failure.content[0].text

    # Agents can use the same session through a normal command without MCP configuration.
    process = await asyncio.create_subprocess_exec(
        sys.executable, "-m", "VeraGrid.AI.mcp_cli", "info", "--session", session_id,
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
    )
    output, error = await process.communicate()
    assert process.returncode == 0, error.decode()
    assert b"app.run_power_flow()" in output
    assert b"app.session.register_driver(driver)" in output

    process = await asyncio.create_subprocess_exec(
        sys.executable, "-m", "VeraGrid.AI.mcp_cli", "execute", "--session", session_id,
        stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
    )
    output, error = await process.communicate(b"print(x + 1)")
    assert process.returncode == 0, error.decode()
    assert output.decode().strip() == "43"

    process = await asyncio.create_subprocess_exec(
        sys.executable, "-m", "VeraGrid.AI.mcp_cli", "execute", "--session", session_id,
        stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
    )
    output, error = await process.communicate(b"raise ValueError('bad cli')")
    assert process.returncode != 0
    assert b"ValueError: bad cli" in error


class ClientWorker(threading.Thread):
    """Run the MCP client while Qt handles requests on its main thread.

    :param loop: Qt event loop to stop on completion.
    """

    def __init__(self, loop: QtCore.QEventLoop, session_id: str) -> None:
        threading.Thread.__init__(self, daemon=True)
        self.loop: QtCore.QEventLoop = loop
        self.session_id: str = session_id
        self.error: BaseException | None = None

    def run(self) -> None:
        """Exercise the client and notify the Qt event loop.

        :returns: Nothing.
        """
        try:
            asyncio.run(exercise_client(self.session_id))
        except BaseException as error:
            self.error = error
        else:
            pass
        QtCore.QMetaObject.invokeMethod(self.loop, "quit", QtCore.Qt.ConnectionType.QueuedConnection)


def test_live_mcp_python_session() -> None:
    """Verify live state, persistence, error reporting, and server cleanup.

    :returns: Nothing.
    """
    app: QtWidgets.QApplication = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    window: SessionWindow = SessionWindow()
    bridge: LiveMcpBridge = LiveMcpBridge(window)
    loop: QtCore.QEventLoop = QtCore.QEventLoop()
    timer: QtCore.QTimer = QtCore.QTimer()
    timer.setSingleShot(True)
    timer.timeout.connect(loop.quit)
    worker: ClientWorker = ClientWorker(loop, bridge.get_session_id())
    worker.start()
    timer.start(120000)
    loop.exec()
    timer.stop()
    worker.join(timeout=2)
    bridge.stop()
    assert not worker.is_alive()
    assert worker.error is None, str(worker.error)


def accept_connection_dialog() -> None:
    """Accept the connection consent dialog.

    :returns: Nothing.
    """
    dialog: QtWidgets.QWidget | None = QtWidgets.QApplication.activeModalWidget()
    if isinstance(dialog, QtWidgets.QMessageBox):
        dialog.button(QtWidgets.QMessageBox.StandardButton.Yes).click()
    else:
        pass


def test_gui_enables_agent_only_after_consent() -> None:
    """Enable access through the GUI and verify copied session instructions.

    :returns: Nothing.
    """
    app: QtWidgets.QApplication = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    window: VeraGridMainGUI = VeraGridMainGUI()
    try:
        assert window.live_mcp_bridge is None
        QtCore.QTimer.singleShot(100, accept_connection_dialog)
        window.connect_ai_agent()
        assert window.live_mcp_bridge is not None
        window.settings_window.ai_connection_ui.copy_button.click()
        assert window.live_mcp_bridge.get_session_id() in app.clipboard().text()
        assert "VeraGrid.AI.mcp_cli execute" in app.clipboard().text()
        window.settings_window.ai_connection_ui.disconnect_button.click()
        assert window.live_mcp_bridge is None
        QtCore.QTimer.singleShot(100, accept_connection_dialog)
        window.connect_ai_agent()
        assert window.live_mcp_bridge is not None
    finally:
        window.close()
        window.deleteLater()
