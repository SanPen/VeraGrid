# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import bounded_dgs_matrix_columns, parse_dgs_bounded_float_vector, parse_dgs_real_matrix, split_dgs_line



class ElmShnt(DGSElement):
    pfd_vector_names = ('satcur', 'satflux', 'satcue', 'satvol')
    __slots__ = (
        "ID",
        "mTaps",
        "pfd_matrix_columns",
        "loc_name",
        "fold_id",
        "chr_name",
        "shtype",
        "ushnm",
        "qcapn",
        "ncapx",
        "ncapa",
        "outserv",
        "qrean",
        "ctech",
        "capsa",
        "nshph",
        "systp",
        "ilcph",
        "ignd",
        "iintgnd",
        "iZeConfig",
        "bus1",
        "bus1n",
        "pStoch",
        "pOwner",
        "pOperator",
        "fres",
        "greaf0",
        "grea",
        "iswitch",
        "qtotn",
        "tandc",
        "usetp",
        "rpara",
        "i_cont",
        "usetp_mx",
        "usetp_mn",
        "cgnd",
        "gparac",
        "c2",
        "c1",
        "ccap",
        "xrea",
        "rrea",
        "pf_recap_mx",
        "pf_recap_mn",
        "pfsetp_mx",
        "pfsetp_mn",
        "iQorient",
        "qsetp_mx",
        "qsetp_mn",
        "p_cub",
        "p_rem",
        "i_rem",
        "uset_mode",
        "imldc",
        "Kctrl",
        "Tctrl",
        "iIntTapCtrl",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "sernum",
        "manuf",
        "commissionDate",
        "appr_modby",
        "mode_inp",
        "iSchemeStatus",
        "i_opt",
        "i_optCont",
        "isCtrlShnt",
        "isCtrlShntCont",
        "ctrlUsage",
        "curativeLim",
        "isAllowSwitching",
        "minTap",
        "itrmt",
        "iFinalSlope",
        "ksat",
        "iLimb",
        "iInterPol",
        "iFit",
        "iHyster",
        "iResFlux",
        "constr",
        "appr_status",
        "iTaps",
        "iperfect",
        "cucap",
        "cutot",
        "bcap",
        "pgrad",
        "nres",
        "curea",
        "rlrea",
        "cknee",
        "psi0",
        "xmair",
        "smoothfac",
        "Lwidth",
        "PsiresA",
        "PsiresB",
        "PsiresC",
        "Bg",
        "Xe",
        "Re",
        "X0toX1",
        "R0toR1",
        "B0toB1",
        "G0toG1",
        "acost",
        "availFactor",
        "GPSlat",
        "GPSlon",
        "penaltyCosts",
        "curativeCosts",
        "switchOnCosts",
        "switchOffCosts",
        "gnrl_modif",
        "appr_modif",
        "fcharL",
        "fcharR",
        "fcharC",
        "fcharL0",
        "fcharR0",
        "fcharC0",
        "fcharC1",
        "fcharC2",
        "fcharRp",
        "doc_id",
        "root_id",
        "cimRdfId",
        "desc",
        "sOpComment",
        "pfd_vectors",
    )
    element_type = 'ElmShnt'
    properties_list = [
        DgsProperty('pf_recap_mx', 'i', 'Upper power-factor reactive quadrant', py_name='pf_recap_mx', optional=True),
        DgsProperty('pf_recap_mn', 'i', 'Lower power-factor reactive quadrant', py_name='pf_recap_mn', optional=True),
        DgsProperty('pfsetp_mx', 'r', 'Upper power-factor bound', py_name='pfsetp_mx', optional=True),
        DgsProperty('pfsetp_mn', 'r', 'Lower power-factor bound', py_name='pfsetp_mn', optional=True),
        DgsProperty('iQorient', 'i', 'Measured reactive power orientation', py_name='iQorient', optional=True),
        DgsProperty('qsetp_mx', 'r', 'Upper reactive-power control band in Mvar', py_name='qsetp_mx', optional=True),
        DgsProperty('qsetp_mn', 'r', 'Lower reactive-power control band in Mvar', py_name='qsetp_mn', optional=True),
        DgsProperty('p_cub', 'p', 'Reactive-power or power-factor measuring cubicle', py_name='p_cub', optional=True),
        DgsProperty('p_rem', 'p', 'Remote controlled terminal', py_name='p_rem', optional=True),
        DgsProperty('i_rem', 'i', 'Remote measurement enabled', py_name='i_rem', optional=True),
        DgsProperty('uset_mode', 'i', 'Voltage setpoint source: local or bus target', py_name='uset_mode', optional=True),
        DgsProperty('imldc', 'a', 'Native control mode', py_name='imldc', optional=True),
        DgsProperty('Kctrl', 'r', 'Load-flow controller sensitivity in pu per percent', py_name='Kctrl', optional=True),
        DgsProperty('Tctrl', 'r', 'RMS time between step changes in seconds', py_name='Tctrl', optional=True),
        DgsProperty('iIntTapCtrl', 'i', 'Use integrated RMS step controller', py_name='iIntTapCtrl', optional=True),
        DgsProperty('gparac', 'r', 'Parallel capacitor conductance per step in microsiemens', py_name='gparac', optional=True),
        DgsProperty('c2', 'r', 'C-type main capacitance per step in microfarads', py_name='c2', optional=True),
        DgsProperty('c1', 'r', 'C-type auxiliary capacitance per step in microfarads', py_name='c1', optional=True),
        DgsProperty('ccap', 'r', 'Capacitance per step in microfarads', py_name='ccap', optional=True),
        DgsProperty('xrea', 'r', 'Series reactance per step in ohms', py_name='xrea', optional=True),
        DgsProperty('rrea', 'r', 'Series resistance per step in ohms', py_name='rrea', optional=True),
        DgsProperty('ID', 'a:40', 'Unique identifier for DGS file', py_name='ID'),
        DgsProperty('loc_name', 'a:40', 'Name', py_name='loc_name'),
        DgsProperty('fold_id', 'p', 'In Folder', py_name='fold_id'),
        DgsProperty('chr_name', 'a:20', 'Characteristic Name', py_name='chr_name'),
        DgsProperty('shtype', 'i', 'Shunt Type Code', py_name='shtype'),
        DgsProperty('ushnm', 'r', 'Rated Voltage in kV', py_name='ushnm'),
        DgsProperty('qcapn', 'r', 'Rated Capacitive Reactive Power per Step in MVAr', py_name='qcapn'),
        DgsProperty('ncapx', 'i', 'Maximum Number of Capacitor Steps', py_name='ncapx'),
        DgsProperty('ncapa', 'i', 'Actual Number of Switched Capacitor Steps', py_name='ncapa'),
        DgsProperty('outserv', 'i', 'Out of Service', py_name='outserv'),
        DgsProperty('qrean', 'r', 'Rated Inductive Reactive Power per Step in MVAr', py_name='qrean'),
        DgsProperty('ctech', 'i', 'Connection Technology Code', py_name='ctech', optional=True),
        DgsProperty('capsa', 'a:4', 'Stored winding connection', py_name='capsa', optional=True),
        DgsProperty('nshph', 'i', 'Number of shunt phases', py_name='nshph', optional=True),
        DgsProperty('systp', 'i', 'System type', py_name='systp', optional=True),
        DgsProperty('ilcph', 'i', 'Connected phase selection', py_name='ilcph', optional=True),
        DgsProperty('ignd', 'i', 'Grounding option', py_name='ignd', optional=True),
        DgsProperty('iintgnd', 'i', 'Internal grounding option', py_name='iintgnd', optional=True),
        DgsProperty('iZeConfig', 'i', 'Ground impedance configuration', py_name='iZeConfig', optional=True),
        DgsProperty('bus1', 'p', 'Connected terminal cubicle', py_name='bus1', optional=True),
        DgsProperty('bus1n', 'p', 'Neutral cubicle', py_name='bus1n', optional=True),
        DgsProperty('pStoch', 'p', 'Stochastic model', py_name='pStoch', optional=True),
        DgsProperty('pOwner', 'p', 'Owner', py_name='pOwner', optional=True),
        DgsProperty('pOperator', 'p', 'Operator', py_name='pOperator', optional=True),
        DgsProperty('fres', 'r', 'Resonance Frequency in Hz', py_name='fres'),
        DgsProperty('greaf0', 'r', 'Zero-Sequence Conductance in S', py_name='greaf0'),
        DgsProperty('grea', 'r', 'Positive-Sequence Conductance in S', py_name='grea'),
        DgsProperty('iswitch', 'i', 'Automatic Step Switching Enabled', py_name='iswitch'),
        DgsProperty('qtotn', 'r', 'Rated Reactive Power per Step in MVAr', py_name='qtotn'),
        DgsProperty('tandc', 'r', 'Loss Factor tan(delta)', py_name='tandc'),
        # Voltage setpoint for controlled operation (p.u.). Not always present in the DGS header.
        # If absent in the file, it will remain at its default value (1.0).
        DgsProperty('usetp', 'r', 'Voltage Setpoint in p.u.', py_name='usetp'),
        DgsProperty('rpara', 'r', 'Parallel Damping Resistance in Ohm', py_name='rpara'),
        DgsProperty('i_cont', 'i', 'Tap Changer (Discrete=0, Continuous=1)', py_name='i_cont'),
        DgsProperty('usetp_mx', 'r', 'Upper Voltage Limit in p.u.', py_name='usetp_mx'),
        DgsProperty('usetp_mn', 'r', 'Lower Voltage Limit in p.u.', py_name='usetp_mn'),
        DgsProperty('cgnd', 'i', 'Star Point (Grounded=0, Neutral=1)', py_name='cgnd'),
        DgsExactOptionalProperty("for_name", "a:100", "Stored ElmShnt field for_name", py_name="for_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored ElmShnt field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored ElmShnt field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("sernum", "a:40", "Stored ElmShnt field sernum", py_name="sernum", optional=True),
        DgsExactOptionalProperty("manuf", "a:40", "Stored ElmShnt field manuf", py_name="manuf", optional=True),
        DgsExactOptionalProperty("commissionDate", "a:21", "Stored ElmShnt field commissionDate", py_name="commissionDate", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored ElmShnt field appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("mode_inp", "a:6", "Stored ElmShnt field mode_inp", py_name="mode_inp", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored ElmShnt field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("i_opt", "i", "Stored ElmShnt field i_opt", py_name="i_opt", optional=True),
        DgsExactOptionalProperty("i_optCont", "i", "Stored ElmShnt field i_optCont", py_name="i_optCont", optional=True),
        DgsExactOptionalProperty("isCtrlShnt", "i", "Stored ElmShnt field isCtrlShnt", py_name="isCtrlShnt", optional=True),
        DgsExactOptionalProperty("isCtrlShntCont", "i", "Stored ElmShnt field isCtrlShntCont", py_name="isCtrlShntCont", optional=True),
        DgsExactOptionalProperty("ctrlUsage", "i", "Stored ElmShnt field ctrlUsage", py_name="ctrlUsage", optional=True),
        DgsExactOptionalProperty("curativeLim", "i", "Stored ElmShnt field curativeLim", py_name="curativeLim", optional=True),
        DgsExactOptionalProperty("isAllowSwitching", "i", "Stored ElmShnt field isAllowSwitching", py_name="isAllowSwitching", optional=True),
        DgsExactOptionalProperty("minTap", "i", "Stored ElmShnt field minTap", py_name="minTap", optional=True),
        DgsExactOptionalProperty("itrmt", "i", "Stored ElmShnt field itrmt", py_name="itrmt", optional=True),
        DgsExactOptionalProperty("iFinalSlope", "i", "Stored ElmShnt field iFinalSlope", py_name="iFinalSlope", optional=True),
        DgsExactOptionalProperty("ksat", "i", "Stored ElmShnt field ksat", py_name="ksat", optional=True),
        DgsExactOptionalProperty("iLimb", "i", "Stored ElmShnt field iLimb", py_name="iLimb", optional=True),
        DgsExactOptionalProperty("iInterPol", "i", "Stored ElmShnt field iInterPol", py_name="iInterPol", optional=True),
        DgsExactOptionalProperty("iFit", "i", "Stored ElmShnt field iFit", py_name="iFit", optional=True),
        DgsExactOptionalProperty("iHyster", "i", "Stored ElmShnt field iHyster", py_name="iHyster", optional=True),
        DgsExactOptionalProperty("iResFlux", "i", "Stored ElmShnt field iResFlux", py_name="iResFlux", optional=True),
        DgsExactOptionalProperty("constr", "i", "Stored ElmShnt field constr", py_name="constr", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored ElmShnt field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("iTaps", "i", "Stored ElmShnt field iTaps", py_name="iTaps", optional=True),
        DgsExactOptionalProperty("iperfect", "i", "Stored ElmShnt field iperfect", py_name="iperfect", optional=True),
        DgsExactOptionalProperty("cucap", "r", "Stored ElmShnt field cucap", py_name="cucap", optional=True),
        DgsExactOptionalProperty("cutot", "r", "Stored ElmShnt field cutot", py_name="cutot", optional=True),
        DgsExactOptionalProperty("bcap", "r", "Stored ElmShnt field bcap", py_name="bcap", optional=True),
        DgsExactOptionalProperty("pgrad", "r", "Stored ElmShnt field pgrad", py_name="pgrad", optional=True),
        DgsExactOptionalProperty("nres", "r", "Stored ElmShnt field nres", py_name="nres", optional=True),
        DgsExactOptionalProperty("curea", "r", "Stored ElmShnt field curea", py_name="curea", optional=True),
        DgsExactOptionalProperty("rlrea", "r", "Stored ElmShnt field rlrea", py_name="rlrea", optional=True),
        DgsExactOptionalProperty("cknee", "r", "Stored ElmShnt field cknee", py_name="cknee", optional=True),
        DgsExactOptionalProperty("psi0", "r", "Stored ElmShnt field psi0", py_name="psi0", optional=True),
        DgsExactOptionalProperty("xmair", "r", "Stored ElmShnt field xmair", py_name="xmair", optional=True),
        DgsExactOptionalProperty("smoothfac", "r", "Stored ElmShnt field smoothfac", py_name="smoothfac", optional=True),
        DgsExactOptionalProperty("Lwidth", "r", "Stored ElmShnt field Lwidth", py_name="Lwidth", optional=True),
        DgsExactOptionalProperty("PsiresA", "r", "Stored ElmShnt field PsiresA", py_name="PsiresA", optional=True),
        DgsExactOptionalProperty("PsiresB", "r", "Stored ElmShnt field PsiresB", py_name="PsiresB", optional=True),
        DgsExactOptionalProperty("PsiresC", "r", "Stored ElmShnt field PsiresC", py_name="PsiresC", optional=True),
        DgsExactOptionalProperty("Bg", "r", "Stored ElmShnt field Bg", py_name="Bg", optional=True),
        DgsExactOptionalProperty("Xe", "r", "Stored ElmShnt field Xe", py_name="Xe", optional=True),
        DgsExactOptionalProperty("Re", "r", "Stored ElmShnt field Re", py_name="Re", optional=True),
        DgsExactOptionalProperty("X0toX1", "r", "Stored ElmShnt field X0toX1", py_name="X0toX1", optional=True),
        DgsExactOptionalProperty("R0toR1", "r", "Stored ElmShnt field R0toR1", py_name="R0toR1", optional=True),
        DgsExactOptionalProperty("B0toB1", "r", "Stored ElmShnt field B0toB1", py_name="B0toB1", optional=True),
        DgsExactOptionalProperty("G0toG1", "r", "Stored ElmShnt field G0toG1", py_name="G0toG1", optional=True),
        DgsExactOptionalProperty("acost", "r", "Stored ElmShnt field acost", py_name="acost", optional=True),
        DgsExactOptionalProperty("availFactor", "r", "Stored ElmShnt field availFactor", py_name="availFactor", optional=True),
        DgsExactOptionalProperty("GPSlat", "r", "Stored ElmShnt field GPSlat", py_name="GPSlat", optional=True),
        DgsExactOptionalProperty("GPSlon", "r", "Stored ElmShnt field GPSlon", py_name="GPSlon", optional=True),
        DgsExactOptionalProperty("penaltyCosts", "r", "Stored ElmShnt field penaltyCosts", py_name="penaltyCosts", optional=True),
        DgsExactOptionalProperty("curativeCosts", "r", "Stored ElmShnt field curativeCosts", py_name="curativeCosts", optional=True),
        DgsExactOptionalProperty("switchOnCosts", "r", "Stored ElmShnt field switchOnCosts", py_name="switchOnCosts", optional=True),
        DgsExactOptionalProperty("switchOffCosts", "r", "Stored ElmShnt field switchOffCosts", py_name="switchOffCosts", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored ElmShnt field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored ElmShnt field appr_modif", py_name="appr_modif", optional=True),
        DgsProperty("fcharL", "p", "Stored ElmShnt reference fcharL", py_name="fcharL", optional=True),
        DgsProperty("fcharR", "p", "Stored ElmShnt reference fcharR", py_name="fcharR", optional=True),
        DgsProperty("fcharC", "p", "Stored ElmShnt reference fcharC", py_name="fcharC", optional=True),
        DgsProperty("fcharL0", "p", "Stored ElmShnt reference fcharL0", py_name="fcharL0", optional=True),
        DgsProperty("fcharR0", "p", "Stored ElmShnt reference fcharR0", py_name="fcharR0", optional=True),
        DgsProperty("fcharC0", "p", "Stored ElmShnt reference fcharC0", py_name="fcharC0", optional=True),
        DgsProperty("fcharC1", "p", "Stored ElmShnt reference fcharC1", py_name="fcharC1", optional=True),
        DgsProperty("fcharC2", "p", "Stored ElmShnt reference fcharC2", py_name="fcharC2", optional=True),
        DgsProperty("fcharRp", "p", "Stored ElmShnt reference fcharRp", py_name="fcharRp", optional=True),
        DgsProperty("doc_id", "p", "Stored ElmShnt reference doc_id", py_name="doc_id", optional=True),
        DgsProperty("root_id", "p", "Stored ElmShnt reference root_id", py_name="root_id", optional=True),
        DgsExactOptionalProperty("cimRdfId", "a:2048", "Stored ElmShnt cimRdfId", py_name="cimRdfId", optional=True),
        DgsExactOptionalProperty("desc", "a:2048", "Stored ElmShnt desc", py_name="desc", optional=True),
        DgsExactOptionalProperty("sOpComment", "a:2048", "Stored ElmShnt sOpComment", py_name="sOpComment", optional=True),
    ]

    def __init__(self) -> None:
        self.mTaps: List[List[float | None]] = list()
        self.pfd_matrix_columns: dict[str, int] = dict()
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.chr_name: str = ""
        self.shtype: int = 0
        self.ushnm: float = 0.0
        self.qcapn: float = 0.0
        self.ncapx: int = 0
        self.ncapa: int = 0
        self.outserv: int = 0
        self.qrean: float = 0.0
        self.ctech: int | None = 0
        self.capsa: str | None = None
        self.nshph: int | None = None
        self.systp: int | None = None
        self.ilcph: int | None = None
        self.ignd: int | None = None
        self.iintgnd: int | None = None
        self.iZeConfig: int | None = None
        self.bus1: str | None = None
        self.bus1n: str | None = None
        self.pStoch: str | None = None
        self.pOwner: str | None = None
        self.pOperator: str | None = None
        self.fres: float = 0.0
        self.greaf0: float = 0.0
        self.grea: float = 0.0
        self.iswitch: int = 0
        self.qtotn: float = 0.0
        self.tandc: float = 0.0
        self.usetp: float = 1.0
        self.rpara: float = 0.0
        self.i_cont: int = 0
        self.usetp_mx: float = 1.0
        self.usetp_mn: float = 1.0
        self.cgnd: int = 0
        self.gparac: float | None = None
        self.c2: float | None = None
        self.c1: float | None = None
        self.ccap: float | None = None
        self.xrea: float | None = None
        self.rrea: float | None = None
        self.pf_recap_mx: int = 0
        self.pf_recap_mn: int = 0
        self.pfsetp_mx: float = 1.0
        self.pfsetp_mn: float = 1.0
        self.iQorient: int = 0
        self.qsetp_mx: float = 0.0
        self.qsetp_mn: float = 0.0
        self.p_cub: str = ''
        self.p_rem: str = ''
        self.i_rem: int = 0
        self.uset_mode: int = 0
        self.imldc: str = 'V'
        self.Kctrl: float = 0.1
        self.Tctrl: float = 0.5
        self.iIntTapCtrl: int = 0
        self.for_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.sernum: str | None = None
        self.manuf: str | None = None
        self.commissionDate: str | None = None
        self.appr_modby: str | None = None
        self.mode_inp: str | None = None
        self.iSchemeStatus: int | None = None
        self.i_opt: int | None = None
        self.i_optCont: int | None = None
        self.isCtrlShnt: int | None = None
        self.isCtrlShntCont: int | None = None
        self.ctrlUsage: int | None = None
        self.curativeLim: int | None = None
        self.isAllowSwitching: int | None = None
        self.minTap: int | None = None
        self.itrmt: int | None = None
        self.iFinalSlope: int | None = None
        self.ksat: int | None = None
        self.iLimb: int | None = None
        self.iInterPol: int | None = None
        self.iFit: int | None = None
        self.iHyster: int | None = None
        self.iResFlux: int | None = None
        self.constr: int | None = None
        self.appr_status: int | None = None
        self.iTaps: int | None = None
        self.iperfect: int | None = None
        self.cucap: float | None = None
        self.cutot: float | None = None
        self.bcap: float | None = None
        self.pgrad: float | None = None
        self.nres: float | None = None
        self.curea: float | None = None
        self.rlrea: float | None = None
        self.cknee: float | None = None
        self.psi0: float | None = None
        self.xmair: float | None = None
        self.smoothfac: float | None = None
        self.Lwidth: float | None = None
        self.PsiresA: float | None = None
        self.PsiresB: float | None = None
        self.PsiresC: float | None = None
        self.Bg: float | None = None
        self.Xe: float | None = None
        self.Re: float | None = None
        self.X0toX1: float | None = None
        self.R0toR1: float | None = None
        self.B0toB1: float | None = None
        self.G0toG1: float | None = None
        self.acost: float | None = None
        self.availFactor: float | None = None
        self.GPSlat: float | None = None
        self.GPSlon: float | None = None
        self.penaltyCosts: float | None = None
        self.curativeCosts: float | None = None
        self.switchOnCosts: float | None = None
        self.switchOffCosts: float | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None
        self.fcharL: str | None = None
        self.fcharR: str | None = None
        self.fcharC: str | None = None
        self.fcharL0: str | None = None
        self.fcharR0: str | None = None
        self.fcharC0: str | None = None
        self.fcharC1: str | None = None
        self.fcharC2: str | None = None
        self.fcharRp: str | None = None
        self.doc_id: str | None = None
        self.root_id: str | None = None
        self.cimRdfId: str | None = None
        self.desc: str | None = None
        self.sOpComment: str | None = None
        self.pfd_vectors: dict[str, list[float]] = dict()

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> "ElmShnt":
        """Read the shunt and its exported tap matrix.

        :param line: Raw DGS row.
        :param header_map: DGS field-to-column mapping.
        :return: Parsed shunt.
        """
        obj: ElmShnt = super().parse_line(line, header_map)
        parts: List[str] = split_dgs_line(line)
        if "mTaps:SIZEROW" in header_map:
            obj.mTaps = parse_dgs_real_matrix(parts, header_map, "mTaps")
            obj.pfd_matrix_columns["mTaps"] = bounded_dgs_matrix_columns(parts, header_map, "mTaps")
        else:
            pass
        for name in obj.pfd_vector_names:
            if f"{name}:SIZEROW" in header_map:
                obj.pfd_vectors[name] = parse_dgs_bounded_float_vector(parts, header_map, name, len(header_map))
            else:
                pass
        return obj
