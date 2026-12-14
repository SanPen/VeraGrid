# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_reference_vector, split_dgs_line



class SetTabgroup(DGSElement):
    """PowerFactory graphics tab group."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'iSchemeStatus', 'activeTabIndex', 'isActiveGroup', 'floating', 'groupIndex', 'principalIndex', 'orthoIndex', 'windowPosX', 'windowPosY', 'windowWidth', 'windowHeight', 'splitExtent', 'orthoExtent', 'gnrl_modif', 'root_id', "tabSet", "raw_pfd_payload")
    element_type = "SetTabgroup"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("activeTabIndex", "i", "activeTabIndex", py_name="activeTabIndex"),
        DgsProperty("isActiveGroup", "i", "isActiveGroup", py_name="isActiveGroup"),
        DgsProperty("floating", "i", "floating", py_name="floating"),
        DgsProperty("groupIndex", "i", "groupIndex", py_name="groupIndex"),
        DgsProperty("principalIndex", "i", "principalIndex", py_name="principalIndex", optional=True),
        DgsProperty("orthoIndex", "i", "orthoIndex", py_name="orthoIndex", optional=True),
        DgsProperty("windowPosX", "i", "windowPosX", py_name="windowPosX"),
        DgsProperty("windowPosY", "i", "windowPosY", py_name="windowPosY"),
        DgsProperty("windowWidth", "i", "windowWidth", py_name="windowWidth"),
        DgsProperty("windowHeight", "i", "windowHeight", py_name="windowHeight"),
        DgsProperty("splitExtent", "r", "splitExtent", py_name="splitExtent"),
        DgsProperty("orthoExtent", "r", "orthoExtent", py_name="orthoExtent", optional=True),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
    ]

    def __init__(self) -> None:
        """Initialize graphics tab settings.

        :return: None.
        """
        self.ID: str = ""
        self.fold_id: str | None = None
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.iSchemeStatus: int = 0
        self.activeTabIndex: int = 0
        self.isActiveGroup: int = 0
        self.floating: int = 0
        self.groupIndex: int = 0
        self.principalIndex: int | None = None
        self.orthoIndex: int | None = None
        self.windowPosX: int = 0
        self.windowPosY: int = 0
        self.windowWidth: int = 0
        self.windowHeight: int = 0
        self.splitExtent: float = 0.0
        self.orthoExtent: float | None = None
        self.gnrl_modif: int = 0
        self.root_id: str | None = None
        self.tabSet: List[str | None] = list()
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> SetTabgroup:
        """Read ordered graphics tab references.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed tab group.
        """
        parts: List[str] = split_dgs_line(line)
        obj: SetTabgroup = super().parse_line(line, header_map)
        obj.tabSet = parse_dgs_reference_vector(parts, header_map, "tabSet")
        return obj
