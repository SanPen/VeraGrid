# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

from __future__ import annotations

import math
import uuid
from typing import Dict, List, Optional, TYPE_CHECKING, Tuple, TypeAlias

from PySide6 import QtCore, QtGui, QtWidgets
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QBrush, QPainter, QPainterPath, QPainterPathStroker, QPen, QAction, QPolygonF
from PySide6.QtWidgets import QAbstractGraphicsShapeItem, QApplication, QColorDialog, QGraphicsEllipseItem, \
    QGraphicsItem, \
    QGraphicsPathItem, QGraphicsPolygonItem, QGraphicsRectItem, QGraphicsScene, \
    QGraphicsTextItem, QGraphicsView, QMenu, QWidget

from PySide6.QtCore import Signal

import VeraGrid.Gui.gui_functions as gf
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Devices.Diagrams.block_diagram import (
    BlockDiagram,
    BlockDiagramNode,
    BlockDiagramSignalPair,
)
from VeraGridEngine.Devices.types import ALL_DEV_TYPES
from VeraGridEngine.enumerations import (
    BlockType,
    DerivativeInactiveBehavior,
    DerivativeOrder,
    DerivativeScalingMode,
    IntegratorBoundSource,
    IntegratorHoldMode,
    IntegratorResetMode,
    IntegratorSaturationMode,
    IntegratorScalingMode,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Var, Expr, BinOp, UnOp
from VeraGridEngine.enumerations import DynamicSimulationMode
from VeraGrid.Gui.DynamicModelEditor.Editor.interface_port_roles import get_root_input_display_name
if TYPE_CHECKING:
    from VeraGrid.Gui.DynamicModelEditor.Editor.dynamic_block_editor import DynamicBlockEditorGUI
else:
    pass



def _build_port_tooltip(direction: str, index: int, variable_name: str) -> str:
    """
    Build one translated tooltip for a block-editor port.

    :param direction: Port direction label.
    :param index: Zero-based port index.
    :param variable_name: Variable currently exposed by the port.
    :return: User-facing tooltip text.
    """
    return QtCore.QCoreApplication.translate(
        "DynamicEditorGraphics",
        "{direction} {index}: {name}",
    ).format(direction=direction, index=index, name=variable_name)


def get_signal_pair_suffix(
        block_name: str,
        is_signal_input: bool,
) -> str | None:
    """
    Return the legacy-compatible suffix encoded in a From/To block name.

    Both historical names (``From_1``/``To_1``) and current names
    (``From1``/``To1``) are accepted. Current signal-pair ownership never
    depends on this suffix; it is retained for legacy migration, counter
    recovery, and readable names for duplicated To blocks. The visible
    PairedItem label is not used because it follows the propagated variable
    name and therefore changes whenever the signal is reconnected.

    :param block_name: Symbolic block name stored in the diagram.
    :param is_signal_input: ``True`` for the From/input block.
    :return: Pair suffix, or ``None`` when the block name is not recognizable.
    """
    prefix_candidates: tuple[str, str]
    prefix: str
    suffix: str

    if is_signal_input:
        prefix_candidates = ("From_", "From")
    else:
        prefix_candidates = ("To_", "To")

    for prefix in prefix_candidates:
        if block_name.startswith(prefix):
            suffix = block_name[len(prefix):]
            if len(suffix) > 0:
                return suffix
            else:
                pass
        else:
            pass

    return None


def duplicate_paired_item(original: PairedItem) -> PairedItem | None:
    """
    Duplicate one To/output tag while preserving its From signal identity.

    :param original: Existing To/output PairedItem selected by the user.
    :return: Newly created output item, or ``None`` when duplication is invalid.
    """
    editor: DynamicBlockEditorGUI
    signal_pair: BlockDiagramSignalPair | None
    signal_input_candidate: QGraphicsItem | None
    signal_input_item: PairedItem
    canonical_var: Var | None
    pair_suffix: str | None
    block_name: str
    block_model: Block
    new_item: PairedItem

    if original.editor is None or original.is_signal_in or original.subsys is None:
        return None
    else:
        editor = original.editor

    # Resolve the From owner from persistent structure rather than from the
    # runtime paired-items cache. Ambiguous or absent ownership cannot be
    # duplicated safely.
    signal_pair = editor.diagram.get_signal_pair_by_to_block_uid(
        to_block_uid=original.subsys.uid,
    )
    if signal_pair is None:
        return None
    else:
        signal_input_candidate = editor.get_scene_item_by_block_uid(
            block_uid=signal_pair.get_from_block_uid(),
        )

    if isinstance(signal_input_candidate, PairedItem) and signal_input_candidate.is_signal_in:
        signal_input_item = signal_input_candidate
    else:
        return None

    canonical_var = signal_input_item.get_signal_var()
    if canonical_var is None or signal_input_item.subsys is None:
        return None
    else:
        pass

    # Preserve the historical FromN/ToN naming convention for readability and
    # legacy compatibility. Persistent ownership itself is resolved exclusively
    # from the diagram relation above.
    pair_suffix = get_signal_pair_suffix(
        block_name=signal_input_item.subsys.name,
        is_signal_input=True,
    )
    if pair_suffix is None:
        pair_suffix = str(signal_input_item.subsys.uid)
    else:
        pass

    block_name = f"To{pair_suffix}"
    block_model = Block(
        out_vars=list((canonical_var,)),
        name=block_name,
    )
    editor.main_block.add(block_model)

    new_item = PairedItem(
        editor=editor,
        var_factory=original.var_factory,
        subsys=block_model,
        api_object=original.api_object,
        mode=original.mode,
        name=block_model.name,
        paired_items=list((signal_input_item,)),
        position_changed_callback=editor.build_position_changed_callback(block_model.uid),
    )
    new_item.recolour()

    new_item.setPos(original.pos() + QPointF(0.0, 80.0))
    if editor.scene is not None:
        editor.scene.add_block_item(block_uid=block_model.uid, item=new_item)
    else:
        pass
    editor.diagram.add_node(
        name=block_model.name,
        x=new_item.pos().x(),
        y=new_item.pos().y(),
        tpe="signal_out",
        device_uid=block_model.uid,
    )

    # The graphical family is persisted independently from the symbolic Var.
    # This keeps duplication stable even when subsequent wire connections
    # propagate a different mutable variable identity through the signal.
    signal_pair_registered: bool = editor.diagram.add_signal_pair(
        signal_pair_uid=signal_input_item.subsys.uid,
        from_block_uid=signal_input_item.subsys.uid,
        to_block_uid=block_model.uid,
    )
    if signal_pair_registered:
        pass
    else:
        # A conflicting owner means that the diagram relation is malformed.
        # Remove only the just-created output so the existing family remains
        # intact and no unpersisted To tag is left on the canvas.
        editor.remove_block_item(new_item)
        return None

    # Keep the runtime presentation cache symmetric after the structural
    # relation has been registered successfully.
    signal_input_item.set_paired_item(new_item)
    new_item.set_paired_item(signal_input_item)

    editor.mark_unapplied_changes()
    return new_item


def bind_signal_pair_items(
        signal_input_item: PairedItem,
        signal_output_items: List[PairedItem],
) -> None:
    """
    Populate the runtime presentation cache for one resolved signal family.

    The persistent ``BlockDiagramSignalPair`` relation must already have
    resolved ownership before this function is called. This helper does not
    compare, replace, or otherwise infer symbolic-variable identities.

    :param signal_input_item: Structurally resolved From/input tag.
    :param signal_output_items: Structurally resolved To/output tags.
    :return: None.
    """

    for signal_output_item in signal_output_items:
        signal_input_item.set_paired_item(signal_output_item)
        signal_output_item.set_paired_item(signal_input_item)


def truncate_port_label(text: str, max_chars: int) -> str:
    """Truncate one port label while preserving a readable suffix.

    :param text: Source text.
    :param max_chars: Maximum visible character count.
    :return: Value produced by the graphics operation.
    """
    if len(text) <= max_chars:
        return text
    else:
        return text[:max_chars]


def build_orthogonal_connection_path(start: QPointF, end: QPointF, elbow_offset: float) -> QPainterPath:
    """Build the orthogonal painter path joining two scene positions.

    :param start: Connection start position.
    :param end: Connection end position.
    :param elbow_offset: Value supplied for ``elbow_offset``.
    :return: Value produced by the graphics operation.
    """
    path: QPainterPath = QPainterPath(start)
    delta_x: float = end.x() - start.x()
    delta_y: float = end.y() - start.y()

    if abs(delta_y) < 1 or abs(delta_x) < 1:
        path.lineTo(end)
        return path
    else:
        pass

    offset: float = min(elbow_offset, abs(delta_x) / 2.0) if delta_x != 0 else elbow_offset
    start_elbow_x: float = start.x() + offset
    end_elbow_x: float = end.x() - offset

    if end.x() >= start.x():
        path.lineTo(start_elbow_x, start.y())
        path.lineTo(start_elbow_x, end.y())
    else:
        middle_x: float = start.x() + max(elbow_offset, abs(delta_x) / 2.0)
        path.lineTo(middle_x, start.y())
        path.lineTo(middle_x, end.y())

    path.lineTo(end_elbow_x, end.y())
    path.lineTo(end)
    return path


def _is_dynamic_block_item(item: QGraphicsItem) -> bool:
    """Return whether an item participates in dynamic-block collision handling.

    :param item: Graphics item being inspected.
    :return: Value produced by the graphics operation.
    """
    return item.__class__.__name__ in set(("GenericBlockItem", "PairedItem", "BlockItem", "ProtectedConnectionBlockItem", "InterfacePortItem", "UnOpItem", "RoundBaseArithmeticOpItem", "RectBaseArithmeticOpItem", "MeasurementsItem",))


def _expanded_item_scene_rect(item: QGraphicsItem, pos: QPointF, margin: float) -> QtCore.QRectF:
    """Return one item scene rectangle expanded by the requested clearance.

    :param item: Graphics item being inspected.
    :param pos: Initial local position.
    :param margin: Value supplied for ``margin``.
    :return: Value produced by the graphics operation.
    """
    delta = pos - item.pos()
    return item.sceneBoundingRect().translated(delta).adjusted(-margin, -margin, margin, margin)


def _connection_is_incident_to_block(connection: ConnectionItem, item: QGraphicsItem) -> bool:
    """Return whether one connection terminates at the moving block.

    Incident connections must remain allowed to touch their owner at a port.
    Treating them as foreign obstacles would reject every connected block at
    its valid attachment point.

    :param connection: Scene connection being classified.
    :param item: Moving root block item.
    :return: ``True`` when either endpoint belongs to the moving block.
    """
    source_owner: QGraphicsItem | None
    target_owner: QGraphicsItem | None
    if isinstance(connection.source_port, PortItem):
        source_owner = connection.source_port.parentItem()
    elif isinstance(connection.source_port, BranchingItem):
        source_owner = connection.source_port.subsystem
    else:
        source_owner = None

    if isinstance(connection.target_port, PortItem):
        target_owner = connection.target_port.parentItem()
    elif isinstance(connection.target_port, BranchingItem):
        target_owner = connection.target_port.subsystem
    else:
        target_owner = None

    return source_owner is item or target_owner is item


def _connection_collides_with_block_position(
        connection: ConnectionItem,
        item: QGraphicsItem,
        pos: QPointF,
        margin: float,
) -> bool:
    """Return whether a foreign connection violates the block clearance.

    The connection path is transformed to scene coordinates and widened by
    the requested clearance. This preserves the real routed shape instead of
    treating its potentially large bounding rectangle as a solid obstacle.

    :param connection: Foreign connection represented by a painter path.
    :param item: Moving root block item.
    :param pos: Proposed block position.
    :param margin: Minimum distance required from the connection.
    :return: ``True`` when the block intersects the widened connection path.
    """
    if _connection_is_incident_to_block(connection=connection, item=item):
        return False
    else:
        connection_path: QPainterPath = connection.path()

    if connection_path.isEmpty():
        return False
    else:
        scene_connection_path: QPainterPath = connection.sceneTransform().map(connection_path)

    # The full requested clearance is represented by half of the stroker width
    # on each side of the route centreline. Include the visible pen width so
    # the distance starts at the rendered edge rather than its centreline.
    path_stroker: QtGui.QPainterPathStroker = QtGui.QPainterPathStroker()
    visible_pen_width: float = max(connection.pen().widthF(), 1.0)
    path_stroker.setWidth(2.0 * margin + visible_pen_width)
    path_stroker.setCapStyle(Qt.PenCapStyle.RoundCap)
    path_stroker.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    connection_obstacle_path: QPainterPath = path_stroker.createStroke(scene_connection_path)

    candidate_rect: QtCore.QRectF = _expanded_item_scene_rect(item=item, pos=pos, margin=0.0)
    candidate_path: QPainterPath = QPainterPath()
    candidate_path.addRect(candidate_rect)
    return candidate_path.intersects(connection_obstacle_path)


def _position_collides_with_blocks(item: QGraphicsItem,
                                   pos: QPointF,
                                   block_margin: float,
                                   connection_margin: float) -> bool:
    """Return whether a proposed item overlaps a block or foreign connection.

    :param item: Item being positioned.
    :param pos: Proposed scene position.
    :param block_margin: Minimum clearance required between block rectangles.
    :param connection_margin: Minimum clearance required from foreign connections.
    :return: ``True`` when any scene obstacle violates the required clearance.
    """
    scene = item.scene()
    if scene is None:
        return False
    else:
        pass

    # Query the scene with the largest clearance so neither obstacle category
    # is missed when the two policies use different distances.
    query_margin: float = max(block_margin, connection_margin)
    scene_query_rect: QtCore.QRectF = _expanded_item_scene_rect(item, pos, query_margin)

    # Expanding only the moving rectangle makes ``block_margin`` equal to the
    # real minimum distance between items. Expanding both rectangles would
    # silently double the configured clearance.
    block_candidate_rect: QtCore.QRectF = _expanded_item_scene_rect(item, pos, block_margin)
    other: QGraphicsItem
    for other in scene.items(scene_query_rect):
        is_distinct_root_block: bool = (
            other is not item
            and _is_dynamic_block_item(other)
            and other.parentItem() is None
        )
        if is_distinct_root_block:
            if block_candidate_rect.intersects(other.sceneBoundingRect()):
                return True
            else:
                pass
        elif isinstance(other, ConnectionItem):
            if _connection_collides_with_block_position(
                    connection=other,
                    item=item,
                    pos=pos,
                    margin=connection_margin,
            ):
                return True
            else:
                pass
        else:
            pass
    return False


def _resolve_non_overlapping_position(item: GenericBlockItem | PairedItem | BlockItem
                                      | RoundBaseArithmeticOpItem | RectBaseArithmeticOpItem | MeasurementsItem,
                                      proposed_pos: QPointF,
                                      reference_pos: QPointF,
                                      block_margin: float,
                                      connection_margin: float) -> QPointF:
    """Resolve a collision-free final position from one drag transaction.

    :param item: Movable dynamic block item.
    :param proposed_pos: Position requested by the drag operation.
    :param reference_pos: Authoritative position captured before the drag.
    :param block_margin: Clearance maintained between block rectangles.
    :param connection_margin: Clearance maintained from foreign connections.
    :return: Accepted proposal, an axis-only alternative, or the drag origin.
    """
    if item.scene() is None:
        return proposed_pos
    else:
        pass

    if not _position_collides_with_blocks(
            item=item,
            pos=proposed_pos,
            block_margin=block_margin,
            connection_margin=connection_margin,
    ):
        return proposed_pos
    else:
        pass

    # Axis-only alternatives must combine the requested coordinate with the
    # transaction origin. Using ``item.pos()`` here would compare the released
    # position with itself and reduce both alternatives to the collision.
    dx: float = proposed_pos.x() - reference_pos.x()
    dy: float = proposed_pos.y() - reference_pos.y()
    axis_candidates: List[QPointF]
    if abs(dx) >= abs(dy):
        axis_candidates = list((
            QPointF(proposed_pos.x(), reference_pos.y()),
            QPointF(reference_pos.x(), proposed_pos.y()),
        ))
    else:
        axis_candidates = list((
            QPointF(reference_pos.x(), proposed_pos.y()),
            QPointF(proposed_pos.x(), reference_pos.y()),
        ))

    candidate: QPointF
    for candidate in axis_candidates:
        if not _position_collides_with_blocks(
                item=item,
                pos=candidate,
                block_margin=block_margin,
                connection_margin=connection_margin,
        ):
            return candidate
        else:
            pass

    # The drag origin and its routing snapshot form one atomic committed state.
    # Never retain the known colliding release position when no alternative is
    # available, even if current scene geometry now reports an obstacle there.
    return QPointF(reference_pos)


def _handle_block_item_change(item: GenericBlockItem | PairedItem | BlockItem
                              | RoundBaseArithmeticOpItem | RectBaseArithmeticOpItem | MeasurementsItem,
                              change: QGraphicsItem.GraphicsItemChange,
                              value: object) -> object:
    """Snap mouse-driven moves to the grid and persist the latest collision-free position.

    :param item: Dynamic block item reporting the change.
    :param change: Qt graphics-item change kind.
    :param value: Qt change payload; a proposed position may be snapped to the grid.
    :return: Qt change payload to apply.
    """
    scene_of_item: QGraphicsScene | None = item.scene()
    if (change == QGraphicsItem.GraphicsItemChange.ItemPositionChange
            and isinstance(value, QPointF)
            and scene_of_item is not None
            and scene_of_item.mouseGrabberItem() is not None
            and (scene_of_item.mouseGrabberItem() is item or item.isSelected())
            and item.editor.diagram.grid_enabled):
        # Like the schematic editor, a block dragged with the mouse jumps from
        # grid point to grid point, so its wires preview on the grid too. The
        # grabber check leaves programmatic moves (loading, creation) untouched;
        # every selected block of a multi-block drag snaps the same way.
        value = item.editor.snap_scene_position(value)
    else:
        pass

    position_was_committed: bool = change in (
        QGraphicsItem.GraphicsItemChange.ItemPositionHasChanged,
        QGraphicsItem.GraphicsItemChange.ItemScenePositionHasChanged,
    )
    if position_was_committed:
        if not _position_collides_with_blocks(
                item=item,
                pos=item.pos(),
                block_margin=EditorGraphicsCommonFeatures.BLOCK_BLOCK_CLEARANCE,
                connection_margin=EditorGraphicsCommonFeatures.BLOCK_WIRE_CLEARANCE,
        ):
            item._last_valid_pos = QPointF(item.pos())
        else:
            pass

        # The scrollable area follows committed block positions only. Routing
        # items therefore cannot enlarge or otherwise disturb the canvas.
        scene: QGraphicsScene | None = item.scene()
        if scene is not None:
            view: QGraphicsView
            for view in scene.views():
                if isinstance(view, GraphicsView):
                    view.expand_scene_rect_to_blocks()
                else:
                    pass
        else:
            pass
    else:
        pass
    return value


def _refresh_block_item_connections(item: GenericBlockItem | PairedItem | BlockItem
                                    | RoundBaseArithmeticOpItem | RectBaseArithmeticOpItem | MeasurementsItem) -> None:
    """Recompute every graphical connection attached to one block.

    :param item: Dynamic block whose incident paths must be refreshed.
    :return: None.
    """
    ports: List[PortItem] = list(item.inputs)
    ports.extend(item.outputs)
    refreshed_connection_uids: set[int] = set()
    port: PortItem
    for port in ports:
        connections: List[ConnectionItem] | None = port.connections
        if connections is not None:
            connection: ConnectionItem
            for connection in connections:
                if connection.con_uid not in refreshed_connection_uids:
                    refreshed_connection_uids.add(connection.con_uid)
                    connection.update_path()
                else:
                    pass
        else:
            pass


def _notify_block_item_manual_route_drag(item: GenericBlockItem | PairedItem | BlockItem
                                         | RoundBaseArithmeticOpItem | RectBaseArithmeticOpItem | MeasurementsItem,
                                         started: bool) -> None:
    """Notify incident connections that a manual endpoint drag changed state.

    :param item: Dynamic block whose incident routes receive the notification.
    :param started: Whether the endpoint drag is starting or ending.
    :return: None.
    """
    if started:
        item.editor.begin_block_routing_drag(item=item)
    else:
        pass

    ports: List[PortItem] = list(item.inputs)
    ports.extend(item.outputs)
    port: PortItem

    for port in ports:
        connections: List[ConnectionItem] | None = port.connections
        if connections is not None:
            connection: ConnectionItem
            for connection in connections:
                if started:
                    connection.begin_manual_block_drag(port)
                else:
                    connection.end_manual_block_drag(port)
        else:
            pass


def _finalize_block_drop(item: GenericBlockItem | PairedItem | BlockItem
                         | RoundBaseArithmeticOpItem | RectBaseArithmeticOpItem | MeasurementsItem,
                         reference_pos: QPointF,
                         block_margin: float,
                         connection_margin: float) -> None:
    """Resolve a final block position and update its incident paths.

    :param item: Dynamic block completing a drag operation.
    :param reference_pos: Authoritative item position captured before the drag.
    :param block_margin: Minimum clearance maintained from neighbouring blocks.
    :param connection_margin: Minimum clearance maintained from foreign connections.
    :return: None.
    """
    if item.scene() is None:
        return
    else:
        pass
    current_pos: QPointF = QPointF(item.pos())
    # The released position snaps to the grid before overlap resolution, so
    # an accepted drop lands on the grid together with its ports.
    corrected_pos: QPointF = _resolve_non_overlapping_position(
        item=item,
        proposed_pos=item.editor.snap_scene_position(current_pos),
        reference_pos=reference_pos,
        block_margin=block_margin,
        connection_margin=connection_margin,
    )
    if corrected_pos != current_pos:
        item.setPos(corrected_pos)
        position_changed_callback: BlockPositionChangedCallback | None = item.position_changed_callback
        if position_changed_callback is not None:
            position_changed_callback(corrected_pos.x(), corrected_pos.y())
        else:
            pass
    else:
        pass


def _complete_block_drag(item: GenericBlockItem | PairedItem | BlockItem
                         | RoundBaseArithmeticOpItem | RectBaseArithmeticOpItem | MeasurementsItem) -> None:
    """Finalize one block drag and preserve atomic rollback on exceptions.

    :param item: Dynamic block completing its position transaction.
    :return: None.
    """
    try:
        drag_start_position: QPointF = item.editor.get_block_routing_drag_start_position(item=item)

        # Discard preview geometry before collision resolution. The block's
        # committed position and the committed routes must be evaluated as one
        # coherent snapshot rather than against temporary automatic paths.
        item.editor.prepare_block_routing_drag_finalization()

        # Resolve only the released position. Movement remains unrestricted
        # during the drag, while an invalid drop returns to the authoritative
        # transaction origin when neither axis-only alternative is available.
        _finalize_block_drop(
            item=item,
            reference_pos=drag_start_position,
            block_margin=EditorGraphicsCommonFeatures.BLOCK_BLOCK_CLEARANCE,
            connection_margin=EditorGraphicsCommonFeatures.BLOCK_WIRE_CLEARANCE,
        )
        _notify_block_item_manual_route_drag(item, started=False)

        # Every connection is synchronized exactly once at the final endpoint
        # positions. Automatic routing is therefore excluded from mouse-move
        # events but remains available for the committed drop candidate.
        _refresh_block_item_connections(item)
        item.editor.finish_block_routing_drag(item=item)
    except Exception:
        item.editor.finish_block_routing_drag(
            item=item,
            commit_requested=False,
        )
        raise
    else:
        pass


class EditorGraphicsDefaultsDark:
    """Colour palette used by the editor's dark visual mode."""

    __slots__ = ()

    BLOCK_BORDER: QColor = QColor("#e1f7ff")
    BLOCK_BORDER_SELECTED: QColor = QColor("#cc6f2c")
    BLOCK_TITLE: QColor = QColor("#e1f7ff")
    WIRE_COLOR: QColor = QColor("#e1f7ff")
    BLOCK_FILL: QColor = QColor("#022633")
    PORT_LABEL_COLOR: QColor = QColor("#173042")
    WIRE_ELBOW_OFFSET: float = 36.0
    WIRE_TERMINAL_STUB_LENGTH: float = 18.0
    PORT_LABEL_MAX_CHARS: int = 12
    BLOCK_HEADER_HEIGHT: float = 30.0
    BLOCK_PORT_ROW_HEIGHT: float = 20.0
    BLOCK_PORT_SECTION_PADDING: float = 10.0
    BLOCK_MIN_WIDTH: float = 160.0
    BLOCK_MIN_HEIGHT: float = 70.0
    BLOCK_COMPACT_MIN_WIDTH: float = 100.0
    BLOCK_COMPACT_MIN_HEIGHT: float = 40.0
    BLOCK_COMPACT_HEADER_HEIGHT: float = 20.0
    BLOCK_COMPACT_PORT_ROW_HEIGHT: float = 14.0
    BLOCK_COMPACT_PORT_SECTION_PADDING: float = 6.0
    PORT_ITEM_COLOR: QColor = QColor("#e1f7ff")
    GRID_DOT_COLOR: QColor = QColor(225, 247, 255, 90)
    VALIDATION_HICHLIGHTED_BORDER = QColor("#b42318")


class EditorGraphicsDefaultsLight:
    """Colour palette used by the editor's light visual mode."""

    BLOCK_BORDER: QColor = QColor("#03384f")
    BLOCK_BORDER_SELECTED: QColor = QColor("#00bbff")
    BLOCK_TITLE: QColor = QColor("#03384f")
    WIRE_COLOR: QColor = QColor("#03384f")
    BLOCK_FILL: QColor = QColor("#f5fdff")
    PORT_LABEL_COLOR: QColor = QColor("#173042")
    WIRE_ELBOW_OFFSET: float = 36.0
    WIRE_TERMINAL_STUB_LENGTH: float = 18.0
    PORT_LABEL_MAX_CHARS: int = 12
    BLOCK_HEADER_HEIGHT: float = 30.0
    BLOCK_PORT_ROW_HEIGHT: float = 20.0
    BLOCK_PORT_SECTION_PADDING: float = 10.0
    BLOCK_MIN_WIDTH: float = 160.0
    BLOCK_MIN_HEIGHT: float = 70.0
    BLOCK_COMPACT_MIN_WIDTH: float = 100.0
    BLOCK_COMPACT_MIN_HEIGHT: float = 40.0
    BLOCK_COMPACT_HEADER_HEIGHT: float = 20.0
    BLOCK_COMPACT_PORT_ROW_HEIGHT: float = 14.0
    BLOCK_COMPACT_PORT_SECTION_PADDING: float = 6.0
    PORT_ITEM_COLOR: QColor = QColor("#03384f")
    GRID_DOT_COLOR: QColor = QColor(170, 170, 170, 180)
    VALIDATION_HICHLIGHTED_BORDER = QColor("#b42318")


class EditorGraphicsCommonFeatures:
    """Shared visual dimensions and roles used by every editor palette."""

    VALIDATION_HICHLIGHTED_BORDER = QColor("#b42318")
    BLOCK_BORDER_SELECTED: QColor = QColor("#00bbff")
    dirtyStateChanged = Signal(bool)
    WIRE_ELBOW_OFFSET: float = 36.0
    WIRE_TERMINAL_STUB_LENGTH: float = 18.0
    BLOCK_BLOCK_CLEARANCE: float = 20.0
    BLOCK_WIRE_CLEARANCE: float = 12.0
    PORT_LABEL_MAX_CHARS: int = 12
    BLOCK_HEADER_HEIGHT: float = 30.0
    BLOCK_PORT_ROW_HEIGHT: float = 20.0
    BLOCK_PORT_SECTION_PADDING: float = 10.0
    # The grid is not configurable: its spacing comes from the port layout.
    # Half a port row lets ports, which sit on full or half rows, land on it.
    GRID_SPACING: float = BLOCK_PORT_ROW_HEIGHT / 2.0
    # Distance, in scene units, at which a dragged segment snaps onto the line
    # of a parallel segment of its route. Half the grid spacing keeps one of
    # the two nearest grid lines always within reach of an off-grid line.
    SEGMENT_ALIGNMENT_DISTANCE: float = GRID_SPACING / 2.0
    # Distance, in screen pixels, at which a free input attracts a new wire.
    PORT_ATTRACTION_RADIUS: float = 20.0
    # Distance, in scene units, at which a wire reacts to the pointer.
    WIRE_HIT_TOLERANCE: float = 12.0
    BLOCK_MIN_WIDTH: float = 160.0
    BLOCK_MIN_HEIGHT: float = 70.0
    BLOCK_COMPACT_MIN_WIDTH: float = 100.0
    BLOCK_COMPACT_MIN_HEIGHT: float = 40.0
    BLOCK_COMPACT_HEADER_HEIGHT: float = 20.0
    BLOCK_COMPACT_PORT_ROW_HEIGHT: float = 14.0
    BLOCK_COMPACT_PORT_SECTION_PADDING: float = 6.0
    TEMPLATE_NODE_TYPE: str = "TEMPLATE"
    INITIAL_LAYOUT_SCALE: float = 0.60
    INITIAL_VIEW_SCALE: float = 1.3
    LAYOUT_MARGIN: float = 40.0
    PARAMETER_VALUE_TYPE_ROLE: int = int(QtCore.Qt.ItemDataRole.UserRole) + 500
    PARAMETER_EDITABLE_ROLE: int = int(QtCore.Qt.ItemDataRole.UserRole) + 501
    LIBRARY_SEARCH_TEXT_ROLE: int = int(QtCore.Qt.ItemDataRole.UserRole) + 502
    BLOCK_SEARCH_ROLE: int = int(QtCore.Qt.ItemDataRole.UserRole) + 503


def fit_block_size_to_grid(width: float, height: float) -> tuple[float, float]:
    """Round block dimensions up so the block edges and its centre fall on the grid.

    The width becomes a whole number of grid steps, so the ports on the right
    edge share the grid columns of the left edge. The height becomes a whole
    number of port rows (two grid steps), so a single centred side port also
    lands on a grid row. The grid is fixed by the port rows, so every block
    follows this rule whether or not the grid is displayed.

    :param width: Width required by the block content.
    :param height: Height required by the block content.
    :return: Grid-compatible ``(width, height)``, never smaller than requested.
    """
    width_step: float = EditorGraphicsCommonFeatures.GRID_SPACING
    height_step: float = 2.0 * EditorGraphicsCommonFeatures.GRID_SPACING
    # The small tolerance keeps exact multiples unchanged despite float noise.
    return (math.ceil(width / width_step - 1e-9) * width_step,
            math.ceil(height / height_step - 1e-9) * height_step)


class BlockPositionChangedCallback:
    """Forward block movement through an explicit typed callable object."""

    __slots__ = ("_editor", "_block_uid")

    def __init__(self, editor: DynamicBlockEditorGUI, block_uid: int) -> None:
        """Bind one editor and symbolic block identifier.

        :param editor: Editor that persists diagram coordinates.
        :param block_uid: Symbolic block whose position is updated.
        :return: None.
        """
        self._editor: DynamicBlockEditorGUI = editor
        self._block_uid: int = block_uid

    def __call__(self, x_pos: float, y_pos: float) -> None:
        """Forward one position update to the owning editor.

        :param x_pos: New scene x coordinate.
        :param y_pos: New scene y coordinate.
        :return: None.
        """
        self._editor.on_block_position_changed(self._block_uid, x_pos, y_pos)


def _build_rounded_triangle_path(v0: QPointF,
                                 v1: QPointF,
                                 v2: QPointF,
                                 radius: float) -> QPainterPath:
    """Build the antialiased rounded triangular path used by a port.

    :param v0: First triangle vertex.
    :param v1: Second triangle vertex.
    :param v2: Third triangle vertex.
    :param radius: Distance trimmed from each sharp corner.
    :return: Closed rounded-triangle painter path.
    """
    delta_01: QPointF = v1 - v0
    length_01: float = math.sqrt(delta_01.x() * delta_01.x() + delta_01.y() * delta_01.y())
    unit_01: QPointF = (QPointF(0.0, 0.0) if length_01 < 1.0e-10
                        else QPointF(delta_01.x() / length_01, delta_01.y() / length_01))
    start_0: QPointF = v0 + unit_01 * radius
    end_0: QPointF = v1 - unit_01 * radius

    delta_12: QPointF = v2 - v1
    length_12: float = math.sqrt(delta_12.x() * delta_12.x() + delta_12.y() * delta_12.y())
    unit_12: QPointF = (QPointF(0.0, 0.0) if length_12 < 1.0e-10
                        else QPointF(delta_12.x() / length_12, delta_12.y() / length_12))
    start_1: QPointF = v1 + unit_12 * radius
    end_1: QPointF = v2 - unit_12 * radius

    delta_20: QPointF = v0 - v2
    length_20: float = math.sqrt(delta_20.x() * delta_20.x() + delta_20.y() * delta_20.y())
    unit_20: QPointF = (QPointF(0.0, 0.0) if length_20 < 1.0e-10
                        else QPointF(delta_20.x() / length_20, delta_20.y() / length_20))
    start_2: QPointF = v2 + unit_20 * radius
    end_2: QPointF = v0 - unit_20 * radius

    path: QPainterPath = QPainterPath()
    path.moveTo(start_0)
    path.lineTo(end_0)
    path.quadTo(v1, start_1)
    path.lineTo(end_1)
    path.quadTo(v2, start_2)
    path.lineTo(end_2)
    path.quadTo(v0, start_0)
    path.closeSubpath()
    return path


class ResizeHandle(QGraphicsItem):
    """Interactive lower-right resize handle owned by one generic block."""

    __slots__ = ("editor", "_size", "block", "pen_color")

    def __init__(self, block_item: GenericBlockItem, editor: DynamicBlockEditorGUI, size: int = 10) -> None:
        """Create a resize handle for one block.

        :param block_item: Block whose rectangle is resized.
        :param editor: Owning dynamic editor.
        :param size: Visual handle size in scene units.
        :return: None.
        """
        super().__init__(block_item)
        self.editor: DynamicBlockEditorGUI = editor
        self._size: int = size
        self.setCursor(Qt.CursorShape.SizeFDiagCursor)
        self.setZValue(2)
        self.block: GenericBlockItem = block_item
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsMovable)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemSendsScenePositionChanges)
        self.setAcceptHoverEvents(True)
        self.pen_color: QColor = QColor("#03384f")

    def boundingRect(self) -> QtCore.QRectF:
        """Return the local clickable handle rectangle.

        :return: Local handle bounds.
        """
        return QtCore.QRectF(0, 0, 13, 13)

    def shape(self) -> QPainterPath:
        """Return the precise rectangular hit-test path.

        :return: Handle hit-test path.
        """
        path: QPainterPath = QPainterPath()
        path.addRect(QtCore.QRectF(0, 0, 13, 13))
        return path

    def recolour_mode(self) -> None:
        """Apply the active editor palette to the handle.

        :return: None.
        """
        self.pen_color = self.editor.colors_palet.WIRE_COLOR

    def recolour(self, use_custom_color: bool = False) -> None:
        """Refresh handle colours unless a caller preserves custom colours.

        :param use_custom_color: Whether the existing custom colour is retained.
        :return: None.
        """
        if use_custom_color:
            pass
        else:
            self.recolour_mode()

    def paint(self, painter: QPainter,
              option: QtWidgets.QStyleOptionGraphicsItem,
              widget: Optional[QWidget] = None) -> None:

        """Paint the graphics item using its current palette and interaction state.

        :param painter: Painter supplied by Qt.
        :param option: Qt style options for the item.
        :param widget: Optional target widget.
        :return: None.
        """
        pen = QPen(self.pen_color, 2)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.drawLine(QPointF(2, 2), QPointF(11, 11))
        painter.drawLine(QPointF(11, 11), QPointF(8, 11))
        painter.drawLine(QPointF(11, 11), QPointF(11, 8))

    def itemChange(self, change: QGraphicsItem.GraphicsItemChange, value: object) -> object:
        """Translate handle movement into bounded block dimensions.

        :param change: Qt item-change kind.
        :param value: Opaque Qt value, normally a proposed position.
        :return: Bounded position or the base-class result.
        """
        if change == QGraphicsItem.GraphicsItemChange.ItemPositionChange and isinstance(value, QPointF):
            if self.block.resizing_from_handle:
                new_pos: QPointF = value
                min_width: float
                min_height: float
                min_width, min_height = self.block.get_minimum_block_size()
                new_width: float = max(new_pos.x(), min_width)
                new_height: float = max(new_pos.y(), min_height)
                self.block.resize_block(new_width, new_height)
                return QPointF(new_width, new_height)
            else:
                return super().itemChange(change, value)
        else:
            return super().itemChange(change, value)


