# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from typing import Tuple

from PySide6 import QtCore, QtWidgets
from shiboken6 import isValid

from VeraGrid.Gui.Main.MainWindow import Ui_mainWindow
from VeraGrid.Gui.Main.VeraGridMain import VeraGridMainGUI
from VeraGrid.Gui.Scripting.scripting import ScriptingWindow
from VeraGrid.Gui.Server.server_window import ServerWindow
from VeraGrid.Gui.Settings.settings_window import SettingsWindow
from VeraGrid.Gui.Main.window_manager import WindowManager


def get_splitter_section_hint(splitter: QtWidgets.QSplitter, section_index: int) -> int:
    """
    Return the current size hint for one splitter section.

    :param splitter: Splitter to inspect.
    :param section_index: Section index inside the splitter.
    :returns: Preferred section size along the splitter orientation.
    """
    section_widget: QtWidgets.QWidget | None = splitter.widget(section_index)

    if section_widget is None:
        return 0
    else:
        section_widget.updateGeometry()

        if splitter.orientation() == QtCore.Qt.Orientation.Horizontal:
            return max(section_widget.minimumSizeHint().width(), section_widget.minimumWidth())
        else:
            return max(section_widget.minimumSizeHint().height(), section_widget.minimumHeight())


def refresh_translated_splitter_layouts(root_widget: QtWidgets.QWidget) -> None:
    """
    Refresh splitter sections after a language change.

    When translated labels become wider, Qt retranslates the text but can keep
    old splitter allocations until another layout pass happens. This helper
    nudges every splitter to re-evaluate its section sizes against the updated
    widget hints.

    :param root_widget: Top-level widget owning the splitters.
    :returns: None.
    """
    splitter: QtWidgets.QSplitter

    for splitter in root_widget.findChildren(QtWidgets.QSplitter):
        current_sizes: list[int] = splitter.sizes()
        desired_sizes: list[int] = list(current_sizes)
        section_index: int

        if len(current_sizes) == 0:
            pass
        else:
            for section_index in range(splitter.count()):
                section_hint: int = get_splitter_section_hint(splitter=splitter, section_index=section_index)

                if desired_sizes[section_index] < section_hint:
                    desired_sizes[section_index] = section_hint
                else:
                    pass

            splitter.setSizes(desired_sizes)


def build_main_window() -> Tuple[QtWidgets.QMainWindow, Ui_mainWindow]:
    """
    Build the generated main-window UI on a plain Qt main window.

    :return: Main window and configured generated UI object.
    """
    window: QtWidgets.QMainWindow = QtWidgets.QMainWindow()
    ui: Ui_mainWindow = Ui_mainWindow()
    ui.setupUi(window)
    return window, ui


def test_scripting_window_lifecycle(qt_app: QtWidgets.QApplication) -> None:
    """Focus, detach, reattach, and reuse the detachable Scripting tab.

    :param qt_app: Shared Qt application.
    :return: None.
    """
    gui: VeraGridMainGUI = VeraGridMainGUI()
    try:
        assert not hasattr(gui.ui, "actionScripting")
        assert not hasattr(gui.ui, "actionSettings")
        assert not hasattr(gui.ui, "actionShow_dynamic_models_editor")
        assert isinstance(gui.scripting_window, ScriptingWindow)
        assert gui.ui.mainTabWidget.indexOf(gui.scripting_window) == 3
        assert gui.scripting_window.font() == gui.font()

        console: QtWidgets.QWidget = gui.scripting_window.console
        editor: QtWidgets.QWidget = gui.scripting_window.code_editor
        model: QtCore.QObject = gui.scripting_window.python_fs_model
        gui.scripting_window.code_editor.setPlainText("preserved script")

        gui.show_scripting_window()
        qt_app.processEvents()
        assert gui.ui.mainTabWidget.currentWidget() is gui.scripting_window

        floating = gui.window_manager.detach_tab(gui.scripting_window)
        qt_app.processEvents()
        assert floating is not None
        assert floating.isVisible()
        assert gui.window_manager.is_tab_detached(gui.scripting_window)

        gui.show_scripting_window()
        qt_app.processEvents()
        assert floating.isVisible()
        assert gui.scripting_window.code_editor.toPlainText() == "preserved script"

        floating.close()
        qt_app.processEvents()
        assert not gui.window_manager.is_tab_detached(gui.scripting_window)
        assert gui.ui.mainTabWidget.indexOf(gui.scripting_window) == 3
        assert gui.scripting_window.code_editor.toPlainText() == "preserved script"
        assert isValid(console)
        assert isValid(editor)
        assert isValid(model)
    finally:
        gui.close()
        gui.deleteLater()


