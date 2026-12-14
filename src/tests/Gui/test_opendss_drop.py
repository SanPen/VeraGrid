# SPDX-License-Identifier: MPL-2.0
"""Exercise the OpenDSS main-window drop workflow."""

from pathlib import Path
from unittest.mock import Mock

from VeraGrid.Gui.Main.VeraGridMain import VeraGridMainGUI
from VeraGridEngine.Devices.multi_circuit import MultiCircuit


class DropTarget:
    """Minimal main-window state needed to exercise a file drop."""

    __slots__ = ('accepted_extensions', 'circuit', 'opened', 'warning')

    def __init__(self) -> None:
        """Create an empty project and capture open requests."""
        self.accepted_extensions: list[str] = ['.dss']
        self.circuit: MultiCircuit = MultiCircuit()
        self.opened: list[str] = list()
        self.warning: str = ''

    def check_extension(self, path: str) -> bool:
        """Use the production extension matching logic.

        :param path: Dropped path.
        :return: Whether the extension is accepted.
        """
        return VeraGridMainGUI.check_extension(self, path)

    def open_file_now(self, filenames: list[str]) -> bool:
        """Record the request that would start the file-opening thread.

        :param filenames: Files to open.
        :return: Whether the open was started.
        """
        self.opened = filenames
        return True

    def tr(self, text: str) -> str:
        """Return untranslated test text.

        :param text: Source text.
        :return: Source text.
        """
        return text

    def show_warning_toast(self, text: str) -> None:
        """Capture the multi-file warning.

        :param text: Warning text.
        """
        self.warning = text


def test_drop_one_dss_and_reject_multiple(tmp_path: Path) -> None:
    """Drop one entry file and reject an ambiguous multi-file DSS selection.

    :param tmp_path: Temporary directory.
    """
    master: Path = tmp_path / 'Master.DSS'
    component: Path = tmp_path / 'Lines.dss'
    first: Mock = Mock()
    first.toLocalFile.return_value = str(master)
    second: Mock = Mock()
    second.toLocalFile.return_value = str(component)
    mime: Mock = Mock()
    mime.hasUrls.return_value = True
    mime.urls.return_value = [first]
    event: Mock = Mock()
    event.mimeData.return_value = mime
    target: DropTarget = DropTarget()
    VeraGridMainGUI.dropEvent(target, event)
    assert target.opened == [str(master)]
    target.opened = list()
    mime.urls.return_value = [first, second]
    VeraGridMainGUI.dropEvent(target, event)
    assert not target.opened
    assert 'one OpenDSS master' in target.warning
