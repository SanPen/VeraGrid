# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
import uuid
from typing import Any


class DiagramGroup:
    """Persistent schematic representation of a group of buses."""

    __slots__ = ('idtag', 'name', 'bus_ids', 'child_group_ids', 'x', 'y', 'diameter', 'anchor_x', 'anchor_y', 'collapsed', 'color')

    def __init__(self, name: str, bus_ids: list[str], x: float, y: float,
                 diameter: float = 120.0, collapsed: bool = True, idtag: str | None = None,
                 anchor_x: float | None = None, anchor_y: float | None = None, color: str | None = None,
                 child_group_ids: list[str] | None = None) -> None:
        """
        Create a group independently of its graphical representation.

        :param name: Display name.
        :param bus_ids: Identifiers of member buses.
        :param x: Circle center x coordinate.
        :param y: Circle center y coordinate.
        :param diameter: Circle diameter.
        :param collapsed: Whether the circle replaces its members.
        :param idtag: Stable group identifier.
        :param anchor_x: Circle x coordinate when members were last visible.
        :param anchor_y: Circle y coordinate when members were last visible.
        :param color: Optional circle fill colour in hexadecimal form.
        :param child_group_ids: Identifiers of immediate child groups.
        """
        self.idtag: str = uuid.uuid4().hex if idtag is None else idtag
        self.name: str = name
        self.bus_ids: list[str] = list(bus_ids)
        self.child_group_ids: list[str] = list() if child_group_ids is None else list(child_group_ids)
        self.x: float = x
        self.y: float = y
        self.diameter: float = diameter
        self.anchor_x: float = x if anchor_x is None else anchor_x
        self.anchor_y: float = y if anchor_y is None else anchor_y
        self.collapsed: bool = collapsed
        self.color: str | None = color

    def get_data_dict(self) -> dict[str, Any]:
        """Return a JSON-compatible representation of the group."""
        return {'idtag': self.idtag, 'name': self.name, 'bus_ids': list(self.bus_ids),
                'x': self.x, 'y': self.y, 'diameter': self.diameter,
                'anchor_x': self.anchor_x, 'anchor_y': self.anchor_y, 'collapsed': self.collapsed,
                'color': self.color, 'child_group_ids': list(self.child_group_ids)}

    def copy(self) -> 'DiagramGroup':
        """Copy the group without sharing its mutable member list."""
        return DiagramGroup(name=self.name, bus_ids=self.bus_ids, x=self.x, y=self.y,
                            diameter=self.diameter, collapsed=self.collapsed, idtag=self.idtag,
                            anchor_x=self.anchor_x, anchor_y=self.anchor_y, color=self.color,
                            child_group_ids=self.child_group_ids)