class PortItem(QAbstractGraphicsShapeItem):
    """Graphical input or output port attached to one dynamic block."""

    __slots__ = (
        "_size",
        "editor",
        "is_input",
        "_path",
        "_hit_path",
        "subsystem",
        "connections",
        "index",
        "total",
        "base_var",
        "_hovered",
        "_attracting",
    )

    _CORNER_RADIUS: float = 2.0

    def __init__(self,
                 subsystem: BlockItem | GenericBlockItem | PairedItem | RoundBaseArithmeticOpItem | RectBaseArithmeticOpItem | MeasurementsItem,
                 editor: DynamicBlockEditorGUI,
                 is_input: bool,
                 index: int,
                 total: int,
                 size: int = 10) -> None:
        """Create one typed triangular block port.

        :param subsystem: Graphical block owning the port.
        :param editor: Owning dynamic editor.
        :param is_input: Whether the port receives a signal.
        :param index: Zero-based position within its side.
        :param total: Total number of ports on the same side.
        :param size: Triangle side length in scene units.
        :return: None.
        """
        super().__init__(subsystem)
        self._size: int = size
        self.editor: DynamicBlockEditorGUI = editor
        self.is_input: bool = is_input
        self._path: QPainterPath = QPainterPath()
        self._hit_path: QPainterPath = QPainterPath()
        self._build_path()
        self.setZValue(3)
        self.setAcceptHoverEvents(True)
        self.subsystem: BlockItem | MeasurementsItem | GenericBlockItem | PairedItem | RoundBaseArithmeticOpItem | RectBaseArithmeticOpItem = subsystem
        self.connections: List["ConnectionItem"] | None = None
        self.index: int = index
        self.total: int = total
        self.base_var: Var | None = None

        # A connected output is drawn only under the pointer; the flag is the
        # only state paint() needs to make that decision.
        self._hovered: bool = False
        # An input attracting the wire being drawn is highlighted.
        self._attracting: bool = False

        self.setPos(0, 0)

    def recolour_mode(self) -> None:
        """Apply the active editor palette to this graphics item.

        :return: None.
        """
        self.setBrush(QBrush(self.editor.colors_palet.PORT_ITEM_COLOR))
        self.setPen(QPen(Qt.PenStyle.NoPen))

    def recolour(self, use_custom_color: bool = False) -> None:
        """Refresh this graphics item unless a custom colour must be preserved.

        :param use_custom_color: Whether an existing custom colour is preserved.
        :return: None.
        """
        if use_custom_color:
            pass
        else:
            self.recolour_mode()

    def _build_path(self) -> None:
        """Rebuild the local painter path that defines the graphics item.

        :return: None.
        """
        side: float = float(self._size)
        h: float = math.sqrt(3.0) / 2.0 * side
        r: float = self._CORNER_RADIUS

        if self.is_input:
            v0: QPointF = QPointF(0.0, 0.0)
            v1: QPointF = QPointF(-h, -side / 2.0)
            v2: QPointF = QPointF(-h, side / 2.0)
            circle_center: QPointF = QPointF(-2.0 * h / 3.0, 0.0)
        else:
            v0 = QPointF(h, 0)
            v1 = QPointF(0.0, -side / 2.0)
            v2 = QPointF(0.0, side / 2.0)
            circle_center = QPointF(h / 3.0, 0.0)

        self._path = _build_rounded_triangle_path(v0, v1, v2, r)

        # The smallest circle containing the three original triangle vertices
        # provides a more forgiving hit target without changing what is drawn.
        circumradius: float = side / math.sqrt(3.0)
        self._hit_path = QPainterPath()
        self._hit_path.addEllipse(circle_center, circumradius, circumradius)

    # --- QGraphicsItem interface ---

    def boundingRect(self) -> QtCore.QRectF:
        """Return the local bounding rectangle used by the graphics scene.

        :return: Value produced by the graphics operation.
        """
        return self._hit_path.boundingRect()

    def shape(self) -> QPainterPath:
        """Return the precise painter path used for hit testing.

        :return: Value produced by the graphics operation.
        """
        return self._hit_path

    def paint(self,
              painter: QPainter,
              option: QtWidgets.QStyleOptionGraphicsItem,
              widget: Optional[QWidget] = None) -> None:
        """Paint the graphics item using its current palette and interaction state.

        :param painter: Painter supplied by Qt.
        :param option: Qt style options for the item.
        :param widget: Optional target widget.
        :return: None.
        """
        if not self.is_input and self.is_connected() and not self._hovered:
            # A connected output stays visible to Qt, so it can still be found
            # and dragged for fan-out, but it is only drawn under the pointer.
            pass
        else:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setBrush(self.brush())
            if self._attracting:
                # The input that will receive the wire being drawn stands out
                # with the selection colour of the active palette.
                painter.setPen(QPen(self.editor.colors_palet.BLOCK_BORDER_SELECTED, 2))
            else:
                painter.setPen(self.pen())
            painter.drawPath(self._path)

    def hoverEnterEvent(self, event: QtWidgets.QGraphicsSceneHoverEvent) -> None:
        """Apply the hover interaction state when the pointer enters the item.

        :param event: Incoming Qt graphics event.
        :return: None.
        """
        QApplication.setOverrideCursor(Qt.CursorShape.PointingHandCursor)
        # Reveal a connected output while the pointer is over it.
        self._hovered = True
        self.update()

    def hoverLeaveEvent(self, event: QtWidgets.QGraphicsSceneHoverEvent) -> None:
        """Restore the normal interaction state when the pointer leaves the item.

        :param event: Incoming Qt graphics event.
        :return: None.
        """
        QApplication.restoreOverrideCursor()
        # Conceal a connected output again once the pointer leaves it.
        self._hovered = False
        self.update()

    def set_attracting(self, attracting: bool) -> None:
        """Mark whether this input attracts the wire being drawn.

        :param attracting: Whether the port is the current attraction target.
        :return: None.
        """
        self._attracting = attracting
        self.update()

    def is_connected(self) -> bool:
        """Return whether this endpoint owns at least one connection.

        :return: Value produced by the graphics operation.
        """
        if self.connections is not None:
            return True
        else:
            return False

    def set_block_position(self, x_pos: float, y_pos: float) -> None:
        """Place the port in its block's coordinates, on a grid line of the block.

        Only the coordinate along the block edge snaps, so the port never leaves
        the edge: ``y`` for side ports and ``x`` for the rotated top and bottom
        ports. Block sizes are whole grid steps, so the edges are grid lines
        too. With the block itself on the grid the port lands on a grid point,
        which keeps the wire leaving it, and the router elbows on that wire,
        on the grid as well. The layout does not depend on whether the grid is
        displayed, so enabling it never resizes or relays out a block.

        :param x_pos: Requested x in the block's coordinates.
        :param y_pos: Requested y in the block's coordinates.
        :return: None.
        """
        spacing: float = EditorGraphicsCommonFeatures.GRID_SPACING
        if self.rotation() == 0.0:
            y_pos = round(y_pos / spacing) * spacing
        else:
            x_pos = round(x_pos / spacing) * spacing
        self.setPos(x_pos, y_pos)

    def update_port_visibility(self) -> None:
        """Hide connected inputs and keep outputs available for more connections.

        An input admits a single connection, so it is hidden once connected.
        An output may feed several inputs: it stays visible to Qt, so the scene
        still finds it under the pointer, and paint() only draws it on hover
        while it is connected.

        :return: None.
        """
        if self.is_input:
            if self.connections is not None and len(self.connections) > 0:
                self.setVisible(False)
            else:
                self.setVisible(True)
        else:
            self.setVisible(True)
            # The connection state changed, so the drawing decision must be repainted.
            self.update()

class BranchingItem(QGraphicsEllipseItem):
    """Movable junction used to branch one visible dynamic connection."""

    __slots__ = ()

    def __init__(self,
                 subsystem: "BlockItem",
                 editor: DynamicBlockEditorGUI,
                 index: int,
                 radius: int = 6) -> None:
        """Initialize the graphics object and its interaction state.

        :param subsystem: Owning block graphics item.
        :param editor: Owning dynamic editor.
        :param index: Zero-based item or port index.
        :param radius: Visible junction radius.
        :return: None.
        """
        super().__init__(-radius, -radius, 2 * radius, 2 * radius)

        self.editor = editor
        self.setZValue(3)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsMovable)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsSelectable)
        self.setAcceptHoverEvents(True)
        self.subsystem: BlockItem = subsystem
        self.index: int = index
        self.connections: List["ConnectionItem"] | None = None
        self.base_var: Var | None = None
        self.owner_connection: ConnectionItem | None = None
        self.routing_node_id: int | None = None

    def hoverEnterEvent(self, event: QtWidgets.QGraphicsSceneHoverEvent) -> None:
        """Apply the hover interaction state when the pointer enters the item.

        :param event: Incoming Qt graphics event.
        :return: None.
        """
        QApplication.setOverrideCursor(Qt.CursorShape.PointingHandCursor)

    def hoverLeaveEvent(self, event: QtWidgets.QGraphicsSceneHoverEvent) -> None:
        """Restore the normal interaction state when the pointer leaves the item.

        :param event: Incoming Qt graphics event.
        :return: None.
        """
        QApplication.restoreOverrideCursor()

    def is_connected(self) -> bool:
        """Return whether this endpoint owns at least one connection.

        :return: Value produced by the graphics operation.
        """
        if self.connections is not None:
            return True
        else:
            return False

    def recolour_mode(self) -> None:
        """Apply the active editor palette to this graphics item.

        :return: None.
        """
        self.setBrush(QBrush(self.editor.colors_palet.BLOCK_FILL))
        self.setPen(QPen(self.editor.colors_palet.BLOCK_BORDER, 1))

    def recolour(self, use_custom_color: bool = False) -> None:
        """Refresh this graphics item unless a custom colour must be preserved.

        :param use_custom_color: Whether an existing custom colour is preserved.
        :return: None.
        """
        if use_custom_color:
            pass
        else:
            self.recolour_mode()


class ConnectionItem(QGraphicsPathItem):
    """Graphical wire joining two compatible dynamic-model ports."""

    __slots__ = ()

    def __init__(self,
                 source_port: PortItem | BranchingItem,
                 target_port: PortItem | BranchingItem,
                 diagram: BlockDiagram | None = None,
                 con_uid: int | None = None,
                 uid: int | None = None,
                 editor: DynamicBlockEditorGUI | None = None) -> None:
        """Initialize the graphics object and its interaction state.

        :param source_port: Connection source endpoint.
        :param target_port: Connection target endpoint.
        :param diagram: Persisted block diagram.
        :param con_uid: Persisted connection identifier.
        :param uid: Graphics connection identifier.
        :param editor: Owning dynamic editor.
        :return: None.
        """
        super().__init__()
        if editor is not None:
            self.editor: DynamicBlockEditorGUI | None = editor
        else:
            self.editor = source_port.subsystem.editor
        self.uid: int = uid if uid is not None else uuid.uuid4().int
        self.setZValue(-1)
        self.source_port: PortItem | BranchingItem = source_port
        self.target_port: PortItem | BranchingItem = target_port
        self.diagram = diagram
        self.con_uid = con_uid if con_uid is not None else self.uid

        if self.source_port.connections is None:
            self.source_port.connections = list()
        else:
            pass
        if self.source_port.connections is not None:
            self.source_port.connections.append(self)
        else:
            pass

        if self.target_port.connections is None:
            self.target_port.connections = list()
        else:
            pass
        if self.target_port.connections is not None:
            self.target_port.connections.append(self)
        else:
            pass

        if isinstance(self.source_port, PortItem):
            self.source_port.update_port_visibility()
        else:
            pass
        if isinstance(self.target_port, PortItem):
            self.target_port.update_port_visibility()
        else:
            pass

        self.setAcceptHoverEvents(True)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsMovable, False)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsSelectable, True)
        self.setAcceptedMouseButtons(Qt.MouseButton.LeftButton)
        self._dragging_segment: int = -1
        self._drag_start_scene_pos: QPointF | None = None
        self._manual_block_drag_active: bool = False
        self.update_path()

    def recolour_mode(self) -> None:
        """Apply the active editor palette to this graphics item.

        :return: None.
        """
        if self.editor is not None:
            pen = self.pen()
            pen.setColor(self.editor.colors_palet.WIRE_COLOR)
            self.setPen(pen)
            self.update()
        else:
            pen = self.pen()
            pen.setColor(self.source_port.subsystem.editor.colors_palet.WIRE_COLOR)
            self.setPen(pen)
            self.update()

    def recolour(self, use_custom_color: bool = False) -> None:
        """Refresh this graphics item unless a custom colour must be preserved.

        :param use_custom_color: Whether an existing custom colour is preserved.
        :return: None.
        """
        if use_custom_color:
            pass
        else:
            self.recolour_mode()

    def _uses_routing_graph(self) -> bool:
        """
        Return whether this connection is currently owned by the new routing engine.

        :return: Ownership state.
        """
        if self.editor is not None:
            return self.editor.supports_routing_graph_connection(self)
        else:
            return False

    def update_path(self) -> None:
        """Recompute the complete visible path from the current connection geometry.

        :return: None.
        """
        if self._manual_block_drag_active:
            # Preview updates only endpoint-local graph geometry. Obstacle
            # capture, automatic search and persistence remain deferred until
            # the owner block is released.
            if self.editor is not None:
                self.editor.preview_connection_with_routing_graph(item=self)
            else:
                pass
            return
        elif self._uses_routing_graph():
            if self.editor is not None:
                if self.editor.sync_connection_with_routing_graph(self):
                    return
                else:
                    return
            else:
                return
        else:
            return

    def begin_manual_block_drag(self, port: PortItem | BranchingItem) -> None:
        """
        Suppress routing reconstruction while an endpoint owner is moving.

        :param port: Port whose owning block has started moving.
        :return: None.
        """
        del port
        self._manual_block_drag_active = True

    def end_manual_block_drag(self, port: PortItem | BranchingItem) -> None:
        """
        Re-enable routing before the final block-drop synchronization.

        :param port: Port whose owning block has finished moving.
        :return: None.
        """
        del port
        self._manual_block_drag_active = False

    def on_elbow_moved(self, index: int, new_pos: QPointF) -> None:
        """Persist one moved elbow and refresh the connection path.

        :param index: Zero-based item or port index.
        :param new_pos: Value supplied for ``new_pos``.
        :return: None.
        """
        del index
        del new_pos

    def get_route_points_for_editing(self) -> list[tuple[float, float]]:
        """
        :return: The current rendered route points as a normalized point list.
        """
        path: QPainterPath = self.path()
        if path.isEmpty():
            return list()
        else:
            pass

        points: list[tuple[float, float]] = list()
        index: int
        for index in range(path.elementCount()):
            element = path.elementAt(index)
            points.append((float(element.x), float(element.y)))
        return points

    def find_segment_at_scene_position(
            self,
            pos: QPointF,
            threshold: float = EditorGraphicsCommonFeatures.WIRE_HIT_TOLERANCE,
            editable_only: bool = True,
    ) -> tuple[int, bool]:
        """
        Return the path segment index under one scene position.

        :param pos: Scene position to inspect.
        :param threshold: Hit-test tolerance.
        :param editable_only: Whether only editable drag segments are allowed.
        :return: Tuple ``(segment_index, is_horizontal)`` or ``(-1, False)``.
        """
        if self._uses_routing_graph():
            if self.editor is not None:
                return self._find_routing_graph_segment_at_scene_position(
                    pos=pos,
                    threshold=threshold,
                    editable_only=editable_only,
                )
            else:
                return -1, False
        else:
            return -1, False

    def _find_routing_graph_segment_at_scene_position(
            self,
            pos: QPointF,
            threshold: float,
            editable_only: bool,
    ) -> tuple[int, bool]:
        """
        Return the routing-graph segment under one scene position.

        :param pos: Scene position to inspect.
        :param threshold: Hit-test tolerance.
        :param editable_only: Whether only editable drag segments are allowed.
        :return: Tuple ``(segment_index, is_horizontal)`` or ``(-1, False)``.
        """
        if self.editor is None:
            return -1, False
        else:
            pass

        ordered_segments: List[Tuple[int, QPointF, QPointF]] = self.editor.get_connection_routing_graph_segments(self)
        if len(ordered_segments) == 0:
            return -1, False
        else:
            pass

        editable_segment_indices: List[int] = list()
        if editable_only:
            if len(ordered_segments) >= 3:
                if len(ordered_segments) == 3:
                    editable_segment_indices.append(1)
                else:
                    pass

                interior_segment_index: int
                for interior_segment_index in range(2, len(ordered_segments) - 2):
                    editable_segment_indices.append(interior_segment_index)
            else:
                pass
        else:
            segment_index: int
            for segment_index in range(len(ordered_segments)):
                editable_segment_indices.append(segment_index)

        if len(editable_segment_indices) == 0:
            return -1, False
        else:
            pass

        segment_index = 0
        for segment_index in editable_segment_indices:
            segment_entry: Tuple[int, QPointF, QPointF] = ordered_segments[segment_index]
            start_point: QPointF = segment_entry[1]
            end_point: QPointF = segment_entry[2]
            delta_y: float = abs(end_point.y() - start_point.y())
            delta_x: float = abs(end_point.x() - start_point.x())

            if delta_y < 1.0:
                if start_point.y() - threshold <= pos.y() <= start_point.y() + threshold:
                    if min(start_point.x(), end_point.x()) - threshold <= pos.x() <= max(start_point.x(), end_point.x()) + threshold:
                        return segment_index, True
                    else:
                        pass
                else:
                    pass
            elif delta_x < 1.0:
                if start_point.x() - threshold <= pos.x() <= start_point.x() + threshold:
                    if min(start_point.y(), end_point.y()) - threshold <= pos.y() <= max(start_point.y(), end_point.y()) + threshold:
                        return segment_index, False
                    else:
                        pass
                else:
                    pass
            else:
                minimum_x: float = min(start_point.x(), end_point.x()) - threshold
                maximum_x: float = max(start_point.x(), end_point.x()) + threshold
                minimum_y: float = min(start_point.y(), end_point.y()) - threshold
                maximum_y: float = max(start_point.y(), end_point.y()) + threshold
                if minimum_x <= pos.x() <= maximum_x and minimum_y <= pos.y() <= maximum_y:
                    return segment_index, False
                else:
                    pass

        return -1, False

    def shape(self) -> QPainterPath:
        """Return the area where the wire reacts to the pointer: a band along its segments.

        The default shape of an open path also contains the polygon that closes
        it, so a bent wire would capture clicks over the whole area between its
        segments and steal them from other wires below.

        :return: Band of the hit tolerance around every segment.
        """
        stroker: QPainterPathStroker = QPainterPathStroker()
        stroker.setWidth(2.0 * EditorGraphicsCommonFeatures.WIRE_HIT_TOLERANCE)
        return stroker.createStroke(self.path())

    def boundingRect(self) -> QtCore.QRectF:
        """Return a rectangle that contains the whole interaction band of the wire.

        :return: Path bounds enlarged by the hit tolerance.
        """
        tolerance: float = EditorGraphicsCommonFeatures.WIRE_HIT_TOLERANCE
        return super().boundingRect().adjusted(-tolerance, -tolerance, tolerance, tolerance)

    def _segment_hit_test(self, pos: QPointF, threshold: float = EditorGraphicsCommonFeatures.WIRE_HIT_TOLERANCE) -> tuple:
        """
        Return the editable segment under one scene position.

        :param pos: Scene position to inspect.
        :param threshold: Hit-test tolerance.
        :return: Tuple ``(segment_index, is_horizontal)`` or ``(-1, False)``.
        """
        return self.find_segment_at_scene_position(
            pos=pos,
            threshold=threshold,
            editable_only=True,
        )

    def mousePressEvent(self, event: QtWidgets.QGraphicsSceneMouseEvent) -> None:
        """Handle a graphics-scene mouse press for this item.

        :param event: Incoming Qt graphics event.
        :return: None.
        """
        scene_pos: QPointF = event.scenePos()
        seg_idx, is_horizontal = self._segment_hit_test(scene_pos)
        if seg_idx >= 0:
            del is_horizontal
            self._dragging_segment = seg_idx
            self._drag_start_scene_pos = QPointF(scene_pos)
            event.accept()
            return
        else:
            pass
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QtWidgets.QGraphicsSceneMouseEvent) -> None:
        """Handle pointer movement for dragging or resizing this item.

        :param event: Incoming Qt graphics event.
        :return: None.
        """
        if self._dragging_segment >= 0:
            if self._drag_start_scene_pos is None:
                super().mouseMoveEvent(event)
                return
            else:
                pass

            if self._uses_routing_graph() and self.editor is not None:
                new_pos_for_engine: QPointF = event.scenePos()
                original_elements_for_engine: List[QPointF] = list()
                path: QPainterPath = self.path()
                element_index: int
                for element_index in range(path.elementCount()):
                    path_element = path.elementAt(element_index)
                    original_elements_for_engine.append(QPointF(path_element.x, path_element.y))
                if self._dragging_segment < len(original_elements_for_engine) - 1:
                    segment_start: QPointF = original_elements_for_engine[self._dragging_segment]
                    segment_end: QPointF = original_elements_for_engine[self._dragging_segment + 1]
                    engine_delta_x: float = 0.0
                    engine_delta_y: float = 0.0

                    if self.editor.diagram.grid_enabled:
                        # With the grid the segment follows the pointer snapped
                        # to the grid, measured from the segment itself: small
                        # incremental deltas would otherwise round to zero.
                        snapped_pos: QPointF = self.editor.snap_scene_position(new_pos_for_engine)
                        if abs(segment_end.x() - segment_start.x()) < 1.0:
                            engine_delta_x = snapped_pos.x() - segment_start.x()
                        else:
                            pass

                        if abs(segment_end.y() - segment_start.y()) < 1.0:
                            engine_delta_y = snapped_pos.y() - segment_start.y()
                        else:
                            pass
                    else:
                        if abs(segment_end.x() - segment_start.x()) < 1.0:
                            engine_delta_x = new_pos_for_engine.x() - self._drag_start_scene_pos.x()
                        else:
                            pass

                        if abs(segment_end.y() - segment_start.y()) < 1.0:
                            engine_delta_y = new_pos_for_engine.y() - self._drag_start_scene_pos.y()
                        else:
                            pass

                    if self.editor.move_connection_segment_with_routing_graph(
                            self,
                            segment_index=self._dragging_segment,
                            delta_x=engine_delta_x,
                            delta_y=engine_delta_y,
                    ):
                        if self.path().elementCount() == len(original_elements_for_engine):
                            self._drag_start_scene_pos = QPointF(new_pos_for_engine)
                        else:
                            # The segment snapped onto a parallel one and the
                            # router removed the elbows that no longer bend:
                            # the dragged segment no longer exists, so the
                            # drag ends at the aligned position.
                            self._dragging_segment = -1
                            self._drag_start_scene_pos = None
                        event.accept()
                        return
                    else:
                        event.accept()
                        return
                else:
                    event.accept()
                    return
            else:
                event.accept()
                return
        else:
            pass
        super().mouseMoveEvent(event)

    def _sync_elbow_items(self) -> None:
        """Synchronize interactive elbow handles with the stored route points.

        :return: None.
        """
        scene = self.scene()
        if scene is None:
            return
        else:
            pass
        item: QGraphicsItem
        for item in list(scene.items()):
            if isinstance(item, ElbowItem) and item.connection_item is self:
                scene.removeItem(item)
            elif isinstance(item, BranchingItem) and item.owner_connection is self:
                scene.removeItem(item)
            else:
                pass
        if self._uses_routing_graph():
            pass
        else:
            pass

    def mouseReleaseEvent(self, event: QtWidgets.QGraphicsSceneMouseEvent) -> None:
        """Finalize the current graphics interaction after mouse release.

        :param event: Incoming Qt graphics event.
        :return: None.
        """
        if self._dragging_segment >= 0:
            self._dragging_segment = -1
            self._drag_start_scene_pos = None
            if self._uses_routing_graph() and self.editor is not None:
                if self.editor.finalize_connection_routing_graph_drag(self):
                    event.accept()
                    return
                else:
                    event.accept()
                    return
            else:
                event.accept()
                return
        else:
            pass
        super().mouseReleaseEvent(event)

    def paint(self,
              painter: QPainter,
              option: QtWidgets.QStyleOptionGraphicsItem,
              widget: Optional[QWidget] = None) -> None:
        """Paint the graphics item using its current palette and interaction state.

        :param painter: Painter supplied by Qt.
        :param option: Qt style options for the item.
        :param widget: Optional target widget.
        :return: None.
        """
        super().paint(painter, option, widget)

        path = self.path()
        count = path.elementCount()
        if count < 2:
            return
        else:
            pass

        last = path.elementAt(count - 1)
        prev = path.elementAt(count - 2)
        end = QPointF(last.x, last.y)
        prev_pt = QPointF(prev.x, prev.y)

        dx = end.x() - prev_pt.x()
        dy = end.y() - prev_pt.y()
        length = math.sqrt(dx * dx + dy * dy)
        if length < 0.1:
            return
        else:
            pass

        dx /= length
        dy /= length

        arrow_size = 8.0
        arrow_angle = 0.5
        cos_a = math.cos(arrow_angle)
        sin_a = math.sin(arrow_angle)
        perp_x = -dy
        perp_y = dx

        p1 = end
        p2 = end + QPointF(
            -dx * arrow_size * cos_a + perp_x * arrow_size * sin_a,
            -dy * arrow_size * cos_a + perp_y * arrow_size * sin_a,
        )
        p3 = end + QPointF(
            -dx * arrow_size * cos_a - perp_x * arrow_size * sin_a,
            -dy * arrow_size * cos_a - perp_y * arrow_size * sin_a,
        )

        arrow = QPolygonF(list((p1, p2, p3,)))
        painter.setBrush(QBrush(self.pen().color()))
        painter.setPen(QPen(self.pen().color(), 1.5,
                            Qt.PenStyle.SolidLine,
                            Qt.PenCapStyle.RoundCap,
                            Qt.PenJoinStyle.RoundJoin))
        painter.drawPolygon(arrow)

    def hoverEnterEvent(self, event: QtWidgets.QGraphicsSceneHoverEvent) -> None:
        """Apply the hover interaction state when the pointer enters the item.

        :param event: Incoming Qt graphics event.
        :return: None.
        """
        QApplication.setOverrideCursor(Qt.CursorShape.PointingHandCursor)
        pen: QPen = self.pen()
        # pen.setColor(_get_editor_constants(self.editor).WIRE_HOVER_COLOR)
        pen.setWidthF(3.5)
        self.setPen(pen)

    def hoverLeaveEvent(self, event: QtWidgets.QGraphicsSceneHoverEvent) -> None:
        """Restore the normal interaction state when the pointer leaves the item.

        :param event: Incoming Qt graphics event.
        :return: None.
        """
        QApplication.restoreOverrideCursor()
        pen: QPen = self.pen()
        # pen.setColor(_get_editor_constants(self.editor).WIRE_COLOR)
        pen.setWidthF(1.5)
        self.setPen(pen)


