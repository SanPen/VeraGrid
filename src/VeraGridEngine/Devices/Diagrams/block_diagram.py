# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Persist the graphical projection of one symbolic block hierarchy.

``BlockDiagram`` stores editor layout, visible ports, and wire routing only.
Electrical assembly must resolve physical connectivity from ``MultiCircuit``
and symbolic behavior from ``Block``; diagram records are never authoritative
runtime topology.
"""

from __future__ import annotations

from typing import Dict, Any, Sequence
from dataclasses import dataclass


class BlockDiagramProjectionNode:
    """Store one Qt-free position in a derived semantic projection."""

    __slots__ = ("_layout_uid", "_x", "_y")

    def __init__(self, layout_uid: int, x: float, y: float) -> None:
        """Initialize one stable projection position.

        :param layout_uid: Deterministic semantic projection identifier.
        :param x: Scene x coordinate.
        :param y: Scene y coordinate.
        :return: None.
        """
        self._layout_uid: int = int(layout_uid)
        self._x: float = float(x)
        self._y: float = float(y)

    def get_layout_uid(self) -> int:
        """Return the deterministic projection identifier.

        :return: Stable projection identifier.
        """
        return self._layout_uid

    def get_x(self) -> float:
        """Return the persisted scene x coordinate.

        :return: Scene x coordinate.
        """
        return self._x

    def get_y(self) -> float:
        """Return the persisted scene y coordinate.

        :return: Scene y coordinate.
        """
        return self._y

    def set_position(self, x: float, y: float) -> None:
        """Replace the persisted scene position.

        :param x: New scene x coordinate.
        :param y: New scene y coordinate.
        :return: None.
        """
        self._x = float(x)
        self._y = float(y)

    def get_projection_node_dict(self) -> Dict[str, float | int]:
        """Return the declarative persistence record.

        :return: JSON-compatible projection position.
        """
        return dict(layout_uid=self._layout_uid, x=self._x, y=self._y)

    def copy(self) -> "BlockDiagramProjectionNode":
        """Return an independent projection position.

        :return: Copied projection node.
        """
        return BlockDiagramProjectionNode(
            layout_uid=self._layout_uid,
            x=self._x,
            y=self._y,
        )


class BlockDiagramSignalPair:
    """Persist one graphical From/To routing family in a block diagram.

    Signal-pair ownership is structural diagram information. It is deliberately
    independent from symbolic-variable identities because connecting a signal
    may change or share the variable UID without changing which From and To
    blocks belong to the same graphical family.
    """

    __slots__ = (
        "_signal_pair_uid",
        "_from_block_uid",
        "_to_block_uids",
    )

    def __init__(
            self,
            signal_pair_uid: int,
            from_block_uid: int,
            to_block_uids: Sequence[int],
    ) -> None:
        """Initialize one persistent signal-pair relation.

        :param signal_pair_uid: Stable identity of the signal-pair family.
        :param from_block_uid: UID of the unique From block which owns the family.
        :param to_block_uids: UIDs of every To block supplied by the From block.
        :return: None.
        """
        self._signal_pair_uid: int = int(signal_pair_uid)
        self._from_block_uid: int = int(from_block_uid)
        self._to_block_uids: list[int] = list()

        # Preserve declaration order while preventing one To block from being
        # stored more than once in the same family.
        to_block_uid: int
        for to_block_uid in to_block_uids:
            self.add_to_block_uid(to_block_uid=int(to_block_uid))

    def get_signal_pair_uid(self) -> int:
        """Return the stable identity of this signal-pair family.

        :return: Signal-pair family UID.
        """
        return self._signal_pair_uid

    def get_from_block_uid(self) -> int:
        """Return the UID of the From block which owns the family.

        :return: From block UID.
        """
        return self._from_block_uid

    def get_to_block_uids(self) -> tuple[int, ...]:
        """Return an immutable view of the associated To block UIDs.

        :return: Ordered To block UIDs.
        """
        return tuple(self._to_block_uids)

    def add_to_block_uid(self, to_block_uid: int) -> bool:
        """Add one To block to the family when it is not already registered.

        :param to_block_uid: UID of the To block to register.
        :return: Whether a new UID was added.
        """
        if to_block_uid in self._to_block_uids:
            added: bool = False
        else:
            self._to_block_uids.append(to_block_uid)
            added = True
        return added

    def remove_to_block_uid(self, to_block_uid: int) -> bool:
        """Remove one To block UID while retaining the rest of the family.

        :param to_block_uid: UID of the To block to remove.
        :return: Whether the UID was present and removed.
        """
        if to_block_uid in self._to_block_uids:
            self._to_block_uids.remove(to_block_uid)
            removed: bool = True
        else:
            removed = False
        return removed

    def get_signal_pair_dict(self) -> Dict[str, int | list[int]]:
        """Return the declarative persistence record for this family.

        :return: JSON-compatible signal-pair relation.
        """
        return dict(
            signal_pair_uid=self._signal_pair_uid,
            from_block_uid=self._from_block_uid,
            to_block_uids=list(self._to_block_uids),
        )

    def copy(self) -> "BlockDiagramSignalPair":
        """Return an independent copy of this signal-pair relation.

        :return: Copied signal-pair relation.
        """
        return BlockDiagramSignalPair(
            signal_pair_uid=self._signal_pair_uid,
            from_block_uid=self._from_block_uid,
            to_block_uids=self._to_block_uids,
        )


@dataclass(slots=True)
class BlockDiagramNode:
    """
    BlockDiagramNode
    """
    name: str
    x: float
    y: float
    tpe: str
    device_uid: int
    api_object_name: str
    state_ins: int
    state_outs: Sequence[str]
    algeb_ins: int
    algeb_outs: Sequence[str]
    color: str
    sub_diagram: "BlockDiagram" = None

    def get_node_dict(self) -> Dict[str, Any]:
        """

        :return:
        """
        data: Dict[str, Any] = {
            'name': self.name,
            'x': self.x,
            'y': self.y,
            'tpe': self.tpe,
            'device_uid': self.device_uid,
            'api_object_name': self.api_object_name,
            'state_ins': self.state_ins,
            'state_outs': self.state_outs,
            'algeb_ins': self.algeb_ins,
            'algeb_outs': self.algeb_outs,
            'color': self.color
        }
        if self.sub_diagram is not None:
            data['sub_diagram'] = {
                "nodes": self.sub_diagram.get_node_data_dict(),
                "connections": self.sub_diagram.get_con_data_dict(),
                "projection_nodes": self.sub_diagram.get_projection_node_data_dict(),
                "signal_pairs": self.sub_diagram.get_signal_pair_data_dict(),
            }
        return data

    def copy(self):
        """
        Deep copy
        :return:
        """
        return BlockDiagramNode(
            name=self.name,
            x=self.x,
            y=self.y,
            tpe=self.tpe,
            device_uid=self.device_uid,
            api_object_name=self.api_object_name,
            state_ins=self.state_ins,
            state_outs=[e for e in self.state_outs],
            algeb_ins=self.algeb_ins,
            algeb_outs=[e for e in self.algeb_outs],
            color=self.color,
            sub_diagram=self.sub_diagram  # should not be a copy but a pointer!
        )


@dataclass(slots=True)
class BlockDiagramConnection:
    """
    BlockDiagramConnection
    """
    from_uid: int
    to_uid: int
    port_number_from: int
    port_number_to: int
    color: str
    routing_payload: Dict[str, Any] | None = None

    def is_routing_graph_managed(self) -> bool:
        """
        Return whether this connection stores a new-engine routing payload.

        :return: ``True`` when the new routing payload exists.
        """
        if self.routing_payload is not None:
            return True
        else:
            return False

    def get_connection_dict(self):
        """
        get as a dictionary point
        :return:
        """
        data: Dict[str, Any] = {
            'from_uid': self.from_uid,
            'to_uid': self.to_uid,
            'port_number_from': self.port_number_from,
            'port_number_to': self.port_number_to,
            'color': self.color,
        }
        if self.is_routing_graph_managed():
            data['routing_payload'] = self.routing_payload
        else:
            pass
        return data

    def copy(self):
        return BlockDiagramConnection(
            from_uid=self.from_uid,
            to_uid=self.to_uid,
            port_number_from=self.port_number_from,
            port_number_to=self.port_number_to,
            color=self.color,
            routing_payload=dict(self.routing_payload) if self.routing_payload is not None else None,
        )


class BlockDiagram:
    """
    Diagram
    """

    __slots__ = (
        'status',
        'node_data',
        'con_data',
        'projection_node_data',
        'signal_pair_data',
        'grid_enabled',
    )

    # Todo: add parse and to_dict functions

    def __init__(self) -> None:
        """

        """
        self.status: str | None = None
        self.node_data: Dict[int, BlockDiagramNode] = dict()
        self.con_data: Dict[int, BlockDiagramConnection] = dict()
        self.projection_node_data: Dict[int, BlockDiagramProjectionNode] = dict()
        self.signal_pair_data: Dict[int, BlockDiagramSignalPair] = dict()
        # Editor grid: when enabled it is drawn and blocks, ports and wire
        # elbows snap to it. Its spacing follows the port layout of the editor.
        self.grid_enabled: bool = False


    def empty(self) -> bool:
        return (not self.node_data
                and not self.con_data
                and not self.projection_node_data
                and not self.signal_pair_data)

    def copy(self):
        """
        Deep copy of the block diagram
        :return:
        """
        diag = BlockDiagram()

        diag.status = self.status
        diag.grid_enabled = self.grid_enabled
        # diag.block_counters = self.block_counters

        diag.node_data = {key: val.copy() for key, val in self.node_data.items()}
        diag.con_data = {key: val.copy() for key, val in self.con_data.items()}
        diag.projection_node_data = {
            key: val.copy() for key, val in self.projection_node_data.items()
        }
        diag.signal_pair_data = {
            key: val.copy() for key, val in self.signal_pair_data.items()
        }

        return diag

    def add_node(self,
                 name: str,
                 x: float,
                 y: float,
                 tpe: str,
                 device_uid: int,
                 api_object_name: str = "",
                 state_ins: int = 0,
                 state_outs: Sequence[str] | None = None,
                 algeb_ins: int = 0,
                 algeb_outs: Sequence[str] | None = None,
                 color=None,
                 subdiagram: BlockDiagram | None = None):
        """
        :param api_object_name:
        :param state_ins:
        :param state_outs:
        :param algeb_ins:
        :param algeb_outs:
        :param name:
        :param x:
        :param y:
        :param device_uid:
        :param tpe:
        :param color:
        :param subdiagram:
        :return:
        """

        self.node_data[device_uid] = BlockDiagramNode(
            name=name,
            x=x,
            y=y,
            tpe=tpe,
            device_uid=device_uid,
            api_object_name=api_object_name,
            state_ins=state_ins,
            state_outs=list() if state_outs is None else state_outs,
            algeb_ins=algeb_ins,
            algeb_outs=list() if algeb_outs is None else algeb_outs,
            color="#f5fdff" if color is None else color,
            sub_diagram=subdiagram
        )

    def add_branch(self,
                   connectionitem_uid: int,
                   device_uid_from: int,
                   device_uid_to: int,
                   port_number_from: int,
                   port_number_to: int,
                   color: str | None = None,
                   routing_payload: Dict[str, Any] | None = None):
        """
        :param connectionitem_uid:
        :param device_uid_from:
        :param device_uid_to:
        :param port_number_from:
        :param port_number_to:
        :param color:
        :return:
        """

        self.con_data[connectionitem_uid] = BlockDiagramConnection(
            from_uid=device_uid_from,
            to_uid=device_uid_to,
            port_number_from=port_number_from,
            port_number_to=port_number_to,
            color=color,
            routing_payload=dict(routing_payload) if routing_payload is not None else None,
        )

    def get_node_data_dict(self) -> Dict[int, Dict[str, Any]]:
        """

        :return:
        """
        graph_info = {device_uid: node.get_node_dict() for device_uid, node in self.node_data.items()}
        return graph_info

    def get_con_data_dict(self) -> Dict[int, Dict[str, Any]]:
        """

        :return:
        """
        graph_info = {connection_uid: connection.get_connection_dict() for connection_uid, connection in
                      self.con_data.items()}
        return graph_info

    def get_projection_node_data_dict(self) -> Dict[int, Dict[str, float | int]]:
        """Return every derived projection position for persistence.

        :return: Projection positions keyed by deterministic semantic uid.
        """
        graph_info: Dict[int, Dict[str, float | int]] = dict()
        layout_uid: int
        projection_node: BlockDiagramProjectionNode
        for layout_uid, projection_node in self.projection_node_data.items():
            graph_info[layout_uid] = projection_node.get_projection_node_dict()
        return graph_info

    def get_signal_pair_data_dict(self) -> Dict[int, Dict[str, int | list[int]]]:
        """Return every persistent signal-pair relation in the diagram.

        :return: Signal-pair records keyed by their stable family UID.
        """
        signal_pair_records: Dict[int, Dict[str, int | list[int]]] = dict()
        signal_pair_uid: int
        signal_pair: BlockDiagramSignalPair
        for signal_pair_uid, signal_pair in self.signal_pair_data.items():
            signal_pair_records[signal_pair_uid] = signal_pair.get_signal_pair_dict()
        return signal_pair_records

    def add_signal_pair(
            self,
            signal_pair_uid: int,
            from_block_uid: int,
            to_block_uid: int,
    ) -> bool:
        """Create a signal-pair family or append one To block to its owner.

        A repeated family UID is accepted only when it refers to the same From
        owner. This prevents malformed data from merging two unrelated signal
        families.

        :param signal_pair_uid: Stable family identity.
        :param from_block_uid: UID of the unique From owner.
        :param to_block_uid: UID of the To block to register.
        :return: Whether the relation is valid after the operation.
        """
        signal_pair: BlockDiagramSignalPair | None = self.signal_pair_data.get(
            signal_pair_uid,
            None,
        )
        if signal_pair_uid != from_block_uid:
            valid_relation: bool = False
        elif signal_pair is None:
            self.signal_pair_data[signal_pair_uid] = BlockDiagramSignalPair(
                signal_pair_uid=signal_pair_uid,
                from_block_uid=from_block_uid,
                to_block_uids=list((to_block_uid,)),
            )
            valid_relation: bool = True
        elif signal_pair.get_from_block_uid() == from_block_uid:
            signal_pair.add_to_block_uid(to_block_uid=to_block_uid)
            valid_relation = True
        else:
            valid_relation = False
        return valid_relation

    def get_signal_pair(self, signal_pair_uid: int) -> BlockDiagramSignalPair | None:
        """Return one signal-pair relation by its stable family UID.

        :param signal_pair_uid: Stable family identity.
        :return: Matching relation, or ``None`` when it is not registered.
        """
        return self.signal_pair_data.get(signal_pair_uid, None)

    def get_signal_pair_by_to_block_uid(
            self,
            to_block_uid: int,
    ) -> BlockDiagramSignalPair | None:
        """Return the unique signal-pair relation containing one To block.

        A malformed diagram may list the same To block under several From
        owners. Such data is deliberately treated as ambiguous instead of
        selecting a family according to dictionary iteration order.

        :param to_block_uid: UID of the To block being resolved.
        :return: Unique owning relation, or ``None`` when absent or ambiguous.
        """
        matching_signal_pair: BlockDiagramSignalPair | None = None
        signal_pair: BlockDiagramSignalPair
        for signal_pair in self.signal_pair_data.values():
            if to_block_uid in signal_pair.get_to_block_uids():
                if matching_signal_pair is None:
                    matching_signal_pair = signal_pair
                else:
                    return None
            else:
                pass
        return matching_signal_pair

    def remove_signal_pair(self, signal_pair_uid: int) -> bool:
        """Remove one complete signal-pair relation from the diagram.

        :param signal_pair_uid: Stable family identity to remove.
        :return: Whether the relation existed and was removed.
        """
        if signal_pair_uid in self.signal_pair_data:
            del self.signal_pair_data[signal_pair_uid]
            removed: bool = True
        else:
            removed = False
        return removed

    def remove_signal_pair_output(self, signal_pair_uid: int, to_block_uid: int) -> bool:
        """Remove one To block from a persistent signal-pair relation.

        :param signal_pair_uid: Stable family identity.
        :param to_block_uid: UID of the To block to remove.
        :return: Whether the requested To block was removed.
        """
        signal_pair: BlockDiagramSignalPair | None = self.signal_pair_data.get(
            signal_pair_uid,
            None,
        )
        if signal_pair is None:
            removed: bool = False
        else:
            removed = signal_pair.remove_to_block_uid(to_block_uid=to_block_uid)
        return removed

    def set_projection_node_position(
            self,
            layout_uid: int,
            x: float,
            y: float,
    ) -> None:
        """Create or update one stable derived projection position.

        :param layout_uid: Deterministic semantic projection identifier.
        :param x: Scene x coordinate.
        :param y: Scene y coordinate.
        :return: None.
        """
        projection_node: BlockDiagramProjectionNode | None = (
            self.projection_node_data.get(layout_uid, None)
        )
        if projection_node is None:
            self.projection_node_data[layout_uid] = BlockDiagramProjectionNode(
                layout_uid=layout_uid,
                x=x,
                y=y,
            )
        else:
            projection_node.set_position(x=x, y=y)

    def get_projection_node(
            self,
            layout_uid: int,
    ) -> BlockDiagramProjectionNode | None:
        """Return one declared projection position when it exists.

        :param layout_uid: Deterministic semantic projection identifier.
        :return: Matching projection node or ``None``.
        """
        return self.projection_node_data.get(layout_uid, None)

    def to_dict(self):
        """
        to dictionary function
        """
        return {
            "status": self.status,
            # "block_counters": self.block_counters,
            "nodes_data": self.get_node_data_dict(),
            "cons_data": self.get_con_data_dict(),
            "projection_nodes_data": self.get_projection_node_data_dict(),
            "signal_pairs_data": self.get_signal_pair_data_dict(),
            "grid_enabled": self.grid_enabled,
        }


    def parse(self, data: Dict[str, Any]):
        """

        :param data:
        :return:
        """
        nodes_data: Dict[str, Any]
        cons_data: Dict[str, Any]
        projection_nodes_data: Dict[int | str, Dict[str, float | int]]
        signal_pairs_data: Dict[int | str, Dict[str, Any]]

        # Legacy dynamic block diagrams can omit editor-only sections. Treat
        # those omissions as an empty diagram so project loading remains
        # tolerant across older saved files.
        if data is None:
            nodes_data = dict()
            cons_data = dict()
            projection_nodes_data = dict()
            signal_pairs_data = dict()
            self.status = None
        else:
            nodes_data = data.get("nodes_data", dict())
            cons_data = data.get("cons_data", dict())
            projection_nodes_data = data.get("projection_nodes_data", dict())
            signal_pairs_data = data.get("signal_pairs_data", dict())
            self.status = data.get("status", None)

            # Files saved before the grid existed omit the switch; an invalid
            # value falls back to the default instead of failing the load.
            grid_enabled: object = data.get("grid_enabled", False)
            self.grid_enabled = grid_enabled if isinstance(grid_enabled, bool) else False

        self.parse_nodes(nodes_data)
        self.parse_branches(cons_data)
        self.parse_projection_nodes(projection_nodes_data)
        self.parse_signal_pairs(signal_pairs_data)


    def parse_nodes(self, nodes_data) -> None:
        """
        Parse node data from dictionary
        """
        self.node_data = dict()
        for uid, node in nodes_data.items():
            subdiagram = None
            if "sub_diagram" in node and node["sub_diagram"] is not None:
                subdiagram = BlockDiagram()
                subdiagram.parse_nodes(node["sub_diagram"].get("nodes", dict()))
                subdiagram.parse_branches(node["sub_diagram"].get("connections", dict()))
                subdiagram.parse_projection_nodes(
                    node["sub_diagram"].get("projection_nodes", dict())
                )
                subdiagram.parse_signal_pairs(
                    node["sub_diagram"].get("signal_pairs", dict())
                )
            else:
                pass

            self.node_data[int(uid)] = BlockDiagramNode(
                name=node.get('name', ''),
                x=node.get('x', 0.0),
                y=node.get('y', 0.0),
                tpe=node.get('tpe', ''),
                device_uid=node.get('device_uid', int(uid)),
                api_object_name=node.get('api_object_name', ''),
                state_ins=node.get('state_ins', 0),
                state_outs=node.get('state_outs', list()),
                algeb_ins=node.get('algeb_ins', 0),
                algeb_outs=node.get('algeb_outs', list()),
                color=node.get('color', '#f5fdff'),
                sub_diagram=subdiagram
            )

    def parse_projection_nodes(
            self,
            projection_nodes_data: Dict[int | str, Dict[str, float | int]],
    ) -> None:
        """Parse Qt-free derived projection positions.

        :param projection_nodes_data: Declarative projection-node records.
        :return: None.
        """
        self.projection_node_data = dict()
        uid_value: int | str
        node_data: Dict[str, float | int]
        for uid_value, node_data in projection_nodes_data.items():
            layout_uid: int = int(node_data.get("layout_uid", int(uid_value)))
            self.projection_node_data[layout_uid] = BlockDiagramProjectionNode(
                layout_uid=layout_uid,
                x=float(node_data.get("x", 0.0)),
                y=float(node_data.get("y", 0.0)),
            )

    def parse_signal_pairs(
            self,
            signal_pairs_data: Dict[int | str, Dict[str, Any]],
    ) -> None:
        """Parse persistent signal-pair relations without inferring missing data.

        Older diagrams do not contain this section. They intentionally produce
        an empty relation registry here and are migrated later by the Dynamic
        Editor, where the historical From/To objects are available.

        :param signal_pairs_data: Declarative signal-pair records.
        :return: None.
        """
        self.signal_pair_data = dict()
        persisted_uid: int | str
        relation_data: Dict[str, Any]
        for persisted_uid, relation_data in signal_pairs_data.items():
            if isinstance(relation_data, dict):
                raw_signal_pair_uid: Any = relation_data.get("signal_pair_uid", persisted_uid)
                raw_from_block_uid: Any = relation_data.get("from_block_uid", None)
                raw_to_block_uids: Any = relation_data.get("to_block_uids", list())
            else:
                raw_signal_pair_uid = None
                raw_from_block_uid = None
                raw_to_block_uids = list()

            signal_pair_uid: int | None
            from_block_uid: int | None
            if isinstance(raw_signal_pair_uid, int) and not isinstance(raw_signal_pair_uid, bool):
                signal_pair_uid = raw_signal_pair_uid
            elif isinstance(raw_signal_pair_uid, str) and raw_signal_pair_uid.isdecimal():
                signal_pair_uid = int(raw_signal_pair_uid)
            else:
                signal_pair_uid = None

            if isinstance(raw_from_block_uid, int) and not isinstance(raw_from_block_uid, bool):
                from_block_uid = raw_from_block_uid
            elif isinstance(raw_from_block_uid, str) and raw_from_block_uid.isdecimal():
                from_block_uid = int(raw_from_block_uid)
            else:
                from_block_uid = None

            to_block_uids: list[int] = list()
            if isinstance(raw_to_block_uids, list):
                raw_to_block_uid: Any
                for raw_to_block_uid in raw_to_block_uids:
                    if isinstance(raw_to_block_uid, int) and not isinstance(raw_to_block_uid, bool):
                        to_block_uids.append(raw_to_block_uid)
                    elif isinstance(raw_to_block_uid, str) and raw_to_block_uid.isdecimal():
                        to_block_uids.append(int(raw_to_block_uid))
                    else:
                        pass
            else:
                pass

            if (signal_pair_uid is not None
                    and from_block_uid is not None
                    and signal_pair_uid == from_block_uid):
                self.signal_pair_data[signal_pair_uid] = BlockDiagramSignalPair(
                    signal_pair_uid=signal_pair_uid,
                    from_block_uid=from_block_uid,
                    to_block_uids=to_block_uids,
                )
            else:
                pass

    def parse_branches(self, con_data) -> None:
        """
        Parse connection data from dictionary
        """
        self.con_data = dict()
        for uid, con in con_data.items():
            routing_payload: Dict[str, Any] | None = (
                dict(con.get('routing_payload', None))
                if con.get('routing_payload', None) is not None
                else None
            )
            self.con_data[int(uid)] = (BlockDiagramConnection(
                from_uid=con.get('from_uid', 0),
                to_uid=con.get('to_uid', 0),
                port_number_from=con.get('port_number_from', 0),
                port_number_to=con.get('port_number_to', 0),
                color=con.get('color', '#000000'),
                routing_payload=routing_payload,
            ))
