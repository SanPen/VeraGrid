# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ElmSvs(DGSElement):
    __slots__ = (
        "ID",
        "loc_name",
        "fold_id",
        "c_pmod",
        "chr_name",
        "qmin",
        "qmax",
        "tcrmax",
        "nxcap",
        "nfixcap",
        "Qfixcap",
        "outserv",
        "usetp",
        "ddroop",
        "Srated",
        "i_ctrl",
        "i_droop",
        "nncap",
        "tcrqact",
        "qsetp",
        "uset_mode",
        "cpCtrlNode",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "sernum",
        "manuf",
        "commissionDate",
        "appr_modby",
        "iSchemeStatus",
        "ictsv",
        "iOPFCQmin",
        "iOPFCQmax",
        "isRPR",
        "QtargetBase",
        "ivcop",
        "i_sctrl",
        "i_rem",
        "iconn",
        "i_det",
        "i_udeadb",
        "constr",
        "appr_status",
        "icurref",
        "i_int",
        "maxorder",
        "iAstabint",
        "i_qini",
        "pcu",
        "q0",
        "Re",
        "Xe",
        "R0",
        "X0",
        "Qdroop",
        "udeadbup",
        "udeadblow",
        "availFactor",
        "GPSlat",
        "GPSlon",
        "QtargetRPR",
        "gnrl_modif",
        "appr_modif",
        "root_id",
        "bus1",
        "p_rem",
        "p_cub",
        "pQmeas",
        "doc_id",
        "pOwner",
        "pOperator",
        "phmc",
        "pSubModel",
        "desc",
        "cimRdfId",
    )
    element_type = 'ElmSvs'
    properties_list = [
        DgsProperty("c_pmod", "p", "Assigned composite dynamic model", py_name="c_pmod", optional=True),
        DgsProperty('ID', 'a:40', 'Unique identifier for DGS file', py_name='ID'),
        DgsProperty('loc_name', 'a:40', 'Name', py_name='loc_name'),
        DgsProperty('fold_id', 'p', 'In Folder', py_name='fold_id'),
        DgsProperty('chr_name', 'a:20', 'Characteristic Name', py_name='chr_name'),

        # Reactive limits (MVAr @ v=1 p.u.)
        DgsProperty('qmin', 'r', 'Minimum Reactive Power at 1.0 p.u. in MVAr', py_name='qmin'),
        DgsProperty('qmax', 'r', 'Maximum Reactive Power at 1.0 p.u. in MVAr', py_name='qmax'),

        # PF SVS/SVC model-specific fields (kept for completeness)
        DgsProperty('tcrmax', 'r', 'Maximum TCR Reactive Absorption in MVAr', py_name='tcrmax'),
        DgsProperty('nxcap', 'i', 'Maximum Number of Switched Capacitor Steps', py_name='nxcap'),
        DgsProperty('nfixcap', 'i', 'Number of Fixed Capacitor Steps', py_name='nfixcap'),
        DgsProperty('Qfixcap', 'r', 'Reactive Power of Fixed Capacitor Part in MVAr', py_name='Qfixcap'),

        # Out of service flag (0/1)
        DgsProperty('outserv', 'i', 'Out of Service', py_name='outserv'),

        # Voltage setpoint for controlled operation (p.u.). Not always present in the DGS header.
        # If absent in the file, it will remain at its default value (1.0).
        DgsProperty('usetp', 'r', 'Voltage Setpoint in p.u.', py_name='usetp'),

        DgsProperty('i_ctrl', 'i', 'Control mode', py_name='i_ctrl'),
        DgsProperty('i_droop', 'i', 'Droop control enabled?', py_name='i_droop'),
        DgsProperty('ddroop', 'r', 'Droop [%]', py_name='ddroop'),
        DgsProperty('Srated', 'r', 'Rated reactive power [Mvar]', py_name='Srated'),
        DgsProperty('nncap', 'i', 'Actual number of capacitors', py_name='nncap'),
        DgsProperty('tcrqact', 'r', 'Actual value of TCR [Mvar]', py_name='tcrqact'),
        DgsProperty('qsetp', 'r', 'Reactive Power Setpoint [Mvar]', py_name='qsetp'),
        DgsProperty('uset_mode', 'i', 'Voltage setpoint source: 0 usetp, 1 target of the controlled node',
                    py_name='uset_mode', optional=True),
        DgsProperty('cpCtrlNode', 'p', 'Controlled node', py_name='cpCtrlNode', optional=True),
        DgsExactOptionalProperty("for_name", "a:100", "Stored ElmSvs field for_name", py_name="for_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored ElmSvs field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored ElmSvs field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("sernum", "a:40", "Stored ElmSvs field sernum", py_name="sernum", optional=True),
        DgsExactOptionalProperty("manuf", "a:40", "Stored ElmSvs field manuf", py_name="manuf", optional=True),
        DgsExactOptionalProperty("commissionDate", "a:21", "Stored ElmSvs field commissionDate", py_name="commissionDate", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored ElmSvs field appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored ElmSvs field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("ictsv", "i", "Stored ElmSvs field ictsv", py_name="ictsv", optional=True),
        DgsExactOptionalProperty("iOPFCQmin", "i", "Stored ElmSvs field iOPFCQmin", py_name="iOPFCQmin", optional=True),
        DgsExactOptionalProperty("iOPFCQmax", "i", "Stored ElmSvs field iOPFCQmax", py_name="iOPFCQmax", optional=True),
        DgsExactOptionalProperty("isRPR", "i", "Stored ElmSvs field isRPR", py_name="isRPR", optional=True),
        DgsExactOptionalProperty("QtargetBase", "i", "Stored ElmSvs field QtargetBase", py_name="QtargetBase", optional=True),
        DgsExactOptionalProperty("ivcop", "i", "Stored ElmSvs field ivcop", py_name="ivcop", optional=True),
        DgsExactOptionalProperty("i_sctrl", "i", "Stored ElmSvs field i_sctrl", py_name="i_sctrl", optional=True),
        DgsExactOptionalProperty("i_rem", "i", "Stored ElmSvs field i_rem", py_name="i_rem", optional=True),
        DgsExactOptionalProperty("iconn", "i", "Stored ElmSvs field iconn", py_name="iconn", optional=True),
        DgsExactOptionalProperty("i_det", "i", "Stored ElmSvs field i_det", py_name="i_det", optional=True),
        DgsExactOptionalProperty("i_udeadb", "i", "Stored ElmSvs field i_udeadb", py_name="i_udeadb", optional=True),
        DgsExactOptionalProperty("constr", "i", "Stored ElmSvs field constr", py_name="constr", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored ElmSvs field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("icurref", "i", "Stored ElmSvs field icurref", py_name="icurref", optional=True),
        DgsExactOptionalProperty("i_int", "i", "Stored ElmSvs field i_int", py_name="i_int", optional=True),
        DgsExactOptionalProperty("maxorder", "i", "Stored ElmSvs field maxorder", py_name="maxorder", optional=True),
        DgsExactOptionalProperty("iAstabint", "i", "Stored ElmSvs field iAstabint", py_name="iAstabint", optional=True),
        DgsExactOptionalProperty("i_qini", "i", "Stored ElmSvs field i_qini", py_name="i_qini", optional=True),
        DgsExactOptionalProperty("pcu", "r", "Stored ElmSvs field pcu", py_name="pcu", optional=True),
        DgsExactOptionalProperty("q0", "r", "Stored ElmSvs field q0", py_name="q0", optional=True),
        DgsExactOptionalProperty("Re", "r", "Stored ElmSvs field Re", py_name="Re", optional=True),
        DgsExactOptionalProperty("Xe", "r", "Stored ElmSvs field Xe", py_name="Xe", optional=True),
        DgsExactOptionalProperty("R0", "r", "Stored ElmSvs field R0", py_name="R0", optional=True),
        DgsExactOptionalProperty("X0", "r", "Stored ElmSvs field X0", py_name="X0", optional=True),
        DgsExactOptionalProperty("Qdroop", "r", "Stored ElmSvs field Qdroop", py_name="Qdroop", optional=True),
        DgsExactOptionalProperty("udeadbup", "r", "Stored ElmSvs field udeadbup", py_name="udeadbup", optional=True),
        DgsExactOptionalProperty("udeadblow", "r", "Stored ElmSvs field udeadblow", py_name="udeadblow", optional=True),
        DgsExactOptionalProperty("availFactor", "r", "Stored ElmSvs field availFactor", py_name="availFactor", optional=True),
        DgsExactOptionalProperty("GPSlat", "r", "Stored ElmSvs field GPSlat", py_name="GPSlat", optional=True),
        DgsExactOptionalProperty("GPSlon", "r", "Stored ElmSvs field GPSlon", py_name="GPSlon", optional=True),
        DgsExactOptionalProperty("QtargetRPR", "r", "Stored ElmSvs field QtargetRPR", py_name="QtargetRPR", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored ElmSvs field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored ElmSvs field appr_modif", py_name="appr_modif", optional=True),
        DgsProperty("root_id", "p", "Stored ElmSvs reference root_id", py_name="root_id", optional=True),
        DgsProperty("bus1", "p", "Stored ElmSvs reference bus1", py_name="bus1", optional=True),
        DgsProperty("p_rem", "p", "Stored ElmSvs reference p_rem", py_name="p_rem", optional=True),
        DgsProperty("p_cub", "p", "Stored ElmSvs reference p_cub", py_name="p_cub", optional=True),
        DgsProperty("pQmeas", "p", "Stored ElmSvs reference pQmeas", py_name="pQmeas", optional=True),
        DgsProperty("doc_id", "p", "Stored ElmSvs reference doc_id", py_name="doc_id", optional=True),
        DgsProperty("pOwner", "p", "Stored ElmSvs reference pOwner", py_name="pOwner", optional=True),
        DgsProperty("pOperator", "p", "Stored ElmSvs reference pOperator", py_name="pOperator", optional=True),
        DgsProperty("phmc", "p", "Stored ElmSvs reference phmc", py_name="phmc", optional=True),
        DgsProperty("pSubModel", "p", "Stored ElmSvs reference pSubModel", py_name="pSubModel", optional=True),
        DgsExactOptionalProperty("desc", "a:2048", "Stored ElmSvs desc", py_name="desc", optional=True),
        DgsExactOptionalProperty("cimRdfId", "a:2048", "Stored ElmSvs cimRdfId", py_name="cimRdfId", optional=True),
    ]

    def __init__(self) -> None:
        self.c_pmod: str | None = None
        # Identifiers
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.chr_name: str = ""

        # Operating limits (MVAr @ v=1 p.u.)
        self.qmin: float = 0.0
        self.qmax: float = 0.0

        # Thyristor controlled reactor max (PF SVC/SVS model-specific, may be unused in VeraGrid)
        self.tcrmax: float = 0.0

        # Step / block data (PF model-specific, may be used to infer an equivalent stepped model)
        self.nxcap: int = 0
        self.nfixcap: int = 0
        self.Qfixcap: float = 0.0

        # Status
        self.outserv: int = 0

        # Voltage setpoint (p.u.) for controlled shunts
        self.usetp: float = 1.0

        self.ddroop: float = 0.0  # Droop [%]
        self.Srated: float = 0.0  # Rated reactive power [Mvar]
        self.i_ctrl: int = 0  # Control mode
        self.i_droop: int = 0  # Droop control
        self.nncap: int = 0  # Actual number of capacitors
        self.tcrqact: float = 0.0  # Actual value of TCR [Mvar]
        self.qsetp: float = 0.0  # Reactive Power Setpoint [Mvar]
        self.uset_mode: int | None = None  # Voltage setpoint source
        self.cpCtrlNode: str | None = None  # Controlled node
        self.for_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.sernum: str | None = None
        self.manuf: str | None = None
        self.commissionDate: str | None = None
        self.appr_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.ictsv: int | None = None
        self.iOPFCQmin: int | None = None
        self.iOPFCQmax: int | None = None
        self.isRPR: int | None = None
        self.QtargetBase: int | None = None
        self.ivcop: int | None = None
        self.i_sctrl: int | None = None
        self.i_rem: int | None = None
        self.iconn: int | None = None
        self.i_det: int | None = None
        self.i_udeadb: int | None = None
        self.constr: int | None = None
        self.appr_status: int | None = None
        self.icurref: int | None = None
        self.i_int: int | None = None
        self.maxorder: int | None = None
        self.iAstabint: int | None = None
        self.i_qini: int | None = None
        self.pcu: float | None = None
        self.q0: float | None = None
        self.Re: float | None = None
        self.Xe: float | None = None
        self.R0: float | None = None
        self.X0: float | None = None
        self.Qdroop: float | None = None
        self.udeadbup: float | None = None
        self.udeadblow: float | None = None
        self.availFactor: float | None = None
        self.GPSlat: float | None = None
        self.GPSlon: float | None = None
        self.QtargetRPR: float | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None
        self.root_id: str | None = None
        self.bus1: str | None = None
        self.p_rem: str | None = None
        self.p_cub: str | None = None
        self.pQmeas: str | None = None
        self.doc_id: str | None = None
        self.pOwner: str | None = None
        self.pOperator: str | None = None
        self.phmc: str | None = None
        self.pSubModel: str | None = None
        self.desc: str | None = None
        self.cimRdfId: str | None = None