class ElbowItem(QGraphicsEllipseItem):
    """Movable bend point belonging to one orthogonal connection path."""

    __slots__ = ()

    def __init__(self, connection_item: ConnectionItem, index: int, pos: QPointF = QPointF()) -> None:
        """Initialize the graphics object and its interaction state.

        :param connection_item: Connection that owns this elbow.
        :param index: Zero-based item or port index.
        :param pos: Initial local position.
        :return: None.
        """
        radius = 5
        super().__init__(-radius, -radius, radius * 2, radius * 2)
        self.connection_item = connection_item
        self.index = index
        self.setZValue(2)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsMovable, True)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsSelectable, True)
        self.setPos(pos)

    def itemChange(self, change: QGraphicsItem.GraphicsItemChange, value: object) -> object:
        """Process one Qt graphics-item state change and propagate dependent geometry.

        :param change: Qt graphics-item change kind.
        :param value: Opaque value associated with the Qt change.
        :return: Value produced by the graphics operation.
        """
        if change == QGraphicsItem.GraphicsItemChange.ItemPositionChange and isinstance(value, QPointF):
            scene = self.connection_item.scene()
            if scene is not None:
                rect = scene.sceneRect()
                x = max(rect.left(), min(value.x(), rect.right()))
                y = max(rect.top(), min(value.y(), rect.bottom()))
                return QPointF(x, y)
            else:
                pass
        else:
            pass
        return super().itemChange(change, value)

    def mouseMoveEvent(self, event: QtWidgets.QGraphicsSceneMouseEvent) -> None:
        """Handle pointer movement for dragging or resizing this item.

        :param event: Incoming Qt graphics event.
        :return: None.
        """
        super().mouseMoveEvent(event)
        self.connection_item.on_elbow_moved(self.index, self.scenePos())

    def recolour_mode(self) -> None:
        """Apply the active editor palette to this graphics item.

        :return: None.
        """
        if self.connection_item.editor is not None:
            color_fill = self.connection_item.editor.colors_palet.BLOCK_FILL
            pen_color = self.connection_item.editor.colors_palet.BLOCK_BORDER
        else:
            color_fill = self.connection_item.source_port.editor.colors_palet.BLOCK_FILL
            pen_color = self.connection_item.source_port.editor.colors_palet.BLOCK_BORDER

        self.setBrush(QBrush(color_fill))
        self.setPen(QPen(pen_color, 1))

    def recolour(self, use_custom_color: bool = False) -> None:
        """Refresh this graphics item unless a custom colour must be preserved.

        :param use_custom_color: Whether an existing custom colour is preserved.
        :return: None.
        """
        if use_custom_color:
            pass
        else:
            self.recolour_mode()

    def contextMenuEvent(self, event: QtWidgets.QGraphicsSceneContextMenuEvent) -> None:
        """
        Show the default elbow context menu behaviour.

        :param event: Qt context-menu event.
        :return: None.
        """
        super().contextMenuEvent(event)


def show_menu_shortcut(action: QAction, key_sequence: QtGui.QKeySequence) -> None:
    """Display the keyboard shortcut of one context-menu entry.

    Every canvas shortcut also has a menu entry; showing the keys next to the
    entry tells the user both ways of running the same action.

    :param action: Context-menu entry.
    :param key_sequence: Shortcut that runs the same action on the canvas.
    :return: None.
    """
    action.setShortcut(key_sequence)
    action.setShortcutVisibleInContextMenu(True)


class EditableBlockNameItem(QGraphicsTextItem):
    """Inline editor for the authoritative name of one symbolic block item."""

    __slots__ = ("_owner", "_original_name", "_editing")

    def __init__(self,
                 owner: GenericBlockItem | BlockItem,
                 name: str) -> None:
        """Create a non-editable label that can enter an explicit edit mode.

        :param owner: Graphics block whose symbolic model owns the name.
        :param name: Initial visible block name.
        :return: None.
        """
        super().__init__(name, owner)
        self._owner: GenericBlockItem | BlockItem = owner
        self._original_name: str = name
        self._editing: bool = False
        self.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)

    def start_editing(self) -> None:
        """Enable text editing in place and select the complete current name.

        :return: None.
        """
        if self._editing:
            pass
        else:
            self._original_name = self.toPlainText()
            self._editing = True
            self.setTextInteractionFlags(Qt.TextInteractionFlag.TextEditorInteraction)
            self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsFocusable, True)
            self.setFocus(Qt.FocusReason.OtherFocusReason)
            cursor: QtGui.QTextCursor = self.textCursor()
            cursor.select(QtGui.QTextCursor.SelectionType.Document)
            self.setTextCursor(cursor)

    def finish_editing(self, apply_changes: bool) -> None:
        """Leave edit mode, applying a valid candidate or restoring the model name.

        :param apply_changes: Whether the typed text should be validated and applied.
        :return: None.
        """
        if not self._editing:
            return
        else:
            self._editing = False
            candidate_name: str = self.toPlainText().strip()

        if apply_changes:
            accepted: bool = self._owner.editor.apply_block_name_edit(
                item=self._owner,
                new_name=candidate_name,
            )
        else:
            accepted = False

        if accepted:
            # Re-read the authoritative value so surrounding whitespace is
            # normalized even when the candidate equals the existing name.
            self._owner.refresh_block_name()
        elif self._owner.subsys is not None:
            # Validation failures and Escape both restore the authoritative
            # model value, never an uncommitted graphics-only label.
            self._owner.refresh_block_name()
        else:
            self.setPlainText(self._original_name)

        self.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsFocusable, False)
        self.clearFocus()

    def keyPressEvent(self, event: QtGui.QKeyEvent) -> None:
        """Commit with Enter, cancel with Escape, or edit the current text.

        :param event: Key event received while the label has editing focus.
        :return: None.
        """
        if event.key() == Qt.Key.Key_Return or event.key() == Qt.Key.Key_Enter:
            self.finish_editing(apply_changes=True)
            event.accept()
        elif event.key() == Qt.Key.Key_Escape:
            self.finish_editing(apply_changes=False)
            event.accept()
        else:
            super().keyPressEvent(event)

    def focusOutEvent(self, event: QtGui.QFocusEvent) -> None:
        """Commit the typed name when focus leaves the inline editor.

        :param event: Focus event received from the graphics scene.
        :return: None.
        """
        self.finish_editing(apply_changes=True)
        super().focusOutEvent(event)

    def mouseDoubleClickEvent(self, event: QtWidgets.QGraphicsSceneMouseEvent) -> None:
        """Forward a name-label double click to the complete block item.

        Renaming remains available through the block context menu. Forwarding
        here makes the documented double-click gesture consistent over both the
        block body and its visible name, including specialized block editors.

        :param event: Mouse event received on the block-name label.
        :return: None.
        """
        if event.button() == Qt.MouseButton.LeftButton:
            self._owner.mouseDoubleClickEvent(event)
        else:
            super().mouseDoubleClickEvent(event)


class GenericBlockItem(QGraphicsRectItem):
    """Resizable graphics item exposing every port of one symbolic block."""

    __slots__ = ()

    def __init__(self,
                 editor: DynamicBlockEditorGUI,
                 var_factory: VarFactory,
                 subsys: Block,
                 api_object: ALL_DEV_TYPES,
                 mode: DynamicSimulationMode,
                 name: str,
                 position_changed_callback: BlockPositionChangedCallback | None = None,
                 show_inputs: bool = True,
                 show_outputs: bool = True) -> None:
        """
        Create one resizable graphics item for a symbolic block.

        :param editor: Dynamic editor that owns the item and its interactions.
        :param var_factory: Factory that owns the symbolic variables shown by the item.
        :param subsys: Symbolic block represented by this graphics item.
        :param api_object: Static grid device associated with the edited dynamic model.
        :param mode: RMS or EMT editing mode used to configure the item.
        :param name: Display name written below the block.
        :param position_changed_callback: Optional callback used to persist position changes.
        :param show_inputs: Whether symbolic inputs receive visible ports.
        :param show_outputs: Whether symbolic outputs receive visible ports.
        :return: None.
        """
        super().__init__(0, 0, 100, 60)

        self.editor: DynamicBlockEditorGUI = editor
        self.var_factory = var_factory
        self.subsys = subsys
        self.mode = mode
        self.name: str = name
        self.api_object = api_object
        self.position_changed_callback = position_changed_callback
        self.name_item: EditableBlockNameItem = EditableBlockNameItem(self, self.name)

        self.update_name_position()

        self.update_name_position()

        self.inputs: List[PortItem] = list()
        self.outputs: List[PortItem] = list()
        self.input_labels: List[QGraphicsTextItem] = list()
        self.output_labels: List[QGraphicsTextItem] = list()

        self.resize_handle: ResizeHandle | None = None
        self.resizing_from_handle = False
        self._suppress_resize: bool = False
        self._validation_highlighted: bool = False
        self.setFlags(
            QGraphicsItem.GraphicsItemFlag.ItemIsMovable |
            QGraphicsItem.GraphicsItemFlag.ItemIsSelectable |
            QGraphicsItem.GraphicsItemFlag.ItemSendsScenePositionChanges
        )
        self.setAcceptHoverEvents(True)
        self._last_valid_pos: QPointF = QPointF(self.pos())

        self.update_name_position()

        n_inputs: int = len(self.subsys.in_vars) if show_inputs else 0
        n_outputs: int = len(self.subsys.out_vars) if show_outputs else 0
        self.inputs = [PortItem(self, self.editor, True, i, n_inputs) for i in range(n_inputs)]
        self.outputs = [PortItem(self, self.editor, False, i, n_outputs) for i in range(n_outputs)]
        for port_item in self.inputs:
            port_item.recolour()
        for port_item in self.outputs:
            port_item.recolour()
        self.input_labels = [self.create_port_label_item() for _ in range(n_inputs)]
        self.output_labels = [self.create_port_label_item() for _ in range(n_outputs)]

        self.refresh_port_metadata()
        self.resize_handle = ResizeHandle(self, self.editor)
        self.resize_to_content()

    def recolour_mode(self) -> None:
        """Apply the active editor palette to this graphics item.

        :return: None.
        """
        self.name_item.setDefaultTextColor(self.editor.colors_palet.BLOCK_TITLE)
        self.setBrush(QBrush(self.editor.colors_palet.BLOCK_FILL))
        self.setPen(QPen(self.editor.colors_palet.BLOCK_BORDER, 1))
        for input_label_item in self.input_labels:
            input_label_item.setDefaultTextColor(self.editor.colors_palet.BLOCK_TITLE)
        for output_label_item in self.output_labels:
            output_label_item.setDefaultTextColor(self.editor.colors_palet.BLOCK_TITLE)

    def recolour(self, use_custom_color: bool = False) -> None:
        """Refresh this graphics item unless a custom colour must be preserved.

        :param use_custom_color: Whether an existing custom colour is preserved.
        :return: None.
        """
        if use_custom_color:
            pass
        else:
            self.recolour_mode()

    def mousePressEvent(self, event: QtWidgets.QGraphicsSceneMouseEvent) -> None:
        """Handle a graphics-scene mouse press for this item.

        :param event: Incoming Qt graphics event.
        :return: None.
        """
        if (
                event.button() == Qt.MouseButton.LeftButton
                and event.modifiers() & Qt.KeyboardModifier.ControlModifier
        ):
            self.editor.request_navigate_to_block(self.subsys)

            event.accept()
            return
        else:
            pass

        if event.button() == Qt.MouseButton.LeftButton:
            _notify_block_item_manual_route_drag(self, started=True)
        else:
            pass

        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event: QtWidgets.QGraphicsSceneMouseEvent) -> None:
        """Finalize the current graphics interaction after mouse release.

        :param event: Incoming Qt graphics event.
        :return: None.
        """
        super().mouseReleaseEvent(event)
        _complete_block_drag(self)

    def mouseDoubleClickEvent(self, event: QtWidgets.QGraphicsSceneMouseEvent) -> None:
        """
        Open the modal block properties dialogue on a left-button double click.

        :param event: Incoming Qt event.
        :return: None.
        """
        if event.button() == Qt.MouseButton.LeftButton:
            self.editor.request_open_block_properties(self.subsys)
            event.accept()
        else:
            super().mouseDoubleClickEvent(event)

    def set_subsystem(self, block: Block) -> None:
        """Associate this graphics item with its authoritative symbolic block.

        :param block: Authoritative symbolic block.
        :return: None.
        """
        self.subsys = block

    def refresh_block_name(self) -> None:
        """
        Refresh the visible block name from the authoritative symbolic block.

        :return: None.
        """
        if self.subsys is not None:
            # The symbolic block owns the authoritative name. The graphics item
            # mirrors that value so rename operations keep model and scene text in sync.
            self.name = self.subsys.name
            self.name_item.setPlainText(self.name)
            self.update_name_position()
            self.resize_to_content()
        else:
            pass

    def build_item(self) -> None:
        """Build ports, labels, and resize controls from the symbolic block.

        :return: None.
        """
        if self.subsys is not None:
            self.update_name_position()
            n_inputs: int = len(self.subsys.in_vars)
            n_outputs: int = len(self.subsys.out_vars)
            self.inputs = [PortItem(self, self.editor, True, i, n_inputs) for i in range(n_inputs)]
            for port_item in self.inputs:
                port_item.recolour()
            for port_item in self.outputs:
                port_item.recolour()
            self.outputs = [PortItem(self, self.editor, False, i, n_outputs) for i in range(n_outputs)]
            for port_item in self.inputs:
                port_item.recolour()
            for port_item in self.outputs:
                port_item.recolour()
            self.input_labels = [self.create_port_label_item() for _ in range(n_inputs)]
            self.output_labels = [self.create_port_label_item() for _ in range(n_outputs)]
            self.refresh_port_metadata()
            self.resize_handle = ResizeHandle(self, self.editor)
            self.resize_to_content()
        else:
            pass

    def resize_block(self, width: float, height: float) -> None:
        """Resize the block while enforcing its content-derived minimum dimensions.

        :param width: Requested body width.
        :param height: Requested body height.
        :return: None.
        """
        self.prepareGeometryChange()
        min_width: float
        min_height: float
        min_width, min_height = self.get_minimum_block_size()
        grid_width: float
        grid_height: float
        grid_width, grid_height = fit_block_size_to_grid(width=max(width, min_width), height=max(height, min_height))
        QGraphicsRectItem.setRect(self, 0, 0, grid_width, grid_height)
        self.update_ports()
        self.update_handle_position()
        self.update_name_position()

    def update_handle_position(self) -> None:
        """Move the resize handle to the current lower-right block corner.

        :return: None.
        """
        rect = self.rect()
        self.resizing_from_handle = False
        if self.resize_handle is not None:
            self.resize_handle.setPos(rect.width() - 9, rect.height() - 9)
        else:
            pass
        self.resizing_from_handle = True

    def update_name_position(self) -> None:
        """Centre the visible block name below the current body rectangle.

        :return: None.
        """
        if self.name_item is None:
            return
        else:
            pass

        rect = self.rect()

        text_width = self.name_item.boundingRect().width()

        x = (rect.width() - text_width) / 2
        y = rect.height() + 5

        self.name_item.setPos(x, y)

    def paint(self,
              painter: QPainter,
              option: QtWidgets.QStyleOptionGraphicsItem,
              widget: Optional[QWidget] = None) -> None:

        """Paint the graphics item using its current palette and interaction state.

        :param painter: Painter supplied by Qt.
        :param option: Qt style options for the item.
        :param widget: Optional target widget.
        :return: None.
        """
        rect: QtCore.QRectF = self.rect()
        outer_rect: QtCore.QRectF = rect.adjusted(2, 2, -2, -2)
        body_rect: QtCore.QRectF = outer_rect

        if self._validation_highlighted:
            border_color: QColor = EditorGraphicsCommonFeatures.VALIDATION_HICHLIGHTED_BORDER
        else:
            border_color = (
                EditorGraphicsCommonFeatures.BLOCK_BORDER_SELECTED
                if self.isSelected()
                else self.pen().color()
            )

        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        radius = 4.0

        # body
        painter.setBrush(self.brush())

        # delimiter
        painter.setPen(QPen(border_color, 1.6))
        painter.drawRoundedRect(body_rect, radius, radius)

    def set_validation_highlighted(self, val: bool) -> None:
        """
        Toggle the validation overlay state for this block.

        :param val: Whether the block should be outlined as a validation issue.
        :return: None.
        """
        self._validation_highlighted = val
        self.update()

    def get_minimum_block_size(self) -> tuple[float, float]:
        """Compute the minimum dimensions required by ports and labels.

        :return: Value produced by the graphics operation.
        """
        port_rows: int = max(len(self.inputs), len(self.outputs), 1)
        # Generic blocks define the canonical vertical grid followed by every
        # other rectangular multi-port representation.
        min_height: float = max(
            EditorGraphicsCommonFeatures.BLOCK_MIN_HEIGHT,
            EditorGraphicsCommonFeatures.BLOCK_HEADER_HEIGHT
            + EditorGraphicsCommonFeatures.BLOCK_PORT_SECTION_PADDING
            + float(port_rows) * EditorGraphicsCommonFeatures.BLOCK_PORT_ROW_HEIGHT,
        )

        input_label_width = 0.0
        for label in self.input_labels:
            input_label_width = max(input_label_width, label.boundingRect().width())

        output_label_width = 0.0
        for label in self.output_labels:
            output_label_width = max(output_label_width, label.boundingRect().width())

        padding = 28.0

        min_width = max(
            EditorGraphicsCommonFeatures.BLOCK_MIN_WIDTH,
            input_label_width + output_label_width + padding
        )
        return min_width, min_height

    def resize_to_content(self) -> None:
        """Resize the block to fit its current ports, labels, and title.

        :return: None.
        """
        self.prepareGeometryChange()
        min_width: float
        min_height: float
        min_width, min_height = self.get_minimum_block_size()
        grid_width: float
        grid_height: float
        grid_width, grid_height = fit_block_size_to_grid(width=min_width, height=min_height)
        QGraphicsRectItem.setRect(self, 0, 0, grid_width, grid_height)
        self.update_ports()
        self.update_handle_position()
        self.update_name_position()

    def create_port_label_item(self) -> QGraphicsTextItem:
        """Create one non-interactive text label for a block port.

        :return: Value produced by the graphics operation.
        """
        label_item: QGraphicsTextItem = QGraphicsTextItem("", self)
        label_item.setDefaultTextColor(self.editor.colors_palet.BLOCK_TITLE)
        label_item.setZValue(4)

        return label_item

    def refresh_port_metadata(self) -> None:
        """Synchronize visible port variables, labels, and tooltips.

        :return: None.
        """
        if self.subsys is not None:
            i: int
            port: PortItem
            label_item: QGraphicsTextItem
            variable_name: str
            for i, port in enumerate(self.inputs):
                port.base_var = self.subsys.in_vars[i]
                variable_name = self.subsys.in_vars[i].name
                port.setToolTip(_build_port_tooltip("Input", i, variable_name))
                label_item = self.input_labels[i]
                label_item.setPlainText(
                    truncate_port_label(variable_name, EditorGraphicsCommonFeatures.PORT_LABEL_MAX_CHARS))

            for i, port in enumerate(self.outputs):
                port.base_var = self.subsys.out_vars[i]
                variable_name = self.subsys.out_vars[i].name
                port.setToolTip(_build_port_tooltip("Output", i, variable_name))
                label_item = self.output_labels[i]
                label_item.setPlainText(
                    truncate_port_label(variable_name, EditorGraphicsCommonFeatures.PORT_LABEL_MAX_CHARS))
        else:
            pass

    def update_ports(self) -> None:
        """Position ports and labels and refresh their attached connection paths.

        :return: None.
        """
        i: int
        port: PortItem
        for i, port in enumerate(self.inputs):
            spacing = self.rect().height() / (len(self.inputs) + 1)
            port.set_block_position(0, spacing * (i + 1))
        for i, port in enumerate(self.outputs):
            spacing = self.rect().height() / (len(self.outputs) + 1)
            port.set_block_position(self.rect().width(), spacing * (i + 1))

        label_item: QGraphicsTextItem
        for i, label_item in enumerate(self.input_labels):
            port = self.inputs[i]
            label_item.setPos(14.0, port.pos().y() - label_item.boundingRect().height() / 2)

        for i, label_item in enumerate(self.output_labels):
            port = self.outputs[i]
            label_width = label_item.boundingRect().width()
            label_height = label_item.boundingRect().height()

            label_item.setPos(
                self.rect().width() - label_width - 14.0,
                port.pos().y() - label_height / 2
            )

        self.update_handle_position()
        port_collection: List[PortItem]
        for port_collection in (self.inputs, self.outputs):
            for port in port_collection:
                if port.connections:
                    conn: ConnectionItem
                    for conn in port.connections:
                        conn.update_path()
                else:
                    pass

    def hoverEnterEvent(self, event: QtWidgets.QGraphicsSceneHoverEvent) -> None:
        """Apply the hover interaction state when the pointer enters the item.

        :param event: Incoming Qt graphics event.
        :return: None.
        """
        QApplication.setOverrideCursor(Qt.CursorShape.OpenHandCursor)

    def hoverLeaveEvent(self, event: QtWidgets.QGraphicsSceneHoverEvent) -> None:
        """Restore the normal interaction state when the pointer leaves the item.

        :param event: Incoming Qt graphics event.
        :return: None.
        """
        if self.resize_handle is not None and self.resize_handle.isVisible():
            self.resize_handle.hide()
        else:
            pass
        QApplication.restoreOverrideCursor()

    def hoverMoveEvent(self, event: QtWidgets.QGraphicsSceneHoverEvent) -> None:
        """Update resize-handle visibility while the pointer moves over the block.

        :param event: Incoming Qt graphics event.
        :return: None.
        """
        pos = event.pos()
        rect = self.rect()
        margin = 10.0
        near_corner = (pos.x() >= rect.width() - margin and
                       pos.y() >= rect.height() - margin)
        if self.resize_handle is not None:
            if near_corner and not self.resize_handle.isVisible():
                self.resize_handle.show()
            elif not near_corner and self.resize_handle.isVisible():
                self.resize_handle.hide()
            else:
                pass
        else:
            pass

    def itemChange(self, change: QGraphicsItem.GraphicsItemChange, value: object) -> object:
        """Process one Qt graphics-item state change and propagate dependent geometry.

        :param change: Qt graphics-item change kind.
        :param value: Opaque value associated with the Qt change.
        :return: Value produced by the graphics operation.
        """
        value = _handle_block_item_change(self, change, value)
        if change == QGraphicsItem.GraphicsItemChange.ItemPositionChange and isinstance(value, QPointF):
            if self.position_changed_callback is not None:
                self.position_changed_callback(value.x(), value.y())
            else:
                pass
            port: PortItem
            port_collection: List[PortItem]
            for port_collection in (self.inputs, self.outputs):
                for port in port_collection:
                    if port.connections:
                        conn: ConnectionItem
                        for conn in port.connections:
                            conn.update_path()
                    else:
                        pass
        else:
            pass
        return super().itemChange(change, value)


