# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_bounded_float_vector, parse_dgs_reference_vector, split_dgs_line



class ElmStactrl(DGSElement):
    """Read-only station ownership and voltage-control metadata.

    Source references are not written back to DGS. Without an exported control
    mode the controller owns no sources (-1).
    """
    pfd_vector_names = ('vqq',)
    __slots__ = (
        "ID",
        "loc_name",
        "fold_id",
        "outserv",
        "i_ctrl",
        "imode",
        "cpCtrlNode",
        "rembar",
        "refbar",
        "usetp",
        "uset_mode",
        "psym",
        "pshunts",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "sernum",
        "manuf",
        "commissionDate",
        "appr_modby",
        "iSchemeStatus",
        "i_phase",
        "consQdisp",
        "i_uest",
        "i_uopt",
        "iTrfCtrl",
        "selBus",
        "iQorient",
        "pf_recap",
        "iOPFCqsummax",
        "iOPFCqsummin",
        "shntAjdMethod",
        "i_droop",
        "iopt_tdr",
        "qu_char",
        "cosphi_char",
        "constr",
        "appr_status",
        "dReserve",
        "selAutoUn",
        "qsetp",
        "tansetp",
        "pfsetp",
        "qsummax",
        "qsummin",
        "Tctrl",
        "Kqshnt",
        "TctrlShnt",
        "Qdroop",
        "Srated",
        "Qdroopue",
        "Qmin",
        "Qmax",
        "udeadbup",
        "udeadblow",
        "pf_under",
        "pf_over",
        "p_under",
        "p_over",
        "u_under",
        "u_over",
        "gnrl_modif",
        "appr_modif",
        "desc",
        "sOpComment",
        "pfd_vectors",
        "vqq",
    )
    element_type = 'ElmStactrl'
    properties_list = [
        DgsProperty('ID', 'a:40', 'Unique identifier for DGS file', py_name='ID'),
        DgsProperty('loc_name', 'a:80', 'Name', py_name='loc_name'),
        DgsProperty('fold_id', 'p', 'In Folder', py_name='fold_id'),
        DgsProperty('outserv', 'i', 'Out of service', py_name='outserv'),
        DgsProperty('i_ctrl', 'i', 'Control mode: 0 voltage control', py_name='i_ctrl'),
        DgsProperty('imode', 'i', 'Reactive power distribution', py_name='imode', optional=True),
        DgsProperty('cpCtrlNode', 'p', 'Controlled station bus', py_name='cpCtrlNode', optional=True),
        DgsProperty('rembar', 'p', 'Remote controlled station bus', py_name='rembar', optional=True),
        DgsProperty('refbar', 'p', 'Reference station bus', py_name='refbar', optional=True),
        DgsProperty('usetp', 'r', 'Station voltage target', py_name='usetp', optional=True),
        DgsProperty('uset_mode', 'i', 'Station voltage target selection', py_name='uset_mode', optional=True),
        DgsExactOptionalProperty("chr_name", "a:40", "Stored ElmStactrl field chr_name", py_name="chr_name", optional=True),
        DgsExactOptionalProperty("for_name", "a:100", "Stored ElmStactrl field for_name", py_name="for_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored ElmStactrl field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored ElmStactrl field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("sernum", "a:40", "Stored ElmStactrl field sernum", py_name="sernum", optional=True),
        DgsExactOptionalProperty("manuf", "a:40", "Stored ElmStactrl field manuf", py_name="manuf", optional=True),
        DgsExactOptionalProperty("commissionDate", "a:21", "Stored ElmStactrl field commissionDate", py_name="commissionDate", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored ElmStactrl field appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored ElmStactrl field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("i_phase", "i", "Stored ElmStactrl field i_phase", py_name="i_phase", optional=True),
        DgsExactOptionalProperty("consQdisp", "i", "Stored ElmStactrl field consQdisp", py_name="consQdisp", optional=True),
        DgsExactOptionalProperty("i_uest", "i", "Stored ElmStactrl field i_uest", py_name="i_uest", optional=True),
        DgsExactOptionalProperty("i_uopt", "i", "Stored ElmStactrl field i_uopt", py_name="i_uopt", optional=True),
        DgsExactOptionalProperty("iTrfCtrl", "i", "Stored ElmStactrl field iTrfCtrl", py_name="iTrfCtrl", optional=True),
        DgsExactOptionalProperty("selBus", "i", "Stored ElmStactrl field selBus", py_name="selBus", optional=True),
        DgsExactOptionalProperty("iQorient", "i", "Stored ElmStactrl field iQorient", py_name="iQorient", optional=True),
        DgsExactOptionalProperty("pf_recap", "i", "Stored ElmStactrl field pf_recap", py_name="pf_recap", optional=True),
        DgsExactOptionalProperty("iOPFCqsummax", "i", "Stored ElmStactrl field iOPFCqsummax", py_name="iOPFCqsummax", optional=True),
        DgsExactOptionalProperty("iOPFCqsummin", "i", "Stored ElmStactrl field iOPFCqsummin", py_name="iOPFCqsummin", optional=True),
        DgsExactOptionalProperty("shntAjdMethod", "i", "Stored ElmStactrl field shntAjdMethod", py_name="shntAjdMethod", optional=True),
        DgsExactOptionalProperty("i_droop", "i", "Stored ElmStactrl field i_droop", py_name="i_droop", optional=True),
        DgsExactOptionalProperty("iopt_tdr", "i", "Stored ElmStactrl field iopt_tdr", py_name="iopt_tdr", optional=True),
        DgsExactOptionalProperty("qu_char", "i", "Stored ElmStactrl field qu_char", py_name="qu_char", optional=True),
        DgsExactOptionalProperty("cosphi_char", "i", "Stored ElmStactrl field cosphi_char", py_name="cosphi_char", optional=True),
        DgsExactOptionalProperty("constr", "i", "Stored ElmStactrl field constr", py_name="constr", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored ElmStactrl field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("dReserve", "r", "Stored ElmStactrl field dReserve", py_name="dReserve", optional=True),
        DgsExactOptionalProperty("selAutoUn", "r", "Stored ElmStactrl field selAutoUn", py_name="selAutoUn", optional=True),
        DgsExactOptionalProperty("qsetp", "r", "Stored ElmStactrl field qsetp", py_name="qsetp", optional=True),
        DgsExactOptionalProperty("tansetp", "r", "Stored ElmStactrl field tansetp", py_name="tansetp", optional=True),
        DgsExactOptionalProperty("pfsetp", "r", "Stored ElmStactrl field pfsetp", py_name="pfsetp", optional=True),
        DgsExactOptionalProperty("qsummax", "r", "Stored ElmStactrl field qsummax", py_name="qsummax", optional=True),
        DgsExactOptionalProperty("qsummin", "r", "Stored ElmStactrl field qsummin", py_name="qsummin", optional=True),
        DgsExactOptionalProperty("Tctrl", "r", "Stored ElmStactrl field Tctrl", py_name="Tctrl", optional=True),
        DgsExactOptionalProperty("Kqshnt", "r", "Stored ElmStactrl field Kqshnt", py_name="Kqshnt", optional=True),
        DgsExactOptionalProperty("TctrlShnt", "r", "Stored ElmStactrl field TctrlShnt", py_name="TctrlShnt", optional=True),
        DgsExactOptionalProperty("Qdroop", "r", "Stored ElmStactrl field Qdroop", py_name="Qdroop", optional=True),
        DgsExactOptionalProperty("Srated", "r", "Stored ElmStactrl field Srated", py_name="Srated", optional=True),
        DgsExactOptionalProperty("Qdroopue", "r", "Stored ElmStactrl field Qdroopue", py_name="Qdroopue", optional=True),
        DgsExactOptionalProperty("Qmin", "r", "Stored ElmStactrl field Qmin", py_name="Qmin", optional=True),
        DgsExactOptionalProperty("Qmax", "r", "Stored ElmStactrl field Qmax", py_name="Qmax", optional=True),
        DgsExactOptionalProperty("udeadbup", "r", "Stored ElmStactrl field udeadbup", py_name="udeadbup", optional=True),
        DgsExactOptionalProperty("udeadblow", "r", "Stored ElmStactrl field udeadblow", py_name="udeadblow", optional=True),
        DgsExactOptionalProperty("pf_under", "r", "Stored ElmStactrl field pf_under", py_name="pf_under", optional=True),
        DgsExactOptionalProperty("pf_over", "r", "Stored ElmStactrl field pf_over", py_name="pf_over", optional=True),
        DgsExactOptionalProperty("p_under", "r", "Stored ElmStactrl field p_under", py_name="p_under", optional=True),
        DgsExactOptionalProperty("p_over", "r", "Stored ElmStactrl field p_over", py_name="p_over", optional=True),
        DgsExactOptionalProperty("u_under", "r", "Stored ElmStactrl field u_under", py_name="u_under", optional=True),
        DgsExactOptionalProperty("u_over", "r", "Stored ElmStactrl field u_over", py_name="u_over", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored ElmStactrl field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored ElmStactrl field appr_modif", py_name="appr_modif", optional=True),
        DgsExactOptionalProperty("desc", "a:2048", "Stored ElmStactrl desc", py_name="desc", optional=True),
        DgsExactOptionalProperty("sOpComment", "a:2048", "Stored ElmStactrl sOpComment", py_name="sOpComment", optional=True),
    ]

    def __init__(self) -> None:
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.outserv: int = 0
        self.i_ctrl: int = -1
        self.imode: int = 3
        self.cpCtrlNode: str = ""
        self.rembar: str = ""
        self.refbar: str = ""
        self.usetp: float = 1.0
        self.uset_mode: int = 0
        self.psym: List[str | None] = list()
        self.pshunts: List[str | None] = list()
        self.chr_name: str | None = None
        self.for_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.sernum: str | None = None
        self.manuf: str | None = None
        self.commissionDate: str | None = None
        self.appr_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.i_phase: int | None = None
        self.consQdisp: int | None = None
        self.i_uest: int | None = None
        self.i_uopt: int | None = None
        self.iTrfCtrl: int | None = None
        self.selBus: int | None = None
        self.iQorient: int | None = None
        self.pf_recap: int | None = None
        self.iOPFCqsummax: int | None = None
        self.iOPFCqsummin: int | None = None
        self.shntAjdMethod: int | None = None
        self.i_droop: int | None = None
        self.iopt_tdr: int | None = None
        self.qu_char: int | None = None
        self.cosphi_char: int | None = None
        self.constr: int | None = None
        self.appr_status: int | None = None
        self.dReserve: float | None = None
        self.selAutoUn: float | None = None
        self.qsetp: float | None = None
        self.tansetp: float | None = None
        self.pfsetp: float | None = None
        self.qsummax: float | None = None
        self.qsummin: float | None = None
        self.Tctrl: float | None = None
        self.Kqshnt: float | None = None
        self.TctrlShnt: float | None = None
        self.Qdroop: float | None = None
        self.Srated: float | None = None
        self.Qdroopue: float | None = None
        self.Qmin: float | None = None
        self.Qmax: float | None = None
        self.udeadbup: float | None = None
        self.udeadblow: float | None = None
        self.pf_under: float | None = None
        self.pf_over: float | None = None
        self.p_under: float | None = None
        self.p_over: float | None = None
        self.u_under: float | None = None
        self.u_over: float | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None
        self.desc: str | None = None
        self.sOpComment: str | None = None
        self.pfd_vectors: dict[str, list[float]] = dict()
        self.vqq: list[float] = list()

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> "ElmStactrl":
        """Read the controller and the reactive power sources it acts on.

        :param line: Raw DGS line.
        :param header_map: Column index by header name.
        :return: Parsed station controller.
        """
        obj: ElmStactrl = super().parse_line(line, header_map)
        parts: List[str] = split_dgs_line(line)
        obj.psym = parse_dgs_reference_vector(parts, header_map, "psym")
        obj.pshunts = parse_dgs_reference_vector(parts, header_map, "pshunts")
        if "vqq:SIZEROW" in header_map:
            obj.vqq = parse_dgs_bounded_float_vector(parts, header_map, "vqq", len(header_map))
            obj.pfd_vectors["vqq"] = obj.vqq
        else:
            pass
        return obj
