"""Check that each plugin menu action launches its own entry point."""

from PySide6 import QtWidgets
from VeraGrid.Gui.Settings.configuration import ConfigurationMain
from VeraGrid.plugins import PluginFunction, PluginInfo


class PluginMenuHost:
    """Provide the GUI state needed by the real plugin menu methods."""

    def __init__(self) -> None:
        """Create two working plugins and a final plugin without an entry point.

        :return: None.
        """
        self.ui: PluginMenuHost = self
        self.main: PluginMenuHost = self
        self.menuplugins: QtWidgets.QMenu = QtWidgets.QMenu()
        self.plugins_info: PluginMenuHost = self
        self.plugin_windows_list: list[QtWidgets.QWidget] = list()
        self.plugins_investment_evaluation_method_dict: dict = dict()
        first: PluginInfo = PluginInfo("", "")
        first.name = "First"
        first.main_fcn.function_ptr = self.first_window
        first.main_fcn.call_gui = True
        second: PluginInfo = PluginInfo("", "")
        second.name = "Second"
        second.main_fcn.function_ptr = self.second_window
        second.main_fcn.call_gui = True
        missing: PluginInfo = PluginInfo("", "")
        missing.name = "Unavailable"
        self.plugins: dict[str, PluginInfo] = {"first": first, "second": second, "missing": missing}

    def read(self) -> None:
        """Keep the fixture's discovery order when the menu refreshes.

        :return: None.
        """
        pass

    def first_window(self, gui: "PluginMenuHost") -> QtWidgets.QWidget:
        """Create the first plugin window.

        :param gui: Plugin host passed by VeraGrid.
        :return: Window identifying the first plugin.
        """
        window: QtWidgets.QWidget = QtWidgets.QWidget()
        window.setWindowTitle("First")
        return window

    def second_window(self, gui: "PluginMenuHost") -> QtWidgets.QWidget:
        """Create the second plugin window.

        :param gui: Plugin host passed by VeraGrid.
        :return: Window identifying the second plugin.
        """
        window: QtWidgets.QWidget = QtWidgets.QWidget()
        window.setWindowTitle("Second")
        return window

    def add_plugins(self) -> None:
        """Populate the menu using VeraGrid's implementation.

        :return: None.
        """
        ConfigurationMain.add_plugins(self)

    def launch_plugin(self, fcn: PluginFunction) -> None:
        """Launch a plugin using VeraGrid's implementation.

        :param fcn: Selected plugin entry point.
        :return: None.
        """
        ConfigurationMain.launch_plugin(self, fcn)


def test_plugin_menu_actions_keep_their_entry_points() -> None:
    """Click both actions even when an unavailable plugin was discovered last.

    :return: None.
    """
    app: QtWidgets.QApplication = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    host: PluginMenuHost = PluginMenuHost()
    host.add_plugins()
    actions: list = host.menuplugins.actions()
    actions[1].trigger()
    actions[2].trigger()
    assert [window.windowTitle() for window in host.plugin_windows_list] == ["First", "Second"]
    for window in host.plugin_windows_list:
        window.close()
