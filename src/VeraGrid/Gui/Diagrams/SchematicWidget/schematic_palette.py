# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

import math
from typing import List, Union, TYPE_CHECKING

from PySide6.QtCore import Qt, QSize, QRect, QModelIndex, QSortFilterProxyModel, QCoreApplication
from PySide6.QtGui import QFont, QIcon, QPainter, QResizeEvent, QStandardItem, QStandardItemModel, QTextOption
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFrame,
    QLineEdit,
    QListView,
    QScrollArea,
    QSizePolicy,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

if TYPE_CHECKING:
    from VeraGrid.Gui.Diagrams.SchematicWidget.schematic_widget import SchematicLibraryModel


class _PaletteItemDelegate(QStyledItemDelegate):
    """
    Custom delegate that draws a centered small icon above multiline wrapped text.
    """

    def __init__(self, tile_w: int, tile_h: int, icon_px: int, parent: Union[QWidget, None] = None) -> None:
        """
        Initialize the palette item delegate.

        :param tile_w: Tile width in pixels.
        :param tile_h: Tile height in pixels.
        :param icon_px: Icon size in pixels.
        :param parent: Optional parent widget.
        :return: None.
        """
        super().__init__(parent)
        self._tile_w: int = tile_w
        self._tile_h: int = tile_h
        self._icon_px: int = icon_px

    def sizeHint(self, option: QStyleOptionViewItem, index: QModelIndex) -> QSize:
        """
        Return the uniform tile size so every item gets full width for multiline text.

        :param option: Style option.
        :param index: Model index.
        :return: Fixed tile QSize.
        """
        return QSize(self._tile_w, self._tile_h)

    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index: QModelIndex) -> None:
        """
        Render selection/hover background, centered icon, and multiline wrapped label.

        :param painter: Active QPainter.
        :param option: Style option.
        :param index: Model index.
        :return: None.
        """
        painter.save()

        opt: QStyleOptionViewItem = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)

        if opt.state & QStyle.StateFlag.State_Selected:
            painter.fillRect(opt.rect, opt.palette.highlight())
        elif opt.state & QStyle.StateFlag.State_MouseOver:
            painter.fillRect(opt.rect, opt.palette.midlight())
        else:
            pass

        icon_x: int = opt.rect.x() + (opt.rect.width() - self._icon_px) // 2
        icon_y: int = opt.rect.y() + 2
        icon_rect: QRect = QRect(icon_x, icon_y, self._icon_px, self._icon_px)
        icon: QIcon = opt.icon
        if not icon.isNull():
            icon.paint(painter, icon_rect, Qt.AlignmentFlag.AlignCenter)
        else:
            pass

        text_rect: QRect = QRect(
            opt.rect.x() + 1,
            icon_y + self._icon_px + 1,
            opt.rect.width() - 2,
            max(10, opt.rect.height() - (self._icon_px + 4)),
        )
        if opt.state & QStyle.StateFlag.State_Selected:
            painter.setPen(opt.palette.highlightedText().color())
        else:
            painter.setPen(opt.palette.text().color())

        painter.setFont(opt.font)
        text_option: QTextOption = QTextOption(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
        text_option.setWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
        painter.drawText(text_rect, opt.text, text_option)

        painter.restore()


class _PaletteIconListView(QListView):
    """
    Wrapping icon-grid list view for one schematic palette category.
    """

    def __init__(self, parent: Union[QWidget, None] = None) -> None:
        """
        Initialize the icon-grid list view with drag-only behaviour.

        :param parent: Optional parent widget.
        :return: None.
        """
        super().__init__(parent)
        self._grid_w: int = 66
        self._grid_h: int = 46
        self._icon_px: int = 16

        self.setViewMode(QListView.ViewMode.IconMode)
        self.setFlow(QListView.Flow.LeftToRight)
        self.setWrapping(True)
        self.setResizeMode(QListView.ResizeMode.Adjust)
        self.setMovement(QListView.Movement.Static)
        self.setDragEnabled(True)
        self.setDragDropMode(QAbstractItemView.DragDropMode.DragOnly)
        self.setDefaultDropAction(Qt.DropAction.CopyAction)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setIconSize(QSize(self._icon_px, self._icon_px))
        self.setGridSize(QSize(self._grid_w, self._grid_h))
        self.setSpacing(2)
        self.setWordWrap(True)
        self.setTextElideMode(Qt.TextElideMode.ElideNone)
        self.setItemDelegate(_PaletteItemDelegate(tile_w=self._grid_w, tile_h=self._grid_h, icon_px=self._icon_px, parent=self))
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setStyleSheet("QListView { background: transparent; }")

        compact_font: QFont = self.font()
        point_size: float = compact_font.pointSizeF()
        if point_size > 0.0:
            compact_font.setPointSizeF(max(6.5, point_size - 3.0))
        else:
            compact_font.setPixelSize(9)
        self.setFont(compact_font)

    def sync_height(self) -> None:
        """
        Recompute fixed height so all visible items fit without an inner scrollbar.

        :return: None.
        """
        mdl = self.model()
        if mdl is None:
            self.setFixedHeight(0)
            return
        else:
            pass

        item_count: int = mdl.rowCount(self.rootIndex())
        if item_count <= 0:
            self.setFixedHeight(0)
            return
        else:
            pass

        available_width: int = max(self.viewport().width(), self.width(), self._grid_w)
        columns: int = max(1, available_width // self._grid_w)
        rows: int = math.ceil(float(item_count) / float(columns))
        self.setFixedHeight(rows * self._grid_h + 2)

    def resizeEvent(self, event: QResizeEvent) -> None:
        """
        Reflow grid height when the palette width changes.

        :param event: Qt resize event.
        :return: None.
        """
        super().resizeEvent(event)
        self.sync_height()


class PaletteCategorySection(QWidget):
    """
    Collapsible category header and wrapping icon grid for a schematic library category.
    """

    def __init__(self,
                 library_model: QStandardItemModel,
                 category_row: int,
                 parent: Union[QWidget, None] = None) -> None:
        """
        Build a collapsible section bound to one category row of ``library_model``.

        :param library_model: Source library model.
        :param category_row: Top-level category row index in ``library_model``.
        :param parent: Optional parent widget.
        :return: None.
        """
        super().__init__(parent)
        self._library_model: QStandardItemModel = library_model
        self._category_row: int = category_row
        self._user_expanded: bool = True

        self._proxy_model: QSortFilterProxyModel = QSortFilterProxyModel(self)
        self._proxy_model.setSourceModel(library_model)
        self._proxy_model.setRecursiveFilteringEnabled(True)
        self._proxy_model.setFilterCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)

        self._layout: QVBoxLayout = QVBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 2)
        self._layout.setSpacing(2)

        self._header_button: QToolButton = QToolButton(self)
        self._header_button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self._header_button.setArrowType(Qt.ArrowType.DownArrow)
        self._header_button.setCheckable(True)
        self._header_button.setChecked(True)
        self._header_button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._header_button.setStyleSheet(
            "QToolButton {"
            "  border: none;"
            "  border-bottom: 1px solid palette(mid);"
            "  padding: 4px 6px;"
            "  font-weight: 600;"
            "  text-align: left;"
            "}"
            "QToolButton:hover {"
            "  background-color: palette(midlight);"
            "}"
        )
        self._header_button.toggled.connect(self._on_header_toggled)
        self._layout.addWidget(self._header_button)

        self._icon_view: _PaletteIconListView = _PaletteIconListView(self)
        self._icon_view.setModel(self._proxy_model)
        self._layout.addWidget(self._icon_view)

        self.refresh_from_model()

    def _on_header_toggled(self, checked: bool) -> None:
        """
        Expand or collapse the icon grid when the user clicks the section header.

        :param checked: Expanded state.
        :return: None.
        """
        self._user_expanded = checked
        self._apply_expanded_state(expanded=checked)

    def _apply_expanded_state(self, expanded: bool) -> None:
        """
        Apply visual expanded/collapsed state to the header arrow and icon view.

        :param expanded: Whether the icon grid should be visible.
        :return: None.
        """
        if expanded:
            self._header_button.setArrowType(Qt.ArrowType.DownArrow)
            self._icon_view.setVisible(True)
            self._icon_view.sync_height()
        else:
            self._header_button.setArrowType(Qt.ArrowType.RightArrow)
            self._icon_view.setVisible(False)

    def refresh_from_model(self) -> None:
        """
        Sync the header title and root index from the underlying library model.

        :return: None.
        """
        source_cat_index: QModelIndex = self._library_model.index(self._category_row, 0)
        cat_item: Union[QStandardItem, None] = self._library_model.item(self._category_row, 0)
        if cat_item is not None:
            self._header_button.setText(cat_item.text())
        else:
            pass

        proxy_cat_index: QModelIndex = self._proxy_model.mapFromSource(source_cat_index)
        if proxy_cat_index.isValid():
            self._icon_view.setRootIndex(proxy_cat_index)
            self._icon_view.sync_height()
        else:
            pass

    def apply_filter(self, filter_text: str) -> None:
        """
        Filter items in this category and hide the section when no items match.

        :param filter_text: Case-insensitive search query.
        :return: None.
        """
        self._proxy_model.setFilterFixedString(filter_text)
        source_cat_index: QModelIndex = self._library_model.index(self._category_row, 0)
        proxy_cat_index: QModelIndex = self._proxy_model.mapFromSource(source_cat_index)

        if not proxy_cat_index.isValid():
            self.setVisible(False)
            return
        else:
            pass

        self._icon_view.setRootIndex(proxy_cat_index)
        match_count: int = self._proxy_model.rowCount(proxy_cat_index)

        if match_count <= 0:
            self.setVisible(False)
        else:
            self.setVisible(True)
            if filter_text.strip() != "":
                self._apply_expanded_state(expanded=True)
            else:
                self._header_button.blockSignals(True)
                self._header_button.setChecked(self._user_expanded)
                self._header_button.blockSignals(False)
                self._apply_expanded_state(expanded=self._user_expanded)

    def get_icon_view(self) -> _PaletteIconListView:
        """
        Return the underlying icon-grid list view for this category.

        :return: Category icon list view.
        """
        return self._icon_view

    def get_header_button(self) -> QToolButton:
        """
        Return the collapsible header button for this category.

        :return: Category header button.
        """
        return self._header_button