class PairedItem(QGraphicsPolygonItem):
    """Named From/To tag with a structural owner and a runtime display cache."""

    __slots__ = ()

    _LABEL_W: float = 70.0
    _LABEL_H: float = 40.0
    _NOTCH_DEPTH: float = 6.0
    _TIP_BASE: float = 20.0

    def __init__(self,
                 var_factory: VarFactory,
                 subsys: Block,
                 api_object: ALL_DEV_TYPES,
                 mode: DynamicSimulationMode,
                 name: str,
                 editor: DynamicBlockEditorGUI,
                 paired_items: List["PairedItem"] | None = None,
                 position_changed_callback: BlockPositionChangedCallback | None = None) -> None:
        """Initialize the graphics object and its interaction state.

        :param var_factory: Factory that owns symbolic variables.
        :param subsys: Symbolic block represented by the item.
        :param api_object: Static network device associated with the model.
        :param mode: Dynamic simulation mode.
        :param name: Visible block name.
        :param editor: Owning dynamic editor.
        :param paired_items: Related graphics items cached for display refreshes.
        :param position_changed_callback: Typed callback used to persist movement.
        :return: None.
        """
        super().__init__()
        self.paired_items: List[PairedItem] | None = [paired_item for paired_item in
                                                      paired_items] if paired_items else None
        self.editor: DynamicBlockEditorGUI = editor
        self.var_factory = var_factory
        self.subsys = subsys
        self.mode = mode
        self.name: str = name
        self.api_object = api_object
        self.position_changed_callback = position_changed_callback
        self.is_signal_in: bool = bool(self.subsys.in_vars) and not bool(self.subsys.out_vars)

        self.name_item = QGraphicsTextItem(self.name, self)

        self.inputs: List[PortItem] = list()
        self.outputs: List[PortItem] = list()
        self.setFlags(
            QGraphicsItem.GraphicsItemFlag.ItemIsMovable |
            QGraphicsItem.GraphicsItemFlag.ItemIsSelectable |
            QGraphicsItem.GraphicsItemFlag.ItemSendsScenePositionChanges
        )
        self.setAcceptHoverEvents(True)
        self._last_valid_pos: QPointF = QPointF(self.pos())

        n_inputs = len(self.subsys.in_vars)
        n_outputs = len(self.subsys.out_vars)
        self.inputs = [PortItem(self, self.editor, True, i, n_inputs) for i in range(n_inputs)]
        self.outputs = [PortItem(self, self.editor, False, i, n_outputs) for i in range(n_outputs)]
        for port_item in self.inputs:
            port_item.recolour()
        for port_item in self.outputs:
            port_item.recolour()

        self.refresh_port_metadata()
        self._build_polygon()

    def recolour_mode(self) -> None:
        """Apply the active editor palette to this graphics item.

        :return: None.
        """
        self.name_item.setDefaultTextColor(self.editor.colors_palet.BLOCK_TITLE)
        self.setBrush(QBrush(self.editor.colors_palet.BLOCK_FILL))
        self.setPen(QPen(self.editor.colors_palet.BLOCK_BORDER, 1))

    def recolour(self, use_custom_color: bool = False) -> None:
        """Refresh this graphics item unless a custom colour must be preserved.

        :param use_custom_color: Whether an existing custom colour is preserved.
        :return: None.
        """
        if use_custom_color:
            pass
        else:
            self.recolour_mode()

    def rect(self) -> QtCore.QRectF:
        """Return the local body rectangle represented by the polygon item.

        :return: Value produced by the graphics operation.
        """
        return self.polygon().boundingRect()

    def _build_polygon(self) -> None:
        """Rebuild the directional signal-tag polygon and its port positions.

        :return: None.
        """
        w = self._LABEL_W
        h = self._LABEL_H
        notch = self._NOTCH_DEPTH
        tip = self._TIP_BASE
        half = h / 2.0
        if self.is_signal_in:
            poly = QtGui.QPolygonF(list((QtCore.QPointF(w, 0.0), QtCore.QPointF(tip, 0.0), QtCore.QPointF(0.0, half), QtCore.QPointF(tip, h), QtCore.QPointF(w, h), QtCore.QPointF(w - notch, half),)))
        else:
            poly = QtGui.QPolygonF(list((QtCore.QPointF(0.0, 0.0), QtCore.QPointF(w - tip, 0.0), QtCore.QPointF(w, half), QtCore.QPointF(w - tip, h), QtCore.QPointF(0.0, h), QtCore.QPointF(notch, half),)))
        self.setPolygon(poly)
        self._position_name_and_ports()

    def _position_name_and_ports(self) -> None:
        """Position the signal name and endpoint around the current polygon.

        :return: None.
        """
        w = self._LABEL_W
        h = self._LABEL_H
        notch = self._NOTCH_DEPTH
        tip = self._TIP_BASE
        half = h / 2.0

        if self.is_signal_in:
            if self.inputs:
                port = self.inputs[0]
                port.set_block_position(0.0, half)
            else:
                pass
            body_left = tip
            body_right = w - notch
        else:
            if self.outputs:
                port = self.outputs[0]
                port.set_block_position(w, half)
            else:
                pass
            body_left = notch
            body_right = w - tip

        body_width = body_right - body_left
        name_width = self.name_item.boundingRect().width()
        name_height = self.name_item.boundingRect().height()
        name_x = body_left + (body_width - name_width) / 2.0
        self.name_item.setPos(name_x, half - name_height / 2.0)

        port: PortItem
        port_collection: List[PortItem]
        for port_collection in (self.inputs, self.outputs):
            for port in port_collection:
                if port.connections:
                    conn: ConnectionItem
                    for conn in port.connections:
                        conn.update_path()
                else:
                    pass

    def get_signal_var(self) -> Var | None:
        """
        Return the symbolic variable represented by this signal tag.

        :return: Input or output signal variable, or ``None`` for an invalid block.
        """
        if self.subsys is None:
            return None
        elif len(self.subsys.in_vars) == 1 and len(self.subsys.out_vars) == 0:
            return self.subsys.in_vars[0]
        elif len(self.subsys.out_vars) == 1 and len(self.subsys.in_vars) == 0:
            return self.subsys.out_vars[0]
        else:
            return None

    def refresh_variable_name(self) -> None:
        """
        Refresh the visible signal-pair label from its symbolic variable.

        :return: None.
        """
        signal_var: Var | None = self.get_signal_var()

        if signal_var is None:
            pass
        else:
            self.name = signal_var.name
            self.name_item.setPlainText(signal_var.name)
            self._position_name_and_ports()

    def set_paired_item(self, paired_item: PairedItem) -> None:
        """
        Add one associated signal tag without duplicating the relationship.

        :param paired_item: Signal tag belonging to the same logical pair.
        :return: None.
        """
        if paired_item is self:
            pass
        elif self.paired_items is None:
            self.paired_items = list((paired_item,))
        elif paired_item not in self.paired_items:
            self.paired_items.append(paired_item)
        else:
            pass

    def paint(self,
              painter: QPainter,
              option: QtWidgets.QStyleOptionGraphicsItem,
              widget: Optional[QWidget] = None) -> None:
        """Paint the graphics item using its current palette and interaction state.

        :param painter: Painter supplied by Qt.
        :param option: Qt style options for the item.
        :param widget: Optional target widget.
        :return: None.
        """
        polygon: QtGui.QPolygonF = self.polygon()
        border_color: QColor = EditorGraphicsCommonFeatures.BLOCK_BORDER_SELECTED if self.isSelected() else self.pen().color()

        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setPen(QPen(border_color, 1.6))
        painter.setBrush(self.brush())
        painter.drawPolygon(polygon)

    def _refresh_local_port_metadata(self) -> None:
        """
        Refresh only this item, without recursively traversing paired tags.

        :return: None.
        """
        i: int
        port: PortItem
        variable_name: str

        if self.subsys is not None:
            for i, port in enumerate(self.inputs):
                port.base_var = self.subsys.in_vars[i]
                variable_name = self.subsys.in_vars[i].name
                port.setToolTip(_build_port_tooltip("Input", i, variable_name))

            for i, port in enumerate(self.outputs):
                port.base_var = self.subsys.out_vars[i]
                variable_name = self.subsys.out_vars[i].name
                port.setToolTip(_build_port_tooltip("Output", i, variable_name))
        else:
            pass

        self.refresh_variable_name()

    def refresh_port_metadata(self) -> None:
        """
        Refresh this signal tag and every associated tag exactly once.

        :return: None.
        """
        paired_item: PairedItem

        self._refresh_local_port_metadata()

        # Pair refresh must not remove and re-add relationship entries. The old
        # recursive implementation could leave asymmetric pair lists while one
        # endpoint was being disconnected and immediately reconnected.
        if self.paired_items is not None:
            for paired_item in self.paired_items:
                if paired_item is self:
                    pass
                else:
                    paired_item._refresh_local_port_metadata()
        else:
            pass

    def hoverEnterEvent(self, event: QtWidgets.QGraphicsSceneHoverEvent) -> None:
        """Apply the hover interaction state when the pointer enters the item.

        :param event: Incoming Qt graphics event.
        :return: None.
        """
        QApplication.setOverrideCursor(Qt.CursorShape.OpenHandCursor)

    def hoverLeaveEvent(self, event: QtWidgets.QGraphicsSceneHoverEvent) -> None:
        """Restore the normal interaction state when the pointer leaves the item.

        :param event: Incoming Qt graphics event.
        :return: None.
        """
        QApplication.restoreOverrideCursor()

    def mousePressEvent(self, event: QtWidgets.QGraphicsSceneMouseEvent) -> None:
        """Handle a graphics-scene mouse press for this item.

        :param event: Incoming Qt graphics event.
        :return: None.
        """
        if event.button() == Qt.MouseButton.LeftButton:
            _notify_block_item_manual_route_drag(self, started=True)
        else:
            pass
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event: QtWidgets.QGraphicsSceneMouseEvent) -> None:
        """Finalize the current graphics interaction after mouse release.

        :param event: Incoming Qt graphics event.
        :return: None.
        """
        super().mouseReleaseEvent(event)
        _complete_block_drag(self)

    def itemChange(self, change: QGraphicsItem.GraphicsItemChange, value: object) -> object:
        """Process one Qt graphics-item state change and propagate dependent geometry.

        :param change: Qt graphics-item change kind.
        :param value: Opaque value associated with the Qt change.
        :return: Value produced by the graphics operation.
        """
        value = _handle_block_item_change(self, change, value)
        if change == QGraphicsItem.GraphicsItemChange.ItemPositionChange and isinstance(value, QPointF):
            if self.position_changed_callback is not None:
                self.position_changed_callback(value.x(), value.y())
            else:
                pass
            port: PortItem
            port_collection: List[PortItem]
            for port_collection in (self.inputs, self.outputs):
                for port in port_collection:
                    if port.connections:
                        conn: ConnectionItem
                        for conn in port.connections:
                            conn.update_path()
                    else:
                        pass
        else:
            pass
        return super().itemChange(change, value)

    def select_group(self) -> None:
        """Select every graphics item belonging to the same signal-pair group.

        :return: None.
        """
        scene: QGraphicsScene | None = self.scene()
        signal_pair: BlockDiagramSignalPair | None
        signal_pair_item: QGraphicsItem | None
        to_block_uid: int

        if scene is None or self.editor is None or self.subsys is None:
            return
        else:
            pass

        scene.clearSelection()

        # The persisted diagram relation is authoritative. Runtime Python
        # references are only a presentation cache and may be stale after a
        # rebuild, so they must not decide which tags are highlighted.
        if self.is_signal_in:
            signal_pair = self.editor.diagram.get_signal_pair(
                signal_pair_uid=self.subsys.uid,
            )
        else:
            signal_pair = self.editor.diagram.get_signal_pair_by_to_block_uid(
                to_block_uid=self.subsys.uid,
            )

        if signal_pair is None:
            self.setSelected(True)
        else:
            signal_pair_item = self.editor.get_scene_item_by_block_uid(
                block_uid=signal_pair.get_from_block_uid(),
            )
            if isinstance(signal_pair_item, PairedItem):
                signal_pair_item.setSelected(True)
            else:
                pass

            for to_block_uid in signal_pair.get_to_block_uids():
                signal_pair_item = self.editor.get_scene_item_by_block_uid(
                    block_uid=to_block_uid,
                )
                if isinstance(signal_pair_item, PairedItem):
                    signal_pair_item.setSelected(True)
                else:
                    pass


class BlockItem(QGraphicsRectItem):
    """Compact graphics item representing one nested symbolic subsystem."""

    __slots__ = ()

    def __init__(self,
                 var_factory: VarFactory,
                 name: str,
                 editor: DynamicBlockEditorGUI,
                 mode: DynamicSimulationMode,
                 api_object: ALL_DEV_TYPES,
                 position_changed_callback: BlockPositionChangedCallback | None = None
                 ) -> None:
        """Initialize the graphics object and its interaction state.

        :param var_factory: Factory that owns symbolic variables.
        :param name: Visible block name.
        :param editor: Owning dynamic editor.
        :param mode: Dynamic simulation mode.
        :param api_object: Static network device associated with the model.
        :param position_changed_callback: Typed callback used to persist movement.
        :return: None.
        """
        super().__init__(0, 0, 80, 40)
        self.editor: DynamicBlockEditorGUI = editor
        self.var_factory: VarFactory = var_factory
        self.api_object = api_object
        self.mode = mode
        self.name: str = name
        self.name_item: EditableBlockNameItem = EditableBlockNameItem(self, self.name)
        self.position_changed_callback = position_changed_callback
        self.resize_handle: ResizeHandle | None = None
        self.resizing_from_handle: bool = False
        self.subsys: Block | None = None

        self.inputs: List[PortItem] = list()
        self.outputs: List[PortItem] = list()
        self.input_labels: List[QGraphicsTextItem] = list()
        self.output_labels: List[QGraphicsTextItem] = list()
        self._validation_highlighted: bool = False

        self.setFlags(
            QGraphicsItem.GraphicsItemFlag.ItemIsMovable |
            QGraphicsItem.GraphicsItemFlag.ItemIsSelectable |
            QGraphicsItem.GraphicsItemFlag.ItemSendsScenePositionChanges
        )
        self.setAcceptHoverEvents(True)
        self._last_valid_pos: QPointF = QPointF(self.pos())

    def recolour_mode(self) -> None:
        """Apply the active editor palette to this graphics item.

        :return: None.
        """
        self.name_item.setDefaultTextColor(self.editor.colors_palet.BLOCK_TITLE)
        self.setBrush(QBrush(self.editor.colors_palet.BLOCK_FILL))
        self.setPen(QPen(self.editor.colors_palet.BLOCK_BORDER, 1))

    def recolour(self, use_custom_color: bool = False) -> None:
        """Refresh this graphics item unless a custom colour must be preserved.

        :param use_custom_color: Whether an existing custom colour is preserved.
        :return: None.
        """
        if use_custom_color:
            pass
        else:
            self.recolour_mode()

    def set_subsystem(self, block: Block) -> None:
        """Associate this graphics item with its authoritative symbolic block.

        :param block: Authoritative symbolic block.
        :return: None.
        """
        self.subsys = block

    def refresh_block_name(self) -> None:
        """
        Refresh the visible block name from the authoritative symbolic block.

        :return: None.
        """
        if self.subsys is not None:
            # Compact block items also mirror the symbolic block name locally so
            # the rendered label stays consistent after a rename from the editor.
            self.name = self.subsys.name
            self.name_item.setPlainText(self.name)
            self.resize_to_content()
            self._center_name()
        else:
            pass

    def build_item(self) -> None:
        """Build ports, labels, and resize controls from the symbolic block.

        :return: None.
        """
        if self.subsys is not None:
            # Keep the constructor-owned editable title. Replacing it here
            # would leave the original child rendered and disable inline edit.
            self.name_item.setPlainText(self.name)

            n_inputs: int = len(self.subsys.in_vars)
            n_outputs: int = len(self.subsys.out_vars)
            self.inputs = [PortItem(self, self.editor, True, i, n_inputs) for i in range(n_inputs)]
            self.outputs = [PortItem(self, self.editor, False, i, n_outputs) for i in range(n_outputs)]
            for port_item in self.inputs:
                port_item.recolour()
            for port_item in self.outputs:
                port_item.recolour()
            self.refresh_port_metadata()

            self.resize_to_content()
        else:
            pass

    def create_port_label_item(self) -> QGraphicsTextItem:
        """Create one non-interactive text label for a block port.

        :return: Value produced by the graphics operation.
        """
        label_item: QGraphicsTextItem = QGraphicsTextItem("", self)
        label_item.setDefaultTextColor(self.editor.colors_palet.PORT_LABEL_COLOR)
        label_item.setZValue(4)
        return label_item

    def get_minimum_block_size(self) -> tuple[float, float]:

        """Compute the minimum dimensions required by ports and labels.

        :return: Value produced by the graphics operation.
        """
        port_rows: int = max(len(self.inputs), len(self.outputs), 1)
        if port_rows > 1:
            # Multi-port compact blocks must share the generic vertical grid
            # so port-to-port bundles remain horizontally aligned.
            min_height: float = max(
                EditorGraphicsCommonFeatures.BLOCK_MIN_HEIGHT,
                EditorGraphicsCommonFeatures.BLOCK_HEADER_HEIGHT
                + EditorGraphicsCommonFeatures.BLOCK_PORT_SECTION_PADDING
                + float(port_rows) * EditorGraphicsCommonFeatures.BLOCK_PORT_ROW_HEIGHT,
            )
        else:
            # Single-port interface ovals retain their compact silhouette
            # because there is no inter-port spacing to synchronize.
            min_height = max(
                EditorGraphicsCommonFeatures.BLOCK_COMPACT_MIN_HEIGHT,
                EditorGraphicsCommonFeatures.BLOCK_COMPACT_HEADER_HEIGHT
                + EditorGraphicsCommonFeatures.BLOCK_COMPACT_PORT_SECTION_PADDING
                + port_rows * EditorGraphicsCommonFeatures.BLOCK_COMPACT_PORT_ROW_HEIGHT
            )
        name_width = len(self.name) * 5
        max_label_length = 0
        if self.subsys:
            var: Var
            for var in self.subsys.in_vars:
                max_label_length = max(max_label_length, len(var.name))
            for var in self.subsys.out_vars:
                max_label_length = max(max_label_length, len(var.name))
        else:
            pass
        port_width = max_label_length * 5
        min_width = max(EditorGraphicsCommonFeatures.BLOCK_COMPACT_MIN_WIDTH, name_width + 10, port_width + 20)
        return min_width, min_height

    def resize_to_content(self) -> None:
        """Resize the block to fit its current ports, labels, and title.

        :return: None.
        """
        self.prepareGeometryChange()
        min_width: float
        min_height: float
        min_width, min_height = self.get_minimum_block_size()
        grid_width: float
        grid_height: float
        grid_width, grid_height = fit_block_size_to_grid(width=min_width, height=min_height)
        QGraphicsRectItem.setRect(self, 0, 0, grid_width, grid_height)
        self.update_ports()
        # self.update_handle_position()
        self._center_name()

    def _center_name(self) -> None:
        """Centre the block title below the current body rectangle.

        :return: None.
        """
        if self.name_item is None:
            return
        else:
            pass
        rect = self.rect()
        text_width = self.name_item.boundingRect().width()
        text_height = self.name_item.boundingRect().height()
        self.name_item.setPos(
            (rect.width() - text_width) / 2,
            (rect.height() - text_height) / 2,
        )

    def refresh_port_metadata(self) -> None:
        """Synchronize visible port variables, labels, and tooltips.

        :return: None.
        """
        if self.subsys is not None:
            i: int
            port: PortItem
            label_item: QGraphicsTextItem
            variable_name: str
            for i, port in enumerate(self.inputs):
                port.base_var = self.subsys.in_vars[i]
                variable_name = self.subsys.in_vars[i].name
                port.setToolTip(_build_port_tooltip("Input", i, variable_name))
                if i < len(self.input_labels):
                    label_item = self.input_labels[i]
                    label_item.setPlainText(
                        truncate_port_label(variable_name, EditorGraphicsCommonFeatures.PORT_LABEL_MAX_CHARS))
                else:
                    pass

            for i, port in enumerate(self.outputs):
                port.base_var = self.subsys.out_vars[i]
                variable_name = self.subsys.out_vars[i].name
                port.setToolTip(_build_port_tooltip("Output", i, variable_name))
                if i < len(self.output_labels):
                    label_item = self.output_labels[i]
                    label_item.setPlainText(
                        truncate_port_label(variable_name, EditorGraphicsCommonFeatures.PORT_LABEL_MAX_CHARS))
                else:
                    pass

            self.update_ports()

        else:
            pass

    def paint(self,
              painter: QPainter,
              option: QtWidgets.QStyleOptionGraphicsItem,
              widget: Optional[QWidget] = None) -> None:
        """Paint the graphics item using its current palette and interaction state.

        :param painter: Painter supplied by Qt.
        :param option: Qt style options for the item.
        :param widget: Optional target widget.
        :return: None.
        """
        rect: QtCore.QRectF = self.rect()
        outer_rect: QtCore.QRectF = rect.adjusted(2, 2, -2, -2)
        body_rect: QtCore.QRectF = outer_rect
        radius: float = body_rect.height() / 2.0

        if self._validation_highlighted:
            border_color: QColor = EditorGraphicsCommonFeatures.VALIDATION_HICHLIGHTED_BORDER
        else:
            border_color = (
                EditorGraphicsCommonFeatures.BLOCK_BORDER_SELECTED
                if self.isSelected()
                else self.pen().color()
            )

        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        # body
        painter.setBrush(self.brush())
        painter.setPen(QPen(border_color, 1.6))
        painter.drawRoundedRect(body_rect, radius, radius)

    def set_validation_highlighted(self, val: bool) -> None:
        """
        Toggle the validation overlay state for this compact block item.

        :param val: Whether the block should be outlined as a validation issue.
        :return: None.
        """
        self._validation_highlighted = val
        self.update()

    def resize_block(self, width: float, height: float) -> None:
        """Resize the block while enforcing its content-derived minimum dimensions.

        :param width: Requested body width.
        :param height: Requested body height.
        :return: None.
        """
        pass

    def update_ports(self) -> None:
        """Position ports and labels and refresh their attached connection paths.

        :return: None.
        """
        block_height: float = self.rect().height()

        i: int
        port: PortItem
        for i, port in enumerate(self.inputs):
            input_spacing = block_height / (len(self.inputs) + 1)
            port.set_block_position(0, input_spacing * (i + 1))

        for i, port in enumerate(self.outputs):
            output_spacing = block_height / (len(self.outputs) + 1)
            port.set_block_position(self.rect().width(), output_spacing * (i + 1))

        label_item: QGraphicsTextItem
        for i, label_item in enumerate(self.input_labels):
            port = self.inputs[i]
            label_item.setPos(10.0, port.pos().y() - 6.0)

        for i, label_item in enumerate(self.output_labels):
            port = self.outputs[i]
            label_width: float = label_item.boundingRect().width()
            label_item.setPos(self.rect().width() - label_width - 10.0, port.pos().y() - 6.0)

        port_collection: List[PortItem]
        for port_collection in (self.inputs, self.outputs):
            for port in port_collection:
                if port.connections is not None:
                    conn: ConnectionItem
                    for conn in port.connections:
                        conn.update_path()
                else:
                    pass

    def hoverEnterEvent(self, event: QtWidgets.QGraphicsSceneHoverEvent) -> None:
        """Apply the hover interaction state when the pointer enters the item.

        :param event: Incoming Qt graphics event.
        :return: None.
        """
        QApplication.setOverrideCursor(Qt.CursorShape.OpenHandCursor)
        self.update()

    def hoverLeaveEvent(self, event: QtWidgets.QGraphicsSceneHoverEvent) -> None:
        """Restore the normal interaction state when the pointer leaves the item.

        :param event: Incoming Qt graphics event.
        :return: None.
        """
        QApplication.restoreOverrideCursor()
        self.update()

    def mousePressEvent(self, event: QtWidgets.QGraphicsSceneMouseEvent) -> None:
        """Handle a graphics-scene mouse press for this item.

        :param event: Incoming Qt graphics event.
        :return: None.
        """
        if event.button() == Qt.MouseButton.LeftButton:
            _notify_block_item_manual_route_drag(self, started=True)
        else:
            pass
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event: QtWidgets.QGraphicsSceneMouseEvent) -> None:
        """Finalize the current graphics interaction after mouse release.

        :param event: Incoming Qt graphics event.
        :return: None.
        """
        super().mouseReleaseEvent(event)
        _complete_block_drag(self)

    def mouseDoubleClickEvent(self, event: QtWidgets.QGraphicsSceneMouseEvent) -> None:
        """
        Open the modal block properties dialogue on a left-button double click.

        :param event: Incoming Qt event.
        :return: None.
        """
        if event.button() == Qt.MouseButton.LeftButton and self.subsys is not None:
            self.editor.request_open_block_properties(self.subsys)
            event.accept()
        else:
            super().mouseDoubleClickEvent(event)

    def itemChange(self, change: QGraphicsItem.GraphicsItemChange, value: object) -> object:
        """Process one Qt graphics-item state change and propagate dependent geometry.

        :param change: Qt graphics-item change kind.
        :param value: Opaque value associated with the Qt change.
        :return: Value produced by the graphics operation.
        """
        value = _handle_block_item_change(self, change, value)
        if change == QGraphicsItem.GraphicsItemChange.ItemPositionChange and isinstance(value, QPointF):
            if self.position_changed_callback is not None:
                self.position_changed_callback(value.x(), value.y())
            else:
                pass
            port: PortItem
            port_collection: List[PortItem]
            for port_collection in (self.inputs, self.outputs):
                for port in port_collection:
                    if port.connections:
                        conn: ConnectionItem
                        for conn in port.connections:
                            conn.update_path()
                    else:
                        pass
            return super().itemChange(change, value)
        else:
            return super().itemChange(change, value)

