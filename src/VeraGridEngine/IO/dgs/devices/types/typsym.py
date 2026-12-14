# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_bounded_float_vector, parse_dgs_float_vector, split_dgs_line



class TypSym(DGSElement):
    pfd_vector_names = ('curTab', 'xlTab', 'satv', 'satse', 'satvq', 'satseq')
    __slots__ = (
        "ID", "loc_name", "fold_id", "sgn", "ugn", "cosn", "xd", "xq", "model_inp",
        "xdsss", "xstr", "rstr", "xdsat", "satur", "sg10", "sg12",
        "sg10q", "sg12q", "isat", "isat_salient", "iusesat",
        "speed_variation_mode", "saturation_smoothing_factor",
        "saturation_voltage_points", "saturation_excitation_points",
        "saturation_q_voltage_points", "saturation_q_excitation_points",
        "Q_min", "Q_max", "q_min", "q_max", "for_name", "nphase",
        "nslty", "x0sy", "r0sy", "x2sy", "r2sy", "iopt_data", "xds",
        "xqs", "xl", "xdss", "xqss", "xrl", "xrlq", "tds", "tqs",
        "tdss", "tqss", "tag", "calculated_tag", "dpu", "dkd", "dpe",
        "chr_name",
        "dat_src",
        "gnrl_modby",
        "bname",
        "manuf",
        "appr_modby",
        "iner_inp",
        "iSchemeStatus",
        "i_condenser",
        "iTdcManual",
        "iamort",
        "iturbo",
        "iuseXdk",
        "i_trans",
        "i_xl",
        "appr_status",
        "i_speedD",
        "polepairs",
        "i_extModel",
        "i_exactConv",
        "i_xme2",
        "Tdc",
        "Ikd",
        "xtor",
        "rgf",
        "curk",
        "curk1p",
        "curk2p",
        "tds0",
        "tqs0",
        "tdss0",
        "tqss0",
        "depSmoothFac",
        "slipmin",
        "frequ",
        "iinrush",
        "Tinrush",
        "Tcold",
        "Thot",
        "kw",
        "xad",
        "xaq",
        "xrl2d",
        "x1d",
        "r1d",
        "x2d",
        "r2d",
        "xfd",
        "rfd",
        "x1q",
        "r1q",
        "x2q",
        "r2q",
        "x3q",
        "r3q",
        "t1d",
        "t2d",
        "t3d",
        "t4d",
        "t5d",
        "t6d",
        "t7d",
        "t8d",
        "t1q",
        "t2q",
        "t3q",
        "t4q",
        "t5q",
        "t6q",
        "x1dc",
        "x1de",
        "r1de",
        "xfde",
        "rfde",
        "x1qc",
        "x1qe",
        "r1qe",
        "psim",
        "gnrl_modif",
        "appr_modif",
        "fcharrstr",
        "fcharlss",
        "fcharr2",
        "fcharl2",
        "fcharr0",
        "fcharl0",
        "doc_id",
        "root_id",
        "typemetadata_version",
        "typemetadata_key",
        "typemetadata_changeLog",
        "desc",
        "pfd_vectors",
    )
    element_type = 'TypSym'

    # We comment out the dynamic stuff because it will trigger errors at import
    properties_list = [
        DgsProperty('ID', 'a:40', 'Unique identifier for DGS file', py_name='ID'),
        DgsProperty('loc_name', 'a:40', 'Name', py_name='loc_name'),
        DgsProperty('fold_id', 'p', 'In Folder', py_name='fold_id'),
        DgsProperty('model_inp', 'a:8', 'Electrical model: cls or det', py_name='model_inp', optional=True),
        DgsProperty('sgn', 'r', 'Rated Apparent Power in MVA', py_name='sgn'),
        DgsProperty('ugn', 'r', 'Rated voltage in kV', py_name='ugn'),
        DgsProperty('cosn', 'r', 'Rated Power Factor', py_name='cosn'),
        DgsProperty('xd', 'r', 'Synchronous d-Axis Reactance in p.u.', py_name='xd'),
        DgsProperty('xq', 'r', 'Synchronous q-Axis Reactance in p.u.', py_name='xq'),
        DgsProperty('xdsss', 'r', 'Subtransient d-Axis Reactance in p.u.', py_name='xdsss'),
        DgsProperty('xstr', 'r', 'PowerFactory short-circuit reactance in p.u.', py_name='xstr', optional=True),
        DgsProperty('rstr', 'r', 'Stator Resistance in p.u.', py_name='rstr'),
        DgsProperty('xdsat', 'r', 'Saturated d-Axis Reactance in p.u.', py_name='xdsat'),
        DgsProperty('satur', 'i', 'Magnetic Saturation Enabled', py_name='satur'),
        DgsProperty('sg10', 'r', 'd-axis saturation at 1.0 p.u. flux', py_name='sg10', optional=True),
        DgsProperty('sg12', 'r', 'd-axis saturation at 1.2 p.u. flux', py_name='sg12', optional=True),
        DgsProperty('sg10q', 'r', 'q-axis saturation at 1.0 p.u. flux', py_name='sg10q', optional=True),
        DgsProperty('sg12q', 'r', 'q-axis saturation at 1.2 p.u. flux', py_name='sg12q', optional=True),
        DgsProperty('isat', 'i', 'RMS main-flux curve: 0 none, 1 quadratic, 2 table, 3 exponential', py_name='isat', optional=True),
        DgsProperty('isatSalient', 'i', 'Salient-pole saturation axis mode', py_name='isat_salient', optional=True),
        DgsProperty('iusesat', 'i', 'Use saturated reactance value selector', py_name='iusesat', optional=True),
        DgsProperty(
            'i_speedVar',
            'i',
            'Rotor-speed treatment in stator-voltage equations',
            py_name='speed_variation_mode',
            optional=True,
        ),
        DgsProperty(
            'smoothFac',
            'r',
            'Main-flux saturation table smoothing factor',
            py_name='saturation_smoothing_factor',
            optional=True,
        ),
        DgsProperty('Q_min', 'r', 'Minimum Reactive Power Capability in MVAr', py_name='Q_min'),
        DgsProperty('Q_max', 'r', 'Maximum Reactive Power Capability in MVAr', py_name='Q_max'),
        DgsProperty('q_min', 'r', 'Minimum Reactive Power Limit in pu on machine nominal MVA', py_name='q_min'),
        DgsProperty('q_max', 'r', 'Maximum Reactive Power Limit in pu on machine nominal MVA', py_name='q_max'),
        DgsProperty('for_name', 'a:50', 'Foreign Key', py_name='for_name'),
        DgsProperty('nphase', 'i', 'Number of Phases', py_name='nphase'),
        DgsProperty('nslty', 'i', 'Connection:D:Y:YN', py_name='nslty', optional=True),
        DgsProperty('x0sy', 'r', 'Zero-Sequence Reactance in p.u.', py_name='x0sy', optional=True),
        DgsProperty('r0sy', 'r', 'Zero-Sequence Resistance in p.u.', py_name='r0sy', optional=True),
        DgsProperty('x2sy', 'r', 'Negative-Sequence Reactance in p.u.', py_name='x2sy', optional=True),
        DgsProperty('r2sy', 'r', 'Negative-Sequence Resistance in p.u.', py_name='r2sy', optional=True),
        DgsProperty('iopt_data', 'i', 'Machine Data Option Code', py_name='iopt_data'),
        DgsProperty('xds', 'r', 'Transient d-Axis Reactance in p.u.', py_name='xds'),
        DgsProperty('xqs', 'r', 'Transient q-Axis Reactance in p.u.', py_name='xqs'),
        DgsProperty('xl', 'r', 'Leakage Reactance in p.u.', py_name='xl'),
        DgsProperty('xdss', 'r', 'Subtransient d-Axis Reactance in p.u.', py_name='xdss'),
        DgsProperty('xqss', 'r', 'Subtransient q-Axis Reactance in p.u.', py_name='xqss'),
        DgsProperty(
            'xrl',
            'r',
            'Coupling reactance between field and d-axis damper windings in p.u.',
            py_name='xrl',
            optional=True,
        ),
        DgsProperty('xrlq', 'r', 'q-Axis Damper Leakage Reactance in p.u.', py_name='xrlq'),
        DgsProperty('tds', 'r', 'Short-circuit transient time constant d-axis in s', py_name='tds'),
        DgsProperty('tqs', 'r', 'Short-circuit transient time constant q-axis in s', py_name='tqs'),
        DgsProperty('tdss', 'r', 'Short-circuit subtransient time constant d-axis in s', py_name='tdss'),
        DgsProperty('tqss', 'r', 'Short-circuit subtransient time constant q-axis in s', py_name='tqss'),
        DgsProperty(
            'tag',
            'r',
            'Acceleration time constant rated to active power in s',
            py_name='tag',
            optional=True,
        ),
        DgsProperty(
            'c:tag',
            'r',
            'Calculated acceleration time constant rated to active power in s',
            py_name='calculated_tag',
            optional=True,
        ),
        DgsProperty(
            'dpu',
            'r',
            'Turbine shaft friction torque coefficient in p.u.',
            py_name='dpu',
            optional=True,
        ),
        DgsProperty(
            'dkd',
            'r',
            'Damping torque coefficient in p.u.',
            py_name='dkd',
            optional=True,
        ),
        DgsProperty(
            'dpe',
            'r',
            'Power-based damping coefficient in p.u.',
            py_name='dpe',
            optional=True,
        ),
        DgsExactOptionalProperty("chr_name", "a:40", "Stored TypSym field chr_name", py_name="chr_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored TypSym field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored TypSym field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("bname", "a:20", "Stored TypSym field bname", py_name="bname", optional=True),
        DgsExactOptionalProperty("manuf", "a:40", "Stored TypSym field manuf", py_name="manuf", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored TypSym field appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("iner_inp", "a:6", "Stored TypSym field iner_inp", py_name="iner_inp", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored TypSym field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("i_condenser", "i", "Stored TypSym field i_condenser", py_name="i_condenser", optional=True),
        DgsExactOptionalProperty("iTdcManual", "i", "Stored TypSym field iTdcManual", py_name="iTdcManual", optional=True),
        DgsExactOptionalProperty("iamort", "i", "Stored TypSym field iamort", py_name="iamort", optional=True),
        DgsExactOptionalProperty("iturbo", "i", "Stored TypSym field iturbo", py_name="iturbo", optional=True),
        DgsExactOptionalProperty("iuseXdk", "i", "Stored TypSym field iuseXdk", py_name="iuseXdk", optional=True),
        DgsExactOptionalProperty("i_trans", "i", "Stored TypSym field i_trans", py_name="i_trans", optional=True),
        DgsExactOptionalProperty("i_xl", "i", "Stored TypSym field i_xl", py_name="i_xl", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored TypSym field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("i_speedD", "i", "Stored TypSym field i_speedD", py_name="i_speedD", optional=True),
        DgsExactOptionalProperty("polepairs", "i", "Stored TypSym field polepairs", py_name="polepairs", optional=True),
        DgsExactOptionalProperty("i_extModel", "i", "Stored TypSym field i_extModel", py_name="i_extModel", optional=True),
        DgsExactOptionalProperty("i_exactConv", "i", "Stored TypSym field i_exactConv", py_name="i_exactConv", optional=True),
        DgsExactOptionalProperty("i_xme2", "i", "Stored TypSym field i_xme2", py_name="i_xme2", optional=True),
        DgsExactOptionalProperty("Tdc", "r", "Stored TypSym field Tdc", py_name="Tdc", optional=True),
        DgsExactOptionalProperty("Ikd", "r", "Stored TypSym field Ikd", py_name="Ikd", optional=True),
        DgsExactOptionalProperty("xtor", "r", "Stored TypSym field xtor", py_name="xtor", optional=True),
        DgsExactOptionalProperty("rgf", "r", "Stored TypSym field rgf", py_name="rgf", optional=True),
        DgsExactOptionalProperty("curk", "r", "Stored TypSym field curk", py_name="curk", optional=True),
        DgsExactOptionalProperty("curk1p", "r", "Stored TypSym field curk1p", py_name="curk1p", optional=True),
        DgsExactOptionalProperty("curk2p", "r", "Stored TypSym field curk2p", py_name="curk2p", optional=True),
        DgsExactOptionalProperty("tds0", "r", "Stored TypSym field tds0", py_name="tds0", optional=True),
        DgsExactOptionalProperty("tqs0", "r", "Stored TypSym field tqs0", py_name="tqs0", optional=True),
        DgsExactOptionalProperty("tdss0", "r", "Stored TypSym field tdss0", py_name="tdss0", optional=True),
        DgsExactOptionalProperty("tqss0", "r", "Stored TypSym field tqss0", py_name="tqss0", optional=True),
        DgsExactOptionalProperty("depSmoothFac", "r", "Stored TypSym field depSmoothFac", py_name="depSmoothFac", optional=True),
        DgsExactOptionalProperty("slipmin", "r", "Stored TypSym field slipmin", py_name="slipmin", optional=True),
        DgsExactOptionalProperty("frequ", "r", "Stored TypSym field frequ", py_name="frequ", optional=True),
        DgsExactOptionalProperty("iinrush", "r", "Stored TypSym field iinrush", py_name="iinrush", optional=True),
        DgsExactOptionalProperty("Tinrush", "r", "Stored TypSym field Tinrush", py_name="Tinrush", optional=True),
        DgsExactOptionalProperty("Tcold", "r", "Stored TypSym field Tcold", py_name="Tcold", optional=True),
        DgsExactOptionalProperty("Thot", "r", "Stored TypSym field Thot", py_name="Thot", optional=True),
        DgsExactOptionalProperty("kw", "r", "Stored TypSym field kw", py_name="kw", optional=True),
        DgsExactOptionalProperty("xad", "r", "Stored TypSym field xad", py_name="xad", optional=True),
        DgsExactOptionalProperty("xaq", "r", "Stored TypSym field xaq", py_name="xaq", optional=True),
        DgsExactOptionalProperty("xrl2d", "r", "Stored TypSym field xrl2d", py_name="xrl2d", optional=True),
        DgsExactOptionalProperty("x1d", "r", "Stored TypSym field x1d", py_name="x1d", optional=True),
        DgsExactOptionalProperty("r1d", "r", "Stored TypSym field r1d", py_name="r1d", optional=True),
        DgsExactOptionalProperty("x2d", "r", "Stored TypSym field x2d", py_name="x2d", optional=True),
        DgsExactOptionalProperty("r2d", "r", "Stored TypSym field r2d", py_name="r2d", optional=True),
        DgsExactOptionalProperty("xfd", "r", "Stored TypSym field xfd", py_name="xfd", optional=True),
        DgsExactOptionalProperty("rfd", "r", "Stored TypSym field rfd", py_name="rfd", optional=True),
        DgsExactOptionalProperty("x1q", "r", "Stored TypSym field x1q", py_name="x1q", optional=True),
        DgsExactOptionalProperty("r1q", "r", "Stored TypSym field r1q", py_name="r1q", optional=True),
        DgsExactOptionalProperty("x2q", "r", "Stored TypSym field x2q", py_name="x2q", optional=True),
        DgsExactOptionalProperty("r2q", "r", "Stored TypSym field r2q", py_name="r2q", optional=True),
        DgsExactOptionalProperty("x3q", "r", "Stored TypSym field x3q", py_name="x3q", optional=True),
        DgsExactOptionalProperty("r3q", "r", "Stored TypSym field r3q", py_name="r3q", optional=True),
        DgsExactOptionalProperty("t1d", "r", "Stored TypSym field t1d", py_name="t1d", optional=True),
        DgsExactOptionalProperty("t2d", "r", "Stored TypSym field t2d", py_name="t2d", optional=True),
        DgsExactOptionalProperty("t3d", "r", "Stored TypSym field t3d", py_name="t3d", optional=True),
        DgsExactOptionalProperty("t4d", "r", "Stored TypSym field t4d", py_name="t4d", optional=True),
        DgsExactOptionalProperty("t5d", "r", "Stored TypSym field t5d", py_name="t5d", optional=True),
        DgsExactOptionalProperty("t6d", "r", "Stored TypSym field t6d", py_name="t6d", optional=True),
        DgsExactOptionalProperty("t7d", "r", "Stored TypSym field t7d", py_name="t7d", optional=True),
        DgsExactOptionalProperty("t8d", "r", "Stored TypSym field t8d", py_name="t8d", optional=True),
        DgsExactOptionalProperty("t1q", "r", "Stored TypSym field t1q", py_name="t1q", optional=True),
        DgsExactOptionalProperty("t2q", "r", "Stored TypSym field t2q", py_name="t2q", optional=True),
        DgsExactOptionalProperty("t3q", "r", "Stored TypSym field t3q", py_name="t3q", optional=True),
        DgsExactOptionalProperty("t4q", "r", "Stored TypSym field t4q", py_name="t4q", optional=True),
        DgsExactOptionalProperty("t5q", "r", "Stored TypSym field t5q", py_name="t5q", optional=True),
        DgsExactOptionalProperty("t6q", "r", "Stored TypSym field t6q", py_name="t6q", optional=True),
        DgsExactOptionalProperty("x1dc", "r", "Stored TypSym field x1dc", py_name="x1dc", optional=True),
        DgsExactOptionalProperty("x1de", "r", "Stored TypSym field x1de", py_name="x1de", optional=True),
        DgsExactOptionalProperty("r1de", "r", "Stored TypSym field r1de", py_name="r1de", optional=True),
        DgsExactOptionalProperty("xfde", "r", "Stored TypSym field xfde", py_name="xfde", optional=True),
        DgsExactOptionalProperty("rfde", "r", "Stored TypSym field rfde", py_name="rfde", optional=True),
        DgsExactOptionalProperty("x1qc", "r", "Stored TypSym field x1qc", py_name="x1qc", optional=True),
        DgsExactOptionalProperty("x1qe", "r", "Stored TypSym field x1qe", py_name="x1qe", optional=True),
        DgsExactOptionalProperty("r1qe", "r", "Stored TypSym field r1qe", py_name="r1qe", optional=True),
        DgsExactOptionalProperty("psim", "r", "Stored TypSym field psim", py_name="psim", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored TypSym field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored TypSym field appr_modif", py_name="appr_modif", optional=True),
        DgsProperty("fcharrstr", "p", "Stored TypSym reference fcharrstr", py_name="fcharrstr", optional=True),
        DgsProperty("fcharlss", "p", "Stored TypSym reference fcharlss", py_name="fcharlss", optional=True),
        DgsProperty("fcharr2", "p", "Stored TypSym reference fcharr2", py_name="fcharr2", optional=True),
        DgsProperty("fcharl2", "p", "Stored TypSym reference fcharl2", py_name="fcharl2", optional=True),
        DgsProperty("fcharr0", "p", "Stored TypSym reference fcharr0", py_name="fcharr0", optional=True),
        DgsProperty("fcharl0", "p", "Stored TypSym reference fcharl0", py_name="fcharl0", optional=True),
        DgsProperty("doc_id", "p", "Stored TypSym reference doc_id", py_name="doc_id", optional=True),
        DgsProperty("root_id", "p", "Stored TypSym reference root_id", py_name="root_id", optional=True),
        DgsExactOptionalProperty("typemetadata_version", "a:2048", "Stored TypSym typemetadata_version", py_name="typemetadata_version", optional=True),
        DgsExactOptionalProperty("typemetadata_key", "a:2048", "Stored TypSym typemetadata_key", py_name="typemetadata_key", optional=True),
        DgsExactOptionalProperty("typemetadata_changeLog", "a:2048", "Stored TypSym typemetadata_changeLog", py_name="typemetadata_changeLog", optional=True),
        DgsExactOptionalProperty("desc", "a:2048", "Stored TypSym desc", py_name="desc", optional=True),
    ]

    def __init__(self) -> None:
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.model_inp: str | None = None
        self.sgn: float = 0.1
        self.ugn: float = 0.0
        self.cosn: float = 0.0
        self.xd: float = 0.0
        self.xq: float = 0.0
        self.xdsss: float = 0.0
        # Preserve column presence separately from an explicit zero.  The
        # conservative short-circuit mapping still prefers the documented
        # saturated subtransient reactance ``xdsss``.
        self.xstr: float | None = None
        self.rstr: float = 0.0
        self.xdsat: float = 0.0
        self.satur: int = 0
        self.sg10: float | None = None
        self.sg12: float | None = None
        self.sg10q: float | None = None
        self.sg12q: float | None = None
        self.isat: int | None = None
        self.isat_salient: int | None = None
        self.iusesat: int | None = None
        self.speed_variation_mode: int | None = None
        self.saturation_smoothing_factor: float | None = None
        self.saturation_voltage_points: List[float | None] = list()
        self.saturation_excitation_points: List[float | None] = list()
        self.saturation_q_voltage_points: List[float | None] = list()
        self.saturation_q_excitation_points: List[float | None] = list()
        self.Q_min: float = 0.0
        self.Q_max: float = 0.0
        self.q_min: float = 0.0
        self.q_max: float = 0.0
        self.for_name: str = ""
        self.nphase: int = 3
        self.nslty: int | None = None
        self.x0sy: float | None = None
        self.r0sy: float | None = None
        self.x2sy: float | None = None
        self.r2sy: float | None = None
        self.iopt_data: int = 0
        self.xds: float = 0.0
        self.xqs: float = 0.0
        self.xl: float = 0.0
        self.xdss: float = 0.0
        self.xqss: float = 0.0
        self.xrl: float | None = None
        self.xrlq: float = 0.0
        self.tds: float = 0.0
        self.tqs: float = 0.0
        self.tdss: float = 0.0
        self.tqss: float = 0.0
        self.tag: float | None = None
        self.calculated_tag: float | None = None
        self.dpu: float | None = None
        self.dkd: float | None = None
        self.dpe: float | None = None
        self.chr_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.bname: str | None = None
        self.manuf: str | None = None
        self.appr_modby: str | None = None
        self.iner_inp: str | None = None
        self.iSchemeStatus: int | None = None
        self.i_condenser: int | None = None
        self.iTdcManual: int | None = None
        self.iamort: int | None = None
        self.iturbo: int | None = None
        self.iuseXdk: int | None = None
        self.i_trans: int | None = None
        self.i_xl: int | None = None
        self.appr_status: int | None = None
        self.i_speedD: int | None = None
        self.polepairs: int | None = None
        self.i_extModel: int | None = None
        self.i_exactConv: int | None = None
        self.i_xme2: int | None = None
        self.Tdc: float | None = None
        self.Ikd: float | None = None
        self.xtor: float | None = None
        self.rgf: float | None = None
        self.curk: float | None = None
        self.curk1p: float | None = None
        self.curk2p: float | None = None
        self.tds0: float | None = None
        self.tqs0: float | None = None
        self.tdss0: float | None = None
        self.tqss0: float | None = None
        self.depSmoothFac: float | None = None
        self.slipmin: float | None = None
        self.frequ: float | None = None
        self.iinrush: float | None = None
        self.Tinrush: float | None = None
        self.Tcold: float | None = None
        self.Thot: float | None = None
        self.kw: float | None = None
        self.xad: float | None = None
        self.xaq: float | None = None
        self.xrl2d: float | None = None
        self.x1d: float | None = None
        self.r1d: float | None = None
        self.x2d: float | None = None
        self.r2d: float | None = None
        self.xfd: float | None = None
        self.rfd: float | None = None
        self.x1q: float | None = None
        self.r1q: float | None = None
        self.x2q: float | None = None
        self.r2q: float | None = None
        self.x3q: float | None = None
        self.r3q: float | None = None
        self.t1d: float | None = None
        self.t2d: float | None = None
        self.t3d: float | None = None
        self.t4d: float | None = None
        self.t5d: float | None = None
        self.t6d: float | None = None
        self.t7d: float | None = None
        self.t8d: float | None = None
        self.t1q: float | None = None
        self.t2q: float | None = None
        self.t3q: float | None = None
        self.t4q: float | None = None
        self.t5q: float | None = None
        self.t6q: float | None = None
        self.x1dc: float | None = None
        self.x1de: float | None = None
        self.r1de: float | None = None
        self.xfde: float | None = None
        self.rfde: float | None = None
        self.x1qc: float | None = None
        self.x1qe: float | None = None
        self.r1qe: float | None = None
        self.psim: float | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None
        self.fcharrstr: str | None = None
        self.fcharlss: str | None = None
        self.fcharr2: str | None = None
        self.fcharl2: str | None = None
        self.fcharr0: str | None = None
        self.fcharl0: str | None = None
        self.doc_id: str | None = None
        self.root_id: str | None = None
        self.typemetadata_version: str | None = None
        self.typemetadata_key: str | None = None
        self.typemetadata_changeLog: str | None = None
        self.desc: str | None = None
        self.pfd_vectors: dict[str, list[float]] = dict()

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> "TypSym":
        """Parse scalar machine data and variable-size saturation curves.

        :param line: Raw DGS row.
        :param header_map: DGS field-to-column mapping.
        :return: Parsed synchronous-machine type.
        """
        parts: List[str] = split_dgs_line(line)
        obj: TypSym = super().parse_line(line, header_map)
        # Retain aligned flux/excitation point pairs.  Empty vector positions
        # are significant because compacting one side corrupts the curve.
        obj.saturation_voltage_points = parse_dgs_float_vector(parts, header_map, 'satv')
        obj.saturation_excitation_points = parse_dgs_float_vector(parts, header_map, 'satse')
        obj.saturation_q_voltage_points = parse_dgs_float_vector(parts, header_map, 'satvq')
        obj.saturation_q_excitation_points = parse_dgs_float_vector(parts, header_map, 'satseq')
        for name in obj.pfd_vector_names:
            if f"{name}:SIZEROW" in header_map:
                obj.pfd_vectors[name] = parse_dgs_bounded_float_vector(parts, header_map, name, len(header_map))
            else:
                pass
        return obj
