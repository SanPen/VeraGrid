# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

"""Measured geometry of drawn blocks for the automatic layout.

The layered layout lines up connected ports to draw straight wires. That only
works on screen when the layout uses the geometry of the items actually drawn:
the box a block occupies (body, caption and ports) and the height of each port
inside that box. Estimating it from the symbolic block drifts from the drawing,
so the editor measures every item before the layout runs.
"""

from __future__ import annotations

from typing import List

from PySide6.QtCore import QRectF
from PySide6.QtWidgets import QGraphicsItem

import VeraGrid.Gui.DynamicModelEditor.Editor.dynamic_editor_graphics as graph


class MeasuredBlockGeometry:
    """Occupied box of one drawn block and the heights of its ports.

    Offsets are relative to the top-left corner of the occupied box, which is
    placed at ``item.pos() + (box_left, box_top)``.
    """

    __slots__ = ("_box_left", "_box_top", "_width", "_height", "_input_offsets", "_output_offsets")

    def __init__(self, box_left: float, box_top: float, width: float, height: float,
                 input_offsets: List[float], output_offsets: List[float]) -> None:
        """Store the measured geometry.

        :param box_left: Left edge of the occupied box relative to the item position.
        :param box_top: Top edge of the occupied box relative to the item position.
        :param width: Width of the occupied box.
        :param height: Height of the occupied box.
        :param input_offsets: Height of every input port relative to the box top.
        :param output_offsets: Height of every output port relative to the box top.
        :return: None.
        """
        self._box_left: float = box_left
        self._box_top: float = box_top
        self._width: float = width
        self._height: float = height
        self._input_offsets: List[float] = input_offsets
        self._output_offsets: List[float] = output_offsets

    @property
    def box_left(self) -> float:
        """Left edge of the occupied box relative to the item position.

        :return: Horizontal offset.
        """
        return self._box_left

    @property
    def box_top(self) -> float:
        """Top edge of the occupied box relative to the item position.

        :return: Vertical offset.
        """
        return self._box_top

    @property
    def width(self) -> float:
        """Width of the occupied box.

        :return: Width.
        """
        return self._width

    @property
    def height(self) -> float:
        """Height of the occupied box.

        :return: Height.
        """
        return self._height

    def input_offset(self, port_index: int) -> float | None:
        """Return the height of one input port relative to the box top.

        :param port_index: Input index.
        :return: Port height, ``None`` when the item draws no such port.
        """
        offset: float | None = None
        if 0 <= port_index < len(self._input_offsets):
            offset = self._input_offsets[port_index]
        else:
            offset = None
        return offset

    def output_offset(self, port_index: int) -> float | None:
        """Return the height of one output port relative to the box top.

        :param port_index: Output index.
        :return: Port height, ``None`` when the item draws no such port.
        """
        offset: float | None = None
        if 0 <= port_index < len(self._output_offsets):
            offset = self._output_offsets[port_index]
        else:
            offset = None
        return offset


def measure_block_item(item: graph.DynamicBlockGraphicsItem) -> MeasuredBlockGeometry:
    """Measure the box a block item occupies and the heights of its ports.

    The box joins the item body with every visible child (caption, port
    triangles, port labels), so blocks laid out side by side never overlap
    their captions.

    :param item: Drawn block item, already holding its ports.
    :return: Measured geometry relative to the item position.
    """
    # Work in the item's parent frame so the result does not depend on where
    # the item currently is.
    box: QRectF = item.mapRectToParent(item.boundingRect())
    child: QGraphicsItem
    for child in item.childItems():
        if child.isVisible():
            box = box.united(item.mapRectToParent(child.mapRectToParent(child.boundingRect())))
        else:
            pass
    box.translate(-item.pos().x(), -item.pos().y())

    input_offsets: List[float] = list()
    output_offsets: List[float] = list()
    port: graph.PortItem
    for port in item.inputs:
        input_offsets.append(port.pos().y() - box.top())
    for port in item.outputs:
        output_offsets.append(port.pos().y() - box.top())
    return MeasuredBlockGeometry(box_left=box.left(), box_top=box.top(), width=box.width(), height=box.height(),
                                 input_offsets=input_offsets, output_offsets=output_offsets)
