# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from PySide6 import QtCore, QtGui, QtWidgets

from VeraGrid.Gui.Main.window_manager import WindowManager
from VeraGrid.Gui.dialog_lifecycle import is_qt_object_available, is_scene_item_available, delete_qt_object_later


class RefusingDialog(QtWidgets.QDialog):
    """Dialog that keeps its window open when shutdown is requested."""

    __slots__ = ()

    def closeEvent(self, event: QtGui.QCloseEvent) -> None:
        """Reject the close request.

        :param event: Qt close request.
        :return: None.
        """
        event.ignore()


def test_qt_lifecycle_helpers_handle_deleted_objects(qt_app: QtWidgets.QApplication) -> None:
    """Check shared validity and deferred-deletion behavior for Qt objects.

    :param qt_app: Shared Qt application.
    :return: None.
    """
    owner: QtWidgets.QWidget = QtWidgets.QWidget()
    scene: QtWidgets.QGraphicsScene = QtWidgets.QGraphicsScene(owner)
    item: QtWidgets.QGraphicsRectItem = scene.addRect(0, 0, 10, 10)
    assert not is_qt_object_available(None)
    assert is_scene_item_available(item, owner)
    scene.removeItem(item)
    assert is_qt_object_available(item)
    assert not is_scene_item_available(item, owner)
    scene.addItem(item)
    scene.clear()
    assert not is_qt_object_available(item)
    assert not is_scene_item_available(item, owner)
    delete_qt_object_later(owner)
    QtCore.QCoreApplication.sendPostedEvents(None, QtCore.QEvent.Type.DeferredDelete)
    assert not is_qt_object_available(owner)
    delete_qt_object_later(owner)


def test_window_manager_respects_refused_close(qt_app: QtWidgets.QApplication) -> None:
    """A managed window can prevent shutdown without closing an excluded window.

    :param qt_app: Shared Qt application.
    :return: None.
    """
    parent: QtWidgets.QMainWindow = QtWidgets.QMainWindow()
    manager: WindowManager = WindowManager(main_window=parent)
    refusing: RefusingDialog = RefusingDialog(parent)
    excluded: QtWidgets.QDialog = QtWidgets.QDialog(parent)
    later: QtWidgets.QDialog = QtWidgets.QDialog(parent)
    manager.show(refusing, key='refusing')
    manager.show(excluded, key='excluded', delete_on_close=False)
    manager.show(later, key='later', delete_on_close=False)
    assert not manager.close_all(exclude=excluded)
    assert refusing.isVisible()
    assert excluded.isVisible()
    assert later.isVisible()
    refusing.deleteLater()
    excluded.close()
    later.close()
    parent.close()


def test_window_manager_reuses_and_replaces_closed_keyed_windows(qt_app: QtWidgets.QApplication) -> None:
    """Keyed windows reopen consistently after close and deferred deletion.

    :param qt_app: Shared Qt application.
    :return: None.
    """
    parent_window: QtWidgets.QMainWindow = QtWidgets.QMainWindow()
    window_manager: WindowManager = WindowManager(main_window=parent_window)
    first_dialog: QtWidgets.QDialog = QtWidgets.QDialog(parent_window)

    registered_dialog: QtWidgets.QMainWindow | QtWidgets.QDialog = window_manager.show(
        win=first_dialog,
        key="sigma_analysis_dialogue",
    )
    assert registered_dialog is first_dialog

    redundant_dialog: QtWidgets.QDialog = QtWidgets.QDialog(parent_window)
    reused_dialog: QtWidgets.QMainWindow | QtWidgets.QDialog = window_manager.show(
        win=redundant_dialog,
        key="sigma_analysis_dialogue",
    )
    assert reused_dialog is first_dialog
    QtCore.QCoreApplication.sendPostedEvents(None, QtCore.QEvent.Type.DeferredDelete)

    first_dialog.close()
    QtCore.QCoreApplication.sendPostedEvents(None, QtCore.QEvent.Type.DeferredDelete)
    qt_app.processEvents()
    assert window_manager.get(key="sigma_analysis_dialogue") is None

    replacement_dialog: QtWidgets.QDialog = QtWidgets.QDialog(parent_window)
    replacement_window: QtWidgets.QMainWindow | QtWidgets.QDialog = window_manager.show(
        win=replacement_dialog,
        key="sigma_analysis_dialogue",
    )
    assert replacement_window is replacement_dialog

    replacement_dialog.close()
    QtCore.QCoreApplication.sendPostedEvents(None, QtCore.QEvent.Type.DeferredDelete)
    parent_window.close()


