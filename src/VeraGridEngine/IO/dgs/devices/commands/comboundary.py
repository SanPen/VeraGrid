# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List, Tuple


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ComBoundary(DGSElement):
    """PowerFactory ComBoundary source settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'iSchemeStatus', 'frm_select', 'iopt_select', 'iFiNet', 'iopt_split', 'iopt_inter', 'iLineDist', 'order', 'gnrl_modif', 'root_id', 'pRegions', 'pBranches', 'pFiBorder', 'bndfoldname', 'raw_pfd_payload',)
    element_type = "ComBoundary"
    pfd_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('addoptions', 200), ('iSchemeStatus', 101), ('frm_select', 101), ('iopt_select', 101), ('iFiNet', 101), ('iopt_split', 101), ('iopt_inter', 101), ('iLineDist', 101), ('order', 102), ('gnrl_modif', 104), ('dataExtBlob', 303), ('root_id', 400), ('fold_id', 400), ('pRegions', 400), ('pBranches', 400), ('pFiBorder', 400), ('bndfoldname', 400), ('charact', 500)]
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
        DgsProperty("addoptions", "a:512", "addoptions", py_name="addoptions"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("frm_select", "i", "frm_select", py_name="frm_select"),
        DgsProperty("iopt_select", "i", "iopt_select", py_name="iopt_select"),
        DgsProperty("iFiNet", "i", "iFiNet", py_name="iFiNet"),
        DgsProperty("iopt_split", "i", "iopt_split", py_name="iopt_split"),
        DgsProperty("iopt_inter", "i", "iopt_inter", py_name="iopt_inter"),
        DgsProperty("iLineDist", "i", "iLineDist", py_name="iLineDist"),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("pRegions", "p", "pRegions", py_name="pRegions"),
        DgsProperty("pBranches", "p", "pBranches", py_name="pBranches"),
        DgsProperty("pFiBorder", "p", "pFiBorder", py_name="pFiBorder"),
        DgsProperty("bndfoldname", "p", "bndfoldname", py_name="bndfoldname"),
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
        self.addoptions: str = ""
        self.iSchemeStatus: int = 0
        self.frm_select: int = 0
        self.iopt_select: int = 0
        self.iFiNet: int = 0
        self.iopt_split: int = 0
        self.iopt_inter: int = 0
        self.iLineDist: int = 0
        self.order: float = 0.0
        self.gnrl_modif: int = 0
        self.root_id: str | None = None
        self.pRegions: str | None = None
        self.pBranches: str | None = None
        self.pFiBorder: str | None = None
        self.bndfoldname: str | None = None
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