class MeasurementsItem(QGraphicsRectItem):
    """Compact graphics item representing one nested symbolic subsystem."""

    __slots__ = ()

    def __init__(self,
                 var_factory: VarFactory,
                 name: str,
                 editor: DynamicBlockEditorGUI,
                 mode: DynamicSimulationMode,
                 api_object: ALL_DEV_TYPES,
                 center_label: str | None = None,
                 position_changed_callback: BlockPositionChangedCallback | None = None
                 ) -> None:
        """Initialize the graphics object and its interaction state.

        :param var_factory: Factory that owns symbolic variables.
        :param name: Visible block name.
        :param editor: Owning dynamic editor.
        :param mode: Dynamic simulation mode.
        :param api_object: Static network device associated with the model.
        :param center_label: Optional text displayed inside the block body, such as the
            measured bus or the source device of an interconnection.
        :param position_changed_callback: Typed callback used to persist movement.
        :return: None.
        """
        super().__init__(0, 0, 80, 40)
        self.editor: DynamicBlockEditorGUI = editor
        self.var_factory: VarFactory = var_factory
        self.api_object = api_object
        self.mode = mode
        self.name: str = name
        self.name_item = QGraphicsTextItem(self.name, self)
        self.center_label: str | None = center_label
        self.center_label_item: QGraphicsTextItem | None = None
        if self.center_label is not None and self.center_label != "":
            # The centre text is presentation context rather than part of the
            # symbolic block name, so it receives its own non-interactive text item.
            self.center_label_item = QGraphicsTextItem(self.center_label, self)
            self.center_label_item.setZValue(4)
        else:
            pass
        self.position_changed_callback = position_changed_callback
        self.resize_handle: ResizeHandle | None = None
        self.resizing_from_handle: bool = False
        self.subsys: Block | None = None

        self.inputs: List[PortItem] = list()
        self.outputs: List[PortItem] = list()
        self.input_labels: List[QGraphicsTextItem] = list()
        self.output_labels: List[QGraphicsTextItem] = list()
        self._validation_highlighted: bool = False

        self.setFlags(
            QGraphicsItem.GraphicsItemFlag.ItemIsMovable |
            QGraphicsItem.GraphicsItemFlag.ItemIsSelectable |
            QGraphicsItem.GraphicsItemFlag.ItemSendsScenePositionChanges
        )
        self.setAcceptHoverEvents(True)
        self._last_valid_pos: QPointF = QPointF(self.pos())

    def recolour_mode(self) -> None:
        """Apply the active editor palette to this graphics item.

        :return: None.
        """
        self.name_item.setDefaultTextColor(self.editor.colors_palet.BLOCK_TITLE)
        if self.center_label_item is not None:
            self.center_label_item.setDefaultTextColor(self.editor.colors_palet.BLOCK_TITLE)
        else:
            pass
        self.setBrush(QBrush(self.editor.colors_palet.BLOCK_FILL))
        self.setPen(QPen(self.editor.colors_palet.BLOCK_BORDER, 1))
        for input_label_item in self.input_labels:
            input_label_item.setDefaultTextColor(self.editor.colors_palet.BLOCK_TITLE)
        for output_label_item in self.output_labels:
            output_label_item.setDefaultTextColor(self.editor.colors_palet.BLOCK_TITLE)

    def recolour(self, use_custom_color: bool = False) -> None:
        """Refresh this graphics item unless a custom colour must be preserved.

        :param use_custom_color: Whether an existing custom colour is preserved.
        :return: None.
        """
        if use_custom_color:
            pass
        else:
            self.recolour_mode()

    def set_subsystem(self, block: Block) -> None:
        """Associate this graphics item with its authoritative symbolic block.

        :param block: Authoritative symbolic block.
        :return: None.
        """
        self.subsys = block

    def has_connections(self) -> bool:
        """Return whether any measurement port has an attached connection.

        :return: ``True`` when at least one input or output port is connected.
        """
        port_collection: List[PortItem]
        port: PortItem
        for port_collection in (self.inputs, self.outputs):
            for port in port_collection:
                if port.connections is not None and len(port.connections) > 0:
                    return True
                else:
                    pass
        return False

    def refresh_block_name(self) -> None:
        """
        Refresh the visible block name from the authoritative symbolic block.

        :return: None.
        """
        if self.subsys is not None:
            # Compact block items also mirror the symbolic block name locally so
            # the rendered label stays consistent after a rename from the editor.
            self.name = self.subsys.name
            self.name_item.setPlainText(self.name)
            self.resize_to_content()
            self._center_name()
        else:
            pass

    def build_item(self) -> None:
        """Build ports, labels, and resize controls from the symbolic block.

        :return: None.
        """
        if self.subsys is not None:
            # Reuse the title created by the constructor so only one name is
            # rendered and repositioned when the block geometry changes.
            n_inputs: int = len(self.subsys.in_vars)
            n_outputs: int = len(self.subsys.out_vars)
            self.inputs = [PortItem(self, self.editor, True, i, n_inputs) for i in range(n_inputs)]
            self.outputs = [PortItem(self, self.editor, False, i, n_outputs) for i in range(n_outputs)]
            for port_item in self.inputs:
                port_item.recolour()
            for port_item in self.outputs:
                port_item.recolour()
            self.input_labels = [self.create_port_label_item() for _ in range(n_inputs)]
            self.output_labels = [self.create_port_label_item() for _ in range(n_outputs)]
            self.refresh_port_metadata()

            self.resize_to_content()
        else:
            pass

    def create_port_label_item(self) -> QGraphicsTextItem:
        """Create one non-interactive text label for a block port.

        :return: Value produced by the graphics operation.
        """
        label_item: QGraphicsTextItem = QGraphicsTextItem("", self)
        label_item.setDefaultTextColor(self.editor.colors_palet.PORT_LABEL_COLOR)
        label_item.setZValue(4)
        return label_item

    def get_minimum_block_size(self) -> tuple[float, float]:

        """Compute the minimum dimensions required by ports and labels.

        :return: Value produced by the graphics operation.
        """
        port_rows: int = max(len(self.inputs), len(self.outputs), 1)
        if port_rows > 1:
            # Measurements and interconnections use the same vertical grid as
            # generic blocks so equivalent port indexes line up exactly.
            min_height: float = max(
                EditorGraphicsCommonFeatures.BLOCK_MIN_HEIGHT,
                EditorGraphicsCommonFeatures.BLOCK_HEADER_HEIGHT
                + EditorGraphicsCommonFeatures.BLOCK_PORT_SECTION_PADDING
                + float(port_rows) * EditorGraphicsCommonFeatures.BLOCK_PORT_ROW_HEIGHT,
            )
        else:
            # A single measurement port remains compact because its only
            # attachment is already centred on the block body.
            min_height = max(
                EditorGraphicsCommonFeatures.BLOCK_COMPACT_MIN_HEIGHT,
                EditorGraphicsCommonFeatures.BLOCK_COMPACT_HEADER_HEIGHT
                + EditorGraphicsCommonFeatures.BLOCK_COMPACT_PORT_SECTION_PADDING
                + port_rows * EditorGraphicsCommonFeatures.BLOCK_COMPACT_PORT_ROW_HEIGHT
            )
        name_width = len(self.name) * 5
        max_label_length = 0
        if self.subsys:
            var: Var
            for var in self.subsys.in_vars:
                max_label_length = max(max_label_length, len(var.name))
            # Size the body for the text that is drawn, which for a bound
            # device input is its terminal label rather than the bus name.
            root_block: Block = self.editor.get_main_block()
            for var in self.subsys.out_vars:
                max_label_length = max(
                    max_label_length,
                    len(get_root_input_display_name(variable=var, root_block=root_block)),
                )
        else:
            pass
        port_width: float = float(max_label_length * 5)
        min_width: float = max(
            EditorGraphicsCommonFeatures.BLOCK_COMPACT_MIN_WIDTH,
            float(name_width + 10),
            port_width + 20.0,
        )
        if self.center_label_item is not None:
            # Reserve independent horizontal bands for the left ports, centre
            # label, and right ports. This keeps the central label readable for
            # one-row measurements where all three labels share the same y.
            input_label_width: float = 0.0
            output_label_width: float = 0.0
            label_item: QGraphicsTextItem
            for label_item in self.input_labels:
                input_label_width = max(input_label_width, label_item.boundingRect().width())
            for label_item in self.output_labels:
                output_label_width = max(output_label_width, label_item.boundingRect().width())
            center_label_width: float = self.center_label_item.boundingRect().width()
            center_content_width: float = (
                40.0
                + center_label_width
                + 2.0 * max(input_label_width, output_label_width)
            )
            min_width = max(min_width, center_content_width)
        else:
            pass
        return min_width, min_height

    def resize_to_content(self) -> None:
        """Resize the block to fit its current ports, labels, and title.

        :return: None.
        """
        self.prepareGeometryChange()
        min_width: float
        min_height: float
        min_width, min_height = self.get_minimum_block_size()
        grid_width: float
        grid_height: float
        grid_width, grid_height = fit_block_size_to_grid(width=min_width, height=min_height)
        QGraphicsRectItem.setRect(self, 0, 0, grid_width, grid_height)
        self.update_ports()
        # self.update_handle_position()
        self._center_center_label()
        self._center_name()

    def _center_center_label(self) -> None:
        """Centre the optional centre label inside the block body.

        :return: None.
        """
        if self.center_label_item is not None:
            # Centre against the final content-derived rectangle so the label
            # remains stable for measurement types with different port counts.
            rect: QtCore.QRectF = self.rect()
            text_rect: QtCore.QRectF = self.center_label_item.boundingRect()
            self.center_label_item.setPos(
                (rect.width() - text_rect.width()) / 2.0,
                (rect.height() - text_rect.height()) / 2.0,
            )
        else:
            pass

    def _center_name(self) -> None:
        """Centre the block title below the current body rectangle.

        :return: None.
        """
        if self.name_item is None:
            return
        else:
            pass
        rect = self.rect()
        text_width: float = self.name_item.boundingRect().width()
        self.name_item.setPos(
            (rect.width() - text_width) / 2,
            rect.height() + 5.0,
        )

    def refresh_port_metadata(self) -> None:
        """Synchronize visible port variables, labels, and tooltips.

        :return: None.
        """
        if self.subsys is not None:
            i: int
            port: PortItem
            label_item: QGraphicsTextItem
            variable_name: str
            for i, port in enumerate(self.inputs):
                port.base_var = self.subsys.in_vars[i]
                variable_name = self.subsys.in_vars[i].name
                port.setToolTip(_build_port_tooltip("Input", i, variable_name))
                if i < len(self.input_labels):
                    label_item = self.input_labels[i]
                    label_item.setPlainText(
                        truncate_port_label(variable_name, EditorGraphicsCommonFeatures.PORT_LABEL_MAX_CHARS))
                else:
                    pass

            # The outputs of the input boundary are the public inputs of the
            # device. Once bound they carry the bus variable name, so their
            # label is resolved against the device terminals instead.
            root_block: Block = self.editor.get_main_block()
            for i, port in enumerate(self.outputs):
                port.base_var = self.subsys.out_vars[i]
                variable_name = get_root_input_display_name(variable=self.subsys.out_vars[i],
                                                            root_block=root_block)
                port.setToolTip(_build_port_tooltip("Output", i, variable_name))
                if i < len(self.output_labels):
                    label_item = self.output_labels[i]
                    label_item.setPlainText(
                        truncate_port_label(variable_name, EditorGraphicsCommonFeatures.PORT_LABEL_MAX_CHARS))
                else:
                    pass

            self.update_ports()

        else:
            pass

    def paint(self,
              painter: QPainter,
              option: QtWidgets.QStyleOptionGraphicsItem,
              widget: Optional[QWidget] = None) -> None:
        """Paint the graphics item using its current palette and interaction state.

        :param painter: Painter supplied by Qt.
        :param option: Qt style options for the item.
        :param widget: Optional target widget.
        :return: None.
        """
        rect: QtCore.QRectF = self.rect()
        outer_rect: QtCore.QRectF = rect.adjusted(2, 2, -2, -2)
        body_rect: QtCore.QRectF = outer_rect
        # Use the same small fixed corner radius as GenericBlockItem so both
        # symbolic block representations share the same rectangular silhouette.
        radius: float = 4.0

        if self._validation_highlighted:
            border_color: QColor = EditorGraphicsCommonFeatures.VALIDATION_HICHLIGHTED_BORDER
        else:
            border_color = (
                EditorGraphicsCommonFeatures.BLOCK_BORDER_SELECTED
                if self.isSelected()
                else self.pen().color()
            )

        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        # body
        painter.setBrush(self.brush())
        painter.setPen(QPen(border_color, 1.6))
        painter.drawRoundedRect(body_rect, radius, radius)

    def set_validation_highlighted(self, val: bool) -> None:
        """
        Toggle the validation overlay state for this compact block item.

        :param val: Whether the block should be outlined as a validation issue.
        :return: None.
        """
        self._validation_highlighted = val
        self.update()

    def resize_block(self, width: float, height: float) -> None:
        """Resize the block while enforcing its content-derived minimum dimensions.

        :param width: Requested body width.
        :param height: Requested body height.
        :return: None.
        """
        pass

    def update_ports(self) -> None:
        """Position ports and labels and refresh their attached connection paths.

        :return: None.
        """
        block_height: float = self.rect().height()

        i: int
        port: PortItem
        for i, port in enumerate(self.inputs):
            input_spacing = block_height / (len(self.inputs) + 1)
            port.set_block_position(0, input_spacing * (i + 1))

        for i, port in enumerate(self.outputs):
            output_spacing = block_height / (len(self.outputs) + 1)
            port.set_block_position(self.rect().width(), output_spacing * (i + 1))

        label_item: QGraphicsTextItem
        for i, label_item in enumerate(self.input_labels):
            port = self.inputs[i]
            label_height: float = label_item.boundingRect().height()
            label_item.setPos(
                14.0,
                port.pos().y() - label_height / 2.0,
            )

        for i, label_item in enumerate(self.output_labels):
            port = self.outputs[i]
            label_width: float = label_item.boundingRect().width()
            label_height = label_item.boundingRect().height()
            label_item.setPos(
                self.rect().width() - label_width - 14.0,
                port.pos().y() - label_height / 2.0,
            )

        port_collection: List[PortItem]
        for port_collection in (self.inputs, self.outputs):
            for port in port_collection:
                if port.connections is not None:
                    conn: ConnectionItem
                    for conn in port.connections:
                        conn.update_path()
                else:
                    pass

    def hoverEnterEvent(self, event: QtWidgets.QGraphicsSceneHoverEvent) -> None:
        """Apply the hover interaction state when the pointer enters the item.

        :param event: Incoming Qt graphics event.
        :return: None.
        """
        QApplication.setOverrideCursor(Qt.CursorShape.OpenHandCursor)
        self.update()

    def hoverLeaveEvent(self, event: QtWidgets.QGraphicsSceneHoverEvent) -> None:
        """Restore the normal interaction state when the pointer leaves the item.

        :param event: Incoming Qt graphics event.
        :return: None.
        """
        QApplication.restoreOverrideCursor()
        self.update()

    def mousePressEvent(self, event: QtWidgets.QGraphicsSceneMouseEvent) -> None:
        """Handle a graphics-scene mouse press for this item.

        :param event: Incoming Qt graphics event.
        :return: None.
        """
        if event.button() == Qt.MouseButton.LeftButton:
            _notify_block_item_manual_route_drag(self, started=True)
        else:
            pass
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event: QtWidgets.QGraphicsSceneMouseEvent) -> None:
        """Finalize the current graphics interaction after mouse release.

        :param event: Incoming Qt graphics event.
        :return: None.
        """
        super().mouseReleaseEvent(event)
        _complete_block_drag(self)

    def mouseDoubleClickEvent(self, event: QtWidgets.QGraphicsSceneMouseEvent) -> None:
        """
        Open the modal block properties dialogue on a left-button double click.

        :param event: Incoming Qt event.
        :return: None.
        """
        if event.button() == Qt.MouseButton.LeftButton:
            # Pass scene coordinates because the replacement measurement block
            # is inserted directly into the editor scene after configuration.
            item_position: QPointF = self.scenePos()
            self.editor.open_measurements_editor(
                source_item=self,
                x_pos=item_position.x(),
                y_pos=item_position.y(),
            )
            event.accept()
        else:
            super().mouseDoubleClickEvent(event)

    def itemChange(self, change: QGraphicsItem.GraphicsItemChange, value: object) -> object:
        """Process one Qt graphics-item state change and propagate dependent geometry.

        :param change: Qt graphics-item change kind.
        :param value: Opaque value associated with the Qt change.
        :return: Value produced by the graphics operation.
        """
        value = _handle_block_item_change(self, change, value)
        if change == QGraphicsItem.GraphicsItemChange.ItemPositionChange and isinstance(value, QPointF):
            if self.position_changed_callback is not None:
                self.position_changed_callback(value.x(), value.y())
            else:
                pass
            port: PortItem
            port_collection: List[PortItem]
            for port_collection in (self.inputs, self.outputs):
                for port in port_collection:
                    if port.connections:
                        conn: ConnectionItem
                        for conn in port.connections:
                            conn.update_path()
                    else:
                        pass
            return super().itemChange(change, value)
        else:
            return super().itemChange(change, value)



class InterconnectionItem(MeasurementsItem):
    """Display device-to-device references with the measurement port mechanics.

    Like a library measurement, the source device name is shown inside the
    block and the block name below it. Each output variable already carries
    the published signal name (the paired input name plus ``_out``), so the
    ports show the variable names directly, exactly as every other block does.
    """

    __slots__ = ()


class ProtectedConnectionBlockItem(BlockItem):
    __slots__ = ()

    def get_interface_var(self) -> Var | None:
        """
        Return the single symbolic variable represented by this root oval.

        :return: Wrapped interface variable, or ``None`` for an invalid shape.
        """
        block_model: Block | None = self.subsys

        if block_model is None:
            return None
        elif len(block_model.in_vars) == 1 and len(block_model.out_vars) == 0:
            return block_model.in_vars[0]
        elif len(block_model.in_vars) == 0 and len(block_model.out_vars) == 1:
            return block_model.out_vars[0]
        else:
            return None


class InterfacePortItem(ProtectedConnectionBlockItem):
    """Public port of a composite block, seen from inside that block.

    It is drawn as a capsule so it reads as a connection to the parent
    diagram, not as a block with equations. The position of the port on the
    block is written below the capsule, like the name of a block. Double
    clicking it renames the port variable.
    """

    __slots__ = ()

    PORT_HEIGHT: float = 26.0
    MIN_WIDTH: float = 72.0
    NAME_PADDING: float = 24.0
    NUMBER_GAP: float = 2.0

    def __init__(self,
                 var_factory: VarFactory,
                 name: str,
                 editor: DynamicBlockEditorGUI,
                 mode: DynamicSimulationMode,
                 api_object: ALL_DEV_TYPES,
                 port_number: int = 1,
                 position_changed_callback: BlockPositionChangedCallback | None = None
                 ) -> None:
        """Create the port shell graphics.

        :param var_factory: Factory that owns symbolic variables.
        :param name: Visible port name.
        :param editor: Owning dynamic editor.
        :param mode: Dynamic simulation mode.
        :param api_object: Static network device associated with the model.
        :param port_number: One-based position of the port on its side.
        :param position_changed_callback: Typed callback used to persist movement.
        :return: None.
        """
        super().__init__(var_factory=var_factory,
                         name=name,
                         editor=editor,
                         mode=mode,
                         api_object=api_object,
                         position_changed_callback=position_changed_callback)
        self.port_number: int = port_number
        # The port position is a caption below the capsule, as block names are.
        self.number_item: QGraphicsTextItem = QGraphicsTextItem(str(port_number), self)
        self.number_item.setDefaultTextColor(self.editor.colors_palet.BLOCK_TITLE)

    def is_input_port(self) -> bool:
        """Return whether this shell represents a public input of the block.

        :return: ``True`` for an input port (the shell feeds the inside diagram).
        """
        if self.subsys is None:
            return True
        else:
            return len(self.subsys.out_vars) == 1 and len(self.subsys.in_vars) == 0

    def set_port_number(self, port_number: int) -> None:
        """Update the displayed one-based port number.

        :param port_number: One-based position of the port on its side.
        :return: None.
        """
        self.port_number = port_number
        if self.is_input_port():
            direction: str = "Input"
        else:
            direction = "Output"
        self.setToolTip(f"{direction} port {port_number}: {self.name}")
        self.number_item.setPlainText(str(port_number))
        self._center_name()

    def recolour_mode(self) -> None:
        """Apply the active editor palette, including the port number caption.

        :return: None.
        """
        super().recolour_mode()
        self.number_item.setDefaultTextColor(self.editor.colors_palet.BLOCK_TITLE)

    def get_minimum_block_size(self) -> tuple[float, float]:
        """Compute a compact capsule size that fits the port name.

        :return: Minimum ``(width, height)``.
        """
        name_width: float = 0.0
        if self.name_item is not None:
            name_width = self.name_item.boundingRect().width()
        else:
            pass
        width: float = max(self.MIN_WIDTH, name_width + self.NAME_PADDING)
        return width, self.PORT_HEIGHT

    def _center_name(self) -> None:
        """Centre the port name in the capsule and the port number below it.

        :return: None.
        """
        if self.name_item is None:
            return
        else:
            pass
        rect: QtCore.QRectF = self.rect()
        text_width: float = self.name_item.boundingRect().width()
        text_height: float = self.name_item.boundingRect().height()
        self.name_item.setPos((rect.width() - text_width) / 2.0,
                              (rect.height() - text_height) / 2.0)
        number_width: float = self.number_item.boundingRect().width()
        self.number_item.setPos((rect.width() - number_width) / 2.0,
                                rect.height() + self.NUMBER_GAP)

    def paint(self,
              painter: QPainter,
              option: QtWidgets.QStyleOptionGraphicsItem,
              widget: Optional[QWidget] = None) -> None:
        """Paint a solid capsule.

        :param painter: Painter supplied by Qt.
        :param option: Qt style options for the item.
        :param widget: Optional target widget.
        :return: None.
        """
        body_rect: QtCore.QRectF = self.rect().adjusted(1, 1, -1, -1)
        radius: float = body_rect.height() / 2.0

        if self._validation_highlighted:
            border_color: QColor = EditorGraphicsCommonFeatures.VALIDATION_HICHLIGHTED_BORDER
        elif self.isSelected():
            border_color = EditorGraphicsCommonFeatures.BLOCK_BORDER_SELECTED
        else:
            border_color = self.pen().color()

        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setBrush(self.brush())
        painter.setPen(QPen(border_color, self.pen().widthF()))
        painter.drawRoundedRect(body_rect, radius, radius)

    def mouseDoubleClickEvent(self, event: QtWidgets.QGraphicsSceneMouseEvent) -> None:
        """Rename the port variable on a left-button double click.

        :param event: Incoming Qt event.
        :return: None.
        """
        if event.button() == Qt.MouseButton.LeftButton and self.subsys is not None:
            self.editor.rename_variable_item(self)
            event.accept()
        else:
            super().mouseDoubleClickEvent(event)


