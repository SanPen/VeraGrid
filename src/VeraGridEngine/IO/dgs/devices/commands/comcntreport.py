# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ComCntreport(DGSElement):
    """PowerFactory ComCntreport command settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'iSchemeStatus', 'iopt_mde', 'iopt_ml', 'iopt_lv', 'iopt_vr', 'phiuSteps', 'asynch', 'iopt_mmu', 'iopt_mml', 'iopt_vvu', 'iopt_vvl', 'iopt_vcl', 'iopt_vcv', 'iopt_gen', 'iopt_qb', 'iopt_nc', 'summVar', 'summVarPerCnt', 'iopt_acdc', 'iopt_stsummary', 'iBranchMax', 'iSurcont', 'order', 'iopt_maxl', 'iopt_vmax', 'iopt_vmin', 'iopt_range', 'phiuStepLim', 'iopt_meff', 'iopt_meffqb', 'asynchLim', 'critAsynch', 'gnrl_modif', 'studyTime', 'root_id', 'set', 'p_rescnt', "raw_pfd_payload")
    element_type = "ComCntreport"
    pfd_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('addoptions', 200), ('iSchemeStatus', 101), ('iopt_mde', 101), ('iopt_ml', 101), ('iopt_lv', 101), ('iopt_vr', 101), ('phiuSteps', 101), ('asynch', 101), ('iopt_mmu', 101), ('iopt_mml', 101), ('iopt_vvu', 101), ('iopt_vvl', 101), ('iopt_vcl', 101), ('iopt_vcv', 101), ('iopt_gen', 101), ('iopt_qb', 101), ('iopt_nc', 101), ('summVar', 101), ('summVarPerCnt', 101), ('iopt_acdc', 101), ('iopt_stsummary', 101), ('iBranchMax', 101), ('iSurcont', 101), ('order', 102), ('iopt_maxl', 103), ('iopt_vmax', 103), ('iopt_vmin', 103), ('iopt_range', 103), ('phiuStepLim', 103), ('iopt_meff', 103), ('iopt_meffqb', 103), ('asynchLim', 103), ('critAsynch', 103), ('gnrl_modif', 104), ('studyTime', 104), ('dataExtBlob', 303), ('root_id', 400), ('fold_id', 400), ('set', 400), ('p_rescnt', 400), ('charact', 500)]
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("addoptions", "a:512", "addoptions", py_name="addoptions"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("iopt_mde", "i", "iopt_mde", py_name="iopt_mde"),
        DgsProperty("iopt_ml", "i", "iopt_ml", py_name="iopt_ml"),
        DgsProperty("iopt_lv", "i", "iopt_lv", py_name="iopt_lv"),
        DgsProperty("iopt_vr", "i", "iopt_vr", py_name="iopt_vr"),
        DgsProperty("phiuSteps", "i", "phiuSteps", py_name="phiuSteps"),
        DgsProperty("asynch", "i", "asynch", py_name="asynch"),
        DgsProperty("iopt_mmu", "i", "iopt_mmu", py_name="iopt_mmu"),
        DgsProperty("iopt_mml", "i", "iopt_mml", py_name="iopt_mml"),
        DgsProperty("iopt_vvu", "i", "iopt_vvu", py_name="iopt_vvu"),
        DgsProperty("iopt_vvl", "i", "iopt_vvl", py_name="iopt_vvl"),
        DgsProperty("iopt_vcl", "i", "iopt_vcl", py_name="iopt_vcl"),
        DgsProperty("iopt_vcv", "i", "iopt_vcv", py_name="iopt_vcv"),
        DgsProperty("iopt_gen", "i", "iopt_gen", py_name="iopt_gen"),
        DgsProperty("iopt_qb", "i", "iopt_qb", py_name="iopt_qb"),
        DgsProperty("iopt_nc", "i", "iopt_nc", py_name="iopt_nc"),
        DgsProperty("summVar", "i", "summVar", py_name="summVar"),
        DgsProperty("summVarPerCnt", "i", "summVarPerCnt", py_name="summVarPerCnt"),
        DgsProperty("iopt_acdc", "i", "iopt_acdc", py_name="iopt_acdc"),
        DgsProperty("iopt_stsummary", "i", "iopt_stsummary", py_name="iopt_stsummary"),
        DgsProperty("iBranchMax", "i", "iBranchMax", py_name="iBranchMax"),
        DgsProperty("iSurcont", "i", "iSurcont", py_name="iSurcont"),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("iopt_maxl", "r", "iopt_maxl", py_name="iopt_maxl"),
        DgsProperty("iopt_vmax", "r", "iopt_vmax", py_name="iopt_vmax"),
        DgsProperty("iopt_vmin", "r", "iopt_vmin", py_name="iopt_vmin"),
        DgsProperty("iopt_range", "r", "iopt_range", py_name="iopt_range"),
        DgsProperty("phiuStepLim", "r", "phiuStepLim", py_name="phiuStepLim"),
        DgsProperty("iopt_meff", "r", "iopt_meff", py_name="iopt_meff"),
        DgsProperty("iopt_meffqb", "r", "iopt_meffqb", py_name="iopt_meffqb"),
        DgsProperty("asynchLim", "r", "asynchLim", py_name="asynchLim"),
        DgsProperty("critAsynch", "r", "critAsynch", py_name="critAsynch"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("studyTime", "i", "studyTime", py_name="studyTime"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("set", "p", "set", py_name="set"),
        DgsProperty("p_rescnt", "p", "p_rescnt", py_name="p_rescnt"),
    ]

    def __init__(self) -> None:
        """Initialize source command settings.

        :return: None.
        """
        self.ID: str = ""
        self.fold_id: str | None = None
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.addoptions: str = ""
        self.iSchemeStatus: int = 0
        self.iopt_mde: int = 0
        self.iopt_ml: int = 0
        self.iopt_lv: int = 0
        self.iopt_vr: int = 0
        self.phiuSteps: int = 0
        self.asynch: int = 0
        self.iopt_mmu: int = 0
        self.iopt_mml: int = 0
        self.iopt_vvu: int = 0
        self.iopt_vvl: int = 0
        self.iopt_vcl: int = 0
        self.iopt_vcv: int = 0
        self.iopt_gen: int = 0
        self.iopt_qb: int = 0
        self.iopt_nc: int = 0
        self.summVar: int = 0
        self.summVarPerCnt: int = 0
        self.iopt_acdc: int = 0
        self.iopt_stsummary: int = 0
        self.iBranchMax: int = 0
        self.iSurcont: int = 0
        self.order: float = 0.0
        self.iopt_maxl: float = 0.0
        self.iopt_vmax: float = 0.0
        self.iopt_vmin: float = 0.0
        self.iopt_range: float = 0.0
        self.phiuStepLim: float = 0.0
        self.iopt_meff: float = 0.0
        self.iopt_meffqb: float = 0.0
        self.asynchLim: float = 0.0
        self.critAsynch: float = 0.0
        self.gnrl_modif: int = 0
        self.studyTime: int = 0
        self.root_id: str | None = None
        self.set: str | None = None
        self.p_rescnt: str | None = None
        self.raw_pfd_payload: bytes | None = None