def test_refresh_translated_splitter_layouts_respects_updated_widget_hints(qt_app: object) -> None:
    """
    Check that the splitter refresh helper keeps sections large enough for updated hints.

    :param qt_app: Shared Qt application fixture.
    :return: Nothing.
    """
    del qt_app

    window: QtWidgets.QWidget = QtWidgets.QWidget()
    layout: QtWidgets.QVBoxLayout = QtWidgets.QVBoxLayout(window)
    splitter: QtWidgets.QSplitter = QtWidgets.QSplitter(QtCore.Qt.Orientation.Horizontal)
    left_label: QtWidgets.QLabel = QtWidgets.QLabel("Short")
    right_label: QtWidgets.QLabel = QtWidgets.QLabel("Right")
    sizes: list[int]

    splitter.addWidget(left_label)
    splitter.addWidget(right_label)
    layout.addWidget(splitter)
    window.resize(400, 100)
    window.show()
    QtWidgets.QApplication.processEvents()

    left_label.setMinimumWidth(220)
    refresh_translated_splitter_layouts(window)
    QtWidgets.QApplication.processEvents()
    sizes = splitter.sizes()

    assert sizes[0] >= 220

    window.close()
    window.deleteLater()


def test_settings_and_server_windows_preload_and_toggle(qt_app: QtWidgets.QApplication) -> None:
    """Verify Settings tab and ServerWindow initialize cleanly and ServerWindow toggles via toolbar action."""
    gui: VeraGridMainGUI = VeraGridMainGUI()
    try:
        gui.show()
        qt_app.processEvents()

        # Settings is registered at index 5 (not active on startup); ServerWindow is pre-loaded hidden.
        assert isinstance(gui.settings_window, SettingsWindow)
        assert isinstance(gui.server_window, ServerWindow)
        assert gui.ui.mainTabWidget.indexOf(gui.settings_window) == 5
        assert gui.ui.mainTabWidget.currentWidget() is gui.diagrams_tab
        assert not gui.settings_window.isVisible()
        assert not gui.server_window.isVisible()

        # Switching to the Settings tab makes it visible.
        gui.ui.mainTabWidget.setCurrentWidget(gui.settings_window)
        qt_app.processEvents()
        assert gui.ui.mainTabWidget.currentWidget() is gui.settings_window
        assert gui.settings_window.isVisible()

        # Switching items in the left tree updates the stacked widget, and every item has an icon.
        tree = gui.settings_window.ui.settingsTreeWidget
        ai_items = tree.findItems(gui.settings_window.tr("AI connection"), QtCore.Qt.MatchFlag.MatchExactly)
        assert len(ai_items) == 1
        tree.setCurrentItem(ai_items[0])
        assert gui.settings_window.ui.settingsStackedWidget.currentWidget() is gui.settings_window.ai_connection_widget

        def check_tree_icons(item: QtWidgets.QTreeWidgetItem) -> None:
            assert not item.icon(0).isNull(), item.text(0)
            for idx in range(item.childCount()):
                check_tree_icons(item.child(idx))

        for top_idx in range(tree.topLevelItemCount()):
            check_tree_icons(tree.topLevelItem(top_idx))

        opf_items = tree.findItems(gui.settings_window.tr("Optimal Power Flow"), QtCore.Qt.MatchFlag.MatchExactly)
        assert len(opf_items) == 1
        opf_item = opf_items[0]
        assert opf_item is not None and opf_item.childCount() == 3
        opf_nonlinear_item = opf_item.child(2)
        tree.setCurrentItem(opf_nonlinear_item)
        assert gui.settings_window.ui.settingsStackedWidget.currentWidget() is gui.settings_window.opf_nonlinear_widget

        # Switching back to Grid hides the Settings tab without destroying it.
        gui.ui.mainTabWidget.setCurrentWidget(gui.diagrams_tab)
        qt_app.processEvents()
        assert gui.ui.mainTabWidget.currentWidget() is gui.diagrams_tab
        assert not gui.settings_window.isVisible()
        assert gui.get_selected_power_flow_options() is not None

        # Detaching the Settings tab opens it in a floating window; closing reattaches it at index 5.
        floating_settings = gui.window_manager.detach_tab(gui.settings_window)
        qt_app.processEvents()
        assert floating_settings is not None
        assert floating_settings.isVisible()
        assert gui.window_manager.is_tab_detached(gui.settings_window)
        floating_settings.close()
        qt_app.processEvents()
        assert not gui.window_manager.is_tab_detached(gui.settings_window)
        assert gui.ui.mainTabWidget.indexOf(gui.settings_window) == 5

        # Toggling actionServer shows and hides ServerWindow.
        gui.ui.actionServer.trigger()
        qt_app.processEvents()
        assert gui.server_window.isVisible()
        assert gui.ui.actionServer.isChecked()
        gui.server_window.close()
        qt_app.processEvents()
        assert not gui.server_window.isVisible()
        assert not gui.ui.actionServer.isChecked()

        # Re-open ServerWindow and verify the main window still closes cleanly via WindowManager.close_all().
        gui.ui.actionServer.trigger()
        qt_app.processEvents()
        assert gui.close()
    finally:
        gui.close()
        gui.deleteLater()


