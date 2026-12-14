# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List, Tuple


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_bounded_float_vector, split_dgs_line



class ComRel3(DGSElement):
    """PowerFactory ComRel3 source settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'caseNum', 'iopt_fcb', 'iSchemeStatus', 'iopt_mode', 'iopt_type', 'iopt_loads', 'iopt_out', 'iopt_evt', 't_start', 't_end', 'mxN', 'iopt_ShowEvt', 'iopt_rndseed', 'optSel', 'iopt_common', 'iopt_bar', 'iopt_line', 'iopt_trf', 'iopt_shunt', 'iopt_2', 'iopt_cross', 'iopt_maint', 'iopt_prot', 'iopt_gens', 'spon_protOver', 'dep_protOver', 'iBackwRecover', 'iBusbarTransfer', 'iEnableParal', 'iopt_action', 'paralSet', 'minTasks4Par', 'ioptSeparate', 'ioptRestore', 'iCntRep', 'addOutLoops', 'ieee1366SAIFI', 'considerRecl', 'iopt_clus', 'iopt_cfin', 'iopt_cfrem', 'iopt_cpall', 'iopt_lims', 'num_states', 'iopt_noncorr', 'iopt_swt', 'iopt_net', 'iopt_prt4Prot', 'iopt_cb4Prot', 'iopt_time', 'iopt_evts', 'boundaryConstr', 'iopt_load', 'iopt_ldSet', 'iopt_vol', 'iopt_vlSet', 'iopt_ign', 'timePeriod', 'iopt_sec', 'iopt_vdrop', 'iopt_vdSet', 'detailedOutput', 'iopt_eice', 'iopt_eicl', 'iopt_locCst', 'iopt_hmax', 'traceDelay', 'iopt_rep', 'iopt_LS', 'iopt_glob', 'iopt_bcv', 'iopt_clc', 'iopt_prio', 'iopt_avg', 'iopt_avgRCS', 'order', 'cond_lmax', 'accStates', 'vmin_n1', 'vmax_n1', 'vmin_nk', 'vmax_nk', 'vmax_step', 'maxld_n1', 'maxld_nk', 'reclimLoad', 'vlmin', 'vlmax', 'loadmax', 'vlmin_ldf', 'vlmax_ldf', 'vlevconst', 'maxVrise', 'maxVdrop', 'mxldlne', 'mxldcab', 'mxldtrf', 'mxldany', 'mxErr', 'levConf', 'tRemoteCB', 'upd_time', 'ovl_relax', 'AccessTime', 'manTime', 'manTimeAvg', 'FisrRCSTime', 'RCSTimeAvg', 'gnrl_modif', 'root_id', 'p_event', 'sel_grid', 'sel_user', 'sel_backwRec', 'addObjs2Transfer', 'p_resvar', 'p_resenum', 'totTariff', 'loadTariff', 'restoration', 'raw_pfd_payload',)
    element_type = "ComRel3"
    pfd_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('addoptions', 200), ('caseNum', 200), ('iopt_fcb', 200), ('iSchemeStatus', 101), ('iopt_mode', 101), ('iopt_type', 101), ('iopt_loads', 101), ('iopt_out', 101), ('iopt_evt', 101), ('t_start', 101), ('t_end', 101), ('mxN', 101), ('iopt_ShowEvt', 101), ('iopt_rndseed', 101), ('optSel', 101), ('iopt_common', 101), ('iopt_bar', 101), ('iopt_line', 101), ('iopt_trf', 101), ('iopt_shunt', 101), ('iopt_2', 101), ('iopt_cross', 101), ('iopt_maint', 101), ('iopt_prot', 101), ('iopt_gens', 101), ('spon_protOver', 101), ('dep_protOver', 101), ('iBackwRecover', 101), ('iBusbarTransfer', 101), ('iEnableParal', 101), ('iopt_action', 101), ('paralSet', 101), ('minTasks4Par', 101), ('ioptSeparate', 101), ('ioptRestore', 101), ('iCntRep', 101), ('addOutLoops', 101), ('ieee1366SAIFI', 101), ('considerRecl', 101), ('iopt_clus', 101), ('iopt_cfin', 101), ('iopt_cfrem', 101), ('iopt_cpall', 101), ('iopt_lims', 101), ('num_states', 101), ('iopt_noncorr', 101), ('iopt_swt', 101), ('iopt_net', 101), ('iopt_prt4Prot', 101), ('iopt_cb4Prot', 101), ('iopt_time', 101), ('iopt_evts', 101), ('boundaryConstr', 101), ('iopt_load', 101), ('iopt_ldSet', 101), ('iopt_vol', 101), ('iopt_vlSet', 101), ('iopt_ign', 101), ('timePeriod', 101), ('iopt_sec', 101), ('iopt_vdrop', 101), ('iopt_vdSet', 101), ('detailedOutput', 101), ('iopt_eice', 101), ('iopt_eicl', 101), ('iopt_locCst', 101), ('iopt_hmax', 101), ('traceDelay', 101), ('iopt_rep', 101), ('iopt_LS', 101), ('iopt_glob', 101), ('iopt_bcv', 101), ('iopt_clc', 101), ('iopt_prio', 101), ('iopt_avg', 101), ('iopt_avgRCS', 101), ('restoration', 201), ('order', 102), ('cond_lmax', 102), ('accStates', 102), ('vmin_n1', 102), ('vmax_n1', 102), ('vmin_nk', 102), ('vmax_nk', 102), ('vmax_step', 102), ('maxld_n1', 102), ('maxld_nk', 102), ('reclimLoad', 102), ('vlmin', 102), ('vlmax', 102), ('loadmax', 102), ('vlmin_ldf', 102), ('vlmax_ldf', 102), ('vlevconst', 102), ('maxVrise', 102), ('maxVdrop', 102), ('mxldlne', 102), ('mxldcab', 102), ('mxldtrf', 102), ('mxldany', 102), ('mxErr', 103), ('levConf', 103), ('tRemoteCB', 103), ('upd_time', 103), ('ovl_relax', 103), ('AccessTime', 103), ('manTime', 103), ('manTimeAvg', 103), ('FisrRCSTime', 103), ('RCSTimeAvg', 103), ('gnrl_modif', 104), ('dataExtBlob', 303), ('root_id', 400), ('fold_id', 400), ('p_event', 400), ('sel_grid', 400), ('sel_user', 400), ('sel_backwRec', 400), ('addObjs2Transfer', 400), ('p_resvar', 400), ('p_resenum', 400), ('totTariff', 400), ('loadTariff', 400), ('charact', 500), ('contents', 500)]
    numeric_names = ('restoration',)
    reference_names = ()
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("addoptions", "a:512", "addoptions", py_name="addoptions"),
        DgsProperty("caseNum", "a:512", "caseNum", py_name="caseNum"),
        DgsProperty("iopt_fcb", "a:6", "iopt_fcb", py_name="iopt_fcb"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("iopt_mode", "i", "iopt_mode", py_name="iopt_mode"),
        DgsProperty("iopt_type", "i", "iopt_type", py_name="iopt_type"),
        DgsProperty("iopt_loads", "i", "iopt_loads", py_name="iopt_loads"),
        DgsProperty("iopt_out", "i", "iopt_out", py_name="iopt_out"),
        DgsProperty("iopt_evt", "i", "iopt_evt", py_name="iopt_evt"),
        DgsProperty("t_start", "i", "t_start", py_name="t_start"),
        DgsProperty("t_end", "i", "t_end", py_name="t_end"),
        DgsProperty("mxN", "i", "mxN", py_name="mxN"),
        DgsProperty("iopt_ShowEvt", "i", "iopt_ShowEvt", py_name="iopt_ShowEvt"),
        DgsProperty("iopt_rndseed", "i", "iopt_rndseed", py_name="iopt_rndseed"),
        DgsProperty("optSel", "i", "optSel", py_name="optSel"),
        DgsProperty("iopt_common", "i", "iopt_common", py_name="iopt_common"),
        DgsProperty("iopt_bar", "i", "iopt_bar", py_name="iopt_bar"),
        DgsProperty("iopt_line", "i", "iopt_line", py_name="iopt_line"),
        DgsProperty("iopt_trf", "i", "iopt_trf", py_name="iopt_trf"),
        DgsProperty("iopt_shunt", "i", "iopt_shunt", py_name="iopt_shunt"),
        DgsProperty("iopt_2", "i", "iopt_2", py_name="iopt_2"),
        DgsProperty("iopt_cross", "i", "iopt_cross", py_name="iopt_cross"),
        DgsProperty("iopt_maint", "i", "iopt_maint", py_name="iopt_maint"),
        DgsProperty("iopt_prot", "i", "iopt_prot", py_name="iopt_prot"),
        DgsProperty("iopt_gens", "i", "iopt_gens", py_name="iopt_gens"),
        DgsProperty("spon_protOver", "i", "spon_protOver", py_name="spon_protOver"),
        DgsProperty("dep_protOver", "i", "dep_protOver", py_name="dep_protOver"),
        DgsProperty("iBackwRecover", "i", "iBackwRecover", py_name="iBackwRecover"),
        DgsProperty("iBusbarTransfer", "i", "iBusbarTransfer", py_name="iBusbarTransfer"),
        DgsProperty("iEnableParal", "i", "iEnableParal", py_name="iEnableParal"),
        DgsProperty("iopt_action", "i", "iopt_action", py_name="iopt_action"),
        DgsProperty("paralSet", "i", "paralSet", py_name="paralSet"),
        DgsProperty("minTasks4Par", "i", "minTasks4Par", py_name="minTasks4Par"),
        DgsProperty("ioptSeparate", "i", "ioptSeparate", py_name="ioptSeparate"),
        DgsProperty("ioptRestore", "i", "ioptRestore", py_name="ioptRestore"),
        DgsProperty("iCntRep", "i", "iCntRep", py_name="iCntRep"),
        DgsProperty("addOutLoops", "i", "addOutLoops", py_name="addOutLoops"),
        DgsProperty("ieee1366SAIFI", "i", "ieee1366SAIFI", py_name="ieee1366SAIFI"),
        DgsProperty("considerRecl", "i", "considerRecl", py_name="considerRecl"),
        DgsProperty("iopt_clus", "i", "iopt_clus", py_name="iopt_clus"),
        DgsProperty("iopt_cfin", "i", "iopt_cfin", py_name="iopt_cfin"),
        DgsProperty("iopt_cfrem", "i", "iopt_cfrem", py_name="iopt_cfrem"),
        DgsProperty("iopt_cpall", "i", "iopt_cpall", py_name="iopt_cpall"),
        DgsProperty("iopt_lims", "i", "iopt_lims", py_name="iopt_lims"),
        DgsProperty("num_states", "i", "num_states", py_name="num_states"),
        DgsProperty("iopt_noncorr", "i", "iopt_noncorr", py_name="iopt_noncorr"),
        DgsProperty("iopt_swt", "i", "iopt_swt", py_name="iopt_swt"),
        DgsProperty("iopt_net", "i", "iopt_net", py_name="iopt_net"),
        DgsProperty("iopt_prt4Prot", "i", "iopt_prt4Prot", py_name="iopt_prt4Prot"),
        DgsProperty("iopt_cb4Prot", "i", "iopt_cb4Prot", py_name="iopt_cb4Prot"),
        DgsProperty("iopt_time", "i", "iopt_time", py_name="iopt_time"),
        DgsProperty("iopt_evts", "i", "iopt_evts", py_name="iopt_evts"),
        DgsProperty("boundaryConstr", "i", "boundaryConstr", py_name="boundaryConstr"),
        DgsProperty("iopt_load", "i", "iopt_load", py_name="iopt_load"),
        DgsProperty("iopt_ldSet", "i", "iopt_ldSet", py_name="iopt_ldSet"),
        DgsProperty("iopt_vol", "i", "iopt_vol", py_name="iopt_vol"),
        DgsProperty("iopt_vlSet", "i", "iopt_vlSet", py_name="iopt_vlSet"),
        DgsProperty("iopt_ign", "i", "iopt_ign", py_name="iopt_ign"),
        DgsProperty("timePeriod", "i", "timePeriod", py_name="timePeriod"),
        DgsProperty("iopt_sec", "i", "iopt_sec", py_name="iopt_sec"),
        DgsProperty("iopt_vdrop", "i", "iopt_vdrop", py_name="iopt_vdrop"),
        DgsProperty("iopt_vdSet", "i", "iopt_vdSet", py_name="iopt_vdSet"),
        DgsProperty("detailedOutput", "i", "detailedOutput", py_name="detailedOutput"),
        DgsProperty("iopt_eice", "i", "iopt_eice", py_name="iopt_eice"),
        DgsProperty("iopt_eicl", "i", "iopt_eicl", py_name="iopt_eicl"),
        DgsProperty("iopt_locCst", "i", "iopt_locCst", py_name="iopt_locCst"),
        DgsProperty("iopt_hmax", "i", "iopt_hmax", py_name="iopt_hmax"),
        DgsProperty("traceDelay", "i", "traceDelay", py_name="traceDelay"),
        DgsProperty("iopt_rep", "i", "iopt_rep", py_name="iopt_rep"),
        DgsProperty("iopt_LS", "i", "iopt_LS", py_name="iopt_LS"),
        DgsProperty("iopt_glob", "i", "iopt_glob", py_name="iopt_glob"),
        DgsProperty("iopt_bcv", "i", "iopt_bcv", py_name="iopt_bcv"),
        DgsProperty("iopt_clc", "i", "iopt_clc", py_name="iopt_clc"),
        DgsProperty("iopt_prio", "i", "iopt_prio", py_name="iopt_prio"),
        DgsProperty("iopt_avg", "i", "iopt_avg", py_name="iopt_avg"),
        DgsProperty("iopt_avgRCS", "i", "iopt_avgRCS", py_name="iopt_avgRCS"),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("cond_lmax", "r", "cond_lmax", py_name="cond_lmax"),
        DgsProperty("accStates", "r", "accStates", py_name="accStates"),
        DgsProperty("vmin_n1", "r", "vmin_n1", py_name="vmin_n1"),
        DgsProperty("vmax_n1", "r", "vmax_n1", py_name="vmax_n1"),
        DgsProperty("vmin_nk", "r", "vmin_nk", py_name="vmin_nk"),
        DgsProperty("vmax_nk", "r", "vmax_nk", py_name="vmax_nk"),
        DgsProperty("vmax_step", "r", "vmax_step", py_name="vmax_step"),
        DgsProperty("maxld_n1", "r", "maxld_n1", py_name="maxld_n1"),
        DgsProperty("maxld_nk", "r", "maxld_nk", py_name="maxld_nk"),
        DgsProperty("reclimLoad", "r", "reclimLoad", py_name="reclimLoad"),
        DgsProperty("vlmin", "r", "vlmin", py_name="vlmin"),
        DgsProperty("vlmax", "r", "vlmax", py_name="vlmax"),
        DgsProperty("loadmax", "r", "loadmax", py_name="loadmax"),
        DgsProperty("vlmin_ldf", "r", "vlmin_ldf", py_name="vlmin_ldf"),
        DgsProperty("vlmax_ldf", "r", "vlmax_ldf", py_name="vlmax_ldf"),
        DgsProperty("vlevconst", "r", "vlevconst", py_name="vlevconst"),
        DgsProperty("maxVrise", "r", "maxVrise", py_name="maxVrise"),
        DgsProperty("maxVdrop", "r", "maxVdrop", py_name="maxVdrop"),
        DgsProperty("mxldlne", "r", "mxldlne", py_name="mxldlne"),
        DgsProperty("mxldcab", "r", "mxldcab", py_name="mxldcab"),
        DgsProperty("mxldtrf", "r", "mxldtrf", py_name="mxldtrf"),
        DgsProperty("mxldany", "r", "mxldany", py_name="mxldany"),
        DgsProperty("mxErr", "r", "mxErr", py_name="mxErr"),
        DgsProperty("levConf", "r", "levConf", py_name="levConf"),
        DgsProperty("tRemoteCB", "r", "tRemoteCB", py_name="tRemoteCB"),
        DgsProperty("upd_time", "r", "upd_time", py_name="upd_time"),
        DgsProperty("ovl_relax", "r", "ovl_relax", py_name="ovl_relax"),
        DgsProperty("AccessTime", "r", "AccessTime", py_name="AccessTime"),
        DgsProperty("manTime", "r", "manTime", py_name="manTime"),
        DgsProperty("manTimeAvg", "r", "manTimeAvg", py_name="manTimeAvg"),
        DgsProperty("FisrRCSTime", "r", "FisrRCSTime", py_name="FisrRCSTime"),
        DgsProperty("RCSTimeAvg", "r", "RCSTimeAvg", py_name="RCSTimeAvg"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("p_event", "p", "p_event", py_name="p_event"),
        DgsProperty("sel_grid", "p", "sel_grid", py_name="sel_grid"),
        DgsProperty("sel_user", "p", "sel_user", py_name="sel_user"),
        DgsProperty("sel_backwRec", "p", "sel_backwRec", py_name="sel_backwRec"),
        DgsProperty("addObjs2Transfer", "p", "addObjs2Transfer", py_name="addObjs2Transfer"),
        DgsProperty("p_resvar", "p", "p_resvar", py_name="p_resvar"),
        DgsProperty("p_resenum", "p", "p_resenum", py_name="p_resenum"),
        DgsProperty("totTariff", "p", "totTariff", py_name="totTariff"),
        DgsProperty("loadTariff", "p", "loadTariff", py_name="loadTariff"),
    ]

    def __init__(self) -> None:
        """Initialize source settings.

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
        self.caseNum: str = ""
        self.iopt_fcb: str = ""
        self.iSchemeStatus: int = 0
        self.iopt_mode: int = 0
        self.iopt_type: int = 0
        self.iopt_loads: int = 0
        self.iopt_out: int = 0
        self.iopt_evt: int = 0
        self.t_start: int = 0
        self.t_end: int = 0
        self.mxN: int = 0
        self.iopt_ShowEvt: int = 0
        self.iopt_rndseed: int = 0
        self.optSel: int = 0
        self.iopt_common: int = 0
        self.iopt_bar: int = 0
        self.iopt_line: int = 0
        self.iopt_trf: int = 0
        self.iopt_shunt: int = 0
        self.iopt_2: int = 0
        self.iopt_cross: int = 0
        self.iopt_maint: int = 0
        self.iopt_prot: int = 0
        self.iopt_gens: int = 0
        self.spon_protOver: int = 0
        self.dep_protOver: int = 0
        self.iBackwRecover: int = 0
        self.iBusbarTransfer: int = 0
        self.iEnableParal: int = 0
        self.iopt_action: int = 0
        self.paralSet: int = 0
        self.minTasks4Par: int = 0
        self.ioptSeparate: int = 0
        self.ioptRestore: int = 0
        self.iCntRep: int = 0
        self.addOutLoops: int = 0
        self.ieee1366SAIFI: int = 0
        self.considerRecl: int = 0
        self.iopt_clus: int = 0
        self.iopt_cfin: int = 0
        self.iopt_cfrem: int = 0
        self.iopt_cpall: int = 0
        self.iopt_lims: int = 0
        self.num_states: int = 0
        self.iopt_noncorr: int = 0
        self.iopt_swt: int = 0
        self.iopt_net: int = 0
        self.iopt_prt4Prot: int = 0
        self.iopt_cb4Prot: int = 0
        self.iopt_time: int = 0
        self.iopt_evts: int = 0
        self.boundaryConstr: int = 0
        self.iopt_load: int = 0
        self.iopt_ldSet: int = 0
        self.iopt_vol: int = 0
        self.iopt_vlSet: int = 0
        self.iopt_ign: int = 0
        self.timePeriod: int = 0
        self.iopt_sec: int = 0
        self.iopt_vdrop: int = 0
        self.iopt_vdSet: int = 0
        self.detailedOutput: int = 0
        self.iopt_eice: int = 0
        self.iopt_eicl: int = 0
        self.iopt_locCst: int = 0
        self.iopt_hmax: int = 0
        self.traceDelay: int = 0
        self.iopt_rep: int = 0
        self.iopt_LS: int = 0
        self.iopt_glob: int = 0
        self.iopt_bcv: int = 0
        self.iopt_clc: int = 0
        self.iopt_prio: int = 0
        self.iopt_avg: int = 0
        self.iopt_avgRCS: int = 0
        self.order: float = 0.0
        self.cond_lmax: float = 0.0
        self.accStates: float = 0.0
        self.vmin_n1: float = 0.0
        self.vmax_n1: float = 0.0
        self.vmin_nk: float = 0.0
        self.vmax_nk: float = 0.0
        self.vmax_step: float = 0.0
        self.maxld_n1: float = 0.0
        self.maxld_nk: float = 0.0
        self.reclimLoad: float = 0.0
        self.vlmin: float = 0.0
        self.vlmax: float = 0.0
        self.loadmax: float = 0.0
        self.vlmin_ldf: float = 0.0
        self.vlmax_ldf: float = 0.0
        self.vlevconst: float = 0.0
        self.maxVrise: float = 0.0
        self.maxVdrop: float = 0.0
        self.mxldlne: float = 0.0
        self.mxldcab: float = 0.0
        self.mxldtrf: float = 0.0
        self.mxldany: float = 0.0
        self.mxErr: float = 0.0
        self.levConf: float = 0.0
        self.tRemoteCB: float = 0.0
        self.upd_time: float = 0.0
        self.ovl_relax: float = 0.0
        self.AccessTime: float = 0.0
        self.manTime: float = 0.0
        self.manTimeAvg: float = 0.0
        self.FisrRCSTime: float = 0.0
        self.RCSTimeAvg: float = 0.0
        self.gnrl_modif: int = 0
        self.root_id: str | None = None
        self.p_event: str | None = None
        self.sel_grid: str | None = None
        self.sel_user: str | None = None
        self.sel_backwRec: str | None = None
        self.addObjs2Transfer: str | None = None
        self.p_resvar: str | None = None
        self.p_resenum: str | None = None
        self.totTariff: str | None = None
        self.loadTariff: str | None = None
        self.restoration: List[int | None] = list()
        self.raw_pfd_payload: bytes | None = None

    def numeric_vectors(self) -> Tuple[List[float | None], ...]:
        """Return source vectors in field order.

        :return: Ordered source vectors.
        """
        return (self.restoration,)

    def reference_vectors(self) -> Tuple[List[str | None], ...]:
        """Return source vectors in field order.

        :return: Ordered source vectors.
        """
        return ()

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> ComRel3:
        """Read stored vectors and text.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed source object.
        """
        parts: List[str] = split_dgs_line(line)
        obj: ComRel3 = super().parse_line(line, header_map)
        restoration_values: List[float | None] = parse_dgs_bounded_float_vector(parts, header_map, "restoration", len(header_map))
        obj.restoration = [int(value) if value is not None and value.is_integer() else None for value in restoration_values]
        return obj