class IntegratorItem(BlockItem):
    """Dynamic graphics item for every configurable integrator structure."""

    __slots__ = (
        "_block_type",
        "_scaling_mode",
        "_hold_mode",
        "_reset_mode",
        "_saturation_mode",
        "_bound_source",
        "_scale_bounds_by_gain",
    )

    WIDTH: float = 62.0
    MINIMUM_HEIGHT: float = 46.0
    PORT_ROW_HEIGHT: float = 14.0
    RADIUS: float = 4.0

    def __init__(
            self,
            editor: DynamicBlockEditorGUI,
            var_factory: VarFactory,
            subsys: Block,
            api_object: ALL_DEV_TYPES,
            mode: DynamicSimulationMode,
            block_type: BlockType,
            name: str,
            position_changed_callback: BlockPositionChangedCallback | None = None,
    ) -> None:
        """Create one integrator whose drawing follows its symbolic structure.

        :param editor: Owning dynamic editor.
        :param var_factory: Factory that owns symbolic variables.
        :param subsys: Configurable integrator block represented by the item.
        :param api_object: Static network device associated with the model.
        :param mode: Dynamic simulation mode.
        :param block_type: Integrator builder type, including startup freeze.
        :param name: Persistent block name.
        :param position_changed_callback: Callback used to persist movement.
        :return: None.
        """
        super().__init__(
            var_factory=var_factory,
            name=name,
            editor=editor,
            mode=mode,
            api_object=api_object,
            position_changed_callback=position_changed_callback,
        )
        self._block_type: BlockType = block_type
        self._scaling_mode: IntegratorScalingMode = IntegratorScalingMode.UNIT
        self._hold_mode: IntegratorHoldMode = IntegratorHoldMode.NONE
        self._reset_mode: IntegratorResetMode = IntegratorResetMode.NONE
        self._saturation_mode: IntegratorSaturationMode = IntegratorSaturationMode.NONE
        self._bound_source: IntegratorBoundSource = IntegratorBoundSource.PARAMETER
        self._scale_bounds_by_gain: bool = False
        self.subsys = subsys
        self.name_item.setVisible(False)
        self.refresh_integrator_structure()
        self.build_item()

    def refresh_integrator_structure(self) -> None:
        """Recover visual modes exclusively from persisted template metadata.

        :return: None.
        """
        if self.subsys is None:
            return
        else:
            block_model: Block = self.subsys

        # Defaults make missing metadata fail predictably without inspecting
        # any mutable symbolic variable names.
        self._scaling_mode = IntegratorScalingMode.UNIT
        self._hold_mode = IntegratorHoldMode.NONE
        self._reset_mode = IntegratorResetMode.NONE
        self._saturation_mode = IntegratorSaturationMode.NONE
        self._bound_source = IntegratorBoundSource.PARAMETER
        self._scale_bounds_by_gain = False

        # The persisted modal configuration is the only source of truth for
        # the selections made in General Structure.
        stored_configuration: object = block_model.modal_template_config
        if isinstance(stored_configuration, dict):
            stored_scaling: object = stored_configuration.get("scaling", None)
            stored_hold: object = stored_configuration.get("hold_input", None)
            stored_reset: object = stored_configuration.get("reset", None)
            stored_saturation: object = stored_configuration.get("output_saturation", None)
            stored_bound_source: object = stored_configuration.get("bound_source", None)
            stored_bound_gain: object = stored_configuration.get("scale_bounds_by_gain", None)

            if isinstance(stored_scaling, str) and stored_scaling in IntegratorScalingMode.__members__:
                self._scaling_mode = IntegratorScalingMode[stored_scaling]
            else:
                pass
            if isinstance(stored_hold, str) and stored_hold in IntegratorHoldMode.__members__:
                self._hold_mode = IntegratorHoldMode[stored_hold]
            else:
                pass
            if isinstance(stored_reset, str) and stored_reset in IntegratorResetMode.__members__:
                self._reset_mode = IntegratorResetMode[stored_reset]
            else:
                pass
            if (
                    isinstance(stored_saturation, str)
                    and stored_saturation in IntegratorSaturationMode.__members__
            ):
                self._saturation_mode = IntegratorSaturationMode[stored_saturation]
            else:
                pass
            if (
                    isinstance(stored_bound_source, str)
                    and stored_bound_source in IntegratorBoundSource.__members__
            ):
                self._bound_source = IntegratorBoundSource[stored_bound_source]
            else:
                pass
            if isinstance(stored_bound_gain, bool):
                self._scale_bounds_by_gain = stored_bound_gain
            else:
                pass
        else:
            pass

    def get_scaling_mode(self) -> IntegratorScalingMode:
        """Return the scaling mode currently represented by the drawing.

        :return: Recovered integrator scaling mode.
        """
        return self._scaling_mode

    def get_hold_mode(self) -> IntegratorHoldMode:
        """Return the hold mode currently represented by the drawing.

        :return: Recovered integrator hold mode.
        """
        return self._hold_mode

    def get_reset_mode(self) -> IntegratorResetMode:
        """Return the reset mode currently represented by the drawing.

        :return: Recovered integrator reset mode.
        """
        return self._reset_mode

    def get_saturation_mode(self) -> IntegratorSaturationMode:
        """Return the saturation mode currently represented by the drawing.

        :return: Recovered integrator saturation mode.
        """
        return self._saturation_mode

    def get_minimum_block_size(self) -> tuple[float, float]:
        """Compute compact dimensions while keeping every input port distinct.

        :return: Width and height required by the current structure.
        """
        port_rows: int = max(len(self.inputs), len(self.outputs), 1)
        if port_rows > 1:
            # Configurable hold, reset and bound inputs form a normal vertical
            # port bundle and therefore follow the generic grid contract.
            height: float = max(
                EditorGraphicsCommonFeatures.BLOCK_MIN_HEIGHT,
                EditorGraphicsCommonFeatures.BLOCK_HEADER_HEIGHT
                + EditorGraphicsCommonFeatures.BLOCK_PORT_SECTION_PADDING
                + float(port_rows) * EditorGraphicsCommonFeatures.BLOCK_PORT_ROW_HEIGHT,
            )
        else:
            # The ordinary one-input integrator keeps its compact transfer-
            # function symbol because its centred ports cannot drift apart.
            height = max(
                self.MINIMUM_HEIGHT,
                18.0 + float(port_rows) * self.PORT_ROW_HEIGHT,
            )
        return self.WIDTH, height

    def _draw_input_annotations(self, painter: QPainter) -> None:
        """Label optional control and bound ports inside the block body.

        :param painter: Painter supplied by Qt.
        :return: None.
        """
        font: QtGui.QFont = painter.font()
        font.setPointSizeF(6.4)
        painter.setFont(font)
        painter.setPen(QPen(self.editor.colors_palet.BLOCK_TITLE, 1.0))
        input_index: int = 1

        # Port order is part of the builder contract. Deriving annotations from
        # the modes keeps them stable even after a connection substitutes the
        # original symbolic variable name with an upstream signal name.
        if self._hold_mode == IntegratorHoldMode.SIGNAL:
            self._draw_port_annotation(painter=painter, input_index=input_index, text="H")
            input_index += 1
        else:
            pass

        if self._reset_mode == IntegratorResetMode.INITIAL_STATE:
            self._draw_port_annotation(painter=painter, input_index=input_index, text="R")
            input_index += 1
        elif self._reset_mode == IntegratorResetMode.SIGNAL:
            self._draw_port_annotation(painter=painter, input_index=input_index, text="xR")
            input_index += 1
            self._draw_port_annotation(painter=painter, input_index=input_index, text="R")
            input_index += 1
        else:
            pass

        if self._bound_source == IntegratorBoundSource.SIGNAL:
            if self._saturation_mode == IntegratorSaturationMode.LOWER:
                self._draw_port_annotation(painter=painter, input_index=input_index, text="L")
            elif self._saturation_mode == IntegratorSaturationMode.UPPER:
                self._draw_port_annotation(painter=painter, input_index=input_index, text="U")
            elif self._saturation_mode == IntegratorSaturationMode.BOTH:
                self._draw_port_annotation(painter=painter, input_index=input_index, text="L")
                input_index += 1
                self._draw_port_annotation(painter=painter, input_index=input_index, text="U")
            elif self._saturation_mode == IntegratorSaturationMode.SYMMETRIC:
                self._draw_port_annotation(painter=painter, input_index=input_index, text="+/-L")
            else:
                pass
        else:
            pass

    def _draw_port_annotation(self, painter: QPainter, input_index: int, text: str) -> None:
        """Draw one semantic annotation beside an existing input port.

        :param painter: Painter supplied by Qt.
        :param input_index: Zero-based input-port position.
        :param text: Compact semantic label rendered inside the body.
        :return: None.
        """
        if input_index < len(self.inputs):
            port_y: float = self.inputs[input_index].pos().y()
            painter.drawText(QtCore.QPointF(7.0, port_y + 2.5), text)
        else:
            pass

    def _draw_integrator_symbol(self, painter: QPainter, body_rect: QtCore.QRectF) -> None:
        """Draw the transfer function and active structural modifiers.

        :param painter: Painter supplied by Qt.
        :param body_rect: Interior body rectangle.
        :return: None.
        """
        symbol_color: QColor = self.editor.colors_palet.BLOCK_TITLE
        painter.setPen(QPen(symbol_color, 1.2))

        # Express the complete continuous-time operator as a fraction. This is
        # immediately readable as a transfer function and avoids displaying
        # ``1/T`` as though it were an annotation unrelated to integration.
        has_saturation: bool = self._saturation_mode != IntegratorSaturationMode.NONE
        if has_saturation:
            fraction_center_x: float = body_rect.center().x() - 8.0
        else:
            fraction_center_x = body_rect.center().x()

        transfer_font: QtGui.QFont = painter.font()
        transfer_font.setPointSizeF(10.0)
        painter.setFont(transfer_font)
        numerator: str
        denominator: str
        if self._scaling_mode == IntegratorScalingMode.GAIN:
            numerator = "K"
            denominator = "s"
        elif self._scaling_mode == IntegratorScalingMode.TIME_CONSTANT:
            numerator = "1"
            denominator = "Ts"
        else:
            numerator = "1"
            denominator = "s"

        fraction_width: float = 20.0
        fraction_left: float = fraction_center_x - fraction_width / 2.0
        fraction_top: float = body_rect.center().y() - 16.0
        numerator_rect: QtCore.QRectF = QtCore.QRectF(
            fraction_left,
            fraction_top,
            fraction_width,
            14.0,
        )
        denominator_rect: QtCore.QRectF = QtCore.QRectF(
            fraction_left,
            fraction_top + 16.0,
            fraction_width,
            14.0,
        )
        painter.drawText(numerator_rect, Qt.AlignmentFlag.AlignCenter, numerator)
        painter.drawLine(
            QtCore.QPointF(fraction_left + 2.0, fraction_top + 15.0),
            QtCore.QPointF(fraction_left + fraction_width - 2.0, fraction_top + 15.0),
        )
        painter.drawText(denominator_rect, Qt.AlignmentFlag.AlignCenter, denominator)

        modifier_font: QtGui.QFont = painter.font()
        modifier_font.setPointSizeF(6.5)
        painter.setFont(modifier_font)

        if self._block_type == BlockType.STARTUP_FREEZE_INTEGRATOR:
            painter.drawText(QtCore.QPointF(body_rect.right() - 15.0, body_rect.bottom() - 6.0), "t0")
        else:
            pass

        # Draw saturation as one continuous characteristic beside the transfer
        # function. Upper and lower modes flatten only the configured end,
        # while two-sided modes flatten both ends.
        curve_left: float = body_rect.right() - 22.0
        curve_right: float = body_rect.right() - 5.0
        curve_middle: float = (curve_left + curve_right) / 2.0
        upper_y: float = body_rect.center().y() - 10.0
        lower_y: float = body_rect.center().y() + 10.0
        if self._saturation_mode == IntegratorSaturationMode.UPPER:
            painter.drawLine(
                QtCore.QPointF(curve_left, lower_y),
                QtCore.QPointF(curve_middle, upper_y),
            )
            painter.drawLine(
                QtCore.QPointF(curve_middle, upper_y),
                QtCore.QPointF(curve_right, upper_y),
            )
        elif self._saturation_mode == IntegratorSaturationMode.LOWER:
            painter.drawLine(
                QtCore.QPointF(curve_left, lower_y),
                QtCore.QPointF(curve_middle, lower_y),
            )
            painter.drawLine(
                QtCore.QPointF(curve_middle, lower_y),
                QtCore.QPointF(curve_right, upper_y),
            )
        elif self._saturation_mode in (
                IntegratorSaturationMode.BOTH,
                IntegratorSaturationMode.SYMMETRIC,
        ):
            painter.drawLine(
                QtCore.QPointF(curve_left, lower_y),
                QtCore.QPointF(curve_middle - 3.0, lower_y),
            )
            painter.drawLine(
                QtCore.QPointF(curve_middle - 3.0, lower_y),
                QtCore.QPointF(curve_middle + 3.0, upper_y),
            )
            painter.drawLine(
                QtCore.QPointF(curve_middle + 3.0, upper_y),
                QtCore.QPointF(curve_right, upper_y),
            )
        else:
            pass
        if self._saturation_mode == IntegratorSaturationMode.SYMMETRIC:
            painter.drawText(QtCore.QPointF(curve_left - 1.0, body_rect.top() + 7.0), "+/-")
        else:
            pass
        if self._scale_bounds_by_gain and self._saturation_mode != IntegratorSaturationMode.NONE:
            painter.drawText(QtCore.QPointF(curve_left, body_rect.bottom() - 2.0), "K")
        else:
            pass

    def paint(
            self,
            painter: QPainter,
            option: QtWidgets.QStyleOptionGraphicsItem,
            widget: Optional[QWidget] = None,
    ) -> None:
        """Paint the dynamic integrator body and its active modifiers.

        :param painter: Painter supplied by Qt.
        :param option: Qt style options for the item.
        :param widget: Optional target widget.
        :return: None.
        """
        rect: QtCore.QRectF = self.rect()
        body_rect: QtCore.QRectF = rect.adjusted(2.0, 2.0, -2.0, -2.0)
        if self._validation_highlighted:
            border_color: QColor = EditorGraphicsCommonFeatures.VALIDATION_HICHLIGHTED_BORDER
        else:
            border_color = (
                EditorGraphicsCommonFeatures.BLOCK_BORDER_SELECTED
                if self.isSelected()
                else self.pen().color()
            )

        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setBrush(self.brush())
        painter.setPen(QPen(border_color, 1.6))
        painter.drawRoundedRect(body_rect, self.RADIUS, self.RADIUS)
        self._draw_integrator_symbol(painter=painter, body_rect=body_rect)
        self._draw_input_annotations(painter=painter)


class DerivativeItem(BlockItem):
    """Dynamic graphics item for every configurable filtered derivative."""

    __slots__ = (
        "_derivative_order",
        "_scaling_mode",
        "_inactive_behavior",
    )

    WIDTH: float = 82.0
    HEIGHT: float = 48.0
    RADIUS: float = 4.0

    def __init__(
            self,
            editor: DynamicBlockEditorGUI,
            var_factory: VarFactory,
            subsys: Block,
            api_object: ALL_DEV_TYPES,
            mode: DynamicSimulationMode,
            name: str,
            position_changed_callback: BlockPositionChangedCallback | None = None,
    ) -> None:
        """Create one derivative whose drawing follows its symbolic structure.

        :param editor: Owning dynamic editor.
        :param var_factory: Factory that owns symbolic variables.
        :param subsys: Configurable derivative block represented by the item.
        :param api_object: Static network device associated with the model.
        :param mode: Dynamic simulation mode.
        :param name: Persistent block name.
        :param position_changed_callback: Callback used to persist movement.
        :return: None.
        """
        BlockItem.__init__(
            self,
            var_factory=var_factory,
            name=name,
            editor=editor,
            mode=mode,
            api_object=api_object,
            position_changed_callback=position_changed_callback,
        )
        self._derivative_order: DerivativeOrder = DerivativeOrder.FIRST
        self._scaling_mode: DerivativeScalingMode = DerivativeScalingMode.UNIT
        self._inactive_behavior: DerivativeInactiveBehavior = DerivativeInactiveBehavior.STRICT
        self.subsys = subsys
        self.name_item.setVisible(False)
        self.refresh_derivative_structure()
        self.build_item()

    def refresh_derivative_structure(self) -> None:
        """Recover visual selections exclusively from persisted metadata.

        :return: None.
        """
        if self.subsys is None:
            return
        else:
            block_model: Block = self.subsys

        # Defaults make missing metadata explicit without deriving choices
        # from state counts, mode markers or symbolic variable names.
        self._derivative_order = DerivativeOrder.FIRST
        self._scaling_mode = DerivativeScalingMode.UNIT
        self._inactive_behavior = DerivativeInactiveBehavior.STRICT

        # The persisted modal configuration is the only source of truth for
        # the selections made in General Structure.
        stored_configuration: object = block_model.modal_template_config
        if isinstance(stored_configuration, dict):
            stored_order: object = stored_configuration.get("order", None)
            stored_scaling: object = stored_configuration.get("scaling", None)
            stored_inactive_behavior: object = stored_configuration.get("non_positive_time", None)
            if isinstance(stored_order, str) and stored_order in DerivativeOrder.__members__:
                self._derivative_order = DerivativeOrder[stored_order]
            else:
                pass
            if isinstance(stored_scaling, str) and stored_scaling in DerivativeScalingMode.__members__:
                self._scaling_mode = DerivativeScalingMode[stored_scaling]
            else:
                pass
            if (
                    isinstance(stored_inactive_behavior, str)
                    and stored_inactive_behavior in DerivativeInactiveBehavior.__members__
            ):
                self._inactive_behavior = DerivativeInactiveBehavior[stored_inactive_behavior]
            else:
                pass
        else:
            pass

    def get_derivative_order(self) -> DerivativeOrder:
        """Return the derivative order represented by the drawing.

        :return: First- or second-order derivative selection.
        """
        return self._derivative_order

    def get_scaling_mode(self) -> DerivativeScalingMode:
        """Return the numerator scaling represented by the drawing.

        :return: Current derivative scaling mode.
        """
        return self._scaling_mode

    def get_inactive_behavior(self) -> DerivativeInactiveBehavior:
        """Return the non-positive-time behavior represented by the drawing.

        :return: Current derivative inactive behavior.
        """
        return self._inactive_behavior

    def get_minimum_block_size(self) -> tuple[float, float]:
        """Return the compact fixed dimensions of the derivative symbol.

        :return: Width and height of the derivative block.
        """
        return self.WIDTH, self.HEIGHT

    def _get_transfer_function_text(self) -> tuple[str, str]:
        """Build the numerator and denominator displayed on the canvas.

        :return: Numerator and denominator text for the selected structure.
        """
        if self._derivative_order == DerivativeOrder.SECOND:
            derivative_term: str = "s²"
            denominator: str = "(1+Ts)²"
        else:
            derivative_term = "s"
            denominator = "1+Ts"

        if self._scaling_mode == DerivativeScalingMode.GAIN:
            numerator: str = f"K{derivative_term}"
        elif self._scaling_mode == DerivativeScalingMode.TIME_CONSTANT:
            numerator = f"T{derivative_term}"
        elif self._scaling_mode == DerivativeScalingMode.GAIN_TIME_CONSTANT:
            numerator = f"KT{derivative_term}"
        elif self._scaling_mode == DerivativeScalingMode.GAIN_DERIVATIVE_TIME:
            numerator = f"KTd{derivative_term}"
        else:
            numerator = derivative_term
        return numerator, denominator

    def _draw_derivative_symbol(self, painter: QPainter, body_rect: QtCore.QRectF) -> None:
        """Draw the selected transfer function and inactive-mode marker.

        :param painter: Painter supplied by Qt.
        :param body_rect: Interior body rectangle.
        :return: None.
        """
        numerator: str
        denominator: str
        numerator, denominator = self._get_transfer_function_text()
        painter.setPen(QPen(self.editor.colors_palet.BLOCK_TITLE, 1.2))
        transfer_font: QtGui.QFont = painter.font()
        transfer_font.setPointSizeF(8.5)
        painter.setFont(transfer_font)

        fraction_width: float = 52.0
        fraction_left: float = body_rect.center().x() - fraction_width / 2.0
        fraction_top: float = body_rect.center().y() - 16.0
        numerator_rect: QtCore.QRectF = QtCore.QRectF(
            fraction_left,
            fraction_top,
            fraction_width,
            14.0,
        )
        denominator_rect: QtCore.QRectF = QtCore.QRectF(
            fraction_left,
            fraction_top + 16.0,
            fraction_width,
            14.0,
        )
        painter.drawText(numerator_rect, Qt.AlignmentFlag.AlignCenter, numerator)
        painter.drawLine(
            QtCore.QPointF(fraction_left + 2.0, fraction_top + 15.0),
            QtCore.QPointF(fraction_left + fraction_width - 2.0, fraction_top + 15.0),
        )
        painter.drawText(denominator_rect, Qt.AlignmentFlag.AlignCenter, denominator)

        marker_text: str
        if self._inactive_behavior == DerivativeInactiveBehavior.ZERO_OUTPUT:
            marker_text = "0"
        elif self._inactive_behavior == DerivativeInactiveBehavior.BYPASS_INPUT:
            marker_text = "B"
        elif self._inactive_behavior == DerivativeInactiveBehavior.FALLBACK_TIME:
            marker_text = "Tf"
        else:
            marker_text = ""
        if len(marker_text) > 0:
            marker_font: QtGui.QFont = painter.font()
            marker_font.setPointSizeF(6.5)
            painter.setFont(marker_font)
            painter.drawText(
                QtCore.QPointF(body_rect.right() - 15.0, body_rect.bottom() - 4.0),
                marker_text,
            )
        else:
            pass

    def paint(
            self,
            painter: QPainter,
            option: QtWidgets.QStyleOptionGraphicsItem,
            widget: Optional[QWidget] = None,
    ) -> None:
        """Paint the dynamic derivative body and selected transfer function.

        :param painter: Painter supplied by Qt.
        :param option: Qt style options for the item.
        :param widget: Optional target widget.
        :return: None.
        """
        rect: QtCore.QRectF = self.rect()
        body_rect: QtCore.QRectF = rect.adjusted(2.0, 2.0, -2.0, -2.0)
        if self._validation_highlighted:
            border_color: QColor = EditorGraphicsCommonFeatures.VALIDATION_HICHLIGHTED_BORDER
        else:
            border_color = (
                EditorGraphicsCommonFeatures.BLOCK_BORDER_SELECTED
                if self.isSelected()
                else self.pen().color()
            )

        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setBrush(self.brush())
        painter.setPen(QPen(border_color, 1.6))
        painter.drawRoundedRect(body_rect, self.RADIUS, self.RADIUS)
        self._draw_derivative_symbol(painter=painter, body_rect=body_rect)


class UnOpItem(BlockItem):
    """Compact graphics item for one unary symbolic operation."""

    __slots__ = ()

    SIZE: float = 40.0
    RADIUS: float = 4.0

    _SYMBOL_TEXT: Dict[BlockType, str] = dict(((BlockType.CONST, "k"), (BlockType.ABS, "|x|"), (BlockType.POWER, "x^y"), (BlockType.SIN, "sin"), (BlockType.COS, "cos"), (BlockType.TAN, "tan"), (BlockType.EXP, "exp"), (BlockType.LOG, "ln"), (BlockType.LOG10, "log"), (BlockType.SQRT, "√"), (BlockType.ASIN, "asin"), (BlockType.ACOS, "acos"), (BlockType.ATAN, "atan"), (BlockType.SINH, "sinh"), (BlockType.COSH, "cosh"), (BlockType.TANH, "tanh"), (BlockType.REAL, "Re"), (BlockType.IMAG, "Im"), (BlockType.CONJ, "z*"), (BlockType.ANGLE, "∠"),))

    def __init__(self,
                 editor: DynamicBlockEditorGUI,
                 var_factory: VarFactory,
                 subsys: Block,
                 api_object: ALL_DEV_TYPES,
                 mode: DynamicSimulationMode,
                 block_type: BlockType,
                 name: str,
                 position_changed_callback: BlockPositionChangedCallback | None = None) -> None:
        """Initialize the graphics object and its interaction state.

        :param editor: Owning dynamic editor.
        :param var_factory: Factory that owns symbolic variables.
        :param subsys: Symbolic block represented by the item.
        :param api_object: Static network device associated with the model.
        :param mode: Dynamic simulation mode.
        :param block_type: Symbolic operation type.
        :param name: Visible block name.
        :param position_changed_callback: Typed callback used to persist movement.
        :return: None.
        """
        super().__init__(
            var_factory=var_factory,
            name=name,
            editor=editor,
            mode=mode,
            api_object=api_object,
            position_changed_callback=position_changed_callback,
        )
        self.subsys = subsys
        self.block_type: BlockType = block_type
        self.name_item.setVisible(False)
        self.build_item()

    def build_item(self) -> None:
        """Build ports, labels, and resize controls from the symbolic block.

        :return: None.
        """
        if self.subsys is None:
            return
        else:
            pass

        n_inputs: int = len(self.subsys.in_vars)
        n_outputs: int = len(self.subsys.out_vars)
        self.inputs = [PortItem(self, self.editor, True, i, n_inputs) for i in range(n_inputs)]
        self.outputs = [PortItem(self, self.editor, False, i, n_outputs) for i in range(n_outputs)]
        for port_item in self.inputs:
            port_item.recolour()
        for port_item in self.outputs:
            port_item.recolour()
        self.refresh_port_metadata()
        self.resize_to_content()

    def get_minimum_block_size(self) -> tuple[float, float]:
        """Compute the minimum dimensions required by ports and labels.

        :return: Value produced by the graphics operation.
        """
        return self.SIZE, self.SIZE

    def resize_to_content(self) -> None:
        """Resize the block to fit its current ports, labels, and title.

        :return: None.
        """
        self.prepareGeometryChange()
        QGraphicsRectItem.setRect(self, 0, 0, self.SIZE, self.SIZE)
        self.update_ports()

    def update_ports(self) -> None:
        """Position ports and labels and refresh their attached connection paths.

        :return: None.
        """
        rect = self.rect()
        center_y = rect.height() / 2.0

        if self.inputs:
            self.inputs[0].set_block_position(0.0, center_y)
        else:
            pass
        for port in self.inputs[1:]:
            port.set_block_position(0.0, center_y)

        if self.outputs:
            self.outputs[0].set_block_position(rect.width(), center_y)
        else:
            pass
        for port in self.outputs[1:]:
            port.set_block_position(rect.width(), center_y)

        port_collection: List[PortItem]
        for port_collection in (self.inputs, self.outputs):
            for port in port_collection:
                if port.connections:
                    conn: ConnectionItem
                    for conn in port.connections:
                        conn.update_path()
                else:
                    pass

    def _draw_center_symbol(self, painter: QPainter, body_rect: QtCore.QRectF) -> None:
        """Draw the unary-operation symbol inside the supplied body rectangle.

        :param painter: Painter supplied by Qt.
        :param body_rect: Value supplied for ``body_rect``.
        :return: None.
        """
        painter.setPen(QPen(self.editor.colors_palet.BLOCK_TITLE, 1.2))

        if self.block_type == BlockType.GAIN:
            triangle = QtGui.QPolygonF(list((QPointF(body_rect.left() + body_rect.width() * 0.33, body_rect.top() + body_rect.height() * 0.25), QPointF(body_rect.left() + body_rect.width() * 0.33, body_rect.bottom() - body_rect.height() * 0.25), QPointF(body_rect.right() - body_rect.width() * 0.25, body_rect.center().y()),)))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawPolygon(triangle)
            return
        else:
            pass

        symbol = self._SYMBOL_TEXT.get(self.block_type, self.block_type.value)
        font = painter.font()
        point_size = 8.5
        if len(symbol) >= 4:
            point_size = 7.0
        elif len(symbol) == 3:
            point_size = 7.6
        else:
            pass
        font.setPointSizeF(point_size)
        painter.setFont(font)
        painter.drawText(body_rect, Qt.AlignmentFlag.AlignCenter, symbol)

    def paint(self,
              painter: QPainter,
              option: QtWidgets.QStyleOptionGraphicsItem,
              widget: Optional[QWidget] = None) -> None:
        """Paint the graphics item using its current palette and interaction state.

        :param painter: Painter supplied by Qt.
        :param option: Qt style options for the item.
        :param widget: Optional target widget.
        :return: None.
        """
        rect: QtCore.QRectF = self.rect()
        body_rect: QtCore.QRectF = rect.adjusted(2, 2, -2, -2)

        if self._validation_highlighted:
            border_color: QColor = EditorGraphicsCommonFeatures.VALIDATION_HICHLIGHTED_BORDER
        else:
            border_color = (
                EditorGraphicsCommonFeatures.BLOCK_BORDER_SELECTED
                if self.isSelected()
                else self.pen().color()
            )

        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setBrush(self.brush())
        painter.setPen(QPen(border_color, 1.6))
        painter.drawRoundedRect(body_rect, self.RADIUS, self.RADIUS)
        self._draw_center_symbol(painter, body_rect)