def test_main_tabs_independent_and_detach_reattach(qt_app: QtWidgets.QApplication) -> None:
    """Verify all six main tabs register in order and detach/reattach cleanly."""
    gui: VeraGridMainGUI = VeraGridMainGUI()
    try:
        assert gui.diagrams_tab.main_gui is gui
        assert gui.database_tab.main_gui is gui
        assert gui.results_tab.main_gui is gui
        assert gui.ui.mainTabWidget.count() == 6
        assert gui.ui.mainTabWidget.indexOf(gui.diagrams_tab) == 0
        assert gui.ui.mainTabWidget.indexOf(gui.database_tab) == 1
        assert gui.ui.mainTabWidget.indexOf(gui.dynamic_editor_workspace) == 2
        assert gui.ui.mainTabWidget.indexOf(gui.scripting_window) == 3
        assert gui.ui.mainTabWidget.indexOf(gui.results_tab) == 4
        assert gui.ui.mainTabWidget.indexOf(gui.settings_window) == 5

        for expected_idx, tab_widget in (
                (1, gui.database_tab),
                (2, gui.dynamic_editor_workspace),
                (3, gui.scripting_window),
                (5, gui.settings_window),
        ):
            floating = gui.window_manager.detach_tab(tab_widget)
            qt_app.processEvents()
            assert floating is not None
            assert floating.isVisible()
            assert gui.window_manager.is_tab_detached(tab_widget)
            assert gui.ui.mainTabWidget.count() == 5

            floating.close()
            qt_app.processEvents()
            assert not gui.window_manager.is_tab_detached(tab_widget)
            assert gui.ui.mainTabWidget.count() == 6
            assert gui.ui.mainTabWidget.indexOf(tab_widget) == expected_idx
    finally:
        gui.close()
        gui.deleteLater()



