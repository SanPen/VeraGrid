# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
import uuid
from typing import Any


class DiagramVirtualNode:
    """Diagram-owned endpoint representing one or more external buses."""

    __slots__ = ('idtag', 'name', 'bus_ids', 'x', 'y', 'target_diagram_id', 'target_group_id')

    def __init__(self, name: str, bus_ids: list[str], x: float, y: float,
                 idtag: str | None = None, target_diagram_id: str | None = None,
                 target_group_id: str | None = None) -> None:
        """Store an independent visual endpoint without modifying the circuit.

        :param name: Label identifying the external bus or group.
        :param bus_ids: Circuit bus identifiers represented by this node.
        :param x: Horizontal scene position.
        :param y: Vertical scene position.
        :param idtag: Optional persistent node identifier.
        :param target_diagram_id: Optional source diagram identifier for a represented group.
        :param target_group_id: Optional represented group identifier.
        :return: None.
        """
        self.idtag: str = uuid.uuid4().hex if idtag is None else idtag
        self.name: str = name
        self.bus_ids: list[str] = list(bus_ids)
        self.x: float = x
        self.y: float = y
        self.target_diagram_id: str | None = target_diagram_id
        self.target_group_id: str | None = target_group_id

    def get_data_dict(self) -> dict[str, Any]:
        """Return the node's serializable diagram data.

        :return: Persistent node properties.
        """
        return {'idtag': self.idtag, 'name': self.name, 'bus_ids': list(self.bus_ids), 'x': self.x, 'y': self.y,
                'target_diagram_id': self.target_diagram_id, 'target_group_id': self.target_group_id}

    def copy(self) -> 'DiagramVirtualNode':
        """Copy the node without sharing its member list.

        :return: Independent node with the same identifier.
        """
        return DiagramVirtualNode(name=self.name, bus_ids=self.bus_ids, x=self.x, y=self.y, idtag=self.idtag,
                                  target_diagram_id=self.target_diagram_id, target_group_id=self.target_group_id)
