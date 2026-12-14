# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_reference_vector, split_dgs_line



class ElmRelay(DGSElement):
    """PowerFactory protection relay."""

    __slots__ = ("ID", "loc_name", "fold_id", "for_name", "chr_name", "outserv", "dev_no", "actset",
                 "application", "ctprim", "ctsec", "vtprim", "vtsec", "typ_id",
        "dat_src",
        "gnrl_modby",
        "sernum",
        "commissionDate",
        "appr_modby",
        "iSchemeStatus",
        "constr",
        "appr_status",
        "cat_curr",
        "cat_dist",
        "cat_diff",
        "cat_volt",
        "cat_freq",
        "cat_dir",
        "phfaultmini",
        "phfaultmaxi",
        "efaultmini",
        "efaultmaxi",
        "gnrl_modif",
        "appr_modif",
        "desc",
        "sw_settingsGroups",
        "root_id",
        "doc_id",
        "pOwner",
        "pOperator",
        "pReference",
        "pelm",
    )
    element_type = "ElmRelay"
    properties_list = [
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "Name", py_name="loc_name"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("for_name", "a:100", "Foreign name", py_name="for_name"),
        DgsProperty("chr_name", "a:40", "Description", py_name="chr_name"),
        DgsProperty("outserv", "i", "Out of service", py_name="outserv"),
        DgsProperty("dev_no", "i", "Device number", py_name="dev_no"),
        DgsProperty("actset", "i", "Active settings", py_name="actset"),
        DgsProperty("application", "i", "Application", py_name="application"),
        DgsProperty("ctprim", "r", "Current transformer primary", py_name="ctprim"),
        DgsProperty("ctsec", "r", "Current transformer secondary", py_name="ctsec"),
        DgsProperty("vtprim", "r", "Voltage transformer primary", py_name="vtprim"),
        DgsProperty("vtsec", "r", "Voltage transformer secondary", py_name="vtsec"),
        DgsProperty("typ_id", "p", "Relay type", py_name="typ_id"),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored ElmRelay field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored ElmRelay field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("sernum", "a:40", "Stored ElmRelay field sernum", py_name="sernum", optional=True),
        DgsExactOptionalProperty("commissionDate", "a:21", "Stored ElmRelay field commissionDate", py_name="commissionDate", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored ElmRelay field appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored ElmRelay field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("constr", "i", "Stored ElmRelay field constr", py_name="constr", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored ElmRelay field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("cat_curr", "i", "Stored ElmRelay field cat_curr", py_name="cat_curr", optional=True),
        DgsExactOptionalProperty("cat_dist", "i", "Stored ElmRelay field cat_dist", py_name="cat_dist", optional=True),
        DgsExactOptionalProperty("cat_diff", "i", "Stored ElmRelay field cat_diff", py_name="cat_diff", optional=True),
        DgsExactOptionalProperty("cat_volt", "i", "Stored ElmRelay field cat_volt", py_name="cat_volt", optional=True),
        DgsExactOptionalProperty("cat_freq", "i", "Stored ElmRelay field cat_freq", py_name="cat_freq", optional=True),
        DgsExactOptionalProperty("cat_dir", "i", "Stored ElmRelay field cat_dir", py_name="cat_dir", optional=True),
        DgsExactOptionalProperty("phfaultmini", "r", "Stored ElmRelay field phfaultmini", py_name="phfaultmini", optional=True),
        DgsExactOptionalProperty("phfaultmaxi", "r", "Stored ElmRelay field phfaultmaxi", py_name="phfaultmaxi", optional=True),
        DgsExactOptionalProperty("efaultmini", "r", "Stored ElmRelay field efaultmini", py_name="efaultmini", optional=True),
        DgsExactOptionalProperty("efaultmaxi", "r", "Stored ElmRelay field efaultmaxi", py_name="efaultmaxi", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored ElmRelay field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored ElmRelay field appr_modif", py_name="appr_modif", optional=True),
        DgsExactOptionalProperty("desc", "a:2048", "Stored ElmRelay desc", py_name="desc", optional=True),
        DgsExactOptionalProperty("sw_settingsGroups", "a:2048", "Stored ElmRelay sw_settingsGroups", py_name="sw_settingsGroups", optional=True),
        DgsProperty("root_id", "p", "Stored ElmRelay reference root_id", py_name="root_id", optional=True),
        DgsProperty("doc_id", "p", "Stored ElmRelay reference doc_id", py_name="doc_id", optional=True),
        DgsProperty("pOwner", "p", "Stored ElmRelay reference pOwner", py_name="pOwner", optional=True),
        DgsProperty("pOperator", "p", "Stored ElmRelay reference pOperator", py_name="pOperator", optional=True),
        DgsProperty("pReference", "p", "Stored ElmRelay reference pReference", py_name="pReference", optional=True),
    ]

    def __init__(self) -> None:
        """Initialize relay fields.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.for_name: str = ""
        self.chr_name: str = ""
        self.outserv: int = 0
        self.dev_no: int = 0
        self.actset: int = 0
        self.application: int = 0
        self.ctprim: float = 0.0
        self.ctsec: float = 0.0
        self.vtprim: float = 0.0
        self.vtsec: float = 0.0
        self.typ_id: str = ""
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.sernum: str | None = None
        self.commissionDate: str | None = None
        self.appr_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.constr: int | None = None
        self.appr_status: int | None = None
        self.cat_curr: int | None = None
        self.cat_dist: int | None = None
        self.cat_diff: int | None = None
        self.cat_volt: int | None = None
        self.cat_freq: int | None = None
        self.cat_dir: int | None = None
        self.phfaultmini: float | None = None
        self.phfaultmaxi: float | None = None
        self.efaultmini: float | None = None
        self.efaultmaxi: float | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None
        self.desc: str | None = None
        self.sw_settingsGroups: str | None = None
        self.root_id: str | None = None
        self.doc_id: str | None = None
        self.pOwner: str | None = None
        self.pOperator: str | None = None
        self.pReference: str | None = None
        self.pelm: list[str | None] = list()

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> "ElmRelay":
        """Read the relay's ordered protected-equipment references.

        :param line: Raw DGS row.
        :param header_map: DGS field-to-column mapping.
        :return: Parsed relay.
        """
        obj: ElmRelay = super().parse_line(line, header_map)
        obj.pelm = parse_dgs_reference_vector(split_dgs_line(line), header_map, "pelm")
        return obj
