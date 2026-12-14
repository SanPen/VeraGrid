# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_reference_vector, split_dgs_line



class ComSh(DGSElement):
    """PowerFactory graphics result display command."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'filter', 'annex', 'relSigs', 'eigs', 'iSchemeStatus', 'iopt_cmd', 'iopt_all', 'iopt_sub', 'iopt_vpr', 'iopt_vfl', 'iopt_vai', 'iopt_tr2', 'iopt_tr3', 'iopt_lne', 'iopt_scp', 'iopt_sin', 'iopt_shc', 'iopt_out', 'iopt_full', 'iopt_mod', 'iopt_inc', 'iopt_dep', 'st_shc', 'iopt_sel', 'iopt_selvars', 'ibrbus', 'fr_ctrl', 'idef', 'iopt_lst', 'iopt_eig', 'fil_no', 'fil_val', 'fil_sel', 'iopt_rby', 'iopt_hmc', 'iopt_crl', 'iopt_loc', 'iopt_ans', 'iopt_fee', 'comcab_HdE', 'iopt_vzi', 'iopt_edet', 'iVarFilt', 'iBranchMax', 'iSurcont', 'iopt_ret', 'iopt_MaxOpf', 'iOptVsNonOpt', 'iRepType', 'iShowOptTap', 'iShowDrop', 'iShowRise', 'iShowDropTrf', 'iShowRiseTrf', 'iShowSetVoltPlan', 'iShowSetOrcs', 'iRepBbwise', 'iMaxRepBbOrder', 'order', 'sigma', 'Tp', 'min_part', 'iopt_maxl', 'gnrl_modif', 'shw_elm', 'shw_mod', 'pSelSig', 'root_id', 'set', 'pSelObj', 'pSelVars', 'p_resEig', 'p_rescnt', 'p_rescab', 'p_resptdf', 'p_resOpf', 'p_resOpfNon', 'p_resFlkr', 'p_resOrcs', "pSelGen", "raw_pfd_payload")
    element_type = "ComSh"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("addoptions", "a:512", "addoptions", py_name="addoptions"),
        DgsProperty("filter", "a:70", "filter", py_name="filter"),
        DgsProperty("annex", "a:20", "annex", py_name="annex"),
        DgsProperty("relSigs", "a:82", "relSigs", py_name="relSigs"),
        DgsProperty("eigs", "a:20", "eigs", py_name="eigs"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("iopt_cmd", "i", "iopt_cmd", py_name="iopt_cmd"),
        DgsProperty("iopt_all", "i", "iopt_all", py_name="iopt_all"),
        DgsProperty("iopt_sub", "i", "iopt_sub", py_name="iopt_sub"),
        DgsProperty("iopt_vpr", "i", "iopt_vpr", py_name="iopt_vpr"),
        DgsProperty("iopt_vfl", "i", "iopt_vfl", py_name="iopt_vfl"),
        DgsProperty("iopt_vai", "i", "iopt_vai", py_name="iopt_vai"),
        DgsProperty("iopt_tr2", "i", "iopt_tr2", py_name="iopt_tr2"),
        DgsProperty("iopt_tr3", "i", "iopt_tr3", py_name="iopt_tr3"),
        DgsProperty("iopt_lne", "i", "iopt_lne", py_name="iopt_lne"),
        DgsProperty("iopt_scp", "i", "iopt_scp", py_name="iopt_scp"),
        DgsProperty("iopt_sin", "i", "iopt_sin", py_name="iopt_sin"),
        DgsProperty("iopt_shc", "i", "iopt_shc", py_name="iopt_shc"),
        DgsProperty("iopt_out", "i", "iopt_out", py_name="iopt_out"),
        DgsProperty("iopt_full", "i", "iopt_full", py_name="iopt_full"),
        DgsProperty("iopt_mod", "i", "iopt_mod", py_name="iopt_mod"),
        DgsProperty("iopt_inc", "i", "iopt_inc", py_name="iopt_inc"),
        DgsProperty("iopt_dep", "i", "iopt_dep", py_name="iopt_dep"),
        DgsProperty("st_shc", "i", "st_shc", py_name="st_shc"),
        DgsProperty("iopt_sel", "i", "iopt_sel", py_name="iopt_sel"),
        DgsProperty("iopt_selvars", "i", "iopt_selvars", py_name="iopt_selvars"),
        DgsProperty("ibrbus", "i", "ibrbus", py_name="ibrbus"),
        DgsProperty("fr_ctrl", "i", "fr_ctrl", py_name="fr_ctrl"),
        DgsProperty("idef", "i", "idef", py_name="idef"),
        DgsProperty("iopt_lst", "i", "iopt_lst", py_name="iopt_lst"),
        DgsProperty("iopt_eig", "i", "iopt_eig", py_name="iopt_eig"),
        DgsProperty("fil_no", "i", "fil_no", py_name="fil_no"),
        DgsProperty("fil_val", "i", "fil_val", py_name="fil_val"),
        DgsProperty("fil_sel", "i", "fil_sel", py_name="fil_sel"),
        DgsProperty("iopt_rby", "i", "iopt_rby", py_name="iopt_rby"),
        DgsProperty("iopt_hmc", "i", "iopt_hmc", py_name="iopt_hmc"),
        DgsProperty("iopt_crl", "i", "iopt_crl", py_name="iopt_crl"),
        DgsProperty("iopt_loc", "i", "iopt_loc", py_name="iopt_loc"),
        DgsProperty("iopt_ans", "i", "iopt_ans", py_name="iopt_ans"),
        DgsProperty("iopt_fee", "i", "iopt_fee", py_name="iopt_fee"),
        DgsProperty("comcab_HdE", "i", "comcab_HdE", py_name="comcab_HdE"),
        DgsProperty("iopt_vzi", "i", "iopt_vzi", py_name="iopt_vzi"),
        DgsProperty("iopt_edet", "i", "iopt_edet", py_name="iopt_edet"),
        DgsProperty("iVarFilt", "i", "iVarFilt", py_name="iVarFilt"),
        DgsProperty("iBranchMax", "i", "iBranchMax", py_name="iBranchMax"),
        DgsProperty("iSurcont", "i", "iSurcont", py_name="iSurcont"),
        DgsProperty("iopt_ret", "i", "iopt_ret", py_name="iopt_ret"),
        DgsProperty("iopt_MaxOpf", "i", "iopt_MaxOpf", py_name="iopt_MaxOpf"),
        DgsProperty("iOptVsNonOpt", "i", "iOptVsNonOpt", py_name="iOptVsNonOpt"),
        DgsProperty("iRepType", "i", "iRepType", py_name="iRepType"),
        DgsProperty("iShowOptTap", "i", "iShowOptTap", py_name="iShowOptTap"),
        DgsProperty("iShowDrop", "i", "iShowDrop", py_name="iShowDrop"),
        DgsProperty("iShowRise", "i", "iShowRise", py_name="iShowRise"),
        DgsProperty("iShowDropTrf", "i", "iShowDropTrf", py_name="iShowDropTrf"),
        DgsProperty("iShowRiseTrf", "i", "iShowRiseTrf", py_name="iShowRiseTrf"),
        DgsProperty("iShowSetVoltPlan", "i", "iShowSetVoltPlan", py_name="iShowSetVoltPlan"),
        DgsProperty("iShowSetOrcs", "i", "iShowSetOrcs", py_name="iShowSetOrcs"),
        DgsProperty("iRepBbwise", "i", "iRepBbwise", py_name="iRepBbwise"),
        DgsProperty("iMaxRepBbOrder", "i", "iMaxRepBbOrder", py_name="iMaxRepBbOrder"),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("sigma", "r", "sigma", py_name="sigma"),
        DgsProperty("Tp", "r", "Tp", py_name="Tp"),
        DgsProperty("min_part", "r", "min_part", py_name="min_part"),
        DgsProperty("iopt_maxl", "r", "iopt_maxl", py_name="iopt_maxl"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("shw_elm", "a:2048", "shw_elm", py_name="shw_elm"),
        DgsProperty("shw_mod", "a:2048", "shw_mod", py_name="shw_mod"),
        DgsProperty("pSelSig", "a:2048", "pSelSig", py_name="pSelSig"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("set", "p", "set", py_name="set"),
        DgsProperty("pSelObj", "p", "pSelObj", py_name="pSelObj"),
        DgsProperty("pSelVars", "p", "pSelVars", py_name="pSelVars"),
        DgsProperty("p_resEig", "p", "p_resEig", py_name="p_resEig"),
        DgsProperty("p_rescnt", "p", "p_rescnt", py_name="p_rescnt"),
        DgsProperty("p_rescab", "p", "p_rescab", py_name="p_rescab"),
        DgsProperty("p_resptdf", "p", "p_resptdf", py_name="p_resptdf"),
        DgsProperty("p_resOpf", "p", "p_resOpf", py_name="p_resOpf"),
        DgsProperty("p_resOpfNon", "p", "p_resOpfNon", py_name="p_resOpfNon"),
        DgsProperty("p_resFlkr", "p", "p_resFlkr", py_name="p_resFlkr"),
        DgsProperty("p_resOrcs", "p", "p_resOrcs", py_name="p_resOrcs"),
    ]

    def __init__(self) -> None:
        """Initialize graphics result display settings.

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
        self.filter: str = ""
        self.annex: str = ""
        self.relSigs: str = ""
        self.eigs: str = ""
        self.iSchemeStatus: int = 0
        self.iopt_cmd: int = 0
        self.iopt_all: int = 0
        self.iopt_sub: int = 0
        self.iopt_vpr: int = 0
        self.iopt_vfl: int = 0
        self.iopt_vai: int = 0
        self.iopt_tr2: int = 0
        self.iopt_tr3: int = 0
        self.iopt_lne: int = 0
        self.iopt_scp: int = 0
        self.iopt_sin: int = 0
        self.iopt_shc: int = 0
        self.iopt_out: int = 0
        self.iopt_full: int = 0
        self.iopt_mod: int = 0
        self.iopt_inc: int = 0
        self.iopt_dep: int = 0
        self.st_shc: int = 0
        self.iopt_sel: int = 0
        self.iopt_selvars: int = 0
        self.ibrbus: int = 0
        self.fr_ctrl: int = 0
        self.idef: int = 0
        self.iopt_lst: int = 0
        self.iopt_eig: int = 0
        self.fil_no: int = 0
        self.fil_val: int = 0
        self.fil_sel: int = 0
        self.iopt_rby: int = 0
        self.iopt_hmc: int = 0
        self.iopt_crl: int = 0
        self.iopt_loc: int = 0
        self.iopt_ans: int = 0
        self.iopt_fee: int = 0
        self.comcab_HdE: int = 0
        self.iopt_vzi: int = 0
        self.iopt_edet: int = 0
        self.iVarFilt: int = 0
        self.iBranchMax: int = 0
        self.iSurcont: int = 0
        self.iopt_ret: int = 0
        self.iopt_MaxOpf: int = 0
        self.iOptVsNonOpt: int = 0
        self.iRepType: int = 0
        self.iShowOptTap: int = 0
        self.iShowDrop: int = 0
        self.iShowRise: int = 0
        self.iShowDropTrf: int = 0
        self.iShowRiseTrf: int = 0
        self.iShowSetVoltPlan: int = 0
        self.iShowSetOrcs: int = 0
        self.iRepBbwise: int = 0
        self.iMaxRepBbOrder: int = 0
        self.order: float = 0.0
        self.sigma: float = 0.0
        self.Tp: float = 0.0
        self.min_part: float = 0.0
        self.iopt_maxl: float = 0.0
        self.gnrl_modif: int = 0
        self.shw_elm: str = ""
        self.shw_mod: str = ""
        self.pSelSig: str = ""
        self.root_id: str | None = None
        self.set: str | None = None
        self.pSelObj: str | None = None
        self.pSelVars: str | None = None
        self.p_resEig: str | None = None
        self.p_rescnt: str | None = None
        self.p_rescab: str | None = None
        self.p_resptdf: str | None = None
        self.p_resOpf: str | None = None
        self.p_resOpfNon: str | None = None
        self.p_resFlkr: str | None = None
        self.p_resOrcs: str | None = None
        self.pSelGen: List[str | None] = list()
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> ComSh:
        """Read ordered graphics generator references.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed result display command.
        """
        parts: List[str] = split_dgs_line(line)
        obj: ComSh = super().parse_line(line, header_map)
        obj.pSelGen = parse_dgs_reference_vector(parts, header_map, "pSelGen")
        for name in ("shw_elm", "shw_mod", "pSelSig"):
            raw_text: str | None = dgs_get(parts, header_map, name)
            if raw_text is not None and raw_text != "*":
                if name == "shw_elm":
                    obj.shw_elm = raw_text
                elif name == "shw_mod":
                    obj.shw_mod = raw_text
                else:
                    obj.pSelSig = raw_text
            else:
                pass
        return obj