class SchematicPaletteWidget(QWidget):
    """
    Searchable, collapsible icon-grid palette backed by ``SchematicLibraryModel``.
    """

    def __init__(self,
                 library_model: QStandardItemModel,
                 parent: Union[QWidget, None] = None) -> None:
        """
        Initialize the searchable accordion palette.

        :param library_model: Source diagram library model.
        :param parent: Optional parent widget.
        :return: None.
        """
        super().__init__(parent)
        self._library_model: QStandardItemModel = library_model
        self._sections: List[PaletteCategorySection] = list()

        root_layout: QVBoxLayout = QVBoxLayout(self)
        root_layout.setContentsMargins(2, 2, 2, 2)
        root_layout.setSpacing(4)

        self._search_edit: QLineEdit = QLineEdit(self)
        self._search_edit.setClearButtonEnabled(True)
        self._search_edit.setPlaceholderText(
            QCoreApplication.translate("SchematicLibraryModel", "Search components...")
        )
        self._search_edit.textChanged.connect(self._on_search_changed)
        root_layout.addWidget(self._search_edit)

        self._scroll_area: QScrollArea = QScrollArea(self)
        self._scroll_area.setWidgetResizable(True)
        self._scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        self._scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        root_layout.addWidget(self._scroll_area)

        self._container: QWidget = QWidget(self._scroll_area)
        self._sections_layout: QVBoxLayout = QVBoxLayout(self._container)
        self._sections_layout.setContentsMargins(0, 0, 0, 0)
        self._sections_layout.setSpacing(4)

        cat_row: int
        for cat_row in range(self._library_model.rowCount()):
            section: PaletteCategorySection = PaletteCategorySection(
                library_model=self._library_model,
                category_row=cat_row,
                parent=self._container,
            )
            self._sections.append(section)
            self._sections_layout.addWidget(section)

        self._sections_layout.addStretch(1)
        self._scroll_area.setWidget(self._container)

    def _on_search_changed(self, text: str) -> None:
        """
        Apply the search filter across all category sections.

        :param text: Current search input text.
        :return: None.
        """
        section: PaletteCategorySection
        for section in self._sections:
            section.apply_filter(filter_text=text)

    def retranslate(self) -> None:
        """
        Refresh search placeholder and category headers after a language change.

        :return: None.
        """
        self._search_edit.setPlaceholderText(
            QCoreApplication.translate("SchematicLibraryModel", "Search components...")
        )
        section: PaletteCategorySection
        for section in self._sections:
            section.refresh_from_model()
            section.apply_filter(filter_text=self._search_edit.text())

    def get_search_edit(self) -> QLineEdit:
        """
        Return the search filter input widget.

        :return: Search QLineEdit.
        """
        return self._search_edit

    def get_sections(self) -> List[PaletteCategorySection]:
        """
        Return all category sections in display order.

        :return: List of PaletteCategorySection widgets.
        """
        return list(self._sections)
