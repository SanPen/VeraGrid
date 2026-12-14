# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import bounded_dgs_matrix_columns, dgs_get, parse_dgs_bounded_float_vector, parse_dgs_real_matrix, parse_dgs_size, parse_dgs_string_vector, split_dgs_line



class TypTow(DGSElement):
    """PowerFactory tower type (TypTow) mapped to VeraGrid OverheadLineType."""
    pfd_extra_vector_names = ("systpCct",)
    pfd_extra_matrix_names = ("R_c", "X_c", "L_c", "L_c0", "L_c1", "G_c", "B_c", "C_c", "C_c0", "C_c1")
    __slots__ = (
        "ID",
        "OP",
        "loc_name",
        "fold_id",
        "frnom",
        "nlear",
        "nlcir",
        "gearth",
        "i_mode",
        "iTransMode",
        "pcond_e_SIZEROW",
        "pcond_e",
        "nphas_SIZEROW",
        "pcond_c",
        "pcond_c_SIZEROW",
        "nphas",
        "ktrto_SIZEROW",
        "ktrto",
        "xy_e_SIZEROW",
        "xy_e_SIZECOL",
        "xy_e",
        "xy_c_SIZEROW",
        "xy_c_SIZECOL",
        "xy_c",
        "R_c0_SIZEROW",
        "R_c0_SIZECOL",
        "R_c0",
        "X_c0_SIZEROW",
        "X_c0_SIZECOL",
        "X_c0",
        "R_c1_SIZEROW",
        "R_c1_SIZECOL",
        "R_c1",
        "X_c1_SIZEROW",
        "X_c1_SIZECOL",
        "X_c1",
        "B_c0_SIZEROW",
        "B_c0_SIZECOL",
        "B_c0",
        "B_c1_SIZEROW",
        "B_c1_SIZECOL",
        "B_c1",
        "G_c0_SIZEROW",
        "G_c0_SIZECOL",
        "G_c0",
        "G_c1_SIZEROW",
        "G_c1_SIZECOL",
        "G_c1",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "manuf",
        "appr_modby",
        "iSchemeStatus",
        "earthReturn",
        "systp",
        "appr_status",
        "rearth",
        "gshunt",
        "frnomdc",
        "sline",
        "gnrl_modif",
        "appr_modif",
        "root_id",
        "doc_id",
        "pStoch",
        "pfd_vectors",
        "pfd_matrices",
        "pfd_matrix_columns",
        "pfd_description",
        "pfd_description_components",
        "pfd_metadata_version",
        "pfd_metadata_key",
        "pfd_metadata_change_log",
        "pfd_data_ext_blob",
        "raw_pfd_payload",
    )

    element_type = 'TypTow'

    properties_list = [
        DgsProperty(name='FID', dgs_type='a:40', description='Unique identifier for DGS file', py_name='ID'),
        DgsProperty(name='OP', dgs_type='a:1', description='Operation', py_name='OP'),
        DgsProperty(name='loc_name', dgs_type='a:80', description='Name', py_name='loc_name'),
        DgsProperty(name='fold_id', dgs_type='p', description='In Folder', py_name='fold_id'),
        DgsProperty(name='frnom', dgs_type='r', description='Nominal Frequency in Hz', py_name='frnom'),
        DgsProperty(name='nlear', dgs_type='i', description='Number of Earth Wires', py_name='nlear'),
        DgsProperty(name='nlcir', dgs_type='i', description='Number of Line Circuits', py_name='nlcir'),
        DgsProperty(name='gearth', dgs_type='r', description='Earth conductivity in uS/cm', py_name='gearth'),
        DgsProperty(name='i_mode', dgs_type='i', description='Tower model mode code', py_name='i_mode'),
        DgsProperty(name='iTransMode', dgs_type='i', description='Transposition: 0 none, 1 circuit-wise, 2 symmetrical, 3 perfect', py_name='iTransMode'),
        DgsProperty(name='pcond_e:SIZEROW', dgs_type='i', description='Earth conductor vector size',
                    py_name='pcond_e_SIZEROW'),
        DgsProperty(name='pcond_e:0', dgs_type='p', description='Earth conductor pointer 0', py_name='pcond_e_0'),
        DgsProperty(name='pcond_e:1', dgs_type='p', description='Earth conductor pointer 1', py_name='pcond_e_1'),
        DgsProperty(name='nphas:SIZEROW', dgs_type='i', description='Phase-count vector size', py_name='nphas_SIZEROW'),
        DgsProperty(name='nphas:0', dgs_type='r', description='Phase count value 0', py_name='nphas_0'),
        DgsProperty(name='nphas:1', dgs_type='r', description='Phase count value 1', py_name='nphas_1'),
        DgsProperty(name='ktrto:SIZEROW', dgs_type='i', description='Transposition vector size',
                    py_name='ktrto_SIZEROW'),
        DgsProperty(name='ktrto:0', dgs_type='r', description='Transposition value 0', py_name='ktrto_0'),
        DgsProperty(name='ktrto:1', dgs_type='r', description='Transposition value 1', py_name='ktrto_1'),
        DgsProperty(name='pcond_c:SIZEROW', dgs_type='i', description='Circuit conductor vector size',
                    py_name='pcond_c_SIZEROW'),
        DgsProperty(name='pcond_c:0', dgs_type='p', description='Circuit conductor pointer 0', py_name='pcond_c_0'),
        DgsProperty(name='pcond_c:1', dgs_type='p', description='Circuit conductor pointer 1', py_name='pcond_c_1'),
        DgsProperty(name='xy_e:SIZEROW', dgs_type='i', description='Earth coordinate matrix rows',
                    py_name='xy_e_SIZEROW'),
        DgsProperty(name='xy_e:SIZECOL', dgs_type='i', description='Earth coordinate matrix columns',
                    py_name='xy_e_SIZECOL'),
        DgsProperty(name='xy_e:0:0', dgs_type='r', description='Earth coordinate [0,0]', py_name='xy_e_0_0'),
        DgsProperty(name='xy_e:0:1', dgs_type='r', description='Earth coordinate [0,1]', py_name='xy_e_0_1'),
        DgsProperty(name='xy_e:1:0', dgs_type='r', description='Earth coordinate [1,0]', py_name='xy_e_1_0'),
        DgsProperty(name='xy_e:1:1', dgs_type='r', description='Earth coordinate [1,1]', py_name='xy_e_1_1'),
        DgsProperty(name='xy_c:SIZEROW', dgs_type='i', description='Circuit coordinate matrix rows',
                    py_name='xy_c_SIZEROW'),
        DgsProperty(name='xy_c:SIZECOL', dgs_type='i', description='Circuit coordinate matrix columns',
                    py_name='xy_c_SIZECOL'),
        DgsProperty(name='xy_c:0:0', dgs_type='r', description='Circuit coordinate [0,0]', py_name='xy_c_0_0'),
        DgsProperty(name='xy_c:0:1', dgs_type='r', description='Circuit coordinate [0,1]', py_name='xy_c_0_1'),
        DgsProperty(name='xy_c:0:2', dgs_type='r', description='Circuit coordinate [0,2]', py_name='xy_c_0_2'),
        DgsProperty(name='xy_c:0:3', dgs_type='r', description='Circuit coordinate [0,3]', py_name='xy_c_0_3'),
        DgsProperty(name='xy_c:0:4', dgs_type='r', description='Circuit coordinate [0,4]', py_name='xy_c_0_4'),
        DgsProperty(name='xy_c:0:5', dgs_type='r', description='Circuit coordinate [0,5]', py_name='xy_c_0_5'),
        DgsProperty(name='xy_c:1:0', dgs_type='r', description='Circuit coordinate [1,0]', py_name='xy_c_1_0'),
        DgsProperty(name='xy_c:1:1', dgs_type='r', description='Circuit coordinate [1,1]', py_name='xy_c_1_1'),
        DgsProperty(name='xy_c:1:2', dgs_type='r', description='Circuit coordinate [1,2]', py_name='xy_c_1_2'),
        DgsProperty(name='xy_c:1:3', dgs_type='r', description='Circuit coordinate [1,3]', py_name='xy_c_1_3'),
        DgsProperty(name='xy_c:1:4', dgs_type='r', description='Circuit coordinate [1,4]', py_name='xy_c_1_4'),
        DgsProperty(name='xy_c:1:5', dgs_type='r', description='Circuit coordinate [1,5]', py_name='xy_c_1_5'),
        DgsProperty(name='R_c0:SIZEROW', dgs_type='i', description='R_c0 matrix rows', py_name='R_c0_SIZEROW'),
        DgsProperty(name='R_c0:SIZECOL', dgs_type='i', description='R_c0 matrix cols', py_name='R_c0_SIZECOL'),
        DgsProperty(name='R_c0:0:0', dgs_type='r', description='R_c0 [0,0]', py_name='R_c0_0_0'),
        DgsProperty(name='R_c0:0:1', dgs_type='r', description='R_c0 [0,1]', py_name='R_c0_0_1'),
        DgsProperty(name='R_c0:1:0', dgs_type='r', description='R_c0 [1,0]', py_name='R_c0_1_0'),
        DgsProperty(name='R_c0:1:1', dgs_type='r', description='R_c0 [1,1]', py_name='R_c0_1_1'),
        DgsProperty(name='X_c0:SIZEROW', dgs_type='i', description='X_c0 matrix rows', py_name='X_c0_SIZEROW'),
        DgsProperty(name='X_c0:SIZECOL', dgs_type='i', description='X_c0 matrix cols', py_name='X_c0_SIZECOL'),
        DgsProperty(name='X_c0:0:0', dgs_type='r', description='X_c0 [0,0]', py_name='X_c0_0_0'),
        DgsProperty(name='X_c0:0:1', dgs_type='r', description='X_c0 [0,1]', py_name='X_c0_0_1'),
        DgsProperty(name='X_c0:1:0', dgs_type='r', description='X_c0 [1,0]', py_name='X_c0_1_0'),
        DgsProperty(name='X_c0:1:1', dgs_type='r', description='X_c0 [1,1]', py_name='X_c0_1_1'),
        DgsProperty(name='R_c1:SIZEROW', dgs_type='i', description='R_c1 matrix rows', py_name='R_c1_SIZEROW'),
        DgsProperty(name='R_c1:SIZECOL', dgs_type='i', description='R_c1 matrix cols', py_name='R_c1_SIZECOL'),
        DgsProperty(name='R_c1:0:0', dgs_type='r', description='R_c1 [0,0]', py_name='R_c1_0_0'),
        DgsProperty(name='R_c1:0:1', dgs_type='r', description='R_c1 [0,1]', py_name='R_c1_0_1'),
        DgsProperty(name='R_c1:1:0', dgs_type='r', description='R_c1 [1,0]', py_name='R_c1_1_0'),
        DgsProperty(name='R_c1:1:1', dgs_type='r', description='R_c1 [1,1]', py_name='R_c1_1_1'),
        DgsProperty(name='X_c1:SIZEROW', dgs_type='i', description='X_c1 matrix rows', py_name='X_c1_SIZEROW'),
        DgsProperty(name='X_c1:SIZECOL', dgs_type='i', description='X_c1 matrix cols', py_name='X_c1_SIZECOL'),
        DgsProperty(name='X_c1:0:0', dgs_type='r', description='X_c1 [0,0]', py_name='X_c1_0_0'),
        DgsProperty(name='X_c1:0:1', dgs_type='r', description='X_c1 [0,1]', py_name='X_c1_0_1'),
        DgsProperty(name='X_c1:1:0', dgs_type='r', description='X_c1 [1,0]', py_name='X_c1_1_0'),
        DgsProperty(name='X_c1:1:1', dgs_type='r', description='X_c1 [1,1]', py_name='X_c1_1_1'),
        DgsProperty(name='B_c0:SIZEROW', dgs_type='i', description='B_c0 matrix rows', py_name='B_c0_SIZEROW'),
        DgsProperty(name='B_c0:SIZECOL', dgs_type='i', description='B_c0 matrix cols', py_name='B_c0_SIZECOL'),
        DgsProperty(name='B_c0:0:0', dgs_type='r', description='B_c0 [0,0]', py_name='B_c0_0_0'),
        DgsProperty(name='B_c0:0:1', dgs_type='r', description='B_c0 [0,1]', py_name='B_c0_0_1'),
        DgsProperty(name='B_c0:1:0', dgs_type='r', description='B_c0 [1,0]', py_name='B_c0_1_0'),
        DgsProperty(name='B_c0:1:1', dgs_type='r', description='B_c0 [1,1]', py_name='B_c0_1_1'),
        DgsProperty(name='B_c1:SIZEROW', dgs_type='i', description='B_c1 matrix rows', py_name='B_c1_SIZEROW'),
        DgsProperty(name='B_c1:SIZECOL', dgs_type='i', description='B_c1 matrix cols', py_name='B_c1_SIZECOL'),
        DgsProperty(name='B_c1:0:0', dgs_type='r', description='B_c1 [0,0]', py_name='B_c1_0_0'),
        DgsProperty(name='B_c1:0:1', dgs_type='r', description='B_c1 [0,1]', py_name='B_c1_0_1'),
        DgsProperty(name='B_c1:1:0', dgs_type='r', description='B_c1 [1,0]', py_name='B_c1_1_0'),
        DgsProperty(name='B_c1:1:1', dgs_type='r', description='B_c1 [1,1]', py_name='B_c1_1_1'),
        DgsProperty(name='G_c0:SIZEROW', dgs_type='i', description='G_c0 matrix rows', py_name='G_c0_SIZEROW'),
        DgsProperty(name='G_c0:SIZECOL', dgs_type='i', description='G_c0 matrix cols', py_name='G_c0_SIZECOL'),
        DgsProperty(name='G_c0:0:0', dgs_type='r', description='G_c0 [0,0]', py_name='G_c0_0_0'),
        DgsProperty(name='G_c0:0:1', dgs_type='r', description='G_c0 [0,1]', py_name='G_c0_0_1'),
        DgsProperty(name='G_c0:1:0', dgs_type='r', description='G_c0 [1,0]', py_name='G_c0_1_0'),
        DgsProperty(name='G_c0:1:1', dgs_type='r', description='G_c0 [1,1]', py_name='G_c0_1_1'),
        DgsProperty(name='G_c1:SIZEROW', dgs_type='i', description='G_c1 matrix rows', py_name='G_c1_SIZEROW'),
        DgsProperty(name='G_c1:SIZECOL', dgs_type='i', description='G_c1 matrix cols', py_name='G_c1_SIZECOL'),
        DgsProperty(name='G_c1:0:0', dgs_type='r', description='G_c1 [0,0]', py_name='G_c1_0_0'),
        DgsProperty(name='G_c1:0:1', dgs_type='r', description='G_c1 [0,1]', py_name='G_c1_0_1'),
        DgsProperty(name='G_c1:1:0', dgs_type='r', description='G_c1 [1,0]', py_name='G_c1_1_0'),
        DgsProperty(name='G_c1:1:1', dgs_type='r', description='G_c1 [1,1]', py_name='G_c1_1_1'),
        DgsExactOptionalProperty("chr_name", "a:40", "Stored TypTow field chr_name", py_name="chr_name", optional=True),
        DgsExactOptionalProperty("for_name", "a:100", "Stored TypTow field for_name", py_name="for_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored TypTow field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored TypTow field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("manuf", "a:40", "Stored TypTow field manuf", py_name="manuf", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored TypTow field appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored TypTow field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("earthReturn", "i", "Stored TypTow field earthReturn", py_name="earthReturn", optional=True),
        DgsExactOptionalProperty("systp", "i", "Stored TypTow field systp", py_name="systp", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored TypTow field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("rearth", "r", "Stored TypTow field rearth", py_name="rearth", optional=True),
        DgsExactOptionalProperty("gshunt", "r", "Stored TypTow field gshunt", py_name="gshunt", optional=True),
        DgsExactOptionalProperty("frnomdc", "r", "Stored TypTow field frnomdc", py_name="frnomdc", optional=True),
        DgsExactOptionalProperty("sline", "r", "Stored TypTow field sline", py_name="sline", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored TypTow field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored TypTow field appr_modif", py_name="appr_modif", optional=True),
        DgsProperty("root_id", "p", "Stored TypTow reference root_id", py_name="root_id", optional=True),
        DgsProperty("doc_id", "p", "Stored TypTow reference doc_id", py_name="doc_id", optional=True),
        DgsProperty("pStoch", "p", "Stored TypTow reference pStoch", py_name="pStoch", optional=True),
    ]

    def __init__(self):
        # Base scalar fields
        self.ID: str = ''
        self.OP: str = ''
        self.loc_name: str = ''
        self.fold_id: str | None = None
        self.frnom: float = 50.0
        self.nlear: int = 0
        self.nlcir: int = 1
        self.gearth: float = 0.0
        self.i_mode: int = 0
        self.iTransMode: int = 0

        # Dynamic fields (variable-size vectors/matrices)
        self.pcond_e_SIZEROW: int = 0
        self.pcond_e: List[str | None] = list()
        self.nphas_SIZEROW: int = 0
        self.pcond_c: List[str | None] = list()
        self.pcond_c_SIZEROW: int = 0
        self.nphas: List[float] = list()
        self.ktrto_SIZEROW: int = 0
        self.ktrto: List[float] = list()
        self.xy_e_SIZEROW: int = 0
        self.xy_e_SIZECOL: int = 0
        self.xy_e: List[List[float]] = list()  # Each row: [x, y]
        self.xy_c_SIZEROW: int = 0
        self.xy_c_SIZECOL: int = 0
        self.xy_c: List[List[float]] = list()  # Each row: [xA, xB, xC, yA, yB, yC]
        self.R_c0_SIZEROW: int = 0
        self.R_c0_SIZECOL: int = 0
        self.R_c0: List[List[float]] = list()
        self.X_c0_SIZEROW: int = 0
        self.X_c0_SIZECOL: int = 0
        self.X_c0: List[List[float]] = list()
        self.R_c1_SIZEROW: int = 0
        self.R_c1_SIZECOL: int = 0
        self.R_c1: List[List[float]] = list()
        self.X_c1_SIZEROW: int = 0
        self.X_c1_SIZECOL: int = 0
        self.X_c1: List[List[float]] = list()
        self.B_c0_SIZEROW: int = 0
        self.B_c0_SIZECOL: int = 0
        self.B_c0: List[List[float]] = list()
        self.B_c1_SIZEROW: int = 0
        self.B_c1_SIZECOL: int = 0
        self.B_c1: List[List[float]] = list()
        self.G_c0_SIZEROW: int = 0
        self.G_c0_SIZECOL: int = 0
        self.G_c0: List[List[float]] = list()
        self.G_c1_SIZEROW: int = 0
        self.G_c1_SIZECOL: int = 0
        self.G_c1: List[List[float]] = list()
        self.chr_name: str | None = None
        self.for_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.manuf: str | None = None
        self.appr_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.earthReturn: int | None = None
        self.systp: int | None = None
        self.appr_status: int | None = None
        self.rearth: float | None = None
        self.gshunt: float | None = None
        self.frnomdc: float | None = None
        self.sline: float | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None
        self.root_id: str | None = None
        self.doc_id: str | None = None
        self.pStoch: str | None = None
        self.pfd_vectors: dict[str, list[float]] = dict()
        self.pfd_matrices: dict[str, list[list[float]]] = dict()
        self.pfd_matrix_columns: dict[str, int] = dict()
        self.pfd_description: str = ""
        self.pfd_description_components: list[str] = list()
        self.pfd_metadata_version: str = ""
        self.pfd_metadata_key: str = ""
        self.pfd_metadata_change_log: str = ""
        self.pfd_data_ext_blob: bytes = b""
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]):
        """Parse TypTow data line including variable-sized arrays/matrices."""
        parts = split_dgs_line(line)
        obj = cls()

        # Parse the scalar fields via the base schema
        for prop in cls.properties_list:
            idx = header_map.get(prop.name)
            if idx is None and prop.name == 'FID':
                idx = header_map.get('ID')

            # Indexed vector and matrix members are reconstructed below into
            # their aggregate slotted fields, so they are not standalone attrs.
            is_dynamic_member: bool = any(part.isdigit() for part in prop.name.split(':'))
            if idx is not None and 0 <= idx < len(parts):
                if is_dynamic_member:
                    pass
                else:
                    raw = parts[idx]
                    val = prop.parse(raw)
                    setattr(obj, prop.py_name, val)

        # Variable-size vectors
        # Conductor types for earth wires
        raw_n = dgs_get(parts, header_map, 'pcond_e:SIZEROW')
        n = int(float(raw_n.replace(',', '.'))) if raw_n is not None and raw_n.strip() != '' else 0
        obj.pcond_e_SIZEROW = n
        obj.pcond_e = list()
        for i in range(n):
            raw_ptr = dgs_get(parts, header_map, f'pcond_e:{i}')
            raw_ptr = raw_ptr.strip() if raw_ptr is not None else ''
            obj.pcond_e.append(raw_ptr if raw_ptr != '' and raw_ptr != '*' else None)

        # Num. of phases per circuit (often 3)
        raw_nphas = dgs_get(parts, header_map, 'nphas:SIZEROW')
        nphas_n = int(float(raw_nphas.replace(',', '.'))) if raw_nphas is not None and raw_nphas.strip() != '' else 0
        obj.nphas_SIZEROW = nphas_n
        obj.nphas = list()
        for i in range(nphas_n):
            raw_v = dgs_get(parts, header_map, f'nphas:{i}')
            raw_v = raw_v.strip() if raw_v is not None else ''
            obj.nphas.append(float(raw_v.replace(',', '.')) if raw_v != '' and raw_v != '*' else 0.0)

        # Transposition flags per circuit
        raw_ktrto = dgs_get(parts, header_map, 'ktrto:SIZEROW')
        ktrto_n = int(float(raw_ktrto.replace(',', '.'))) if raw_ktrto is not None and raw_ktrto.strip() != '' else 0
        obj.ktrto_SIZEROW = ktrto_n
        obj.ktrto = list()
        for i in range(ktrto_n):
            raw_v = dgs_get(parts, header_map, f'ktrto:{i}')
            raw_v = raw_v.strip() if raw_v is not None else ''
            obj.ktrto.append(float(raw_v.replace(',', '.')) if raw_v != '' and raw_v != '*' else 0.0)

        # Conductor types for line circuits
        raw_pc = dgs_get(parts, header_map, 'pcond_c:SIZEROW')
        pc_n = int(float(raw_pc.replace(',', '.'))) if raw_pc is not None and raw_pc.strip() != '' else 0
        obj.pcond_c_SIZEROW = pc_n
        obj.pcond_c = list()
        for i in range(pc_n):
            raw_ptr = dgs_get(parts, header_map, f'pcond_c:{i}')
            raw_ptr = raw_ptr.strip() if raw_ptr is not None else ''
            obj.pcond_c.append(raw_ptr if raw_ptr != '' and raw_ptr != '*' else None)

        # Earth wire coordinates: xy_e is a matrix with 2 columns (x, y) in meters
        raw_xy_e_rows = dgs_get(parts, header_map, 'xy_e:SIZEROW')
        xy_e_rows = int(
            float(raw_xy_e_rows.replace(',', '.'))) if raw_xy_e_rows is not None and raw_xy_e_rows.strip() != '' else 0
        raw_xy_e_cols = dgs_get(parts, header_map, 'xy_e:SIZECOL')
        xy_e_cols = int(
            float(raw_xy_e_cols.replace(',', '.'))) if raw_xy_e_cols is not None and raw_xy_e_cols.strip() != '' else 0
        obj.xy_e_SIZEROW = xy_e_rows
        obj.xy_e_SIZECOL = xy_e_cols

        obj.xy_e = list()
        for r in range(xy_e_rows):
            row: List[float] = list()
            for c in range(xy_e_cols):
                raw_v = dgs_get(parts, header_map, f'xy_e:{r}:{c}')
                raw_v = raw_v.strip() if raw_v is not None else ''
                row.append(float(raw_v.replace(',', '.')) if raw_v != '' and raw_v != '*' else 0.0)
            obj.xy_e.append(row)

        # Circuit coordinates: xy_c is a matrix; in this dataset it uses 6 columns:
        # [xA, xB, xC, yA, yB, yC] in meters.
        raw_xy_c_rows = dgs_get(parts, header_map, 'xy_c:SIZEROW')
        xy_c_rows = int(
            float(raw_xy_c_rows.replace(',', '.'))) if raw_xy_c_rows is not None and raw_xy_c_rows.strip() != '' else 0
        raw_xy_c_cols = dgs_get(parts, header_map, 'xy_c:SIZECOL')
        xy_c_cols = int(
            float(raw_xy_c_cols.replace(',', '.'))) if raw_xy_c_cols is not None and raw_xy_c_cols.strip() != '' else 0
        obj.xy_c_SIZEROW = xy_c_rows
        obj.xy_c_SIZECOL = xy_c_cols

        obj.xy_c = list()
        for r in range(xy_c_rows):
            row: List[float] = list()
            for c in range(xy_c_cols):
                raw_v = dgs_get(parts, header_map, f'xy_c:{r}:{c}')
                raw_v = raw_v.strip() if raw_v is not None else ''
                row.append(float(raw_v.replace(',', '.')) if raw_v != '' and raw_v != '*' else 0.0)
            obj.xy_c.append(row)

        raw_R_c0_rows = dgs_get(parts, header_map, 'R_c0:SIZEROW')
        R_c0_rows = int(
            float(raw_R_c0_rows.replace(',', '.'))) if raw_R_c0_rows is not None and raw_R_c0_rows.strip() != '' else 0
        raw_R_c0_cols = dgs_get(parts, header_map, 'R_c0:SIZECOL')
        R_c0_cols = int(
            float(raw_R_c0_cols.replace(',', '.'))) if raw_R_c0_cols is not None and raw_R_c0_cols.strip() != '' else 0
        obj.R_c0_SIZEROW = R_c0_rows
        obj.R_c0_SIZECOL = R_c0_cols
        obj.R_c0 = list()
        for r in range(R_c0_rows):
            row = list()
            for c in range(R_c0_cols):
                raw_v = dgs_get(parts, header_map, f'R_c0:{r}:{c}')
                raw_v = raw_v.strip() if raw_v is not None else ''
                row.append(float(raw_v.replace(',', '.')) if raw_v != '' and raw_v != '*' else 0.0)
            obj.R_c0.append(row)

        raw_X_c0_rows = dgs_get(parts, header_map, 'X_c0:SIZEROW')
        X_c0_rows = int(
            float(raw_X_c0_rows.replace(',', '.'))) if raw_X_c0_rows is not None and raw_X_c0_rows.strip() != '' else 0
        raw_X_c0_cols = dgs_get(parts, header_map, 'X_c0:SIZECOL')
        X_c0_cols = int(
            float(raw_X_c0_cols.replace(',', '.'))) if raw_X_c0_cols is not None and raw_X_c0_cols.strip() != '' else 0
        obj.X_c0_SIZEROW = X_c0_rows
        obj.X_c0_SIZECOL = X_c0_cols
        obj.X_c0 = list()
        for r in range(X_c0_rows):
            row = list()
            for c in range(X_c0_cols):
                raw_v = dgs_get(parts, header_map, f'X_c0:{r}:{c}')
                raw_v = raw_v.strip() if raw_v is not None else ''
                row.append(float(raw_v.replace(',', '.')) if raw_v != '' and raw_v != '*' else 0.0)
            obj.X_c0.append(row)

        raw_R_c1_rows = dgs_get(parts, header_map, 'R_c1:SIZEROW')
        R_c1_rows = int(
            float(raw_R_c1_rows.replace(',', '.'))) if raw_R_c1_rows is not None and raw_R_c1_rows.strip() != '' else 0
        raw_R_c1_cols = dgs_get(parts, header_map, 'R_c1:SIZECOL')
        R_c1_cols = int(
            float(raw_R_c1_cols.replace(',', '.'))) if raw_R_c1_cols is not None and raw_R_c1_cols.strip() != '' else 0
        obj.R_c1_SIZEROW = R_c1_rows
        obj.R_c1_SIZECOL = R_c1_cols
        obj.R_c1 = list()
        for r in range(R_c1_rows):
            row = list()
            for c in range(R_c1_cols):
                raw_v = dgs_get(parts, header_map, f'R_c1:{r}:{c}')
                raw_v = raw_v.strip() if raw_v is not None else ''
                row.append(float(raw_v.replace(',', '.')) if raw_v != '' and raw_v != '*' else 0.0)
            obj.R_c1.append(row)

        raw_X_c1_rows = dgs_get(parts, header_map, 'X_c1:SIZEROW')
        X_c1_rows = int(
            float(raw_X_c1_rows.replace(',', '.'))) if raw_X_c1_rows is not None and raw_X_c1_rows.strip() != '' else 0
        raw_X_c1_cols = dgs_get(parts, header_map, 'X_c1:SIZECOL')
        X_c1_cols = int(
            float(raw_X_c1_cols.replace(',', '.'))) if raw_X_c1_cols is not None and raw_X_c1_cols.strip() != '' else 0
        obj.X_c1_SIZEROW = X_c1_rows
        obj.X_c1_SIZECOL = X_c1_cols
        obj.X_c1 = list()
        for r in range(X_c1_rows):
            row = list()
            for c in range(X_c1_cols):
                raw_v = dgs_get(parts, header_map, f'X_c1:{r}:{c}')
                raw_v = raw_v.strip() if raw_v is not None else ''
                row.append(float(raw_v.replace(',', '.')) if raw_v != '' and raw_v != '*' else 0.0)
            obj.X_c1.append(row)

        raw_B_c0_rows = dgs_get(parts, header_map, 'B_c0:SIZEROW')
        B_c0_rows = int(
            float(raw_B_c0_rows.replace(',', '.'))) if raw_B_c0_rows is not None and raw_B_c0_rows.strip() != '' else 0
        raw_B_c0_cols = dgs_get(parts, header_map, 'B_c0:SIZECOL')
        B_c0_cols = int(
            float(raw_B_c0_cols.replace(',', '.'))) if raw_B_c0_cols is not None and raw_B_c0_cols.strip() != '' else 0
        obj.B_c0_SIZEROW = B_c0_rows
        obj.B_c0_SIZECOL = B_c0_cols
        obj.B_c0 = list()
        for r in range(B_c0_rows):
            row = list()
            for c in range(B_c0_cols):
                raw_v = dgs_get(parts, header_map, f'B_c0:{r}:{c}')
                raw_v = raw_v.strip() if raw_v is not None else ''
                row.append(float(raw_v.replace(',', '.')) if raw_v != '' and raw_v != '*' else 0.0)
            obj.B_c0.append(row)

        raw_B_c1_rows = dgs_get(parts, header_map, 'B_c1:SIZEROW')
        B_c1_rows = int(
            float(raw_B_c1_rows.replace(',', '.'))) if raw_B_c1_rows is not None and raw_B_c1_rows.strip() != '' else 0
        raw_B_c1_cols = dgs_get(parts, header_map, 'B_c1:SIZECOL')
        B_c1_cols = int(
            float(raw_B_c1_cols.replace(',', '.'))) if raw_B_c1_cols is not None and raw_B_c1_cols.strip() != '' else 0
        obj.B_c1_SIZEROW = B_c1_rows
        obj.B_c1_SIZECOL = B_c1_cols
        obj.B_c1 = list()
        for r in range(B_c1_rows):
            row = list()
            for c in range(B_c1_cols):
                raw_v = dgs_get(parts, header_map, f'B_c1:{r}:{c}')
                raw_v = raw_v.strip() if raw_v is not None else ''
                row.append(float(raw_v.replace(',', '.')) if raw_v != '' and raw_v != '*' else 0.0)
            obj.B_c1.append(row)

        raw_G_c0_rows = dgs_get(parts, header_map, 'G_c0:SIZEROW')
        G_c0_rows = int(
            float(raw_G_c0_rows.replace(',', '.'))) if raw_G_c0_rows is not None and raw_G_c0_rows.strip() != '' else 0
        raw_G_c0_cols = dgs_get(parts, header_map, 'G_c0:SIZECOL')
        G_c0_cols = int(
            float(raw_G_c0_cols.replace(',', '.'))) if raw_G_c0_cols is not None and raw_G_c0_cols.strip() != '' else 0
        obj.G_c0_SIZEROW = G_c0_rows
        obj.G_c0_SIZECOL = G_c0_cols
        obj.G_c0 = list()
        for r in range(G_c0_rows):
            row = list()
            for c in range(G_c0_cols):
                raw_v = dgs_get(parts, header_map, f'G_c0:{r}:{c}')
                raw_v = raw_v.strip() if raw_v is not None else ''
                row.append(float(raw_v.replace(',', '.')) if raw_v != '' and raw_v != '*' else 0.0)
            obj.G_c0.append(row)

        raw_G_c1_rows = dgs_get(parts, header_map, 'G_c1:SIZEROW')
        G_c1_rows = int(
            float(raw_G_c1_rows.replace(',', '.'))) if raw_G_c1_rows is not None and raw_G_c1_rows.strip() != '' else 0
        raw_G_c1_cols = dgs_get(parts, header_map, 'G_c1:SIZECOL')
        G_c1_cols = int(
            float(raw_G_c1_cols.replace(',', '.'))) if raw_G_c1_cols is not None and raw_G_c1_cols.strip() != '' else 0
        obj.G_c1_SIZEROW = G_c1_rows
        obj.G_c1_SIZECOL = G_c1_cols
        obj.G_c1 = list()
        for r in range(G_c1_rows):
            row = list()
            for c in range(G_c1_cols):
                raw_v = dgs_get(parts, header_map, f'G_c1:{r}:{c}')
                raw_v = raw_v.strip() if raw_v is not None else ''
                row.append(float(raw_v.replace(',', '.')) if raw_v != '' and raw_v != '*' else 0.0)
            obj.G_c1.append(row)

        # Keep the PFD field index consistent with the named tower attributes.
        for name, values in (("ktrto", obj.ktrto), ("nphas", obj.nphas)):
            if f"{name}:SIZEROW" in header_map:
                obj.pfd_vectors[name] = values
            else:
                pass
        for name, values, columns in (("xy_e", obj.xy_e, obj.xy_e_SIZECOL),
                                      ("xy_c", obj.xy_c, obj.xy_c_SIZECOL),
                                      ("R_c0", obj.R_c0, obj.R_c0_SIZECOL),
                                      ("X_c0", obj.X_c0, obj.X_c0_SIZECOL),
                                      ("R_c1", obj.R_c1, obj.R_c1_SIZECOL),
                                      ("X_c1", obj.X_c1, obj.X_c1_SIZECOL),
                                      ("B_c0", obj.B_c0, obj.B_c0_SIZECOL),
                                      ("B_c1", obj.B_c1, obj.B_c1_SIZECOL),
                                      ("G_c0", obj.G_c0, obj.G_c0_SIZECOL),
                                      ("G_c1", obj.G_c1, obj.G_c1_SIZECOL)):
            if f"{name}:SIZEROW" in header_map:
                obj.pfd_matrices[name] = values
                obj.pfd_matrix_columns[name] = columns
            else:
                pass
        obj.pfd_description = parse_dgs_string_vector(parts, header_map, "desc") or ""
        obj.pfd_metadata_version = parse_dgs_string_vector(parts, header_map, "typemetadata_version") or ""
        obj.pfd_metadata_key = parse_dgs_string_vector(parts, header_map, "typemetadata_key") or ""
        obj.pfd_metadata_change_log = parse_dgs_string_vector(parts, header_map, "typemetadata_changeLog") or ""
        for name in obj.pfd_extra_vector_names:
            if f"{name}:SIZEROW" in header_map:
                obj.pfd_vectors[name] = parse_dgs_bounded_float_vector(parts, header_map, name, len(header_map))
            else:
                pass
        for name in obj.pfd_extra_matrix_names:
            if f"{name}:SIZEROW" in header_map:
                obj.pfd_matrices[name] = parse_dgs_real_matrix(parts, header_map, name)
                obj.pfd_matrix_columns[name] = bounded_dgs_matrix_columns(parts, header_map, name)
            else:
                pass
        component_count: int = parse_dgs_size(dgs_get(parts, header_map, "desc_c:SIZEROW"))
        if component_count <= len(header_map):
            for index in range(component_count):
                component: str | None = dgs_get(parts, header_map, f"desc_c:{index}")
                obj.pfd_description_components.append(component if component is not None else "")
        else:
            pass
        return obj
