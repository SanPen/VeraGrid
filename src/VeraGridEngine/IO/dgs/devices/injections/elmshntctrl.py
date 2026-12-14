# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_reference_vector, split_dgs_line



class ElmShntctrl(DGSElement):
    """PowerFactory shunt controller."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'imldc', 'sernum', 'manuf', 'commissionDate', 'appr_modby', 'iSchemeStatus', 'outserv', 'ilcph', 'iQorient', 'shntAjdMethod', 'iIntTapCtrl', 'iSwtLogic', 'uset_mode', 'constr', 'appr_status', 'usetp_mx', 'usetp_mn', 'qsetp_mx', 'qsetp_mn', 'Tctrl', 'Kctrl', 'gnrl_modif', 'appr_modif', 'sOpComment', 'desc', 'root_id', 'rembar', 'p_cub', 'doc_id', 'pOwner', 'pOperator', "pcap", "raw_pfd_payload")
    element_type = "ElmShntctrl"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("imldc", "a:2", "imldc", py_name="imldc"),
        DgsProperty("sernum", "a:40", "sernum", py_name="sernum"),
        DgsProperty("manuf", "a:40", "manuf", py_name="manuf"),
        DgsProperty("commissionDate", "a:21", "commissionDate", py_name="commissionDate"),
        DgsProperty("appr_modby", "a:80", "appr_modby", py_name="appr_modby"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("outserv", "i", "outserv", py_name="outserv"),
        DgsProperty("ilcph", "i", "ilcph", py_name="ilcph"),
        DgsProperty("iQorient", "i", "iQorient", py_name="iQorient"),
        DgsProperty("shntAjdMethod", "i", "shntAjdMethod", py_name="shntAjdMethod"),
        DgsProperty("iIntTapCtrl", "i", "iIntTapCtrl", py_name="iIntTapCtrl"),
        DgsProperty("iSwtLogic", "i", "iSwtLogic", py_name="iSwtLogic"),
        DgsProperty("uset_mode", "i", "uset_mode", py_name="uset_mode"),
        DgsProperty("constr", "i", "constr", py_name="constr"),
        DgsProperty("appr_status", "i", "appr_status", py_name="appr_status"),
        DgsProperty("usetp_mx", "r", "usetp_mx", py_name="usetp_mx"),
        DgsProperty("usetp_mn", "r", "usetp_mn", py_name="usetp_mn"),
        DgsProperty("qsetp_mx", "r", "qsetp_mx", py_name="qsetp_mx"),
        DgsProperty("qsetp_mn", "r", "qsetp_mn", py_name="qsetp_mn"),
        DgsProperty("Tctrl", "r", "Tctrl", py_name="Tctrl"),
        DgsProperty("Kctrl", "r", "Kctrl", py_name="Kctrl"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("appr_modif", "i", "appr_modif", py_name="appr_modif"),
        DgsProperty("sOpComment", "a:2048", "sOpComment", py_name="sOpComment"),
        DgsProperty("desc", "a:2048", "desc", py_name="desc"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("rembar", "p", "rembar", py_name="rembar"),
        DgsProperty("p_cub", "p", "p_cub", py_name="p_cub"),
        DgsProperty("doc_id", "p", "doc_id", py_name="doc_id"),
        DgsProperty("pOwner", "p", "pOwner", py_name="pOwner"),
        DgsProperty("pOperator", "p", "pOperator", py_name="pOperator"),
    ]

    def __init__(self) -> None:
        """Initialize shunt controller settings.

        :return: None.
        """
        self.ID: str = ""
        self.fold_id: str | None = None
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.imldc: str = ""
        self.sernum: str = ""
        self.manuf: str = ""
        self.commissionDate: str = ""
        self.appr_modby: str = ""
        self.iSchemeStatus: int = 0
        self.outserv: int = 0
        self.ilcph: int = 0
        self.iQorient: int = 0
        self.shntAjdMethod: int = 0
        self.iIntTapCtrl: int = 0
        self.iSwtLogic: int = 0
        self.uset_mode: int = 0
        self.constr: int = 0
        self.appr_status: int = 0
        self.usetp_mx: float = 0.0
        self.usetp_mn: float = 0.0
        self.qsetp_mx: float = 0.0
        self.qsetp_mn: float = 0.0
        self.Tctrl: float = 0.0
        self.Kctrl: float = 0.0
        self.gnrl_modif: int = 0
        self.appr_modif: int = 0
        self.sOpComment: str = ""
        self.desc: str = ""
        self.root_id: str | None = None
        self.rembar: str | None = None
        self.p_cub: str | None = None
        self.doc_id: str | None = None
        self.pOwner: str | None = None
        self.pOperator: str | None = None
        self.pcap: List[str | None] = list()
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> ElmShntctrl:
        """Read ordered controlled shunt references.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed shunt controller.
        """
        parts: List[str] = split_dgs_line(line)
        obj: ElmShntctrl = super().parse_line(line, header_map)
        obj.pcap = parse_dgs_reference_vector(parts, header_map, "pcap")
        raw_comment: str | None = dgs_get(parts, header_map, "sOpComment")
        raw_desc: str | None = dgs_get(parts, header_map, "desc")
        if raw_comment is not None and raw_comment != "*":
            obj.sOpComment = raw_comment
        else:
            pass
        if raw_desc is not None and raw_desc != "*":
            obj.desc = raw_desc
        else:
            pass
        return obj
