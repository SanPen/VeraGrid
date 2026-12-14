# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_float_vector, parse_dgs_real_matrix, parse_dgs_string_vector, split_dgs_line



class TypCabsys(DGSElement):
    """PowerFactory geometrical cable-system type."""
    vector_names: tuple[str, ...] = ("nphas", "dInom", "systpCct", "red", "bond", "cPtX", "cPtY",
                                     "cFormat", "cPhsDist")
    matrix_names: tuple[str, ...] = ("xy_c", "Polar_c")
    __slots__ = (
        "ID",
        "OP",
        "loc_name",
        "fold_id",
        "systp",
        "frnom",
        "iopt_bur",
        "nlcir",
        "cnphas",
        "pcab_c_SIZEROW",
        "pcab_c_0",
        "pcab_c",
        "nphas_SIZEROW",
        "nphas_0",
        "nphas",
        "xy_c_SIZEROW",
        "xy_c_SIZECOL",
        "xy_c_0_0",
        "xy_c_0_1",
        "xy_c_0_2",
        "xy_c_0_3",
        "xy_c_0_4",
        "xy_c_0_5",
        "xy_c",
        "cGearth",
        "rhoEarth",
        "dInom_SIZEROW",
        "dInom_0",
        "dInom",
        "chr_name", "for_name", "dat_src", "gnrl_modby", "manuf", "appr_modby", "iSchemeStatus",
        "appr_status", "ins_pipe", "circPosInput", "fr_pipetype", "itranspo", "iequalod", "iopt_calc",
        "numFBFns", "frnomdc", "rad_pipe", "th_pipe", "my_pipe", "epsr_fil", "rho_pipe", "th_ins",
        "epsr_ins", "dep_pipe", "pipeThermRes", "alphae", "cyclenhrs", "gnrl_modif", "appr_modif",
        "root_id", "doc_id", "desc", "raw_pfd_payload", "systpCct", "red", "bond", "cPtX", "cPtY",
        "cFormat", "cPhsDist", "Polar_c",
    )

    element_type = 'TypCabsys'
    properties_list = list((
        DgsProperty('FID', 'a:40', 'Unique DGS identifier', py_name='ID'),
        DgsProperty('OP', 'a:1', 'Operation', py_name='OP'),
        DgsProperty('loc_name', 'a:80', 'Name', py_name='loc_name'),
        DgsProperty('fold_id', 'p', 'In Folder', py_name='fold_id'),
        DgsProperty('systp', 'i', 'System type', py_name='systp'),
        DgsProperty('frnom', 'r', 'Nominal frequency in Hz', py_name='frnom'),
        DgsProperty('iopt_bur', 'a:6', 'Laying type', py_name='iopt_bur'),
        DgsProperty('nlcir', 'i', 'Number of circuits', py_name='nlcir'),
        DgsProperty('cnphas', 'i', 'System phase count', py_name='cnphas'),
        DgsProperty('pcab_c:SIZEROW', 'i', 'Cable pointer vector size', py_name='pcab_c_SIZEROW'),
        DgsProperty('pcab_c:0', 'p', 'Cable pointer 0', py_name='pcab_c_0'),
        DgsProperty('nphas:SIZEROW', 'i', 'Phase-count vector size', py_name='nphas_SIZEROW'),
        DgsProperty('nphas:0', 'r', 'Circuit phase count 0', py_name='nphas_0'),
        DgsProperty('xy_c:SIZEROW', 'i', 'Coordinate matrix rows', py_name='xy_c_SIZEROW'),
        DgsProperty('xy_c:SIZECOL', 'i', 'Coordinate matrix columns', py_name='xy_c_SIZECOL'),
        DgsProperty('xy_c:0:0', 'r', 'Circuit coordinate 0', py_name='xy_c_0_0'),
        DgsProperty('xy_c:0:1', 'r', 'Circuit coordinate 1', py_name='xy_c_0_1'),
        DgsProperty('xy_c:0:2', 'r', 'Circuit coordinate 2', py_name='xy_c_0_2'),
        DgsProperty('xy_c:0:3', 'r', 'Circuit coordinate 3', py_name='xy_c_0_3'),
        DgsProperty('xy_c:0:4', 'r', 'Circuit coordinate 4', py_name='xy_c_0_4'),
        DgsProperty('xy_c:0:5', 'r', 'Circuit coordinate 5', py_name='xy_c_0_5'),
        DgsProperty('cGearth', 'r', 'Earth conductivity in uS/cm', py_name='cGearth'),
        DgsProperty('rhoEarth', 'r', 'Earth resistivity in Ohm*m', py_name='rhoEarth'),
        DgsProperty('dInom:SIZEROW', 'i', 'Rated-current vector size', py_name='dInom_SIZEROW'),
        DgsProperty('dInom:0', 'r', 'Rated current 0 in kA', py_name='dInom_0'),
        DgsProperty('chr_name', 'a:40', 'Description', py_name='chr_name'),
        DgsProperty('for_name', 'a:100', 'Foreign name', py_name='for_name'),
        DgsProperty('dat_src', 'a:6', 'Data source', py_name='dat_src'),
        DgsProperty('gnrl_modby', 'a:80', 'Last modifying user', py_name='gnrl_modby'),
        DgsProperty('manuf', 'a:40', 'Manufacturer', py_name='manuf'),
        DgsProperty('appr_modby', 'a:80', 'Approval modifying user', py_name='appr_modby'),
        DgsProperty('iSchemeStatus', 'i', 'Scheme status', py_name='iSchemeStatus'),
        DgsProperty('appr_status', 'i', 'Approval status', py_name='appr_status'),
        DgsProperty('ins_pipe', 'i', 'Pipe insulation option', py_name='ins_pipe'),
        DgsProperty('circPosInput', 'i', 'Circuit position option', py_name='circPosInput'),
        DgsProperty('fr_pipetype', 'i', 'Pipe type', py_name='fr_pipetype'),
        DgsProperty('itranspo', 'i', 'Transposition option', py_name='itranspo'),
        DgsProperty('iequalod', 'i', 'Equal outside diameter option', py_name='iequalod'),
        DgsProperty('iopt_calc', 'i', 'Calculation option', py_name='iopt_calc'),
        DgsProperty('numFBFns', 'i', 'Number of fitting basis functions', py_name='numFBFns'),
        DgsProperty('frnomdc', 'r', 'DC nominal frequency', py_name='frnomdc'),
        DgsProperty('rad_pipe', 'r', 'Pipe radius', py_name='rad_pipe'),
        DgsProperty('th_pipe', 'r', 'Pipe thickness', py_name='th_pipe'),
        DgsProperty('my_pipe', 'r', 'Pipe permeability', py_name='my_pipe'),
        DgsProperty('epsr_fil', 'r', 'Filler permittivity', py_name='epsr_fil'),
        DgsProperty('rho_pipe', 'r', 'Pipe resistivity', py_name='rho_pipe'),
        DgsProperty('th_ins', 'r', 'Insulation thickness', py_name='th_ins'),
        DgsProperty('epsr_ins', 'r', 'Insulation permittivity', py_name='epsr_ins'),
        DgsProperty('dep_pipe', 'r', 'Pipe depth', py_name='dep_pipe'),
        DgsProperty('pipeThermRes', 'r', 'Pipe thermal resistance', py_name='pipeThermRes'),
        DgsProperty('alphae', 'r', 'Earth temperature coefficient', py_name='alphae'),
        DgsProperty('cyclenhrs', 'r', 'Cycle duration', py_name='cyclenhrs'),
        DgsProperty('gnrl_modif', 'i', 'Modification timestamp', py_name='gnrl_modif'),
        DgsProperty('appr_modif', 'i', 'Approval timestamp', py_name='appr_modif'),
        DgsProperty('root_id', 'p', 'Source root', py_name='root_id'),
        DgsProperty('doc_id', 'p', 'Documentation', py_name='doc_id'),
    ))

    def __init__(self) -> None:
        """Create an empty typed cable-system row.

        :return: None.
        """
        self.ID: str = ''
        self.OP: str = ''
        self.loc_name: str = ''
        self.fold_id: str | None = None
        self.systp: int = 0
        self.frnom: float = 50.0
        self.iopt_bur: str = ''
        self.nlcir: int = 1
        self.cnphas: int = 3
        self.pcab_c_SIZEROW: int = 0
        self.pcab_c_0: str | None = None
        self.pcab_c: List[str | None] = list()
        self.nphas_SIZEROW: int = 0
        self.nphas_0: float = 0.0
        self.nphas: List[float] = list()
        self.xy_c_SIZEROW: int = 0
        self.xy_c_SIZECOL: int = 0
        self.xy_c_0_0: float = 0.0
        self.xy_c_0_1: float = 0.0
        self.xy_c_0_2: float = 0.0
        self.xy_c_0_3: float = 0.0
        self.xy_c_0_4: float = 0.0
        self.xy_c_0_5: float = 0.0
        self.xy_c: List[List[float]] = list()
        self.cGearth: float = 0.0
        self.rhoEarth: float = 100.0
        self.dInom_SIZEROW: int = 0
        self.dInom_0: float = 0.0
        self.dInom: List[float] = list()
        self.chr_name: str = ''
        self.for_name: str = ''
        self.dat_src: str = ''
        self.gnrl_modby: str = ''
        self.manuf: str = ''
        self.appr_modby: str = ''
        self.iSchemeStatus: int = 0
        self.appr_status: int = 0
        self.ins_pipe: int = 0
        self.circPosInput: int = 0
        self.fr_pipetype: int = 0
        self.itranspo: int = 0
        self.iequalod: int = 0
        self.iopt_calc: int = 0
        self.numFBFns: int = 0
        self.frnomdc: float = 0.0
        self.rad_pipe: float = 0.0
        self.th_pipe: float = 0.0
        self.my_pipe: float = 0.0
        self.epsr_fil: float = 0.0
        self.rho_pipe: float = 0.0
        self.th_ins: float = 0.0
        self.epsr_ins: float = 0.0
        self.dep_pipe: float = 0.0
        self.pipeThermRes: float = 0.0
        self.alphae: float = 0.0
        self.cyclenhrs: float = 0.0
        self.gnrl_modif: int = 0
        self.appr_modif: int = 0
        self.root_id: str | None = None
        self.doc_id: str | None = None
        self.desc: str = ''
        self.raw_pfd_payload: bytes | None = None
        self.systpCct: List[float | None] = list()
        self.red: List[float | None] = list()
        self.bond: List[float | None] = list()
        self.cPtX: List[float | None] = list()
        self.cPtY: List[float | None] = list()
        self.cFormat: List[float | None] = list()
        self.cPhsDist: List[float | None] = list()
        self.Polar_c: List[List[float | None]] = list()

    def vectors(self) -> tuple[List[float | None], ...]:
        """Return native real vectors in schema order.

        :return: Phase, rating and circuit vectors.
        """
        if not self.nphas and self.nphas_SIZEROW == 1:
            phases: List[float | None] = [self.nphas_0]
        else:
            phases = self.nphas
        if not self.dInom and self.dInom_SIZEROW == 1:
            currents: List[float | None] = [self.dInom_0]
        else:
            currents = self.dInom
        return (phases, currents, self.systpCct, self.red, self.bond, self.cPtX, self.cPtY,
                self.cFormat, self.cPhsDist)

    def cable_references(self) -> List[str | None]:
        """Return cable pointers, including the legacy single-value fields.

        :return: Cable type references.
        """
        if not self.pcab_c and self.pcab_c_SIZEROW == 1:
            return [self.pcab_c_0]
        else:
            return self.pcab_c

    def coordinates(self) -> List[List[float | None]]:
        """Return geometry, including a legacy single-row representation.

        :return: Cable coordinate matrix.
        """
        if not self.xy_c and self.xy_c_SIZEROW == 1 and 0 < self.xy_c_SIZECOL <= 6:
            row: List[float | None] = [self.xy_c_0_0, self.xy_c_0_1, self.xy_c_0_2,
                                       self.xy_c_0_3, self.xy_c_0_4, self.xy_c_0_5]
            return [row[:self.xy_c_SIZECOL]]
        else:
            return self.xy_c

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> TypCabsys:
        """Parse variable-size cable references, phase counts and coordinates.

        :param line: Raw DGS row.
        :param header_map: DGS column map.
        :return: Parsed cable-system type.
        """
        parts: List[str] = split_dgs_line(line=line)
        obj: TypCabsys = super().parse_line(line=line, header_map=header_map)

        obj.pcab_c = list()
        cable_index: int
        for cable_index in range(obj.pcab_c_SIZEROW):
            raw_pointer: str | None = dgs_get(parts=parts, header_map=header_map, key=f'pcab_c:{cable_index}')
            if raw_pointer is not None and raw_pointer.strip() not in ('', '*'):
                obj.pcab_c.append(raw_pointer.strip())
            else:
                obj.pcab_c.append(None)

        obj.nphas = list()
        circuit_index: int
        for circuit_index in range(obj.nphas_SIZEROW):
            raw_phase_count: str | None = dgs_get(
                parts=parts,
                header_map=header_map,
                key=f'nphas:{circuit_index}',
            )
            phase_count: float = float(raw_phase_count.replace(',', '.')) if raw_phase_count else 0.0
            obj.nphas.append(phase_count)

        obj.xy_c = list()
        row_index: int
        column_index: int
        for row_index in range(obj.xy_c_SIZEROW):
            coordinate_row: List[float] = list()
            for column_index in range(obj.xy_c_SIZECOL):
                raw_coordinate: str | None = dgs_get(
                    parts=parts,
                    header_map=header_map,
                    key=f'xy_c:{row_index}:{column_index}',
                )
                coordinate: float = float(raw_coordinate.replace(',', '.')) if raw_coordinate else 0.0
                coordinate_row.append(coordinate)
            obj.xy_c.append(coordinate_row)

        obj.dInom = list()
        for circuit_index in range(obj.dInom_SIZEROW):
            raw_current: str | None = dgs_get(
                parts=parts,
                header_map=header_map,
                key=f'dInom:{circuit_index}',
            )
            rated_current: float = float(raw_current.replace(',', '.')) if raw_current else 0.0
            obj.dInom.append(rated_current)
        obj.systpCct = parse_dgs_float_vector(parts, header_map, 'systpCct')
        obj.red = parse_dgs_float_vector(parts, header_map, 'red')
        obj.bond = parse_dgs_float_vector(parts, header_map, 'bond')
        obj.cPtX = parse_dgs_float_vector(parts, header_map, 'cPtX')
        obj.cPtY = parse_dgs_float_vector(parts, header_map, 'cPtY')
        obj.cFormat = parse_dgs_float_vector(parts, header_map, 'cFormat')
        obj.cPhsDist = parse_dgs_float_vector(parts, header_map, 'cPhsDist')
        obj.Polar_c = parse_dgs_real_matrix(parts, header_map, 'Polar_c')
        obj.desc = parse_dgs_string_vector(parts, header_map, 'desc') or ''
        return obj
