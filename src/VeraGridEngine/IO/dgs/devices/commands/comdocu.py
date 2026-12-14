# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, split_dgs_line



class ComDocu(DGSElement):
    """PowerFactory device documentation settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'filter', 'annex', 'iSchemeStatus', 'iopt_tr2', 'iopt_tr3', 'iopt_lne', 'iopt_scp', 'iopt_sin', 'iopt_full', 'iopt_mod', 'iopt_inc', 'iopt_sel', 'ibrbus', 'fr_ctrl', 'idef', 'iopt_lst', 'idec', 'order', 'gnrl_modif', 'shw_elm', 'shw_mod', 'root_id', 'set', 'pSelObj', "raw_pfd_payload")
    element_type = "ComDocu"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("addoptions", "a:512", "addoptions", py_name="addoptions"),
        DgsProperty("filter", "a:70", "filter", py_name="filter"),
        DgsProperty("annex", "a:20", "annex", py_name="annex"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("iopt_tr2", "i", "iopt_tr2", py_name="iopt_tr2"),
        DgsProperty("iopt_tr3", "i", "iopt_tr3", py_name="iopt_tr3"),
        DgsProperty("iopt_lne", "i", "iopt_lne", py_name="iopt_lne"),
        DgsProperty("iopt_scp", "i", "iopt_scp", py_name="iopt_scp"),
        DgsProperty("iopt_sin", "i", "iopt_sin", py_name="iopt_sin"),
        DgsProperty("iopt_full", "i", "iopt_full", py_name="iopt_full"),
        DgsProperty("iopt_mod", "i", "iopt_mod", py_name="iopt_mod"),
        DgsProperty("iopt_inc", "i", "iopt_inc", py_name="iopt_inc"),
        DgsProperty("iopt_sel", "i", "iopt_sel", py_name="iopt_sel"),
        DgsProperty("ibrbus", "i", "ibrbus", py_name="ibrbus"),
        DgsProperty("fr_ctrl", "i", "fr_ctrl", py_name="fr_ctrl"),
        DgsProperty("idef", "i", "idef", py_name="idef"),
        DgsProperty("iopt_lst", "i", "iopt_lst", py_name="iopt_lst"),
        DgsProperty("idec", "i", "idec", py_name="idec"),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("shw_elm", "a:2048", "shw_elm", py_name="shw_elm"),
        DgsProperty("shw_mod", "a:2048", "shw_mod", py_name="shw_mod"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("set", "p", "set", py_name="set"),
        DgsProperty("pSelObj", "p", "pSelObj", py_name="pSelObj"),
    ]

    def __init__(self) -> None:
        """Initialize documentation settings.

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
        self.filter: str = ""
        self.annex: str = ""
        self.iSchemeStatus: int = 0
        self.iopt_tr2: int = 0
        self.iopt_tr3: int = 0
        self.iopt_lne: int = 0
        self.iopt_scp: int = 0
        self.iopt_sin: int = 0
        self.iopt_full: int = 0
        self.iopt_mod: int = 0
        self.iopt_inc: int = 0
        self.iopt_sel: int = 0
        self.ibrbus: int = 0
        self.fr_ctrl: int = 0
        self.idef: int = 0
        self.iopt_lst: int = 0
        self.idec: int = 0
        self.order: float = 0.0
        self.gnrl_modif: int = 0
        self.shw_elm: str = ""
        self.shw_mod: str = ""
        self.root_id: str | None = None
        self.set: str | None = None
        self.pSelObj: str | None = None
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> ComDocu:
        """Read documentation selections without trimming their text.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed documentation settings.
        """
        parts: List[str] = split_dgs_line(line)
        obj: ComDocu = super().parse_line(line, header_map)
        raw_shw_elm: str | None = dgs_get(parts, header_map, "shw_elm")
        raw_shw_mod: str | None = dgs_get(parts, header_map, "shw_mod")
        if raw_shw_elm is not None and raw_shw_elm != "*":
            obj.shw_elm = raw_shw_elm
        else:
            pass
        if raw_shw_mod is not None and raw_shw_mod != "*":
            obj.shw_mod = raw_shw_mod
        else:
            pass
        return obj
