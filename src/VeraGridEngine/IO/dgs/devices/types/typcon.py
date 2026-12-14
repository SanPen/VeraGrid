# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class TypCon(DGSElement):
    """PowerFactory conductor type (TypCon) mapped to VeraGrid Wire."""
    __slots__ = (
        "ID",
        "OP",
        "loc_name",
        "fold_id",
        "uline",
        "sline",
        "ncsub",
        "dsubc",
        "rpha",
        "diaco",
        "diatub",
        "mlei",
        "iModel",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "manuf",
        "appr_modby",
        "iopt_inp",
        "iopt_inpshc",
        "iSchemeStatus",
        "iskin",
        "irail",
        "appr_status",
        "radco",
        "radtub",
        "erpha",
        "Lint",
        "my_r",
        "gline",
        "rtemp",
        "Ithr",
        "tmax",
        "rpha_tmax",
        "alpha",
        "gnrl_modif",
        "appr_modif",
        "root_id",
        "doc_id",
        "desc",
        "typemetadata_version",
        "typemetadata_key",
        "typemetadata_changeLog",
    )

    element_type = 'TypCon'

    properties_list = [
        DgsProperty(name='ID', dgs_type='a:40', description='Unique identifier for DGS file', py_name='ID'),
        DgsProperty(name='OP', dgs_type='a:1', description='Operation', py_name='OP'),
        DgsProperty(name='loc_name', dgs_type='a:80', description='Name', py_name='loc_name'),
        DgsProperty(name='fold_id', dgs_type='p', description='In Folder', py_name='fold_id'),
        DgsProperty(name='uline', dgs_type='r', description='Rated Voltage in kV', py_name='uline'),
        DgsProperty(name='sline', dgs_type='r', description='Rated Current in kA', py_name='sline'),
        DgsProperty(name='ncsub', dgs_type='i', description='Number of Subconductors', py_name='ncsub'),
        DgsProperty(name='dsubc', dgs_type='r', description='Bundle Spacing in m', py_name='dsubc'),
        DgsProperty(name='rpha', dgs_type='r', description='DC-Resistance (20C) in Ohm/km', py_name='rpha'),
        DgsProperty(name='diaco', dgs_type='r', description='Outer Diameter in mm', py_name='diaco'),
        DgsProperty(name='diatub', dgs_type='r', description='Inner Diameter in mm', py_name='diatub'),
        DgsProperty(name='mlei', dgs_type='a:20', description='Conductor Material', py_name='mlei'),
        DgsProperty(name='iModel', dgs_type='i', description='Solid or Tubular conductor', py_name='iModel'),
        DgsExactOptionalProperty("chr_name", "a:40", "Stored TypCon field chr_name", py_name="chr_name", optional=True),
        DgsExactOptionalProperty("for_name", "a:100", "Stored TypCon field for_name", py_name="for_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored TypCon field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored TypCon field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("manuf", "a:40", "Stored TypCon field manuf", py_name="manuf", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored TypCon field appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("iopt_inp", "a:6", "Stored TypCon field iopt_inp", py_name="iopt_inp", optional=True),
        DgsExactOptionalProperty("iopt_inpshc", "a:6", "Stored TypCon field iopt_inpshc", py_name="iopt_inpshc", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored TypCon field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("iskin", "i", "Stored TypCon field iskin", py_name="iskin", optional=True),
        DgsExactOptionalProperty("irail", "i", "Stored TypCon field irail", py_name="irail", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored TypCon field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("radco", "r", "Stored TypCon field radco", py_name="radco", optional=True),
        DgsExactOptionalProperty("radtub", "r", "Stored TypCon field radtub", py_name="radtub", optional=True),
        DgsExactOptionalProperty("erpha", "r", "Stored TypCon field erpha", py_name="erpha", optional=True),
        DgsExactOptionalProperty("Lint", "r", "Stored TypCon field Lint", py_name="Lint", optional=True),
        DgsExactOptionalProperty("my_r", "r", "Stored TypCon field my_r", py_name="my_r", optional=True),
        DgsExactOptionalProperty("gline", "r", "Stored TypCon field gline", py_name="gline", optional=True),
        DgsExactOptionalProperty("rtemp", "r", "Stored TypCon field rtemp", py_name="rtemp", optional=True),
        DgsExactOptionalProperty("Ithr", "r", "Stored TypCon field Ithr", py_name="Ithr", optional=True),
        DgsExactOptionalProperty("tmax", "r", "Stored TypCon field tmax", py_name="tmax", optional=True),
        DgsExactOptionalProperty("rpha_tmax", "r", "Stored TypCon field rpha_tmax", py_name="rpha_tmax", optional=True),
        DgsExactOptionalProperty("alpha", "r", "Stored TypCon field alpha", py_name="alpha", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored TypCon field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored TypCon field appr_modif", py_name="appr_modif", optional=True),
        DgsProperty("root_id", "p", "Stored TypCon reference root_id", py_name="root_id", optional=True),
        DgsProperty("doc_id", "p", "Stored TypCon reference doc_id", py_name="doc_id", optional=True),
        DgsExactOptionalProperty("desc", "a:2048", "Stored TypCon desc", py_name="desc", optional=True),
        DgsExactOptionalProperty("typemetadata_version", "a:2048", "Stored TypCon typemetadata_version", py_name="typemetadata_version", optional=True),
        DgsExactOptionalProperty("typemetadata_key", "a:2048", "Stored TypCon typemetadata_key", py_name="typemetadata_key", optional=True),
        DgsExactOptionalProperty("typemetadata_changeLog", "a:2048", "Stored TypCon typemetadata_changeLog", py_name="typemetadata_changeLog", optional=True),
    ]

    def __init__(self):
        self.ID: str = ''
        self.OP: str = ''
        self.loc_name: str = ''
        self.fold_id: str | None = None
        self.uline: float = 0.0
        self.sline: float = 0.0
        self.ncsub: int = 1
        self.dsubc: float = 0.0
        self.rpha: float = 0.0
        self.diaco: float = 0.0
        self.diatub: float = 0.0
        self.mlei: str = ''
        self.iModel: int = 1
        self.chr_name: str | None = None
        self.for_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.manuf: str | None = None
        self.appr_modby: str | None = None
        self.iopt_inp: str | None = None
        self.iopt_inpshc: str | None = None
        self.iSchemeStatus: int | None = None
        self.iskin: int | None = None
        self.irail: int | None = None
        self.appr_status: int | None = None
        self.radco: float | None = None
        self.radtub: float | None = None
        self.erpha: float | None = None
        self.Lint: float | None = None
        self.my_r: float | None = None
        self.gline: float | None = None
        self.rtemp: float | None = None
        self.Ithr: float | None = None
        self.tmax: float | None = None
        self.rpha_tmax: float | None = None
        self.alpha: float | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None
        self.root_id: str | None = None
        self.doc_id: str | None = None
        self.desc: str | None = None
        self.typemetadata_version: str | None = None
        self.typemetadata_key: str | None = None
        self.typemetadata_changeLog: str | None = None
