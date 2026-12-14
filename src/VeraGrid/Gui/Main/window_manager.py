# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations
from typing import Callable, Dict, List
from uuid import uuid4
from PySide6 import QtCore, QtGui
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QMainWindow, QDialog, QMenu, QTabBar, QTabWidget, QWidget
from VeraGrid.Gui.dialog_lifecycle import is_dialog_available, delete_qt_object_later


class DetachedTabWindow(QMainWindow):
    """
    Floating window hosting a detached main-tab widget until closed/reattached.
    """

    def __init__(self,
                 content_widget: QWidget,
                 title: str,
                 icon: QtGui.QIcon,
                 on_reattach: Callable[[QWidget], int],
                 parent: QWidget | None = None) -> None:
        """
        Initialize a floating window for a detached tab widget.

        :param content_widget: Tab widget to host.
        :param title: Window title.
        :param icon: Window icon.
        :param on_reattach: Callback invoked to reattach the widget on close.
        :param parent: Optional parent widget.
        :return: None.
        """
        QMainWindow.__init__(self, parent)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, False)
        self._content_widget: QWidget = content_widget
        self._on_reattach: Callable[[QWidget], int] = on_reattach
        self.setWindowTitle(title)
        self.setWindowIcon(icon)
        self.setCentralWidget(content_widget)
        content_widget.show()

    def closeEvent(self, event: QtGui.QCloseEvent) -> None:
        """
        Reattach the hosted widget back into the host tab widget when closed.

        :param event: Qt close event.
        :return: None.
        """
        self._on_reattach(self._content_widget)
        event.accept()


