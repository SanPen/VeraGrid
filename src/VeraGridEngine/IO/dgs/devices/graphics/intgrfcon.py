# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_intgrfcon_float_vector, split_dgs_line



class IntGrfcon(DGSElement):
    __slots__ = (
        "ID",
        "OP",
        "loc_name",
        "fold_id",
        "rX_SIZEROW",
        "rX_0",
        "rX_1",
        "rX_2",
        "rX_3",
        "rY_SIZEROW",
        "rY_0",
        "rY_1",
        "rY_2",
        "rY_3",
        "rX_4",
        "rX_5",
        "rX_6",
        "rX_7",
        "rX_8",
        "rX_9",
        "rY_4",
        "rY_5",
        "rY_6",
        "rY_7",
        "rY_8",
        "rY_9",
        "iDatConNr",
        "iLinSt",
        "rLinWd",
        "points_SIZEROW",
        "points_SIZECOL",
        "rX",
        "rY",
        "points",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "iSchemeStatus",
        "gnrl_modif",
    )
    element_type = 'IntGrfcon'
    properties_list = [
        DgsProperty('ID', 'a:40', 'DGS field ID (a:40)', py_name='ID'),
        DgsProperty('OP', 'a:1', 'DGS operation marker', py_name='OP'),
        DgsProperty('loc_name', 'a:40', 'DGS field loc_name (a:40)', py_name='loc_name'),
        DgsProperty('fold_id', 'p', 'DGS field fold_id (p)', py_name='fold_id'),
        DgsProperty('rX:SIZEROW', 'i', 'DGS field rX:SIZEROW (i)', py_name='rX_SIZEROW'),
        DgsProperty('rX:0', 'r', 'DGS field rX:0 (r)', py_name='rX_0'),
        DgsProperty('rX:1', 'r', 'DGS field rX:1 (r)', py_name='rX_1'),
        DgsProperty('rX:2', 'r', 'DGS field rX:2 (r)', py_name='rX_2'),
        DgsProperty('rX:3', 'r', 'DGS field rX:3 (r)', py_name='rX_3'),
        DgsProperty('rY:SIZEROW', 'i', 'DGS field rY:SIZEROW (i)', py_name='rY_SIZEROW'),
        DgsProperty('rY:0', 'r', 'DGS field rY:0 (r)', py_name='rY_0'),
        DgsProperty('rY:1', 'r', 'DGS field rY:1 (r)', py_name='rY_1'),
        DgsProperty('rY:2', 'r', 'DGS field rY:2 (r)', py_name='rY_2'),
        DgsProperty('rY:3', 'r', 'DGS field rY:3 (r)', py_name='rY_3'),
        DgsProperty('rX:4', 'r', 'DGS field rX:4 (r)', py_name='rX_4'),
        DgsProperty('rX:5', 'r', 'DGS field rX:5 (r)', py_name='rX_5'),
        DgsProperty('rX:6', 'r', 'DGS field rX:6 (r)', py_name='rX_6'),
        DgsProperty('rX:7', 'r', 'DGS field rX:7 (r)', py_name='rX_7'),
        DgsProperty('rX:8', 'r', 'DGS field rX:8 (r)', py_name='rX_8'),
        DgsProperty('rX:9', 'r', 'DGS field rX:9 (r)', py_name='rX_9'),
        DgsProperty('rY:4', 'r', 'DGS field rY:4 (r)', py_name='rY_4'),
        DgsProperty('rY:5', 'r', 'DGS field rY:5 (r)', py_name='rY_5'),
        DgsProperty('rY:6', 'r', 'DGS field rY:6 (r)', py_name='rY_6'),
        DgsProperty('rY:7', 'r', 'DGS field rY:7 (r)', py_name='rY_7'),
        DgsProperty('rY:8', 'r', 'DGS field rY:8 (r)', py_name='rY_8'),
        DgsProperty('rY:9', 'r', 'DGS field rY:9 (r)', py_name='rY_9'),
        DgsProperty('iDatConNr', 'i', 'Graphic connector or terminal ordinal', py_name='iDatConNr'),
        DgsProperty('iLinSt', 'i', 'Graphic connector line style', py_name='iLinSt'),
        DgsProperty('rLinWd', 'r', 'Graphic connector line width', py_name='rLinWd'),
        DgsProperty('points:SIZEROW', 'i', 'Number of point-matrix rows', py_name='points_SIZEROW'),
        DgsProperty('points:SIZECOL', 'i', 'Number of point-matrix columns', py_name='points_SIZECOL'),
        DgsExactOptionalProperty("chr_name", "a:40", "Stored IntGrfcon field chr_name", py_name="chr_name", optional=True),
        DgsExactOptionalProperty("for_name", "a:100", "Stored IntGrfcon field for_name", py_name="for_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored IntGrfcon field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored IntGrfcon field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored IntGrfcon field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored IntGrfcon field gnrl_modif", py_name="gnrl_modif", optional=True),
    ]

    def __init__(self) -> None:
        self.ID: str = ""
        self.OP: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.rX_SIZEROW: int = 0
        self.rX_0: float = 0.0
        self.rX_1: float = 0.0
        self.rX_2: float = 0.0
        self.rX_3: float = 0.0
        self.rY_SIZEROW: int = 0
        self.rY_0: float = 0.0
        self.rY_1: float = 0.0
        self.rY_2: float = 0.0
        self.rY_3: float = 0.0
        self.rX_4: float = 0.0
        self.rX_5: float = 0.0
        self.rX_6: float = 0.0
        self.rX_7: float = 0.0
        self.rX_8: float = 0.0
        self.rX_9: float = 0.0
        self.rY_4: float = 0.0
        self.rY_5: float = 0.0
        self.rY_6: float = 0.0
        self.rY_7: float = 0.0
        self.rY_8: float = 0.0
        self.rY_9: float = 0.0
        self.iDatConNr: int = -1
        self.iLinSt: int = 0
        self.rLinWd: float = 0.0
        self.points_SIZEROW: int = 0
        self.points_SIZECOL: int = 0
        self.rX: List[float] = list()
        self.rY: List[float] = list()
        self.points: List[tuple[float, float]] = list()
        self.chr_name: str | None = None
        self.for_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.gnrl_modif: int | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> "IntGrfcon":
        """Parse connector geometry without imposing a fixed vector length."""
        obj: IntGrfcon = super().parse_line(line=line, header_map=header_map)
        parts: List[str] = split_dgs_line(line)

        obj.rX = parse_intgrfcon_float_vector(parts=parts, header_map=header_map, prefix="rX", size=int(obj.rX_SIZEROW))
        obj.rY = parse_intgrfcon_float_vector(parts=parts, header_map=header_map, prefix="rY", size=int(obj.rY_SIZEROW))

        matrix_points: List[tuple[float, float]] = list()
        for row_index in range(int(obj.points_SIZEROW)):
            raw_x: str | None = dgs_get(parts=parts, header_map=header_map, key=f"points:{row_index}:0")
            raw_y: str | None = dgs_get(parts=parts, header_map=header_map, key=f"points:{row_index}:1")
            if raw_x is None or raw_y is None or raw_x.strip() in {"", "*"} or raw_y.strip() in {"", "*"}:
                break
            try:
                matrix_points.append((float(raw_x.replace(",", ".")), float(raw_y.replace(",", "."))))
            except ValueError:
                break
        obj.points = matrix_points
        return obj
