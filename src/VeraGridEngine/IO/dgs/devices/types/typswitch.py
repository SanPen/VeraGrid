# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_bounded_float_vector, split_dgs_line



class TypSwitch(DGSElement):
    pfd_vector_names = ("time_Env", "v_Env", "Im", "Vm")
    __slots__ = (
        "ID",
        "loc_name",
        "fold_id",
        "pfd_vectors",
        "raw_pfd_payload",
        "desc",
        "typemetadata_version",
        "typemetadata_key",
        "typemetadata_changeLog",
        "Ron",
        "Xon",
        "InomA",
        "InomB",
        "for_name",
        "chr_name",
        "dat_src",
        "gnrl_modby",
        "manuf",
        "appr_modby",
        "symbol",
        "iSchemeStatus",
        "appr_status",
        "iUse",
        "iType",
        "iStdTest",
        "ioptclose",
        "iComplRat",
        "iInterPol",
        "Inom",
        "Ibnom",
        "Ipnom",
        "R_on",
        "X_on",
        "t_open",
        "Ishcansi",
        "Kfactor",
        "Imaxclose",
        "Imaxclosep",
        "TestXtoR",
        "Tcycles",
        "Umax",
        "ipnom3p",
        "ipnom1p",
        "ibpnom3p",
        "ibpnom1p",
        "Ibnom3p",
        "Ibnom1p",
        "DCTimeConst",
        "smoothfac",
        "Ccdc",
        "Lcdc",
        "Rcdc",
        "Ucinit",
        "gnrl_modif",
        "appr_modif",
        "root_id",
        "doc_id",
    )
    element_type = 'TypSwitch'
    properties_list = [
        DgsProperty('ID', 'a:40', 'Unique identifier of the breaker or switch type', py_name='ID'),
        DgsExactOptionalProperty("desc", "a:2048", "Stored description", py_name="desc", optional=True),
        DgsExactOptionalProperty("typemetadata_version", "a:2048", "Stored metadata version", py_name="typemetadata_version", optional=True),
        DgsExactOptionalProperty("typemetadata_key", "a:2048", "Stored metadata key", py_name="typemetadata_key", optional=True),
        DgsExactOptionalProperty("typemetadata_changeLog", "a:2048", "Stored metadata change log", py_name="typemetadata_changeLog", optional=True),
        DgsProperty('loc_name', 'a:40', 'Name of the breaker or switch type', py_name='loc_name'),
        DgsProperty('fold_id', 'p', 'Folder containing the breaker or switch type', py_name='fold_id'),
        DgsProperty('Ron', 'r', 'Closed-state resistance of the switch', py_name='Ron'),
        DgsProperty('Xon', 'r', 'Closed-state reactance of the switch', py_name='Xon'),
        DgsProperty('InomA', 'r', 'Nominal current at terminal A', py_name='InomA'),
        DgsProperty('InomB', 'r', 'Nominal current at terminal B', py_name='InomB'),
        DgsProperty('for_name', 'a:50', 'Foreign name or external identifier of the switch type', py_name='for_name'),
        DgsExactOptionalProperty("chr_name", "a:40", "Stored TypSwitch field chr_name", py_name="chr_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored TypSwitch field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored TypSwitch field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("manuf", "a:40", "Stored TypSwitch field manuf", py_name="manuf", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored TypSwitch field appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("symbol", "a:80", "Stored TypSwitch field symbol", py_name="symbol", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored TypSwitch field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored TypSwitch field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("iUse", "i", "Stored TypSwitch field iUse", py_name="iUse", optional=True),
        DgsExactOptionalProperty("iType", "i", "Stored TypSwitch field iType", py_name="iType", optional=True),
        DgsExactOptionalProperty("iStdTest", "i", "Stored TypSwitch field iStdTest", py_name="iStdTest", optional=True),
        DgsExactOptionalProperty("ioptclose", "i", "Stored TypSwitch field ioptclose", py_name="ioptclose", optional=True),
        DgsExactOptionalProperty("iComplRat", "i", "Stored TypSwitch field iComplRat", py_name="iComplRat", optional=True),
        DgsExactOptionalProperty("iInterPol", "i", "Stored TypSwitch field iInterPol", py_name="iInterPol", optional=True),
        DgsExactOptionalProperty("Inom", "r", "Stored TypSwitch field Inom", py_name="Inom", optional=True),
        DgsExactOptionalProperty("Ibnom", "r", "Stored TypSwitch field Ibnom", py_name="Ibnom", optional=True),
        DgsExactOptionalProperty("Ipnom", "r", "Stored TypSwitch field Ipnom", py_name="Ipnom", optional=True),
        DgsExactOptionalProperty("R_on", "r", "Stored TypSwitch field R_on", py_name="R_on", optional=True),
        DgsExactOptionalProperty("X_on", "r", "Stored TypSwitch field X_on", py_name="X_on", optional=True),
        DgsExactOptionalProperty("t_open", "r", "Stored TypSwitch field t_open", py_name="t_open", optional=True),
        DgsExactOptionalProperty("Ishcansi", "r", "Stored TypSwitch field Ishcansi", py_name="Ishcansi", optional=True),
        DgsExactOptionalProperty("Kfactor", "r", "Stored TypSwitch field Kfactor", py_name="Kfactor", optional=True),
        DgsExactOptionalProperty("Imaxclose", "r", "Stored TypSwitch field Imaxclose", py_name="Imaxclose", optional=True),
        DgsExactOptionalProperty("Imaxclosep", "r", "Stored TypSwitch field Imaxclosep", py_name="Imaxclosep", optional=True),
        DgsExactOptionalProperty("TestXtoR", "r", "Stored TypSwitch field TestXtoR", py_name="TestXtoR", optional=True),
        DgsExactOptionalProperty("Tcycles", "r", "Stored TypSwitch field Tcycles", py_name="Tcycles", optional=True),
        DgsExactOptionalProperty("Umax", "r", "Stored TypSwitch field Umax", py_name="Umax", optional=True),
        DgsExactOptionalProperty("ipnom3p", "r", "Stored TypSwitch field ipnom3p", py_name="ipnom3p", optional=True),
        DgsExactOptionalProperty("ipnom1p", "r", "Stored TypSwitch field ipnom1p", py_name="ipnom1p", optional=True),
        DgsExactOptionalProperty("ibpnom3p", "r", "Stored TypSwitch field ibpnom3p", py_name="ibpnom3p", optional=True),
        DgsExactOptionalProperty("ibpnom1p", "r", "Stored TypSwitch field ibpnom1p", py_name="ibpnom1p", optional=True),
        DgsExactOptionalProperty("Ibnom3p", "r", "Stored TypSwitch field Ibnom3p", py_name="Ibnom3p", optional=True),
        DgsExactOptionalProperty("Ibnom1p", "r", "Stored TypSwitch field Ibnom1p", py_name="Ibnom1p", optional=True),
        DgsExactOptionalProperty("DCTimeConst", "r", "Stored TypSwitch field DCTimeConst", py_name="DCTimeConst", optional=True),
        DgsExactOptionalProperty("smoothfac", "r", "Stored TypSwitch field smoothfac", py_name="smoothfac", optional=True),
        DgsExactOptionalProperty("Ccdc", "r", "Stored TypSwitch field Ccdc", py_name="Ccdc", optional=True),
        DgsExactOptionalProperty("Lcdc", "r", "Stored TypSwitch field Lcdc", py_name="Lcdc", optional=True),
        DgsExactOptionalProperty("Rcdc", "r", "Stored TypSwitch field Rcdc", py_name="Rcdc", optional=True),
        DgsExactOptionalProperty("Ucinit", "r", "Stored TypSwitch field Ucinit", py_name="Ucinit", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored TypSwitch field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored TypSwitch field appr_modif", py_name="appr_modif", optional=True),
        DgsProperty("root_id", "p", "Stored TypSwitch reference root_id", py_name="root_id", optional=True),
        DgsProperty("doc_id", "p", "Stored TypSwitch reference doc_id", py_name="doc_id", optional=True),
    ]

    def __init__(self) -> None:
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.Ron: float = 0.0
        self.Xon: float = 0.0
        self.InomA: float = 0.0
        self.InomB: float = 0.0
        self.for_name: str = ""
        self.chr_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.manuf: str | None = None
        self.appr_modby: str | None = None
        self.symbol: str | None = None
        self.iSchemeStatus: int | None = None
        self.appr_status: int | None = None
        self.iUse: int | None = None
        self.iType: int | None = None
        self.iStdTest: int | None = None
        self.ioptclose: int | None = None
        self.iComplRat: int | None = None
        self.iInterPol: int | None = None
        self.Inom: float | None = None
        self.Ibnom: float | None = None
        self.Ipnom: float | None = None
        self.R_on: float | None = None
        self.X_on: float | None = None
        self.t_open: float | None = None
        self.Ishcansi: float | None = None
        self.Kfactor: float | None = None
        self.Imaxclose: float | None = None
        self.Imaxclosep: float | None = None
        self.TestXtoR: float | None = None
        self.Tcycles: float | None = None
        self.Umax: float | None = None
        self.ipnom3p: float | None = None
        self.ipnom1p: float | None = None
        self.ibpnom3p: float | None = None
        self.ibpnom1p: float | None = None
        self.Ibnom3p: float | None = None
        self.Ibnom1p: float | None = None
        self.DCTimeConst: float | None = None
        self.smoothfac: float | None = None
        self.Ccdc: float | None = None
        self.Lcdc: float | None = None
        self.Rcdc: float | None = None
        self.Ucinit: float | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None
        self.root_id: str | None = None
        self.doc_id: str | None = None
        self.pfd_vectors: dict[str, list[float | None]] = dict()
        self.raw_pfd_payload: bytes | None = None
        self.desc: str | None = None
        self.typemetadata_version: str | None = None
        self.typemetadata_key: str | None = None
        self.typemetadata_changeLog: str | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]):
        """Parse TypSwitch and tolerate several header aliases used by DGS variants."""
        parts = split_dgs_line(line)
        obj = super().parse_line(line, header_map)

        alias_map: Dict[str, List[str]] = dict()
        alias_map['ID'] = ['ID', 'FID']
        alias_map['loc_name'] = ['loc_name']
        alias_map['fold_id'] = ['fold_id']
        alias_map['Ron'] = ['Ron', 'ron', 'r_on']
        alias_map['Xon'] = ['Xon', 'xon', 'x_on']
        alias_map['InomA'] = ['InomA', 'inom_a', 'Inom1', 'inom1', 'InomBus1', 'inom_bus1']
        alias_map['InomB'] = ['InomB', 'inom_b', 'Inom2', 'inom2', 'InomBus2', 'inom_bus2']
        alias_map['for_name'] = ['for_name']

        prop_by_name: Dict[str, DgsProperty] = dict()
        for prop in cls.properties_list:
            prop_by_name[prop.py_name] = prop

        for py_name, aliases in alias_map.items():
            prop = prop_by_name.get(py_name, None)
            if prop is None:
                pass
            else:
                idx: int | None = None
                for alias in aliases:
                    idx = header_map.get(alias, None)
                    if idx is not None:
                        break
                    else:
                        pass

                if idx is not None and -1 < idx < len(parts):
                    raw = parts[idx]
                    value = prop.parse(raw)
                    setattr(obj, py_name, value)
                else:
                    pass

        for name in obj.pfd_vector_names:
            if f"{name}:SIZEROW" in header_map:
                obj.pfd_vectors[name] = parse_dgs_bounded_float_vector(parts, header_map, name, len(header_map))
            else:
                pass
        return obj