class WindowManager:
    """
    Manager for application secondary windows, dialogues, and detachable main tabs.
    """

    __slots__ = (
        "__parent",
        "__win",
        "__tab_widget",
        "__detached_tabs",
        "__preferred_tab_indices",
        "__tab_icons",
        "__tab_titles",
        "__weakref__",
    )

    def __init__(self, main_window: QMainWindow) -> None:
        """
        Constructor.

        :param main_window: Main window using this manager.
        """
        self.__parent: QMainWindow = main_window
        self.__win: Dict[str, QMainWindow | QDialog] = dict()
        self.__tab_widget: QTabWidget | None = None
        self.__detached_tabs: Dict[QWidget, DetachedTabWindow] = dict()
        self.__preferred_tab_indices: Dict[QWidget, int] = dict()
        self.__tab_icons: Dict[QWidget, QtGui.QIcon] = dict()
        self.__tab_titles: Dict[QWidget, str] = dict()

    def _handle_window_destroyed(self, destroyed_object: object = None) -> None:
        """
        Callback function on window deletion to remove its reference.

        :param destroyed_object: Qt destroyed object pointer.
        :return: None.
        """
        dead_keys: list[str] = list()
        key_name: str
        managed_window: QMainWindow | QDialog
        for key_name, managed_window in list(self.__win.items()):
            if managed_window is destroyed_object or not is_dialog_available(managed_window):
                dead_keys.append(key_name)
            else:
                pass

        dead_key: str
        for dead_key in dead_keys:
            self.__win.pop(dead_key, None)

    def get(self, key: str) -> QMainWindow | QDialog | None:
        """
        Try to obtain a window by its key.

        :param key: Key to refer to the window.
        :return: Window or None if not found.
        """
        win: QMainWindow | QDialog | None = self.__win.get(key, None)
        if win is not None and not is_dialog_available(win):
            self.__win.pop(key, None)
            return None
        else:
            return win

    def has(self, key: str) -> bool:
        """
        Check whether a valid window is currently registered under key.

        :param key: Key to refer to the window.
        :return: True if registered and valid, False otherwise.
        """
        return self.get(key=key) is not None

    def remove(self, key: str) -> None:
        """
        Remove a window reference from management.

        :param key: Key to refer to the window.
        :return: None.
        """
        self.__win.pop(key, None)

    def get_all_windows(self) -> list[QMainWindow | QDialog]:
        """
        Return all valid registered windows.

        :return: List of active windows.
        """
        active: list[QMainWindow | QDialog] = list()
        key: str
        win: QMainWindow | QDialog
        for key, win in list(self.__win.items()):
            if is_dialog_available(win):
                active.append(win)
            else:
                self.__win.pop(key, None)
        return active

    def close_all(self, exclude: QMainWindow | QDialog | None = None) -> bool:
        """
        Close all active managed windows.

        :param exclude: Window to leave open, if any.
        :return: True if all accepted close, False otherwise.
        """
        win: QMainWindow | QDialog
        for win in self.get_all_windows():
            if win is not exclude and is_dialog_available(win):
                if not win.close():
                    return False
                else:
                    pass
            else:
                pass
        return True

    def show(self,
             win: QMainWindow | QDialog,
             key: str | None = None,
             delete_on_close: bool = True,
             parent_to_main: bool = True) -> QMainWindow | QDialog:
        """
        Safely display a window.

        :param win: Window instance.
        :param key: Key to refer to the window.
        :param delete_on_close: Whether the window is deleted when closed.
        :param parent_to_main: Whether to attach the window's Qt parent to the main window.
        :return: Passed window if not registered, existing window if existing.
        """
        if key is None:
            key = f"{win.__class__.__name__}_{id(win)}_{uuid4().hex}"
        else:
            pass

        existing_window: QMainWindow | QDialog | None = self.get(key=key)
        if existing_window is not None and is_dialog_available(existing_window):
            if existing_window is not win:
                win.deleteLater()
            else:
                pass

            existing_window.show()
            existing_window.raise_()
            existing_window.activateWindow()
            return existing_window
        else:
            self.__win.pop(key, None)

        win.destroyed.connect(self._handle_window_destroyed)

        if parent_to_main and win.parent() is not self.__parent:
            win.setParent(self.__parent)
        else:
            pass

        win.setWindowFlags(win.windowFlags() | Qt.WindowType.Window)
        win.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, delete_on_close)

        self.__win[key] = win
        win.show()
        win.raise_()
        win.activateWindow()
        return win

    # ------------------------------------------------------------------
    # Detachable tab management
    # ------------------------------------------------------------------

    def bind_tab_widget(self, tab_widget: QTabWidget) -> None:
        """
        Bind a host QTabWidget so its tabs can be detached into floating windows.

        :param tab_widget: Host QTabWidget.
        :return: None.
        """
        self.__tab_widget = tab_widget
        tab_widget.setMovable(True)
        tab_bar: QTabBar = tab_widget.tabBar()
        tab_bar.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        tab_bar.customContextMenuRequested.connect(self._show_tab_context_menu)

    def register_tab(self,
                     widget: QWidget,
                     title: str,
                     icon: QtGui.QIcon) -> int:
        """
        Add a detachable tab widget to the bound QTabWidget.

        :param widget: Tab widget instance.
        :param title: Translated tab label.
        :param icon: Tab icon.
        :return: Inserted tab index, or -1 if no tab widget is bound.
        """
        if self.__tab_widget is None:
            return -1
        else:
            idx: int = self.__tab_widget.addTab(widget, icon, title)
            self.__preferred_tab_indices[widget] = idx
            self.__tab_icons[widget] = icon
            self.__tab_titles[widget] = title
            return idx

    def update_tab_title(self, widget: QWidget, title: str) -> None:
        """
        Update the title of a registered tab whether attached or detached.

        :param widget: Tab widget instance.
        :param title: Translated title text.
        :return: None.
        """
        self.__tab_titles[widget] = title
        if self.__tab_widget is not None:
            idx: int = self.__tab_widget.indexOf(widget)
            if idx >= 0:
                self.__tab_widget.setTabText(idx, title)
                return
            else:
                pass
        else:
            pass

        win: DetachedTabWindow | None = self.__detached_tabs.get(widget, None)
        if win is not None and is_dialog_available(win):
            win.setWindowTitle(title)
        else:
            pass

    def is_tab_detached(self, widget: QWidget) -> bool:
        """
        Return whether ``widget`` is currently detached into a floating window.

        :param widget: Tab widget instance.
        :return: True if detached.
        """
        return widget in self.__detached_tabs

    def get_detached_tab_windows(self) -> List[DetachedTabWindow]:
        """
        Return all currently open detached tab windows.

        :return: List of DetachedTabWindow instances.
        """
        return [w for w in self.__detached_tabs.values() if is_dialog_available(w)]

    def detach_tab(self, widget: QWidget) -> DetachedTabWindow | None:
        """
        Detach ``widget`` from the bound QTabWidget into a managed floating window.

        :param widget: Tab widget to detach.
        :return: Floating DetachedTabWindow or None if unavailable.
        """
        if widget in self.__detached_tabs:
            existing: DetachedTabWindow = self.__detached_tabs[widget]
            existing.show()
            existing.raise_()
            existing.activateWindow()
            return existing
        else:
            pass

        if self.__tab_widget is None:
            return None
        else:
            pass

        idx: int = self.__tab_widget.indexOf(widget)
        if idx < 0:
            return None
        else:
            pass

        self.__preferred_tab_indices[widget] = idx
        title: str = self.__tab_widget.tabText(idx)
        icon: QtGui.QIcon = self.__tab_widget.tabIcon(idx)
        self.__tab_titles[widget] = title
        self.__tab_icons[widget] = icon

        self.__tab_widget.removeTab(idx)
        floating: DetachedTabWindow = DetachedTabWindow(
            content_widget=widget,
            title=title,
            icon=icon,
            on_reattach=self.reattach_tab,
            parent=None,
        )
        floating.resize(self.__tab_widget.size())
        self.__detached_tabs[widget] = floating
        key: str = f"detached_tab_{id(widget)}"
        self.show(win=floating, key=key, delete_on_close=False, parent_to_main=False)
        return floating

    def reattach_tab(self, widget: QWidget) -> int:
        """
        Reattach a previously detached ``widget`` back into the bound QTabWidget.

        :param widget: Tab widget to reattach.
        :return: Tab index in the bound QTabWidget, or -1 if no tab widget is bound.
        """
        if self.__tab_widget is None:
            return -1
        else:
            pass

        existing_idx: int = self.__tab_widget.indexOf(widget)
        if existing_idx >= 0:
            return existing_idx
        else:
            pass

        floating: DetachedTabWindow | None = self.__detached_tabs.pop(widget, None)
        key: str = f"detached_tab_{id(widget)}"
        self.__win.pop(key, None)
        if floating is not None and is_dialog_available(floating):
            floating.takeCentralWidget()
            floating.hide()
            floating.deleteLater()
        else:
            pass

        title: str = self.__tab_titles.get(widget, widget.windowTitle())
        icon: QtGui.QIcon = self.__tab_icons.get(widget, QtGui.QIcon())
        preferred: int = self.__preferred_tab_indices.get(widget, self.__tab_widget.count())
        insert_at: int = min(max(0, preferred), self.__tab_widget.count())
        idx: int = self.__tab_widget.insertTab(insert_at, widget, icon, title)
        self.__tab_widget.setCurrentIndex(idx)
        return idx

    def _show_tab_context_menu(self, pos: QtCore.QPoint) -> None:
        """
        Show a context menu on the tab bar allowing the user to detach the clicked tab.

        :param pos: Click position in tab-bar coordinates.
        :return: None.
        """
        if self.__tab_widget is None:
            return
        else:
            pass

        tab_bar: QTabBar = self.__tab_widget.tabBar()
        idx: int = tab_bar.tabAt(pos)
        if idx < 0:
            return
        else:
            pass

        widget: QWidget | None = self.__tab_widget.widget(idx)
        if widget is None:
            return
        else:
            pass

        menu: QMenu = QMenu(tab_bar)
        detach_action: QtGui.QAction = menu.addAction(
            QtGui.QIcon(":/Icons/icons/detach_tab.png"),
            QtCore.QCoreApplication.translate("WindowManager", "Detach tab"),
        )
        chosen: QtGui.QAction | None = menu.exec(tab_bar.mapToGlobal(pos))
        if chosen is detach_action and is_dialog_available(widget) and is_dialog_available(tab_bar):
            self.detach_tab(widget)
        else:
            pass
        delete_qt_object_later(menu)
