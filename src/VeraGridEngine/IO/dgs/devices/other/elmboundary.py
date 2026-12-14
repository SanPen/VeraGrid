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



class ElmBoundary(DGSElement):
    """PowerFactory network boundary."""

    __slots__ = ("ID", "loc_name", "fold_id", "for_name", "chr_name", "outserv", "icolor", "iSwitchStates", "iNeutral", "iInterChg",
        "dat_src",
        "gnrl_modby",
        "sernum",
        "manuf",
        "commissionDate",
        "appr_modby",
        "iSchemeStatus",
        "iSimTemp",
        "iOPFCpsummax",
        "iOPFCpsummin",
        "isSoftPConstr",
        "iOPFCqsummax",
        "iOPFCqsummin",
        "isSoftQConstr",
        "isPlimsRel",
        "isQlimsRel",
        "isLimPmax",
        "isLimPmin",
        "isLimQmax",
        "isLimQmin",
        "isLimIncreaseP",
        "isLimDecreaseP",
        "isLimIncreaseQ",
        "isLimDecreaseQ",
        "isSoftPConstrUC",
        "isSoftQConstrUC",
        "allowOutDistFacFiltP",
        "allowMarginFiltP",
        "allowCntConstrFiltP",
        "allowOutDistFacFiltQ",
        "allowMarginFiltQ",
        "allowCntConstrFiltQ",
        "isSepCntConstrTypeP",
        "cntConstrTypeP",
        "isSepCntConstrTypeQ",
        "cntConstrTypeQ",
        "isAllowCurativeCtrlP",
        "isAllowCurativeCtrlQ",
        "isMaxLoadSoftNlinP",
        "isMaxLoadSoftNlinQ",
        "constr",
        "appr_status",
        "InterPset",
        "psummax",
        "psummin",
        "qsummax",
        "qsummin",
        "scalingFacSoftConstrOpfP",
        "scalingFacSoftConstrOpfQ",
        "PlimIncrease",
        "PlimDecrease",
        "QlimIncrease",
        "QlimDecrease",
        "scalingFacSoftConstrCostP",
        "scalingFacSoftConstrCostQ",
        "gnrl_modif",
        "appr_modif",
        "desc",
        "root_id",
        "doc_id",
        "pOwner",
        "pOperator",
        "iorient",
        "cubicles",
    )
    element_type = "ElmBoundary"
    properties_list = [
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "Name", py_name="loc_name"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("for_name", "a:100", "Foreign name", py_name="for_name"),
        DgsProperty("chr_name", "a:40", "Description", py_name="chr_name"),
        DgsProperty("outserv", "i", "Out of service", py_name="outserv"),
        DgsProperty("icolor", "i", "Colour", py_name="icolor"),
        DgsProperty("iSwitchStates", "i", "Switch states option", py_name="iSwitchStates"),
        DgsProperty("iNeutral", "i", "Neutral option", py_name="iNeutral"),
        DgsProperty("iInterChg", "i", "Interchange option", py_name="iInterChg"),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored ElmBoundary field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored ElmBoundary field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("sernum", "a:40", "Stored ElmBoundary field sernum", py_name="sernum", optional=True),
        DgsExactOptionalProperty("manuf", "a:40", "Stored ElmBoundary field manuf", py_name="manuf", optional=True),
        DgsExactOptionalProperty("commissionDate", "a:21", "Stored ElmBoundary field commissionDate", py_name="commissionDate", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored ElmBoundary field appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored ElmBoundary field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("iSimTemp", "i", "Stored ElmBoundary field iSimTemp", py_name="iSimTemp", optional=True),
        DgsExactOptionalProperty("iOPFCpsummax", "i", "Stored ElmBoundary field iOPFCpsummax", py_name="iOPFCpsummax", optional=True),
        DgsExactOptionalProperty("iOPFCpsummin", "i", "Stored ElmBoundary field iOPFCpsummin", py_name="iOPFCpsummin", optional=True),
        DgsExactOptionalProperty("isSoftPConstr", "i", "Stored ElmBoundary field isSoftPConstr", py_name="isSoftPConstr", optional=True),
        DgsExactOptionalProperty("iOPFCqsummax", "i", "Stored ElmBoundary field iOPFCqsummax", py_name="iOPFCqsummax", optional=True),
        DgsExactOptionalProperty("iOPFCqsummin", "i", "Stored ElmBoundary field iOPFCqsummin", py_name="iOPFCqsummin", optional=True),
        DgsExactOptionalProperty("isSoftQConstr", "i", "Stored ElmBoundary field isSoftQConstr", py_name="isSoftQConstr", optional=True),
        DgsExactOptionalProperty("isPlimsRel", "i", "Stored ElmBoundary field isPlimsRel", py_name="isPlimsRel", optional=True),
        DgsExactOptionalProperty("isQlimsRel", "i", "Stored ElmBoundary field isQlimsRel", py_name="isQlimsRel", optional=True),
        DgsExactOptionalProperty("isLimPmax", "i", "Stored ElmBoundary field isLimPmax", py_name="isLimPmax", optional=True),
        DgsExactOptionalProperty("isLimPmin", "i", "Stored ElmBoundary field isLimPmin", py_name="isLimPmin", optional=True),
        DgsExactOptionalProperty("isLimQmax", "i", "Stored ElmBoundary field isLimQmax", py_name="isLimQmax", optional=True),
        DgsExactOptionalProperty("isLimQmin", "i", "Stored ElmBoundary field isLimQmin", py_name="isLimQmin", optional=True),
        DgsExactOptionalProperty("isLimIncreaseP", "i", "Stored ElmBoundary field isLimIncreaseP", py_name="isLimIncreaseP", optional=True),
        DgsExactOptionalProperty("isLimDecreaseP", "i", "Stored ElmBoundary field isLimDecreaseP", py_name="isLimDecreaseP", optional=True),
        DgsExactOptionalProperty("isLimIncreaseQ", "i", "Stored ElmBoundary field isLimIncreaseQ", py_name="isLimIncreaseQ", optional=True),
        DgsExactOptionalProperty("isLimDecreaseQ", "i", "Stored ElmBoundary field isLimDecreaseQ", py_name="isLimDecreaseQ", optional=True),
        DgsExactOptionalProperty("isSoftPConstrUC", "i", "Stored ElmBoundary field isSoftPConstrUC", py_name="isSoftPConstrUC", optional=True),
        DgsExactOptionalProperty("isSoftQConstrUC", "i", "Stored ElmBoundary field isSoftQConstrUC", py_name="isSoftQConstrUC", optional=True),
        DgsExactOptionalProperty("allowOutDistFacFiltP", "i", "Stored ElmBoundary field allowOutDistFacFiltP", py_name="allowOutDistFacFiltP", optional=True),
        DgsExactOptionalProperty("allowMarginFiltP", "i", "Stored ElmBoundary field allowMarginFiltP", py_name="allowMarginFiltP", optional=True),
        DgsExactOptionalProperty("allowCntConstrFiltP", "i", "Stored ElmBoundary field allowCntConstrFiltP", py_name="allowCntConstrFiltP", optional=True),
        DgsExactOptionalProperty("allowOutDistFacFiltQ", "i", "Stored ElmBoundary field allowOutDistFacFiltQ", py_name="allowOutDistFacFiltQ", optional=True),
        DgsExactOptionalProperty("allowMarginFiltQ", "i", "Stored ElmBoundary field allowMarginFiltQ", py_name="allowMarginFiltQ", optional=True),
        DgsExactOptionalProperty("allowCntConstrFiltQ", "i", "Stored ElmBoundary field allowCntConstrFiltQ", py_name="allowCntConstrFiltQ", optional=True),
        DgsExactOptionalProperty("isSepCntConstrTypeP", "i", "Stored ElmBoundary field isSepCntConstrTypeP", py_name="isSepCntConstrTypeP", optional=True),
        DgsExactOptionalProperty("cntConstrTypeP", "i", "Stored ElmBoundary field cntConstrTypeP", py_name="cntConstrTypeP", optional=True),
        DgsExactOptionalProperty("isSepCntConstrTypeQ", "i", "Stored ElmBoundary field isSepCntConstrTypeQ", py_name="isSepCntConstrTypeQ", optional=True),
        DgsExactOptionalProperty("cntConstrTypeQ", "i", "Stored ElmBoundary field cntConstrTypeQ", py_name="cntConstrTypeQ", optional=True),
        DgsExactOptionalProperty("isAllowCurativeCtrlP", "i", "Stored ElmBoundary field isAllowCurativeCtrlP", py_name="isAllowCurativeCtrlP", optional=True),
        DgsExactOptionalProperty("isAllowCurativeCtrlQ", "i", "Stored ElmBoundary field isAllowCurativeCtrlQ", py_name="isAllowCurativeCtrlQ", optional=True),
        DgsExactOptionalProperty("isMaxLoadSoftNlinP", "i", "Stored ElmBoundary field isMaxLoadSoftNlinP", py_name="isMaxLoadSoftNlinP", optional=True),
        DgsExactOptionalProperty("isMaxLoadSoftNlinQ", "i", "Stored ElmBoundary field isMaxLoadSoftNlinQ", py_name="isMaxLoadSoftNlinQ", optional=True),
        DgsExactOptionalProperty("constr", "i", "Stored ElmBoundary field constr", py_name="constr", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored ElmBoundary field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("InterPset", "r", "Stored ElmBoundary field InterPset", py_name="InterPset", optional=True),
        DgsExactOptionalProperty("psummax", "r", "Stored ElmBoundary field psummax", py_name="psummax", optional=True),
        DgsExactOptionalProperty("psummin", "r", "Stored ElmBoundary field psummin", py_name="psummin", optional=True),
        DgsExactOptionalProperty("qsummax", "r", "Stored ElmBoundary field qsummax", py_name="qsummax", optional=True),
        DgsExactOptionalProperty("qsummin", "r", "Stored ElmBoundary field qsummin", py_name="qsummin", optional=True),
        DgsExactOptionalProperty("scalingFacSoftConstrOpfP", "r", "Stored ElmBoundary field scalingFacSoftConstrOpfP", py_name="scalingFacSoftConstrOpfP", optional=True),
        DgsExactOptionalProperty("scalingFacSoftConstrOpfQ", "r", "Stored ElmBoundary field scalingFacSoftConstrOpfQ", py_name="scalingFacSoftConstrOpfQ", optional=True),
        DgsExactOptionalProperty("PlimIncrease", "r", "Stored ElmBoundary field PlimIncrease", py_name="PlimIncrease", optional=True),
        DgsExactOptionalProperty("PlimDecrease", "r", "Stored ElmBoundary field PlimDecrease", py_name="PlimDecrease", optional=True),
        DgsExactOptionalProperty("QlimIncrease", "r", "Stored ElmBoundary field QlimIncrease", py_name="QlimIncrease", optional=True),
        DgsExactOptionalProperty("QlimDecrease", "r", "Stored ElmBoundary field QlimDecrease", py_name="QlimDecrease", optional=True),
        DgsExactOptionalProperty("scalingFacSoftConstrCostP", "r", "Stored ElmBoundary field scalingFacSoftConstrCostP", py_name="scalingFacSoftConstrCostP", optional=True),
        DgsExactOptionalProperty("scalingFacSoftConstrCostQ", "r", "Stored ElmBoundary field scalingFacSoftConstrCostQ", py_name="scalingFacSoftConstrCostQ", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored ElmBoundary field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored ElmBoundary field appr_modif", py_name="appr_modif", optional=True),
        DgsExactOptionalProperty("desc", "a:2048", "Stored ElmBoundary desc", py_name="desc", optional=True),
        DgsProperty("root_id", "p", "Stored ElmBoundary reference root_id", py_name="root_id", optional=True),
        DgsProperty("doc_id", "p", "Stored ElmBoundary reference doc_id", py_name="doc_id", optional=True),
        DgsProperty("pOwner", "p", "Stored ElmBoundary reference pOwner", py_name="pOwner", optional=True),
        DgsProperty("pOperator", "p", "Stored ElmBoundary reference pOperator", py_name="pOperator", optional=True),
    ]

    def __init__(self) -> None:
        """Initialize boundary fields.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.for_name: str = ""
        self.chr_name: str = ""
        self.outserv: int = 0
        self.icolor: int = 0
        self.iSwitchStates: int = 0
        self.iNeutral: int = 0
        self.iInterChg: int = 0
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.sernum: str | None = None
        self.manuf: str | None = None
        self.commissionDate: str | None = None
        self.appr_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.iSimTemp: int | None = None
        self.iOPFCpsummax: int | None = None
        self.iOPFCpsummin: int | None = None
        self.isSoftPConstr: int | None = None
        self.iOPFCqsummax: int | None = None
        self.iOPFCqsummin: int | None = None
        self.isSoftQConstr: int | None = None
        self.isPlimsRel: int | None = None
        self.isQlimsRel: int | None = None
        self.isLimPmax: int | None = None
        self.isLimPmin: int | None = None
        self.isLimQmax: int | None = None
        self.isLimQmin: int | None = None
        self.isLimIncreaseP: int | None = None
        self.isLimDecreaseP: int | None = None
        self.isLimIncreaseQ: int | None = None
        self.isLimDecreaseQ: int | None = None
        self.isSoftPConstrUC: int | None = None
        self.isSoftQConstrUC: int | None = None
        self.allowOutDistFacFiltP: int | None = None
        self.allowMarginFiltP: int | None = None
        self.allowCntConstrFiltP: int | None = None
        self.allowOutDistFacFiltQ: int | None = None
        self.allowMarginFiltQ: int | None = None
        self.allowCntConstrFiltQ: int | None = None
        self.isSepCntConstrTypeP: int | None = None
        self.cntConstrTypeP: int | None = None
        self.isSepCntConstrTypeQ: int | None = None
        self.cntConstrTypeQ: int | None = None
        self.isAllowCurativeCtrlP: int | None = None
        self.isAllowCurativeCtrlQ: int | None = None
        self.isMaxLoadSoftNlinP: int | None = None
        self.isMaxLoadSoftNlinQ: int | None = None
        self.constr: int | None = None
        self.appr_status: int | None = None
        self.InterPset: float | None = None
        self.psummax: float | None = None
        self.psummin: float | None = None
        self.qsummax: float | None = None
        self.qsummin: float | None = None
        self.scalingFacSoftConstrOpfP: float | None = None
        self.scalingFacSoftConstrOpfQ: float | None = None
        self.PlimIncrease: float | None = None
        self.PlimDecrease: float | None = None
        self.QlimIncrease: float | None = None
        self.QlimDecrease: float | None = None
        self.scalingFacSoftConstrCostP: float | None = None
        self.scalingFacSoftConstrCostQ: float | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None
        self.desc: str | None = None
        self.root_id: str | None = None
        self.doc_id: str | None = None
        self.pOwner: str | None = None
        self.pOperator: str | None = None
        self.iorient: list[float | None] = list()
        self.cubicles: list[str | None] = list()

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> "ElmBoundary":
        """Read boundary orientation and cubicle vectors.

        :param line: Raw DGS row.
        :param header_map: DGS field-to-column mapping.
        :return: Parsed boundary.
        """
        obj: ElmBoundary = super().parse_line(line, header_map)
        parts: List[str] = split_dgs_line(line)
        obj.iorient = parse_dgs_bounded_float_vector(parts, header_map, "iorient", len(header_map))
        obj.cubicles = parse_dgs_reference_vector(parts, header_map, "cubicles")
        return obj