class RoundBaseArithmeticOpItem(QGraphicsEllipseItem):
    """Circular graphics item for addition and subtraction expressions."""

    __slots__ = ()

    LABEL_OUTSET: float = 5.0

    def __init__(self,
                 subsys: Block,
                 var_factory: VarFactory,
                 block_type: BlockType,
                 editor: DynamicBlockEditorGUI,
                 position_changed_callback: BlockPositionChangedCallback | None = None) -> None:
        """Initialize the graphics object and its interaction state.

        :param subsys: Symbolic block represented by the item.
        :param var_factory: Factory that owns symbolic variables.
        :param block_type: Symbolic operation type.
        :param editor: Owning dynamic editor.
        :param position_changed_callback: Typed callback used to persist movement.
        :return: None.
        """
        # A diameter of two port rows puts the four ports, at the centre
        # height and width, on the grid when the centre is on it.
        size = 2.0 * EditorGraphicsCommonFeatures.BLOCK_PORT_ROW_HEIGHT
        super().__init__(-size / 2, -size / 2, size, size)
        self.block_type: BlockType = block_type
        self.subsys: Block = subsys
        self.var_factory: VarFactory = var_factory
        self.editor: DynamicBlockEditorGUI = editor
        self.position_changed_callback: BlockPositionChangedCallback | None = position_changed_callback
        self.inputs: List[PortItem] = list()
        self.outputs: List[PortItem] = list()
        self.input_labels: List[QGraphicsTextItem] = list()
        self._input_signs: List[str] = list()

        n_inputs = len(self.subsys.in_vars)
        if n_inputs > 3:
            raise ValueError("SumItem only supports up to 3 input ports")
        else:
            pass
        n_outputs = len(self.subsys.out_vars)

        for i in range(n_inputs):
            port = PortItem(self, self.editor, True, i, n_inputs)
            port.recolour()
            self.inputs.append(port)
            label = QGraphicsTextItem("", self)
            self.input_labels.append(label)

        for i in range(n_outputs):
            port = PortItem(self, self.editor, False, i, n_outputs)
            port.recolour()
            self.outputs.append(port)

        self._analyze_input_signs()
        self.update_ports()
        self.setZValue(2)
        self.setFlags(
            QGraphicsItem.GraphicsItemFlag.ItemIsMovable |
            QGraphicsItem.GraphicsItemFlag.ItemIsSelectable |
            QGraphicsItem.GraphicsItemFlag.ItemSendsScenePositionChanges
        )
        self.setAcceptHoverEvents(True)
        self._last_valid_pos: QPointF = QPointF(self.pos())

    def recolour_mode(self) -> None:
        """Apply the active editor palette to this graphics item.

        :return: None.
        """
        for label in self.input_labels:
            label.setDefaultTextColor(self.editor.colors_palet.BLOCK_TITLE)
        self.setBrush(QBrush(self.editor.colors_palet.BLOCK_FILL))
        self.setPen(QPen(self.editor.colors_palet.BLOCK_BORDER, 1))

    def recolour(self, use_custom_color: bool = False) -> None:
        """Refresh this graphics item unless a custom colour must be preserved.

        :param use_custom_color: Whether an existing custom colour is preserved.
        :return: None.
        """
        if use_custom_color:
            pass
        else:
            self.recolour_mode()

    def _walk_sum_expr(self, expr: Expr, sign: int, result: Dict[int, int]) -> None:
        """Traverse a symbolic sum and record the effective sign of each variable.

        :param expr: Symbolic expression being traversed.
        :param sign: Effective arithmetic sign.
        :param result: Mutable variable-sign lookup.
        :return: None.
        """
        if isinstance(expr, Var):
            result[expr.uid] = sign
        elif isinstance(expr, BinOp):
            if expr.op == "+":
                self._walk_sum_expr(expr.left, sign, result)
                self._walk_sum_expr(expr.right, sign, result)
            elif expr.op == "-":
                self._walk_sum_expr(expr.left, sign, result)
                self._walk_sum_expr(expr.right, -sign, result)
            else:
                pass
        elif isinstance(expr, UnOp):
            if expr.op == "-":
                self._walk_sum_expr(expr.operand, -sign, result)
            else:
                pass
        else:
            pass

    def _walk_product_expr(self, expr: Expr, label: str, result: Dict[int, str]) -> None:
        """Traverse a symbolic product and record numerator or denominator placement.

        :param expr: Symbolic expression being traversed.
        :param label: Value supplied for ``label``.
        :param result: Mutable variable-sign lookup.
        :return: None.
        """
        if isinstance(expr, Var):
            result[expr.uid] = label
        elif isinstance(expr, BinOp):
            if expr.op == "*":
                self._walk_product_expr(expr.left, "x", result)
                self._walk_product_expr(expr.right, "x", result)
            elif expr.op == "/":
                self._walk_product_expr(expr.left, "x", result)
                self._walk_product_expr(expr.right, "/", result)
            else:
                pass
        elif isinstance(expr, UnOp):
            self._walk_product_expr(expr.operand, label, result)
        else:
            pass

    def _analyze_input_signs(self) -> None:
        """Derive the sign or division marker displayed beside every input.

        :return: None.
        """
        self._input_signs = list()
        if not self.subsys.algebraic_eqs:
            return
        else:
            pass

        eq = self.subsys.algebraic_eqs[0]
        if not isinstance(eq, BinOp) or eq.op != "-":
            return
        else:
            pass

        out_var = self.subsys.algebraic_vars[0]

        if isinstance(eq.left, Var) and eq.left.uid == out_var.uid:
            expr = eq.right
        elif isinstance(eq.right, Var) and eq.right.uid == out_var.uid:
            expr = eq.left
        else:
            expr = eq.right

        if self.block_type == BlockType.SUM:
            sign_map: Dict[int, int] = dict()
            self._walk_sum_expr(expr, 1, sign_map)
            for var in self.subsys.in_vars:
                s = sign_map.get(var.uid, 1)
                self._input_signs.append("+" if s >= 0 else "-")

        elif self.block_type == BlockType.PRODUCT:
            label_map: Dict[int, str] = dict()
            self._walk_product_expr(expr, "x", label_map)
            for var in self.subsys.in_vars:
                self._input_signs.append(label_map.get(var.uid, "x"))
        else:
            pass

    def _get_label_outset_offset(self, port: PortItem) -> QPointF:
        """Compute the horizontal offset needed by an exterior input marker.

        :param port: Value supplied for ``port``.
        :return: Value produced by the graphics operation.
        """
        rect = self.rect()
        cx = rect.center().x()
        cy = rect.center().y()
        dx = port.pos().x() - cx
        dy = port.pos().y() - cy
        length = math.sqrt(dx * dx + dy * dy)
        if length < 1e-6:
            return QPointF(0, 0)
        else:
            pass
        return QPointF(dx / length * self.LABEL_OUTSET,
                       dy / length * self.LABEL_OUTSET)

    def refresh_port_metadata(self) -> None:
        """Synchronize visible port variables, labels, and tooltips.

        :return: None.
        """
        if self.subsys is not None:
            i: int
            port: PortItem
            label_item: QGraphicsTextItem
            variable_name: str
            for i, port in enumerate(self.inputs):
                port.base_var = self.subsys.in_vars[i]
                variable_name = self.subsys.in_vars[i].name
                port.setToolTip(_build_port_tooltip("Input", i, variable_name))

            for i, port in enumerate(self.outputs):
                port.base_var = self.subsys.out_vars[i]
                variable_name = self.subsys.out_vars[i].name
                port.setToolTip(_build_port_tooltip("Output", i, variable_name))

        else:
            pass

    def update_ports(self) -> None:
        """Position ports and labels and refresh their attached connection paths.

        :return: None.
        """
        rect = self.rect()
        cx = rect.center().x()
        cy = rect.center().y()
        top = rect.top()
        left = rect.left()
        bottom = rect.bottom()
        right = rect.right()

        n_inputs = len(self.inputs)

        if n_inputs == 1:
            self.inputs[0].setRotation(0)
            self.inputs[0].set_block_position(left, cy)
        elif n_inputs == 2:
            self.inputs[0].setRotation(90)
            self.inputs[0].set_block_position(cx, top)
            self.inputs[1].setRotation(0)
            self.inputs[1].set_block_position(left, cy)
        elif n_inputs == 3:
            self.inputs[0].setRotation(90)
            self.inputs[0].set_block_position(cx, top)
            self.inputs[1].setRotation(0)
            self.inputs[1].set_block_position(left, cy)
            self.inputs[2].setRotation(-90)
            self.inputs[2].set_block_position(cx, bottom)
        else:
            pass

        for i, port in enumerate(self.outputs):
            port.setRotation(0)
            port.set_block_position(right, cy)

        for i, label in enumerate(self.input_labels):
            if i < len(self._input_signs):
                label.setPlainText(self._input_signs[i])
            else:
                pass
            port = self.inputs[i]

            rect = label.boundingRect()
            center = port.pos() - self._get_label_outset_offset(port)
            label.setPos(
                center.x() - rect.width() / 2,
                center.y() - rect.height() / 2,
            )

    def paint(self,
              painter: QPainter,
              option: QtWidgets.QStyleOptionGraphicsItem,
              widget: Optional[QWidget] = None) -> None:
        """Paint the graphics item using its current palette and interaction state.

        :param painter: Painter supplied by Qt.
        :param option: Qt style options for the item.
        :param widget: Optional target widget.
        :return: None.
        """
        rect: QtCore.QRectF = self.rect()
        border_color: QColor = (
            EditorGraphicsCommonFeatures.BLOCK_BORDER_SELECTED
            if self.isSelected()
            else self.pen().color()
        )

        # Arithmetic blocks use a custom painter, so their selection outline
        # must be resolved explicitly just like the other block item classes.
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setBrush(self.brush())
        painter.setPen(QPen(border_color, 1.6))
        painter.drawEllipse(rect)

    def mousePressEvent(self, event: QtWidgets.QGraphicsSceneMouseEvent) -> None:
        """Handle a graphics-scene mouse press for this item.

        :param event: Incoming Qt graphics event.
        :return: None.
        """
        if event.button() == Qt.MouseButton.LeftButton:
            _notify_block_item_manual_route_drag(self, started=True)
        else:
            pass
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event: QtWidgets.QGraphicsSceneMouseEvent) -> None:
        """Finalize the current graphics interaction after mouse release.

        :param event: Incoming Qt graphics event.
        :return: None.
        """
        super().mouseReleaseEvent(event)
        _complete_block_drag(self)

    def mouseDoubleClickEvent(self, event: QtWidgets.QGraphicsSceneMouseEvent) -> None:
        """
        Open the modal properties editor for a compact arithmetic block.

        :param event: Incoming Qt event.
        :return: None.
        """
        if event.button() == Qt.MouseButton.LeftButton:
            self.editor.request_open_block_properties(self.subsys)
            event.accept()
        else:
            super().mouseDoubleClickEvent(event)

    def itemChange(self, change: QGraphicsItem.GraphicsItemChange, value: object) -> object:
        """Process one Qt graphics-item state change and propagate dependent geometry.

        :param change: Qt graphics-item change kind.
        :param value: Opaque value associated with the Qt change.
        :return: Value produced by the graphics operation.
        """
        value = _handle_block_item_change(self, change, value)
        if change == QGraphicsItem.GraphicsItemChange.ItemPositionChange and isinstance(value, QPointF):
            if self.position_changed_callback is not None:
                self.position_changed_callback(value.x(), value.y())
            else:
                pass
            port_collection: List[PortItem]
            for port_collection in (self.inputs, self.outputs):
                for port in port_collection:
                    if port.connections:
                        for conn in port.connections:
                            conn.update_path()
                    else:
                        pass
            return super().itemChange(change, value)
        else:
            return super().itemChange(change, value)


class RectBaseArithmeticOpItem(QGraphicsRectItem):
    """Rectangular graphics item for product and division expressions."""

    __slots__ = ()

    def __init__(self,
                 subsys: Block,
                 var_factory: VarFactory,
                 block_type: BlockType,
                 editor: DynamicBlockEditorGUI,
                 position_changed_callback: BlockPositionChangedCallback | None = None) -> None:
        """Initialize the graphics object and its interaction state.

        :param subsys: Symbolic block represented by the item.
        :param var_factory: Factory that owns symbolic variables.
        :param block_type: Symbolic operation type.
        :param editor: Owning dynamic editor.
        :param position_changed_callback: Typed callback used to persist movement.
        :return: None.
        """
        n_inputs: int = len(subsys.in_vars)
        n_outputs: int = len(subsys.out_vars)
        width: float = 50.0
        canonical_port_grid_height: float = max(
            EditorGraphicsCommonFeatures.BLOCK_MIN_HEIGHT,
            EditorGraphicsCommonFeatures.BLOCK_HEADER_HEIGHT
            + EditorGraphicsCommonFeatures.BLOCK_PORT_SECTION_PADDING
            + float(max(n_inputs, 1)) * EditorGraphicsCommonFeatures.BLOCK_PORT_ROW_HEIGHT,
        )
        # Arithmetic blocks may need extra room for their operator labels, but
        # they must never be shorter than the canonical multi-port grid.
        height: float = max(60.0, float(n_inputs) * 28.0, canonical_port_grid_height)
        width, height = fit_block_size_to_grid(width=width, height=height)
        super().__init__(0, 0, width, height)
        self.block_type: BlockType = block_type
        self.subsys: Block = subsys
        self.var_factory: VarFactory = var_factory
        self.editor: DynamicBlockEditorGUI = editor
        self.position_changed_callback: BlockPositionChangedCallback | None = position_changed_callback
        self.inputs: List[PortItem] = list()
        self.outputs: List[PortItem] = list()
        self.input_labels: List[QGraphicsTextItem] = list()
        self._input_signs: List[str] = list()

        for i in range(n_inputs):
            port = PortItem(self, self.editor, True, i, n_inputs)
            port.recolour()
            self.inputs.append(port)

            label = QGraphicsTextItem("", self)
            label.setDefaultTextColor(QColor("#173042"))
            self.input_labels.append(label)

        for i in range(n_outputs):
            port = PortItem(self, self.editor, False, i, n_outputs)
            self.outputs.append(port)
            port.recolour()

        self._analyze_input_signs()
        self.update_ports()

        self.setZValue(2)
        self.setFlags(
            QGraphicsItem.GraphicsItemFlag.ItemIsMovable |
            QGraphicsItem.GraphicsItemFlag.ItemIsSelectable |
            QGraphicsItem.GraphicsItemFlag.ItemSendsScenePositionChanges
        )
        self.setAcceptHoverEvents(True)
        self._last_valid_pos: QPointF = QPointF(self.pos())

    def recolour_mode(self) -> None:
        """Apply the active editor palette to this graphics item.

        :return: None.
        """
        for label in self.input_labels:
            label.setDefaultTextColor(self.editor.colors_palet.BLOCK_TITLE)
        self.setBrush(QBrush(self.editor.colors_palet.BLOCK_FILL))
        self.setPen(QPen(self.editor.colors_palet.BLOCK_BORDER, 1))

    def recolour(self, use_custom_color: bool = False) -> None:
        """Refresh this graphics item unless a custom colour must be preserved.

        :param use_custom_color: Whether an existing custom colour is preserved.
        :return: None.
        """
        if use_custom_color:
            pass
        else:
            self.recolour_mode()

    def _walk_sum_expr(self, expr: Expr, sign: int, result: Dict[int, int]) -> None:
        """Traverse a symbolic sum and record the effective sign of each variable.

        :param expr: Symbolic expression being traversed.
        :param sign: Effective arithmetic sign.
        :param result: Mutable variable-sign lookup.
        :return: None.
        """
        if isinstance(expr, Var):
            result[expr.uid] = sign
        elif isinstance(expr, BinOp):
            if expr.op == "+":
                self._walk_sum_expr(expr.left, sign, result)
                self._walk_sum_expr(expr.right, sign, result)
            elif expr.op == "-":
                self._walk_sum_expr(expr.left, sign, result)
                self._walk_sum_expr(expr.right, -sign, result)
            else:
                pass
        elif isinstance(expr, UnOp):
            if expr.op == "-":
                self._walk_sum_expr(expr.operand, -sign, result)
            else:
                pass
        else:
            pass

    def _walk_product_expr(self, expr: Expr, label: str, result: Dict[int, str]) -> None:
        """Traverse a symbolic product and record numerator or denominator placement.

        :param expr: Symbolic expression being traversed.
        :param label: Value supplied for ``label``.
        :param result: Mutable variable-sign lookup.
        :return: None.
        """
        if isinstance(expr, Var):
            result[expr.uid] = label
        elif isinstance(expr, BinOp):
            if expr.op == "*":
                self._walk_product_expr(expr.left, "x", result)
                self._walk_product_expr(expr.right, "x", result)
            elif expr.op == "/":
                self._walk_product_expr(expr.left, "x", result)
                self._walk_product_expr(expr.right, "/", result)
            else:
                pass
        elif isinstance(expr, UnOp):
            self._walk_product_expr(expr.operand, label, result)
        else:
            pass

    def _analyze_input_signs(self) -> None:
        """Derive the sign or division marker displayed beside every input.

        :return: None.
        """
        self._input_signs = list()
        if not self.subsys.algebraic_eqs:
            return
        else:
            pass

        eq = self.subsys.algebraic_eqs[0]
        if not isinstance(eq, BinOp) or eq.op != "-":
            return
        else:
            pass

        out_var = self.subsys.algebraic_vars[0]

        if isinstance(eq.left, Var) and eq.left.uid == out_var.uid:
            expr = eq.right
        elif isinstance(eq.right, Var) and eq.right.uid == out_var.uid:
            expr = eq.left
        else:
            expr = eq.right

        if self.block_type == BlockType.SUM:
            sign_map: Dict[int, int] = dict()
            self._walk_sum_expr(expr, 1, sign_map)
            for var in self.subsys.in_vars:
                s = sign_map.get(var.uid, 1)
                self._input_signs.append("+" if s >= 0 else "-")

        elif self.block_type == BlockType.PRODUCT:
            label_map: Dict[int, str] = dict()
            self._walk_product_expr(expr, "x", label_map)
            for var in self.subsys.in_vars:
                self._input_signs.append(label_map.get(var.uid, "x"))
        else:
            pass

    def refresh_port_metadata(self) -> None:
        """Synchronize visible port variables, labels, and tooltips.

        :return: None.
        """
        if self.subsys is not None:
            i: int
            port: PortItem
            label_item: QGraphicsTextItem
            variable_name: str
            for i, port in enumerate(self.inputs):
                port.base_var = self.subsys.in_vars[i]
                variable_name = self.subsys.in_vars[i].name
                port.setToolTip(_build_port_tooltip("Input", i, variable_name))

            for i, port in enumerate(self.outputs):
                port.base_var = self.subsys.out_vars[i]
                variable_name = self.subsys.out_vars[i].name
                port.setToolTip(_build_port_tooltip("Output", i, variable_name))

        else:
            pass

    def update_ports(self) -> None:
        """Position ports and labels and refresh their attached connection paths.

        :return: None.
        """
        rect: QtCore.QRectF = self.rect()
        w: float = rect.width()
        h: float = rect.height()
        n_inputs: int = len(self.inputs)
        canonical_port_grid_height: float = max(
            EditorGraphicsCommonFeatures.BLOCK_MIN_HEIGHT,
            EditorGraphicsCommonFeatures.BLOCK_HEADER_HEIGHT
            + EditorGraphicsCommonFeatures.BLOCK_PORT_SECTION_PADDING
            + float(max(n_inputs, 1)) * EditorGraphicsCommonFeatures.BLOCK_PORT_ROW_HEIGHT,
        )
        port_grid_top: float = (h - canonical_port_grid_height) / 2.0

        for i, port in enumerate(self.inputs):
            # Centre the canonical grid inside a potentially taller arithmetic
            # body so the port ordinates still match a generic peer block.
            spacing: float = canonical_port_grid_height / float(n_inputs + 1)
            port.setRotation(0)
            port.set_block_position(0, port_grid_top + spacing * float(i + 1))

        for i, port in enumerate(self.outputs):
            port.setRotation(0)
            port.set_block_position(w, h / 2)

        for i, label in enumerate(self.input_labels):
            if i < len(self._input_signs):
                label.setPlainText(self._input_signs[i])
            else:
                pass
            port = self.inputs[i]
            tw = label.boundingRect().width()
            th = label.boundingRect().height()
            label.setPos(port.pos().x() + 2.0, port.pos().y() - th / 2)

    def paint(self,
              painter: QPainter,
              option: QtWidgets.QStyleOptionGraphicsItem,
              widget: Optional[QWidget] = None) -> None:
        """Paint the graphics item using its current palette and interaction state.

        :param painter: Painter supplied by Qt.
        :param option: Qt style options for the item.
        :param widget: Optional target widget.
        :return: None.
        """
        rect: QtCore.QRectF = self.rect()
        border_color: QColor = (
            EditorGraphicsCommonFeatures.BLOCK_BORDER_SELECTED
            if self.isSelected()
            else self.pen().color()
        )

        # Keep the large-input arithmetic representation visually consistent
        # with both the round arithmetic item and the regular block items.
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setBrush(self.brush())
        painter.setPen(QPen(border_color, 1.6))
        painter.drawRoundedRect(rect, 6.0, 6.0)

    def mousePressEvent(self, event: QtWidgets.QGraphicsSceneMouseEvent) -> None:
        """Handle a graphics-scene mouse press for this item.

        :param event: Incoming Qt graphics event.
        :return: None.
        """
        if event.button() == Qt.MouseButton.LeftButton:
            _notify_block_item_manual_route_drag(self, started=True)
        else:
            pass
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event: QtWidgets.QGraphicsSceneMouseEvent) -> None:
        """Finalize the current graphics interaction after mouse release.

        :param event: Incoming Qt graphics event.
        :return: None.
        """
        super().mouseReleaseEvent(event)
        _complete_block_drag(self)

    def mouseDoubleClickEvent(self, event: QtWidgets.QGraphicsSceneMouseEvent) -> None:
        """
        Open the modal properties editor for an arithmetic block.

        :param event: Incoming Qt event.
        :return: None.
        """
        if event.button() == Qt.MouseButton.LeftButton:
            self.editor.request_open_block_properties(self.subsys)
            event.accept()
        else:
            super().mouseDoubleClickEvent(event)

    def itemChange(self, change: QGraphicsItem.GraphicsItemChange, value: object) -> object:
        """Process one Qt graphics-item state change and propagate dependent geometry.

        :param change: Qt graphics-item change kind.
        :param value: Opaque value associated with the Qt change.
        :return: Value produced by the graphics operation.
        """
        value = _handle_block_item_change(self, change, value)
        if change == QGraphicsItem.GraphicsItemChange.ItemPositionChange and isinstance(value, QPointF):
            if self.position_changed_callback is not None:
                self.position_changed_callback(value.x(), value.y())
            else:
                pass
            port_collection: List[PortItem]
            for port_collection in (self.inputs, self.outputs):
                for port in port_collection:
                    if port.connections:
                        for conn in port.connections:
                            conn.update_path()
                    else:
                        pass
            return super().itemChange(change, value)
        else:
            return super().itemChange(change, value)


class GraphicsView(QGraphicsView):
    """Graphics view providing zoom, pan, and fit-to-content interactions."""

    __slots__ = (
        "_panning",
        "_pan_start",
        "_pan_button",
    )

    ZOOM_FACTOR: float = 1.15
    SCENE_MARGIN_FACTOR: float = 0.10
    MINIMUM_SCENE_MARGIN: float = 50.0
    BLOCK_CONTENT_TYPES: tuple[type[QGraphicsItem], ...] = (
        BlockItem,
        GenericBlockItem,
        PairedItem,
        MeasurementsItem,
        UnOpItem,
        RoundBaseArithmeticOpItem,
        RectBaseArithmeticOpItem,
    )

    def __init__(self, scene: QGraphicsScene) -> None:
        """Initialize the graphics object and its interaction state.

        :param scene: Graphics scene displayed by the view.
        :return: None.
        """
        super().__init__(scene)
        self.setRenderHints(self.renderHints() | QPainter.RenderHint.Antialiasing)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setDragMode(QGraphicsView.DragMode.NoDrag)
        self.setRubberBandSelectionMode(Qt.ItemSelectionMode.IntersectsItemShape)
        self._panning: bool = False
        self._pan_start: QPointF = QPointF()
        self._pan_button: Qt.MouseButton = Qt.MouseButton.NoButton

    def get_block_content_rect(self) -> QtCore.QRectF:
        """Return the combined scene bounds of every stable block item.

        Connections, ports, elbows and temporary routing graphics are excluded
        so their geometry cannot change the navigable canvas limits.

        :return: Combined block rectangle, or a null rectangle when empty.
        """
        content_rect: QtCore.QRectF = QtCore.QRectF()
        scene: QGraphicsScene | None = self.scene()
        if scene is not None:
            item: QGraphicsItem
            for item in scene.items():
                if isinstance(item, self.BLOCK_CONTENT_TYPES):
                    item_rect: QtCore.QRectF = item.sceneBoundingRect()
                    if content_rect.isNull():
                        content_rect = item_rect
                    else:
                        content_rect = content_rect.united(item_rect)
                else:
                    pass
        else:
            pass
        return content_rect

    def expand_scene_rect_to_blocks(self) -> None:
        """Expand the navigable scene rectangle to contain every block.

        The existing scene rectangle is preserved so adding or moving a block
        cannot unexpectedly discard an area that the user can currently visit.
        This operation changes neither the view transform nor its scroll value.

        :return: None.
        """
        scene: QGraphicsScene | None = self.scene()
        content_rect: QtCore.QRectF = self.get_block_content_rect()
        if scene is not None and not content_rect.isNull():
            margin_x: float = max(
                content_rect.width() * self.SCENE_MARGIN_FACTOR,
                self.MINIMUM_SCENE_MARGIN,
            )
            margin_y: float = max(
                content_rect.height() * self.SCENE_MARGIN_FACTOR,
                self.MINIMUM_SCENE_MARGIN,
            )
            required_rect: QtCore.QRectF = content_rect.adjusted(
                -margin_x,
                -margin_y,
                margin_x,
                margin_y,
            )
            current_rect: QtCore.QRectF = scene.sceneRect()
            if current_rect.isNull():
                expanded_rect: QtCore.QRectF = required_rect
            else:
                expanded_rect = current_rect.united(required_rect)
            scene.setSceneRect(expanded_rect)
        else:
            pass

    def wheelEvent(self, event: QtGui.QWheelEvent) -> None:
        """Convert the mouse-wheel direction into a scene zoom operation.

        :param event: Incoming Qt graphics event.
        :return: None.
        """
        self.apply_zoom(event.angleDelta().y() > 0)

    def mousePressEvent(self, event: QtGui.QMouseEvent) -> None:
        """Handle a graphics-scene mouse press for this item.

        :param event: Incoming Qt graphics event.
        :return: None.
        """
        if self._should_start_canvas_pan(event=event):
            self._start_canvas_pan(event=event)
        else:
            if event.button() == Qt.MouseButton.LeftButton and bool(
                    event.modifiers() & Qt.KeyboardModifier.ControlModifier):
                self.setDragMode(QGraphicsView.DragMode.RubberBandDrag)
            else:
                self.setDragMode(QGraphicsView.DragMode.NoDrag)
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QtGui.QMouseEvent) -> None:
        """Handle pointer movement for dragging or resizing this item.

        :param event: Incoming Qt graphics event.
        :return: None.
        """
        if self._panning:
            delta: QPointF = event.position() - self._pan_start
            self._pan_start = event.position()
            self.horizontalScrollBar().setValue(int(self.horizontalScrollBar().value() - delta.x()))
            self.verticalScrollBar().setValue(int(self.verticalScrollBar().value() - delta.y()))
        else:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QtGui.QMouseEvent) -> None:
        """Finalize the current graphics interaction after mouse release.

        :param event: Incoming Qt graphics event.
        :return: None.
        """
        if self._panning and event.button() == self._pan_button:
            self._stop_canvas_pan()
        else:
            super().mouseReleaseEvent(event)
            self.setDragMode(QGraphicsView.DragMode.NoDrag)

    def _should_start_canvas_pan(self, event: QtGui.QMouseEvent) -> bool:
        """Return whether this mouse press should pan the canvas.

        :param event: Incoming Qt graphics event.
        :return: ``True`` when the press should begin viewport panning.
        """
        item_under_pointer: QGraphicsItem | None = self.itemAt(event.position().toPoint())
        has_scrollable_area: bool = (
            self.horizontalScrollBar().maximum() > self.horizontalScrollBar().minimum()
            or self.verticalScrollBar().maximum() > self.verticalScrollBar().minimum()
        )
        if event.button() == Qt.MouseButton.MiddleButton:
            should_start: bool = True
        elif (
                event.button() == Qt.MouseButton.LeftButton
                and event.modifiers() == Qt.KeyboardModifier.NoModifier
                and item_under_pointer is None
                and has_scrollable_area
        ):
            should_start = True
        else:
            should_start = False

        return should_start

    def _start_canvas_pan(self, event: QtGui.QMouseEvent) -> None:
        """Begin panning the canvas from one mouse press.

        :param event: Mouse press starting the pan.
        :return: None.
        """
        self._panning = True
        self._pan_start = event.position()
        self._pan_button = event.button()
        self.setDragMode(QGraphicsView.DragMode.NoDrag)
        self.setCursor(Qt.CursorShape.ClosedHandCursor)
        event.accept()

    def _stop_canvas_pan(self) -> None:
        """End the active canvas pan interaction.

        :return: None.
        """
        self._panning = False
        self._pan_button = Qt.MouseButton.NoButton
        self.setCursor(Qt.CursorShape.ArrowCursor)
        self.setDragMode(QGraphicsView.DragMode.NoDrag)

    def apply_zoom(self, zoom_in: bool) -> None:
        """Scale the view around the pointer in the requested direction.

        :param zoom_in: Whether to zoom in instead of out.
        :return: None.
        """
        zoom_factor: float = self.ZOOM_FACTOR if zoom_in else 1.0 / self.ZOOM_FACTOR
        self.scale(zoom_factor, zoom_factor)

    def zoom_in(self) -> None:
        """Increase the current graphics-view scale by one step.

        :return: None.
        """
        self.apply_zoom(True)

    def zoom_out(self) -> None:
        """Decrease the current graphics-view scale by one step.

        :return: None.
        """
        self.apply_zoom(False)

    def center_items(self) -> None:
        """Fit all diagram blocks inside the current viewport.

        :return: None.
        """
        scene: QGraphicsScene | None = self.scene()
        target_items: List[QGraphicsItem] = list()
        if scene is not None:
            item: QGraphicsItem
            for item in scene.items():
                if isinstance(item, self.BLOCK_CONTENT_TYPES):
                    target_items.append(item)
                else:
                    pass
        else:
            pass

        if len(target_items) > 0:
            target_rect: QtCore.QRectF = QtCore.QRectF()
            item: QGraphicsItem
            for item in target_items:
                if target_rect.isNull():
                    target_rect = item.sceneBoundingRect()
                else:
                    target_rect = target_rect.united(item.sceneBoundingRect())

            margin_x = max(target_rect.width() * 0.08, 30.0)
            margin_y = max(target_rect.height() * 0.08, 30.0)
            target_rect = target_rect.adjusted(-margin_x, -margin_y, margin_x, margin_y)

            # Scroll ranges must contain the target before fitInView computes
            # the transform and center needed to expose it in the viewport.
            self.expand_scene_rect_to_blocks()
            self.fitInView(target_rect, Qt.AspectRatioMode.KeepAspectRatio)
        else:
            pass


