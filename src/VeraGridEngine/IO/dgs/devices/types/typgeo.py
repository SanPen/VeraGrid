# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, split_dgs_line



class TypGeo(DGSElement):
    __slots__ = (
        "ID",
        "OP",
        "loc_name",
        "fold_id",
        "nlear",
        "nlcir",
        "xy_e_SIZEROW",
        "xy_e_SIZECOL",
        "xy_c_SIZEROW",
        "xy_c_SIZECOL",
        "xy_c_0_0",
        "xy_c_0_1",
        "xy_c_0_2",
        "xy_c_0_3",
        "xy_c_0_4",
        "xy_c_0_5",
        "xy_c_0_6",
        "xy_c_row_0",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "manuf",
        "appr_modby",
        "iSchemeStatus",
        "appr_status",
        "gnrl_modif",
        "appr_modif",
        "root_id",
        "doc_id",
    )
    element_type = 'TypGeo'
    properties_list = [
        DgsProperty('ID', 'a:40', 'Unique identifier of the tower geometry type', py_name='ID'),
        DgsProperty('OP', 'a:1', 'DGS operation marker for the tower geometry type', py_name='OP'),
        DgsProperty('loc_name', 'a:80', 'Name of the tower geometry type', py_name='loc_name'),
        DgsProperty('fold_id', 'p', 'Folder containing the tower geometry type', py_name='fold_id'),
        DgsProperty('nlear', 'i', 'Number of earth wires in the tower geometry', py_name='nlear'),
        DgsProperty('nlcir', 'i', 'Number of line circuits represented by the tower geometry', py_name='nlcir'),
        DgsProperty('xy_e:SIZEROW', 'i', 'Number of earth-wire coordinate rows', py_name='xy_e_SIZEROW'),
        DgsProperty('xy_e:SIZECOL', 'i', 'Number of earth-wire coordinate columns', py_name='xy_e_SIZECOL'),
        DgsProperty('xy_c:SIZEROW', 'i', 'Number of conductor coordinate rows', py_name='xy_c_SIZEROW'),
        DgsProperty('xy_c:SIZECOL', 'i', 'Number of conductor coordinate columns', py_name='xy_c_SIZECOL'),
        DgsProperty('xy_c:0:0', 'r', 'Conductor geometry matrix entry row 0 column 0', py_name='xy_c_0_0'),
        DgsProperty('xy_c:0:1', 'r', 'Conductor geometry matrix entry row 0 column 1', py_name='xy_c_0_1'),
        DgsProperty('xy_c:0:2', 'r', 'Conductor geometry matrix entry row 0 column 2', py_name='xy_c_0_2'),
        DgsProperty('xy_c:0:3', 'r', 'Conductor geometry matrix entry row 0 column 3', py_name='xy_c_0_3'),
        DgsProperty('xy_c:0:4', 'r', 'Conductor geometry matrix entry row 0 column 4', py_name='xy_c_0_4'),
        DgsProperty('xy_c:0:5', 'r', 'Conductor geometry matrix entry row 0 column 5', py_name='xy_c_0_5'),
        DgsProperty('xy_c:0:6', 'r', 'Conductor geometry matrix entry row 0 column 6', py_name='xy_c_0_6'),
        DgsExactOptionalProperty("chr_name", "a:40", "Stored TypGeo field chr_name", py_name="chr_name", optional=True),
        DgsExactOptionalProperty("for_name", "a:100", "Stored TypGeo field for_name", py_name="for_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored TypGeo field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored TypGeo field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("manuf", "a:40", "Stored TypGeo field manuf", py_name="manuf", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored TypGeo field appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored TypGeo field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored TypGeo field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored TypGeo field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored TypGeo field appr_modif", py_name="appr_modif", optional=True),
        DgsProperty("root_id", "p", "Stored TypGeo reference root_id", py_name="root_id", optional=True),
        DgsProperty("doc_id", "p", "Stored TypGeo reference doc_id", py_name="doc_id", optional=True),
    ]

    def __init__(self) -> None:
        self.ID: str = ""
        self.OP: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.nlear: int = 0
        self.nlcir: int = 0
        self.xy_e_SIZEROW: int = 0
        self.xy_e_SIZECOL: int = 0
        self.xy_c_SIZEROW: int = 0
        self.xy_c_SIZECOL: int = 0
        self.xy_c_0_0: float = 0.0
        self.xy_c_0_1: float = 0.0
        self.xy_c_0_2: float = 0.0
        self.xy_c_0_3: float = 0.0
        self.xy_c_0_4: float = 0.0
        self.xy_c_0_5: float = 0.0
        self.xy_c_0_6: float = 0.0
        self.xy_c_row_0: List[float] = list()
        self.chr_name: str | None = None
        self.for_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.manuf: str | None = None
        self.appr_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.appr_status: int | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None
        self.root_id: str | None = None
        self.doc_id: str | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]):
        parts = split_dgs_line(line)
        obj = super().parse_line(line, header_map)

        obj.ID = str(cls.properties['ID'].parse(dgs_get(parts, header_map, 'ID') or ""))
        obj.OP = str(cls.properties['OP'].parse(dgs_get(parts, header_map, 'OP') or ""))
        obj.loc_name = str(cls.properties['loc_name'].parse(dgs_get(parts, header_map, 'loc_name') or ""))
        fold_raw = dgs_get(parts, header_map, 'fold_id')
        obj.fold_id = str(cls.properties['fold_id'].parse(fold_raw or "")) if fold_raw is not None else ""
        obj.nlear = int(cls.properties['nlear'].parse(dgs_get(parts, header_map, 'nlear') or "0") or 0)
        obj.nlcir = int(cls.properties['nlcir'].parse(dgs_get(parts, header_map, 'nlcir') or "0") or 0)
        obj.xy_e_SIZEROW = int(
            cls.properties['xy_e:SIZEROW'].parse(dgs_get(parts, header_map, 'xy_e:SIZEROW') or "0") or 0)
        obj.xy_e_SIZECOL = int(
            cls.properties['xy_e:SIZECOL'].parse(dgs_get(parts, header_map, 'xy_e:SIZECOL') or "0") or 0)
        obj.xy_c_SIZEROW = int(
            cls.properties['xy_c:SIZEROW'].parse(dgs_get(parts, header_map, 'xy_c:SIZEROW') or "0") or 0)
        obj.xy_c_SIZECOL = int(
            cls.properties['xy_c:SIZECOL'].parse(dgs_get(parts, header_map, 'xy_c:SIZECOL') or "0") or 0)

        row_values: List[float] = list()
        for idx in range(7):
            key = f'xy_c:0:{idx}'
            value = float(cls.properties[key].parse(dgs_get(parts, header_map, key) or "0") or 0.0)
            row_values.append(value)

        obj.xy_c_0_0 = row_values[0]
        obj.xy_c_0_1 = row_values[1]
        obj.xy_c_0_2 = row_values[2]
        obj.xy_c_0_3 = row_values[3]
        obj.xy_c_0_4 = row_values[4]
        obj.xy_c_0_5 = row_values[5]
        obj.xy_c_0_6 = row_values[6]
        obj.xy_c_row_0 = row_values

        return obj
