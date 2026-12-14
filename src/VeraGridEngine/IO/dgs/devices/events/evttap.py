# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List, Tuple


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class EvtTap(DGSElement):
    """PowerFactory EvtTap source settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'iSchemeStatus', 'outserv', 'mtime', 'hrtime', 'i_tap', 'ntap', 'bus', 'time', 'gnrl_modif', 'tDateTime', 'root_id', 'p_target', 'p_from', 'raw_pfd_payload',)
    element_type = "EvtTap"
    pfd_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('iSchemeStatus', 101), ('outserv', 101), ('mtime', 101), ('hrtime', 101), ('i_tap', 101), ('ntap', 101), ('bus', 101), ('time', 103), ('gnrl_modif', 104), ('tDateTime', 104), ('root_id', 400), ('fold_id', 400), ('p_target', 400), ('p_from', 400), ('charact', 500)]
    numeric_names = ()
    reference_names = ()
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("outserv", "i", "outserv", py_name="outserv"),
        DgsProperty("mtime", "i", "mtime", py_name="mtime"),
        DgsProperty("hrtime", "i", "hrtime", py_name="hrtime"),
        DgsProperty("i_tap", "i", "i_tap", py_name="i_tap"),
        DgsProperty("ntap", "i", "ntap", py_name="ntap"),
        DgsProperty("bus", "i", "bus", py_name="bus"),
        DgsProperty("time", "r", "time", py_name="time"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("tDateTime", "i", "tDateTime", py_name="tDateTime"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("p_target", "p", "p_target", py_name="p_target"),
        DgsProperty("p_from", "p", "p_from", py_name="p_from"),
    ]

    def __init__(self) -> None:
        """Initialize source settings.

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
        self.outserv: int = 0
        self.mtime: int = 0
        self.hrtime: int = 0
        self.i_tap: int = 0
        self.ntap: int = 0
        self.bus: int = 0
        self.time: float = 0.0
        self.gnrl_modif: int = 0
        self.tDateTime: int = 0
        self.root_id: str | None = None
        self.p_target: str | None = None
        self.p_from: str | None = None
        self.raw_pfd_payload: bytes | None = None

    def numeric_vectors(self) -> Tuple[List[float | None], ...]:
        """Return source vectors in field order.

        :return: Ordered source vectors.
        """
        return ()

    def reference_vectors(self) -> Tuple[List[str | None], ...]:
        """Return source vectors in field order.

        :return: Ordered source vectors.
        """
        return ()
