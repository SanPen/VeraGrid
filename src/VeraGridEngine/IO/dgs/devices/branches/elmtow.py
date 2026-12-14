# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import bounded_dgs_matrix_columns, dgs_get, parse_dgs_bounded_float_vector, parse_dgs_real_matrix, parse_dgs_string_vector, split_dgs_line



class ElmTow(DGSElement):
    """PowerFactory line coupling (ElmTow) that binds ElmLne circuits to a tower geometry."""
    pfd_extra_vector_names = ("towdist", "sag_e", "sag_c", "transp", "pos1", "pos2", "couplen", "pzs", "pys",
                              "pa", "pTa", "grpPoles", "dtmp", "adcFR", "polesZ_Re", "polesZ_Im", "resZ_Re",
                              "resZ_Im", "polesY_Re", "polesY_Im", "resY_Re", "resY_Im", "polesA_Re", "polesA_Im",
                              "resA_Re", "resA_Im", "delayIdx", "summandDelayIdx", "adc")
    pfd_extra_matrix_names = ("tmat", "polesZ", "zerosZ", "polesA", "zerosA", "Rsvec", "Lsvec")
    __slots__ = (
        "ID",
        "OP",
        "loc_name",
        "fold_id",
        "outserv",
        "i_dist",
        "ngeo",
        "pGeo",
        "plines",
        "dpolar",
        "dphasing",
        "ctransp",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "appr_modby",
        "iSchemeStatus",
        "appr_status",
        "earthReturn",
        "iTransMode",
        "iusecoup",
        "c_dist",
        "c_lumped",
        "i_const_rms",
        "lossModel_rms",
        "iopt_tem_rms",
        "i_model",
        "lossModel_emt",
        "disp_mode",
        "disp_col",
        "disp_row",
        "disp_eig",
        "iterVFZ",
        "iterVFA",
        "polesVFZ",
        "polesVFA",
        "strategy",
        "outputPoles",
        "dcCorr",
        "useDCcorr",
        "tuneDelays",
        "methodVFZ",
        "methodVFA",
        "passivity",
        "fd_model",
        "fd_fit",
        "useZorY",
        "internalDataLayout",
        "iopt_tem",
        "freqDepPiModel",
        "numStates",
        "modelPiSec",
        "fittingMethod",
        "numPiSec",
        "rearth",
        "gshunt",
        "dtow",
        "ftau_rms",
        "fmin",
        "fmax",
        "ftau",
        "tolBode",
        "maxErrVFY",
        "maxErrVFZ",
        "maxErrVFA",
        "stMarginZ",
        "stMarginA",
        "maxResPoleRatioZ",
        "maxResPoleRatioA",
        "gnrl_modif",
        "appr_modif",
        "root_id",
        "typ_id",
        "pRoute",
        "pCon_e",
        "pCon_c",
        "pfd_vectors",
        "pfd_matrices",
        "pfd_matrix_columns",
        "pfd_description",
        "pfd_data_ext_blob",
        "raw_pfd_payload",
    )

    element_type = 'ElmTow'

    properties_list = [
        DgsProperty(name='ID', dgs_type='a:40', description='Unique identifier for DGS file', py_name='ID'),
        DgsProperty(name='OP', dgs_type='a:1', description='Operation', py_name='OP'),
        DgsProperty(name='loc_name', dgs_type='a:80', description='Name', py_name='loc_name'),
        DgsProperty(name='fold_id', dgs_type='p', description='In Folder', py_name='fold_id'),
        DgsProperty(name='outserv', dgs_type='i', description='Out of Service', py_name='outserv'),
        DgsProperty(name='i_dist', dgs_type='i', description='Line Model', py_name='i_dist'),
        DgsProperty(name='ngeo', dgs_type='i', description='Number of overhead line systems', py_name='ngeo'),
        DgsExactOptionalProperty("chr_name", "a:40", "Stored ElmTow field chr_name", py_name="chr_name", optional=True),
        DgsExactOptionalProperty("for_name", "a:100", "Stored ElmTow field for_name", py_name="for_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored ElmTow field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored ElmTow field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored ElmTow field appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored ElmTow field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored ElmTow field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("earthReturn", "i", "Stored ElmTow field earthReturn", py_name="earthReturn", optional=True),
        DgsExactOptionalProperty("iTransMode", "i", "Stored ElmTow field iTransMode", py_name="iTransMode", optional=True),
        DgsExactOptionalProperty("iusecoup", "i", "Stored ElmTow field iusecoup", py_name="iusecoup", optional=True),
        DgsExactOptionalProperty("c_dist", "i", "Stored ElmTow field c_dist", py_name="c_dist", optional=True),
        DgsExactOptionalProperty("c_lumped", "i", "Stored ElmTow field c_lumped", py_name="c_lumped", optional=True),
        DgsExactOptionalProperty("i_const_rms", "i", "Stored ElmTow field i_const_rms", py_name="i_const_rms", optional=True),
        DgsExactOptionalProperty("lossModel_rms", "i", "Stored ElmTow field lossModel_rms", py_name="lossModel_rms", optional=True),
        DgsExactOptionalProperty("iopt_tem_rms", "i", "Stored ElmTow field iopt_tem_rms", py_name="iopt_tem_rms", optional=True),
        DgsExactOptionalProperty("i_model", "i", "Stored ElmTow field i_model", py_name="i_model", optional=True),
        DgsExactOptionalProperty("lossModel_emt", "i", "Stored ElmTow field lossModel_emt", py_name="lossModel_emt", optional=True),
        DgsExactOptionalProperty("disp_mode", "i", "Stored ElmTow field disp_mode", py_name="disp_mode", optional=True),
        DgsExactOptionalProperty("disp_col", "i", "Stored ElmTow field disp_col", py_name="disp_col", optional=True),
        DgsExactOptionalProperty("disp_row", "i", "Stored ElmTow field disp_row", py_name="disp_row", optional=True),
        DgsExactOptionalProperty("disp_eig", "i", "Stored ElmTow field disp_eig", py_name="disp_eig", optional=True),
        DgsExactOptionalProperty("iterVFZ", "i", "Stored ElmTow field iterVFZ", py_name="iterVFZ", optional=True),
        DgsExactOptionalProperty("iterVFA", "i", "Stored ElmTow field iterVFA", py_name="iterVFA", optional=True),
        DgsExactOptionalProperty("polesVFZ", "i", "Stored ElmTow field polesVFZ", py_name="polesVFZ", optional=True),
        DgsExactOptionalProperty("polesVFA", "i", "Stored ElmTow field polesVFA", py_name="polesVFA", optional=True),
        DgsExactOptionalProperty("strategy", "i", "Stored ElmTow field strategy", py_name="strategy", optional=True),
        DgsExactOptionalProperty("outputPoles", "i", "Stored ElmTow field outputPoles", py_name="outputPoles", optional=True),
        DgsExactOptionalProperty("dcCorr", "i", "Stored ElmTow field dcCorr", py_name="dcCorr", optional=True),
        DgsExactOptionalProperty("useDCcorr", "i", "Stored ElmTow field useDCcorr", py_name="useDCcorr", optional=True),
        DgsExactOptionalProperty("tuneDelays", "i", "Stored ElmTow field tuneDelays", py_name="tuneDelays", optional=True),
        DgsExactOptionalProperty("methodVFZ", "i", "Stored ElmTow field methodVFZ", py_name="methodVFZ", optional=True),
        DgsExactOptionalProperty("methodVFA", "i", "Stored ElmTow field methodVFA", py_name="methodVFA", optional=True),
        DgsExactOptionalProperty("passivity", "i", "Stored ElmTow field passivity", py_name="passivity", optional=True),
        DgsExactOptionalProperty("fd_model", "i", "Stored ElmTow field fd_model", py_name="fd_model", optional=True),
        DgsExactOptionalProperty("fd_fit", "i", "Stored ElmTow field fd_fit", py_name="fd_fit", optional=True),
        DgsExactOptionalProperty("useZorY", "i", "Stored ElmTow field useZorY", py_name="useZorY", optional=True),
        DgsExactOptionalProperty("internalDataLayout", "i", "Stored ElmTow field internalDataLayout", py_name="internalDataLayout", optional=True),
        DgsExactOptionalProperty("iopt_tem", "i", "Stored ElmTow field iopt_tem", py_name="iopt_tem", optional=True),
        DgsExactOptionalProperty("freqDepPiModel", "i", "Stored ElmTow field freqDepPiModel", py_name="freqDepPiModel", optional=True),
        DgsExactOptionalProperty("numStates", "i", "Stored ElmTow field numStates", py_name="numStates", optional=True),
        DgsExactOptionalProperty("modelPiSec", "i", "Stored ElmTow field modelPiSec", py_name="modelPiSec", optional=True),
        DgsExactOptionalProperty("fittingMethod", "i", "Stored ElmTow field fittingMethod", py_name="fittingMethod", optional=True),
        DgsExactOptionalProperty("numPiSec", "i", "Stored ElmTow field numPiSec", py_name="numPiSec", optional=True),
        DgsExactOptionalProperty("rearth", "r", "Stored ElmTow field rearth", py_name="rearth", optional=True),
        DgsExactOptionalProperty("gshunt", "r", "Stored ElmTow field gshunt", py_name="gshunt", optional=True),
        DgsExactOptionalProperty("dtow", "r", "Stored ElmTow field dtow", py_name="dtow", optional=True),
        DgsExactOptionalProperty("ftau_rms", "r", "Stored ElmTow field ftau_rms", py_name="ftau_rms", optional=True),
        DgsExactOptionalProperty("fmin", "r", "Stored ElmTow field fmin", py_name="fmin", optional=True),
        DgsExactOptionalProperty("fmax", "r", "Stored ElmTow field fmax", py_name="fmax", optional=True),
        DgsExactOptionalProperty("ftau", "r", "Stored ElmTow field ftau", py_name="ftau", optional=True),
        DgsExactOptionalProperty("tolBode", "r", "Stored ElmTow field tolBode", py_name="tolBode", optional=True),
        DgsExactOptionalProperty("maxErrVFY", "r", "Stored ElmTow field maxErrVFY", py_name="maxErrVFY", optional=True),
        DgsExactOptionalProperty("maxErrVFZ", "r", "Stored ElmTow field maxErrVFZ", py_name="maxErrVFZ", optional=True),
        DgsExactOptionalProperty("maxErrVFA", "r", "Stored ElmTow field maxErrVFA", py_name="maxErrVFA", optional=True),
        DgsExactOptionalProperty("stMarginZ", "r", "Stored ElmTow field stMarginZ", py_name="stMarginZ", optional=True),
        DgsExactOptionalProperty("stMarginA", "r", "Stored ElmTow field stMarginA", py_name="stMarginA", optional=True),
        DgsExactOptionalProperty("maxResPoleRatioZ", "r", "Stored ElmTow field maxResPoleRatioZ", py_name="maxResPoleRatioZ", optional=True),
        DgsExactOptionalProperty("maxResPoleRatioA", "r", "Stored ElmTow field maxResPoleRatioA", py_name="maxResPoleRatioA", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored ElmTow field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored ElmTow field appr_modif", py_name="appr_modif", optional=True),
        DgsProperty("root_id", "p", "Stored ElmTow reference root_id", py_name="root_id", optional=True),
        DgsProperty("typ_id", "p", "Stored ElmTow reference typ_id", py_name="typ_id", optional=True),
        DgsProperty("pRoute", "p", "Stored ElmTow reference pRoute", py_name="pRoute", optional=True),
    ]

    def __init__(self):
        self.ID: str = ''
        self.OP: str = ''
        self.loc_name: str = ''
        self.fold_id: str | None = None
        self.outserv: int = 0
        self.i_dist: int = 0
        self.ngeo: int = 0

        # Dynamic vectors
        self.pGeo: List[str | None] = list()  # Pointers to TypTow/TypGeo
        self.plines: List[str | None] = list()  # Pointers to ElmLne / ElmLneRoute
        self.dpolar: List[float] = list()  # Polarity flags
        self.dphasing: List[int] = list()  # Physical phase arrangement per circuit
        self.ctransp: List[float] = list()  # Transposition per circuit
        self.chr_name: str | None = None
        self.for_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.appr_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.appr_status: int | None = None
        self.earthReturn: int | None = None
        self.iTransMode: int | None = None
        self.iusecoup: int | None = None
        self.c_dist: int | None = None
        self.c_lumped: int | None = None
        self.i_const_rms: int | None = None
        self.lossModel_rms: int | None = None
        self.iopt_tem_rms: int | None = None
        self.i_model: int | None = None
        self.lossModel_emt: int | None = None
        self.disp_mode: int | None = None
        self.disp_col: int | None = None
        self.disp_row: int | None = None
        self.disp_eig: int | None = None
        self.iterVFZ: int | None = None
        self.iterVFA: int | None = None
        self.polesVFZ: int | None = None
        self.polesVFA: int | None = None
        self.strategy: int | None = None
        self.outputPoles: int | None = None
        self.dcCorr: int | None = None
        self.useDCcorr: int | None = None
        self.tuneDelays: int | None = None
        self.methodVFZ: int | None = None
        self.methodVFA: int | None = None
        self.passivity: int | None = None
        self.fd_model: int | None = None
        self.fd_fit: int | None = None
        self.useZorY: int | None = None
        self.internalDataLayout: int | None = None
        self.iopt_tem: int | None = None
        self.freqDepPiModel: int | None = None
        self.numStates: int | None = None
        self.modelPiSec: int | None = None
        self.fittingMethod: int | None = None
        self.numPiSec: int | None = None
        self.rearth: float | None = None
        self.gshunt: float | None = None
        self.dtow: float | None = None
        self.ftau_rms: float | None = None
        self.fmin: float | None = None
        self.fmax: float | None = None
        self.ftau: float | None = None
        self.tolBode: float | None = None
        self.maxErrVFY: float | None = None
        self.maxErrVFZ: float | None = None
        self.maxErrVFA: float | None = None
        self.stMarginZ: float | None = None
        self.stMarginA: float | None = None
        self.maxResPoleRatioZ: float | None = None
        self.maxResPoleRatioA: float | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None
        self.root_id: str | None = None
        self.typ_id: str | None = None
        self.pRoute: str | None = None
        self.pCon_e: List[str | None] = list()
        self.pCon_c: List[str | None] = list()
        self.pfd_vectors: dict[str, list[float]] = dict()
        self.pfd_matrices: dict[str, list[list[float]]] = dict()
        self.pfd_matrix_columns: dict[str, int] = dict()
        self.pfd_description: str = ""
        self.pfd_data_ext_blob: bytes = b""
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]):
        """Parse ElmTow data line including variable-sized vectors."""
        parts = split_dgs_line(line)
        obj = cls()

        # Parse scalars
        for prop in cls.properties_list:
            idx = header_map.get(prop.name)
            if idx is None and prop.name == 'ID':
                idx = header_map.get('FID')

            if idx is not None and 0 <= idx < len(parts):
                raw = parts[idx]
                val = prop.parse(raw)
                setattr(obj, prop.py_name, val)

        # Geometry pointers
        raw_ng = dgs_get(parts, header_map, 'pGeo:SIZEROW')
        ng = int(float(raw_ng.replace(',', '.'))) if raw_ng is not None and raw_ng.strip() != '' else 0
        obj.pGeo = list()
        for i in range(ng):
            raw_ptr = dgs_get(parts, header_map, f'pGeo:{i}')
            raw_ptr = raw_ptr.strip() if raw_ptr is not None else ''
            obj.pGeo.append(raw_ptr if raw_ptr != '' and raw_ptr != '*' else None)

        # Circuit pointers (ElmLne)
        raw_nl = dgs_get(parts, header_map, 'plines:SIZEROW')
        nl = int(float(raw_nl.replace(',', '.'))) if raw_nl is not None and raw_nl.strip() != '' else 0
        obj.plines = list()
        for i in range(nl):
            raw_ptr = dgs_get(parts, header_map, f'plines:{i}')
            raw_ptr = raw_ptr.strip() if raw_ptr is not None else ''
            obj.plines.append(raw_ptr if raw_ptr != '' and raw_ptr != '*' else None)

        # Preserve both conductor-reference vectors, including empty positions.
        for name, references in (("pCon_e", obj.pCon_e), ("pCon_c", obj.pCon_c)):
            raw_count: str | None = dgs_get(parts, header_map, f"{name}:SIZEROW")
            count: int = int(float(raw_count.replace(',', '.'))) if raw_count is not None and raw_count.strip() else 0
            for index in range(count):
                raw_ptr = dgs_get(parts, header_map, f"{name}:{index}")
                raw_ptr = raw_ptr.strip() if raw_ptr is not None else ''
                references.append(raw_ptr if raw_ptr not in ('', '*') else None)

        # Polarity flags (optional)
        raw_np = dgs_get(parts, header_map, 'dpolar:SIZEROW')
        np = int(float(raw_np.replace(',', '.'))) if raw_np is not None and raw_np.strip() != '' else 0
        obj.dpolar = list()
        for i in range(np):
            raw_v = dgs_get(parts, header_map, f'dpolar:{i}')
            raw_v = raw_v.strip() if raw_v is not None else ''
            obj.dpolar.append(float(raw_v.replace(',', '.')) if raw_v != '' and raw_v != '*' else 0.0)

        raw_count: str | None = dgs_get(parts, header_map, 'dphasing:SIZEROW')
        count: int = int(float(raw_count.replace(',', '.'))) if raw_count is not None and raw_count.strip() else 0
        for i in range(count):
            raw_value: str | None = dgs_get(parts, header_map, f'dphasing:{i}')
            obj.dphasing.append(int(float(raw_value.replace(',', '.')))
                                if raw_value is not None and raw_value.strip() not in ('', '*') else 0)
        raw_count = dgs_get(parts, header_map, 'ctransp:SIZEROW')
        count = int(float(raw_count.replace(',', '.'))) if raw_count is not None and raw_count.strip() else 0
        for i in range(count):
            raw_value = dgs_get(parts, header_map, f'ctransp:{i}')
            obj.ctransp.append(float(raw_value.replace(',', '.'))
                               if raw_value is not None and raw_value.strip() not in ('', '*') else 0.0)

        # These vectors also have dedicated attributes used by the DGS importer.
        for name, values in (("dpolar", obj.dpolar), ("dphasing", obj.dphasing)):
            if f"{name}:SIZEROW" in header_map:
                obj.pfd_vectors[name] = values
            else:
                pass
        obj.pfd_description = parse_dgs_string_vector(parts, header_map, "desc") or ""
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
        return obj