class DiagramScene(QGraphicsScene):
    """Scene coordinating block selection, wiring, and context actions."""

    __slots__ = ("_block_items_by_uid", "_attracting_port")

    def __init__(self, editor: "DynamicBlockEditorGUI") -> None:
        """Initialize the graphics object and its interaction state.

        :param editor: Owning dynamic editor.
        :return: None.
        """
        super().__init__()
        self.editor: DynamicBlockEditorGUI | None = editor
        self.temp_line: QGraphicsPathItem | None = None
        self.source_port: PortItem | BranchingItem | None = None
        # Free input that the wire being drawn snaps to, if any.
        self._attracting_port: PortItem | None = None
        self.context_item: BlockItem | GenericBlockItem | ConnectionItem | RoundBaseArithmeticOpItem | RectBaseArithmeticOpItem | PairedItem | None = None
        self.context_item: BlockItem | GenericBlockItem | ConnectionItem | RoundBaseArithmeticOpItem | RectBaseArithmeticOpItem | PairedItem | UnOpItem | MeasurementsItem | None = None
        # Qt owns the native scene items, while this index deliberately owns
        # their Python wrappers.  Keeping both ownership paths explicit avoids
        # collection of Python-defined QGraphicsItem subclasses while their
        # native counterparts are still expected to be visible in the scene.
        self._block_items_by_uid: Dict[int, QGraphicsItem] = dict()

    def drawBackground(self, painter: QPainter, rect: QtCore.QRectF) -> None:
        """Draw the diagram grid, when enabled, over the exposed part of the scene.

        Only the exposed rectangle is painted, so the grid costs nothing outside
        the viewport. When zoomed out the drawn spacing doubles until dots are
        at least 8 px apart on screen; snapping keeps the configured spacing.

        :param painter: Scene painter.
        :param rect: Exposed scene rectangle.
        :return: None.
        """
        super().drawBackground(painter, rect)
        if self.editor is not None and self.editor.diagram.grid_enabled:
            spacing: float = EditorGraphicsCommonFeatures.GRID_SPACING
            level: float = QtWidgets.QStyleOptionGraphicsItem.levelOfDetailFromTransform(painter.worldTransform())
            if level > 0.0:
                # Thin the drawn grid so dots never merge into a solid tone.
                while spacing * level < 8.0:
                    spacing *= 2.0

                # Grid indices whose points fall inside the exposed rectangle.
                first_x: int = math.ceil(rect.left() / spacing)
                last_x: int = math.floor(rect.right() / spacing)
                first_y: int = math.ceil(rect.top() / spacing)
                last_y: int = math.floor(rect.bottom() / spacing)
                points: List[QPointF] = list()
                x_index: int
                y_index: int
                for x_index in range(first_x, last_x + 1):
                    for y_index in range(first_y, last_y + 1):
                        points.append(QPointF(x_index * spacing, y_index * spacing))

                # A cosmetic pen keeps every dot the same size at any zoom.
                painter.save()
                pen: QPen = QPen(self.editor.colors_palet.GRID_DOT_COLOR)
                pen.setCosmetic(True)
                pen.setWidth(2)
                painter.setPen(pen)
                painter.drawPoints(points)
                painter.restore()
            else:
                pass
        else:
            pass

    def add_block_item(self, block_uid: int, item: QGraphicsItem) -> None:
        """Add one root block item and retain its Python wrapper.

        :param block_uid: Stable identifier of the represented symbolic block.
        :param item: Root graphics item to add to this scene.
        :return: None.
        """
        self.addItem(item)
        self._block_items_by_uid[block_uid] = item

        # Include items that were positioned before entering the scene. Items
        # positioned afterwards are covered by ItemPositionHasChanged.
        view: QGraphicsView
        for view in self.views():
            if isinstance(view, GraphicsView):
                view.expand_scene_rect_to_blocks()
            else:
                pass

    def remove_block_item(self, block_uid: int, item: QGraphicsItem) -> None:
        """Remove one root block item from both ownership registries.

        :param block_uid: Stable identifier of the represented symbolic block.
        :param item: Root graphics item being removed.
        :return: None.
        """
        registered_item: QGraphicsItem | None = self._block_items_by_uid.get(block_uid, None)
        if registered_item is item:
            del self._block_items_by_uid[block_uid]
        else:
            pass

        if item.scene() is self:
            self.removeItem(item)
        else:
            pass

    def get_block_item(self, block_uid: int) -> QGraphicsItem | None:
        """Return the retained graphics item for one symbolic block.

        :param block_uid: Stable identifier of the represented symbolic block.
        :return: Registered root item, or ``None`` when it is not materialized.
        """
        return self._block_items_by_uid.get(block_uid, None)

    def clear_block_items(self) -> None:
        """Clear native scene contents and every retained block wrapper.

        :return: None.
        """
        # Release the explicit wrappers before Qt deletes their native items so
        # both ownership registries describe the same empty scene throughout
        # reconstruction and final disposal.
        self._block_items_by_uid.clear()
        self.clear()

    def prepare_to_delete(self) -> None:
        """
        Break Python references between scene items before Qt destroys them.

        ``QGraphicsScene.clear()`` deletes its C++ items immediately.  The
        corresponding Python wrappers can nevertheless remain alive when the
        editor graph contains cycles such as ``port -> connection -> port`` or
        ``item -> editor -> scene``.  If cyclic garbage collection later
        finalizes one of those stale wrappers, PySide can attempt to touch an
        already-deleted C++ object.  Detaching the graph first gives Qt and
        Python the same destruction order.

        :return: None.
        """
        scene_items: list[QGraphicsItem] = list(self.items())

        item: QGraphicsItem
        for item in scene_items:
            if isinstance(item, (PortItem, BranchingItem)):
                item.connections = None
            else:
                pass

        for item in scene_items:
            if isinstance(item, ConnectionItem):
                item.diagram = None
                item._drag_start_scene_pos = None
            elif isinstance(item, BranchingItem):
                item.owner_connection = None
                item.base_var = None
            elif isinstance(item, PortItem):
                item.base_var = None
            elif isinstance(item, (BlockItem,
                                   GenericBlockItem,
                                   PairedItem,
                                   RoundBaseArithmeticOpItem,
                                   RectBaseArithmeticOpItem)):
                item.inputs.clear()
                item.outputs.clear()
                item.position_changed_callback = None
                if isinstance(item, (BlockItem, GenericBlockItem)):
                    item.resize_handle = None
                    item.input_labels.clear()
                    item.output_labels.clear()
                elif isinstance(item, PairedItem):
                    item.paired_items = None
                else:
                    item.input_labels.clear()
            else:
                pass

        self.temp_line = None
        self.source_port = None
        self._attracting_port = None
        self.context_item = None
        self.editor = None
        self.clear_block_items()

    def change_item_fill_color(self,
                               item: BlockItem | MeasurementsItem | GenericBlockItem | ConnectionItem |
                                     RoundBaseArithmeticOpItem | RectBaseArithmeticOpItem | PairedItem | UnOpItem) -> None:
        """Open the colour picker and apply a custom fill to the context item.

        :param item: Graphics item being inspected.
        :return: None.
        """
        new_color: QColor = QColorDialog.getColor()

        if new_color.isValid():
            if isinstance(item, (BlockItem, GenericBlockItem, RoundBaseArithmeticOpItem,
                                 RectBaseArithmeticOpItem, UnOpItem, MeasurementsItem,
                                 PairedItem)):
                if self.editor is not None and item.subsys is not None:
                    brush: QBrush = item.brush()
                    brush.setColor(new_color)
                    item.setBrush(brush)
                    self.update()

                    diagram_node: BlockDiagramNode | None = self.editor.get_diagram_node_for_block_uid(item.subsys.uid)
                    if diagram_node is not None:
                        diagram_node.color = new_color.name()
                        self.editor.mark_unapplied_changes()
                    else:
                        pass
                else:
                    pass
            elif isinstance(item, ConnectionItem):
                if self.editor is not None:
                    pen: QPen = item.pen()
                    pen.setColor(new_color)
                    item.setPen(pen)
                    self.update()

                    if item.uid in self.editor.diagram.con_data:
                        self.editor.diagram.con_data[item.uid].color = new_color.name()
                        self.editor.mark_unapplied_changes()
                    else:
                        pass
                else:
                    pass
            else:
                pass
        else:
            pass

    def remove_context_item(self) -> None:
        """Remove the graphics item selected by the scene context menu.

        :return: None.
        """
        if self.context_item is not None and self.editor is not None:
            self.editor.remove_item(self.context_item)
        else:
            pass

    def add_paste_menu_entry(self, menu: QMenu) -> QAction:
        """Add the Paste entry, enabled only when something was copied.

        :param menu: Context menu receiving the entry.
        :return: Created entry.
        """
        paste_action: QAction = gf.add_menu_entry(
            menu=menu,
            text=self.tr("Paste"),
            icon_path=":/Icons/icons/paste.png",
        )
        show_menu_shortcut(paste_action, QtGui.QKeySequence(QtGui.QKeySequence.StandardKey.Paste))
        paste_action.setEnabled(self.editor is not None and self.editor.has_copied_blocks())
        return paste_action

    def copy_context_item(self) -> None:
        """Copy the item under the context menu, as Ctrl+C does.

        When the item is part of the current selection the whole selection is
        copied; otherwise only the item is selected and copied.

        :return: None.
        """
        if self.context_item is not None:
            if not self.context_item.isSelected():
                self.clearSelection()
                self.context_item.setSelected(True)
            else:
                pass
            if self.editor is not None:
                self.editor.copy_selected_blocks()
            else:
                pass
        else:
            pass

    def recolor_context_item(self) -> None:
        """Reapply the active palette to the scene context item.

        :return: None.
        """
        if self.context_item is not None:
            self.change_item_fill_color(self.context_item)
        else:
            pass


    def rename_context_item(self) -> None:
        """
        Rename the current context item through the editor controller.

        :return: None.
        """
        if self.editor is None:
            return
        else:
            pass
        if isinstance(self.context_item, ProtectedConnectionBlockItem):
            interface_var: Var | None = self.context_item.get_interface_var()
            if interface_var is not None:
                self.editor.rename_variable_item(self.context_item)
            else:
                self.editor.rename_block_item(self.context_item)
        elif isinstance(self.context_item, BlockItem):
            self.editor.rename_block_item(self.context_item)
        elif isinstance(self.context_item, GenericBlockItem):
            self.editor.rename_block_item(self.context_item)
        else:
            pass


    def contextMenuEvent(self, event: QtWidgets.QGraphicsSceneContextMenuEvent) -> None:
        """
        Show the context menu for one diagram item.

        :param event: Qt context-menu event.
        :return: None.
        """
        item: QGraphicsItem
        for item in self.items(event.scenePos()):
            if isinstance(
                    item,
                    (GenericBlockItem, BlockItem, ConnectionItem,
                     RoundBaseArithmeticOpItem, RectBaseArithmeticOpItem, UnOpItem, MeasurementsItem),
            ):
                self.context_item = item
                menu: QMenu = QMenu()
                # Ports of the opened block behave as ordinary blocks in the
                # menu; only the device interface ovals keep a reduced menu.
                is_variable_item: bool = (
                    isinstance(item, ProtectedConnectionBlockItem)
                    and not isinstance(item, InterfacePortItem)
                    and item.get_interface_var() is not None
                )
                is_copyable_item: bool = (
                    isinstance(item, (InterfacePortItem, InterconnectionItem))
                    or (isinstance(item, (GenericBlockItem, BlockItem, RoundBaseArithmeticOpItem,
                                          RectBaseArithmeticOpItem, UnOpItem))
                        and not isinstance(item, ProtectedConnectionBlockItem))
                )
                copy_action: QAction | None
                paste_action: QAction | None
                remove_action: QAction | None
                color_action: QAction | None
                rename_action: QAction | None
                edit_action: QAction | None
                block_info_action: QAction | None
                internals_action: QAction | None
                measurement_edit_action: QAction | None
                add_to_plot_action: QAction | None
                context_connection_item: ConnectionItem | None = None

                # Ordinary symbolic blocks expose the same editor from double
                # click and from an explicit context-menu action. Root
                # interface variables and measurement configuration retain
                # their specialized workflows.
                context_block: Block | None = None
                context_measurement_item: MeasurementsItem | None = None
                is_editable_block: bool = (
                        isinstance(
                            item,
                            (GenericBlockItem, BlockItem,
                             RoundBaseArithmeticOpItem, RectBaseArithmeticOpItem),
                        )
                        and not is_variable_item
                        and not isinstance(item, ProtectedConnectionBlockItem)
                        and not isinstance(item, MeasurementsItem)
                )
                if is_editable_block and not isinstance(item, ConnectionItem):
                    context_block = item.subsys

                    edit_action = gf.add_menu_entry(
                        menu=menu,
                        text=self.tr("Properties"),
                        icon_path=":/Icons/icons/dyn_edit.png",
                    )
                    internals_action = gf.add_menu_entry(
                        menu=menu,
                        text=self.tr("Open internals"),
                        icon_path=":/Icons/icons/tree.png",
                    )
                    block_info_action = gf.add_menu_entry(
                        menu=menu,
                        text=self.tr("Block info"),
                        icon_path=":/Icons/icons/grid_icon.png",
                    )
                    menu.addSeparator()
                else:
                    edit_action = None
                    block_info_action = None
                    internals_action = None

                if isinstance(item, MeasurementsItem):
                    context_measurement_item = item
                    measurement_edit_action = gf.add_menu_entry(
                        menu=menu,
                        text=self.tr("Edit"),
                        icon_path=":/Icons/icons/edit.png",
                    )
                    menu.addSeparator()
                else:
                    measurement_edit_action = None

                if isinstance(item, ConnectionItem):
                    context_connection_item = item
                    add_to_plot_action = gf.add_menu_entry(
                        menu=menu,
                        text=self.tr("Add to plot..."),
                        icon_path=":/Icons/icons/rms_plots.png",
                    )
                    menu.addSeparator()
                else:
                    add_to_plot_action = None

                # The clipboard entries run the same actions as Ctrl+C and Ctrl+V.
                if is_copyable_item:
                    copy_action = gf.add_menu_entry(
                        menu=menu,
                        text=self.tr("Copy"),
                        icon_path=":/Icons/icons/copy.png",
                    )
                    show_menu_shortcut(copy_action, QtGui.QKeySequence(QtGui.QKeySequence.StandardKey.Copy))
                    paste_action = self.add_paste_menu_entry(menu)
                    menu.addSeparator()
                else:
                    copy_action = None
                    paste_action = None

                # Individual and grouped device boundaries share the editor's
                # removal protection, including when drawn as measurements.
                if self.editor is not None and self.editor.is_protected_interface_item(item):
                    remove_action = None
                else:
                    remove_action = gf.add_menu_entry(
                        menu=menu,
                        text=self.tr("Remove"),
                        icon_path=":/Icons/icons/delete.png",
                    )
                    show_menu_shortcut(remove_action, QtGui.QKeySequence(Qt.Key.Key_Delete))

                if is_variable_item:
                    color_action = None
                else:
                    color_action = gf.add_menu_entry(
                        menu=menu,
                        text=self.tr("Change Color"),
                        icon_path=":/Icons/icons/color_grid.png",
                    )

                if isinstance(item, (GenericBlockItem, BlockItem)):
                    if is_variable_item:
                        rename_action = gf.add_menu_entry(
                            menu=menu,
                            text=self.tr("Change Variable Name"),
                            icon_path=":/Icons/icons/edit.png",
                        )
                    else:
                        rename_action = gf.add_menu_entry(
                            menu=menu,
                            text=self.tr("Change Name"),
                            icon_path=":/Icons/icons/edit.png",
                        )
                else:
                    rename_action = None



                selected_action: QAction | None = menu.exec(event.screenPos())
                if copy_action is not None and selected_action is copy_action:
                    self.copy_context_item()
                elif paste_action is not None and selected_action is paste_action and self.editor is not None:
                    self.editor.paste_copied_blocks()
                elif remove_action is not None and selected_action is remove_action:
                    self.remove_context_item()
                elif color_action is not None and selected_action is color_action:
                    self.recolor_context_item()
                elif rename_action is not None and selected_action is rename_action:
                    self.rename_context_item()
                elif (add_to_plot_action is not None
                      and selected_action is add_to_plot_action
                      and context_connection_item is not None
                      and self.editor is not None):
                    self.editor.request_add_connection_to_plot(
                        connection=context_connection_item,
                        global_position=event.screenPos(),
                    )
                elif (edit_action is not None
                      and selected_action is edit_action
                      and context_block is not None
                      and self.editor is not None):
                    self.editor.request_open_block_properties(context_block)
                elif (internals_action is not None
                      and selected_action is internals_action
                      and context_block is not None
                      and self.editor is not None):
                    self.editor.request_navigate_to_block(context_block)
                elif (measurement_edit_action is not None
                      and selected_action is measurement_edit_action
                      and context_measurement_item is not None
                      and self.editor is not None):
                    item_position: QPointF = context_measurement_item.scenePos()
                    self.editor.open_measurements_editor(
                        source_item=context_measurement_item,
                        x_pos=item_position.x(),
                        y_pos=item_position.y(),
                    )
                elif (block_info_action is not None
                      and selected_action is block_info_action
                      and context_block is not None
                      and self.editor is not None):
                    self.editor.request_open_block_documentation(context_block)
                else:
                    pass

                self.context_item = None
                return
            elif isinstance(item, PairedItem):
                self.context_item = item
                menu = QMenu()
                remove_action = gf.add_menu_entry(
                    menu=menu,
                    text=self.tr("Remove"),
                    icon_path=":/Icons/icons/delete.png",
                )
                show_menu_shortcut(remove_action, QtGui.QKeySequence(Qt.Key.Key_Delete))
                duplicate_action: QAction | None
                if item.is_signal_in:
                    duplicate_action = None
                else:
                    duplicate_action = gf.add_menu_entry(
                        menu=menu,
                        text=self.tr("Duplicate"),
                        icon_path=":/Icons/icons/copy.png",
                    )
                color_action = gf.add_menu_entry(
                    menu=menu,
                    text=self.tr("Change Color"),
                    icon_path=":/Icons/icons/color_grid.png",
                )

                selected_action = menu.exec(event.screenPos())
                if selected_action is remove_action:
                    self.remove_context_item()
                elif duplicate_action is not None and selected_action is duplicate_action:
                    duplicate_paired_item(item)
                elif selected_action is color_action:
                    self.recolor_context_item()
                else:
                    pass

                self.context_item = None
                return
            else:
                pass

        # An empty area of the canvas offers Paste, the only canvas shortcut
        # that does not act on an item.
        if len(self.items(event.scenePos())) == 0 and self.editor is not None:
            canvas_menu: QMenu = QMenu()
            canvas_paste_action: QAction = self.add_paste_menu_entry(canvas_menu)
            if canvas_menu.exec(event.screenPos()) is canvas_paste_action:
                self.editor.paste_copied_blocks()
            else:
                pass
        else:
            super().contextMenuEvent(event)

    def mousePressEvent(self, event: QtWidgets.QGraphicsSceneMouseEvent) -> None:
        """Handle a graphics-scene mouse press for this item.

        :param event: Incoming Qt graphics event.
        :return: None.
        """
        item: QGraphicsItem

        for item in self.items(event.scenePos()):
            if isinstance(item, PortItem):
                if not item.is_input and self.editor is not None:
                    self.source_port = item
                    path: QPainterPath = QPainterPath(item.scenePos())
                    pen: QPen = QPen(QColor(self.editor.colors_palet.WIRE_COLOR), 1, Qt.PenStyle.DashLine)
                    self.temp_line = self.addPath(path, pen)
                    return
                else:
                    pass

            else:
                pass

        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QtWidgets.QGraphicsSceneMouseEvent) -> None:
        """Handle pointer movement for dragging or resizing this item.

        :param event: Incoming Qt graphics event.
        :return: None.
        """
        if self.temp_line is not None:
            if self.source_port is not None:
                # A free input near the pointer attracts the wire: the preview
                # ends on that input, and releasing the button connects to it.
                self._set_attracting_port(port=self._find_attracting_input_port(scene_pos=event.scenePos()))
                start: QPointF = self.source_port.scenePos()
                end: QPointF
                if self._attracting_port is not None:
                    end = self._attracting_port.scenePos()
                else:
                    end = event.scenePos()
                path: QPainterPath = build_orthogonal_connection_path(
                    start,
                    end,
                    EditorGraphicsCommonFeatures.WIRE_TERMINAL_STUB_LENGTH,
                )
                self.temp_line.setPath(path)
            else:
                pass
        else:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QtWidgets.QGraphicsSceneMouseEvent) -> None:
        """Finalize the current graphics interaction after mouse release.

        :param event: Incoming Qt graphics event.
        :return: None.
        """
        if self.temp_line is not None:
            drop_target_item: GenericBlockItem | BlockItem | None = None
            drop_source_port: PortItem | None = None
            if self.source_port is not None:
                connected: bool = False
                # The attracting input takes precedence over everything under
                # the pointer, so the wire lands where the preview showed it.
                attracting_port: PortItem | None = self._find_attracting_input_port(scene_pos=event.scenePos())
                self._set_attracting_port(port=None)
                if attracting_port is not None:
                    self.connect_ports(self.source_port, attracting_port)
                    connected = True
                else:
                    pass

                item: QGraphicsItem
                if not connected:
                    for item in self.items(event.scenePos()):
                        if isinstance(item, PortItem):
                            if item.is_input and not item.is_connected():
                                self.connect_ports(self.source_port, item)
                                connected = True
                                break
                            else:
                                pass
                        else:
                            pass
                else:
                    pass

                # Dropping the wire on the left half of a composite block adds
                # a new input to that block and connects the wire to it.
                if not connected and self.editor is not None:
                    for item in self.items(event.scenePos()):
                        if isinstance(item, (GenericBlockItem, BlockItem)) and not isinstance(
                                item, ProtectedConnectionBlockItem):
                            local_position: QPointF = item.mapFromScene(event.scenePos())
                            if local_position.x() <= item.rect().width() / 2.0 and isinstance(self.source_port, PortItem):
                                drop_target_item = item
                                drop_source_port = self.source_port
                            else:
                                pass
                            break
                        else:
                            pass
                else:
                    pass
            else:
                pass

            # The temporary wire is removed before any scene rebuild, which
            # would otherwise delete it while this handler still owns it.
            self.removeItem(self.temp_line)
            self.temp_line = None
            self.source_port = None
            if drop_target_item is not None and drop_source_port is not None and self.editor is not None:
                self.editor.add_input_port_by_wire_drop(target_item=drop_target_item,
                                                        source_port=drop_source_port)
            else:
                pass
            if self.editor is not None:
                self.editor.mark_unapplied_changes()
            else:
                pass
        else:
            super().mouseReleaseEvent(event)

    def _find_attracting_input_port(self, scene_pos: QPointF) -> PortItem | None:
        """Return the free input closest to one scene point within the attraction radius.

        The radius is defined in screen pixels, so the attraction feels the
        same at every zoom level.

        :param scene_pos: Pointer position in scene coordinates.
        :return: Nearest free input port, or ``None`` when none is close enough.
        """
        view_scale: float = 1.0
        if len(self.views()) > 0:
            view_scale = abs(self.views()[0].transform().m11())
        else:
            pass
        if view_scale <= 0.0:
            view_scale = 1.0
        else:
            pass
        radius: float = EditorGraphicsCommonFeatures.PORT_ATTRACTION_RADIUS / view_scale

        nearest_port: PortItem | None = None
        nearest_distance_squared: float = radius * radius
        search_area: QtCore.QRectF = QtCore.QRectF(scene_pos.x() - radius, scene_pos.y() - radius,
                                                   2.0 * radius, 2.0 * radius)
        item: QGraphicsItem
        for item in self.items(search_area):
            if isinstance(item, PortItem) and item.is_input and not item.is_connected() and item.isVisible():
                # Distance to the wire endpoint of the input, which is where the
                # preview and the final connection attach.
                offset_x: float = item.scenePos().x() - scene_pos.x()
                offset_y: float = item.scenePos().y() - scene_pos.y()
                distance_squared: float = offset_x * offset_x + offset_y * offset_y
                if distance_squared <= nearest_distance_squared:
                    nearest_port = item
                    nearest_distance_squared = distance_squared
                else:
                    pass
            else:
                pass
        return nearest_port

    def _set_attracting_port(self, port: PortItem | None) -> None:
        """Move the attraction highlight to one input, or clear it.

        :param port: New attracting input, or ``None`` to clear the highlight.
        :return: None.
        """
        if port is self._attracting_port:
            pass
        else:
            if self._attracting_port is not None:
                self._attracting_port.set_attracting(False)
            else:
                pass
            if port is not None:
                port.set_attracting(True)
            else:
                pass
            self._attracting_port = port

    def mouseDoubleClickEvent(self, event: QtWidgets.QGraphicsSceneMouseEvent) -> None:
        """Open the properties editor for the block under a double click.

        :param event: Incoming Qt graphics event.
        :return: None.
        """
        for item in self.items(event.scenePos()):
            if isinstance(item, PairedItem):
                item.select_group()
                event.accept()
                return
            else:
                pass
        super().mouseDoubleClickEvent(event)

    def connect_ports(
            self,
            source_port: PortItem | BranchingItem,
            target_port: PortItem,
    ) -> None:
        """
        Create one live graphical and symbolic port connection.

        :param source_port: Source output port.
        :param target_port: Destination input port.
        :return: None.
        """
        if isinstance(source_port, BranchingItem):
            return
        else:
            pass

        source_block: BlockItem | GenericBlockItem | PairedItem | \
            RoundBaseArithmeticOpItem | RectBaseArithmeticOpItem | MeasurementsItem = source_port.subsystem
        target_block: BlockItem | GenericBlockItem | PairedItem | \
            RoundBaseArithmeticOpItem | RectBaseArithmeticOpItem | MeasurementsItem = target_port.subsystem

        if source_block.subsys is not None and target_block.subsys is not None and self.editor is not None:
            connection: ConnectionItem = ConnectionItem(
                source_port=source_port,
                target_port=target_port,
                diagram=self.editor.diagram,
                editor=self.editor,
            )

            # The editor controller owns symbolic registration, persistence,
            # endpoint refresh, and routing for every connection lifecycle.
            self.editor.attach_new_connection_item(item=connection)
        else:
            pass


DynamicBlockGraphicsItem: TypeAlias = (
        BlockItem
        | GenericBlockItem
        | RoundBaseArithmeticOpItem
        | RectBaseArithmeticOpItem
        | IntegratorItem
        | DerivativeItem
        | UnOpItem
        | PairedItem
        | MeasurementsItem
)
DynamicColorableBlockGraphicsItem: TypeAlias = (
        DynamicBlockGraphicsItem
        | MeasurementsItem
)