def test_window_manager_retains_persistent_dialogue(qt_app: QtWidgets.QApplication) -> None:
    """Persistent dialogues (e.g. AI dialogue) are retained when delete_on_close is False.

    :param qt_app: Shared Qt application.
    :return: None.
    """
    parent_window: QtWidgets.QMainWindow = QtWidgets.QMainWindow()
    window_manager: WindowManager = WindowManager(main_window=parent_window)
    persistent_dialog: QtWidgets.QDialog = QtWidgets.QDialog(parent_window)

    window_manager.show(
        win=persistent_dialog,
        key="AI_chat",
        delete_on_close=False,
    )
    assert window_manager.has(key="AI_chat")
    assert window_manager.get(key="AI_chat") is persistent_dialog

    # Simulating hide or close without WA_DeleteOnClose
    persistent_dialog.hide()
    assert window_manager.has(key="AI_chat")
    assert window_manager.get(key="AI_chat") is persistent_dialog

    # Re-showing the persistent dialogue reuses it
    shown: QtWidgets.QMainWindow | QtWidgets.QDialog = window_manager.show(
        win=persistent_dialog,
        key="AI_chat",
        delete_on_close=False,
    )
    assert shown is persistent_dialog
    assert len(window_manager.get_all_windows()) == 1

    persistent_dialog.deleteLater()
    QtCore.QCoreApplication.sendPostedEvents(None, QtCore.QEvent.Type.DeferredDelete)
    qt_app.processEvents()
    assert not window_manager.has(key="AI_chat")
    assert window_manager.get(key="AI_chat") is None
    parent_window.close()


def test_window_manager_bound_tabs_are_movable(qt_app: QtWidgets.QApplication) -> None:
    """
    Verify that binding a QTabWidget enables dragging/reordering pinned tabs.

    :param qt_app: Shared Qt application fixture.
    :return: None.
    """
    _unused: QtWidgets.QApplication = qt_app
    parent_window: QtWidgets.QMainWindow = QtWidgets.QMainWindow()
    tab_widget: QtWidgets.QTabWidget = QtWidgets.QTabWidget()
    window_manager: WindowManager = WindowManager(main_window=parent_window)
    window_manager.bind_tab_widget(tab_widget=tab_widget)
    assert tab_widget.isMovable()
    parent_window.close()


def test_detached_tab_window_is_not_owned_always_on_top(qt_app: QtWidgets.QApplication) -> None:
    """
    Verify that detached tab windows are independent top-level windows (not forced above main window).

    :param qt_app: Shared Qt application fixture.
    :return: None.
    """
    _unused: QtWidgets.QApplication = qt_app
    parent_window: QtWidgets.QMainWindow = QtWidgets.QMainWindow()
    tab_widget: QtWidgets.QTabWidget = QtWidgets.QTabWidget(parent_window)
    tab_content: QtWidgets.QWidget = QtWidgets.QWidget()
    window_manager: WindowManager = WindowManager(main_window=parent_window)
    window_manager.bind_tab_widget(tab_widget=tab_widget)
    window_manager.register_tab(widget=tab_content, title="Tab", icon=QtWidgets.QWidget().windowIcon())

    floating = window_manager.detach_tab(tab_content)
    assert floating is not None
    assert floating.parent() is None
    assert not bool(floating.windowFlags() & QtCore.Qt.WindowType.WindowStaysOnTopHint)
    assert window_manager.close_all()
    parent_window.close()


