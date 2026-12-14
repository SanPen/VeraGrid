# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

from __future__ import annotations

from typing import TypeVar

import shiboken6
from PySide6 import QtCore, QtWidgets

_WidgetT = TypeVar("_WidgetT", bound=QtWidgets.QWidget)


def is_qt_object_available(obj: QtCore.QObject | QtWidgets.QGraphicsItem | None) -> bool:
    """Check whether a Qt object still has a live native instance.

    :param obj: Qt object or graphics item to inspect.
    :return: Whether the object exists and its native instance is alive.
    """
    if obj is None:
        return False
    else:
        return shiboken6.isValid(obj)


def is_scene_item_available(item: QtWidgets.QGraphicsItem | None, owner: QtWidgets.QWidget | None) -> bool:
    """Check that a graphics item and its owner are alive and scene-attached.

    :param item: Graphics item that may have been destroyed by its scene.
    :param owner: Widget owning the scene.
    :return: Whether the item and owner can still be used.
    """
    if item is not None and is_qt_object_available(item) and is_dialog_available(owner):
        return item.scene() is not None
    else:
        return False


def delete_qt_object_later(obj: QtCore.QObject | None) -> None:
    """Schedule a live Qt object for deletion at the next event-loop turn.

    :param obj: Object to delete, if still available.
    :return: None.
    """
    if obj is not None and is_qt_object_available(obj):
        obj.deleteLater()
    else:
        pass


def is_dialog_available(dialog: QtWidgets.QWidget | None) -> bool:
    """
    Return whether a stored Qt widget pointer still wraps a live C++ widget.

    :param dialog: Stored Qt widget pointer.
    :return: ``True`` when the pointer can be reused.
    """
    return is_qt_object_available(dialog)


def delete_dialog_safely(dialog: QtWidgets.QWidget | None) -> None:
    """
    Schedule one Qt widget for deferred deletion if it is still valid.

    :param dialog: Qt widget to delete.
    :return: None.
    """
    if isinstance(dialog, QtWidgets.QWidget) and is_dialog_available(dialog):
        delete_child_widgets_safely(widget=dialog)
        try:
            delete_qt_object_later(dialog)
        except Exception:
            pass


def delete_child_widgets_safely(widget: QtWidgets.QWidget) -> None:
    """
    Schedule floating or window children for closure before parent deletion.
    Embedded child widgets are safely destroyed by Qt's C++ parent ownership.

    :param widget: Parent widget whose owned children must be released.
    :return: None.
    """
    if isinstance(widget, QtWidgets.QWidget) and is_dialog_available(widget):
        children: list[QtWidgets.QWidget] = widget.findChildren(QtWidgets.QWidget)
        child: QtWidgets.QWidget
        for child in children:
            if is_dialog_available(child) and child.isWindow():
                try:
                    child.close()
                except Exception:
                    pass


def delete_dialogs_safely(dialogs: list[_WidgetT]) -> None:
    """
    Schedule all retained dialogs for deferred deletion and release the list.

    :param dialogs: Owner list containing dialogs to close.
    :return: None.
    """
    retained_dialogs: list[_WidgetT] = list(dialogs)
    for dialog in retained_dialogs:
        delete_dialog_safely(dialog=dialog)
    dialogs.clear()


def exec_dialog_safely(dialog: QtWidgets.QDialog) -> int:
    """
    Execute one modal dialog and always schedule it for deletion afterwards.

    :param dialog: Modal dialog to execute.
    :return: Qt dialog result code.
    """
    try:
        result: int = int(dialog.exec())
    finally:
        # Keep the wrapper valid until the caller has consumed fields populated
        # by the dialog. Qt will perform the deferred deletion on the GUI loop.
        if isinstance(dialog, QtWidgets.QWidget) and is_dialog_available(dialog):
            delete_child_widgets_safely(widget=dialog)
            try:
                delete_qt_object_later(dialog)
            except Exception:
                pass

    return result
