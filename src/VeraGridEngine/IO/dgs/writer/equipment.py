# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.branches.elmtr2 import ElmTr2
from VeraGridEngine.IO.dgs.devices.branches.elmtr3 import ElmTr3
from VeraGridEngine.IO.dgs.devices.graphics.intgrf import IntGrf
from VeraGridEngine.IO.dgs.devices.injections.elmgenstat import ElmGenstat
from VeraGridEngine.IO.dgs.devices.injections.elmlod import ElmLod
from VeraGridEngine.IO.dgs.devices.injections.elmshnt import ElmShnt
from VeraGridEngine.IO.dgs.devices.injections.elmsvs import ElmSvs
from VeraGridEngine.IO.dgs.devices.injections.elmsym import ElmSym
from VeraGridEngine.IO.dgs.devices.injections.elmxnet import ElmXnet
from VeraGridEngine.IO.dgs.devices.substations.elmterm import ElmTerm
from VeraGridEngine.IO.dgs.devices.types.typlne import TypLne
from VeraGridEngine.IO.dgs.devices.types.typsym import TypSym
from VeraGridEngine.IO.dgs.devices.types.typtr2 import TypTr2
from VeraGridEngine.IO.dgs.devices.types.typtr3 import TypTr3
import math
from typing import List, Tuple

import numpy as np

import VeraGridEngine.Devices as dev
from VeraGridEngine.basic_structures import Logger

from VeraGridEngine.enumerations import ExternalGridMode, TapChangerTypes, TapModuleControl, ShuntControlMode, GeneratorControlMode

from VeraGridEngine.IO.dgs.writer.common import (
    SQRT3,
    winding_type_to_pf_code,
    get_tap_phase_step_angle,
    get_table_tap_law,
    get_tr3_winding_tap_fields_from_vgrid,
    get_transformer3w_side_sort_key,
    get_line_export_length,
)


def build_sequence_line_type_from_branch(
        line: dev.Line,
        new_id: str,
        sbase_mva: float,
        t: int | None,
        scn_idx: int,
) -> TypLne:
    """
    Build a DGS line type from a VeraGrid line object.

    :param line: VeraGrid line
    :param new_id: DGS type ID
    :param sbase_mva: Circuit base power in MVA
    :param t: Optional time index
    :return: DGS line type
    """
    export_length: float = get_line_export_length(line=line)
    line_voltage_kv: float = float(line.get_max_bus_nominal_voltage())
    rated_current_ka: float = 1.0

    line_rate_mva: float = float(line.get_rate_at(t, scn_idx=scn_idx))
    if line_voltage_kv > 0.0 and line_rate_mva > 0.0:
        rated_current_ka = line_rate_mva / (SQRT3 * line_voltage_kv)
    else:
        pass

    sequence_line = dev.SequenceLineType(
        name=f"{line.name}_type",
        Imax=rated_current_ka,
        Vnom=line_voltage_kv,
        R=float(line.R) / export_length,
        X=float(line.X) / export_length,
        B=float(line.B) / export_length,
        R0=float(line.R0) / export_length,
        X0=float(line.X0) / export_length,
        B0=float(line.B0) / export_length,
    )

    if line_voltage_kv > 0.0 and float(sbase_mva) > 0.0:
        zbase: float = (line_voltage_kv * line_voltage_kv) / float(sbase_mva)
        ybase: float = 1.0 / zbase

        sequence_line.R *= zbase
        sequence_line.X *= zbase
        sequence_line.R0 *= zbase
        sequence_line.X0 *= zbase
        sequence_line.B *= ybase * 1e6
        sequence_line.B0 *= ybase * 1e6
    else:
        pass

    return convert_sequence_line(seq=sequence_line, new_id=new_id)


def convert_bus(bus: dev.Bus, new_id: str, t: int | None,
                scn_idx: int) -> ElmTerm:
    """

    :param bus:
    :param new_id:
    :param t:
    :return:
    """
    elm_term = ElmTerm()
    elm_term.ID = new_id
    elm_term.loc_name = bus.name
    elm_term.uknom = bus.Vnom
    elm_term.unknom = bus.Vnom / SQRT3
    elm_term.vtarget = float(bus.Vm0)
    elm_term.outserv = 0 if bus.get_active_at(t, scn_idx=scn_idx) else 1

    if bus.get_is_slack_at(t, scn_idx=scn_idx):
        elm_term.bustp = "SL"
    else:
        pass

    return elm_term


def convert_bus_graphic(elm_term, bus: dev.Bus, new_id: str) -> IntGrf:
    """

    :param elm_term:
    :param bus:
    :param new_id:
    :return:
    """
    # opcional: IntGrf para posición
    int_grf = IntGrf()
    int_grf.ID = new_id
    int_grf.pDataObj = elm_term.ID
    int_grf.rCenterX = bus.x
    int_grf.rCenterY = bus.y

    return int_grf


def convert_shunt(shunt: dev.Shunt, new_id: str, ushnm_kv: float, t: int | None,
                  scn_idx: int) -> ElmShnt:
    """
    Export VeraGrid fixed Shunt to PowerFactory ElmShnt.

    VeraGrid:
      - G in MW @ v=1 p.u.
      - B in MVAr @ v=1 p.u. (positive capacitive, negative inductive)

    DGS (ElmShnt) fields used by our importer:
      - shtype: 1 reactor, 2 capacitor
      - qtotn: total rated MVAr magnitude (usually stored as magnitude in PF)
      - qcapn/ncapa (capacitor steps) and qrean (reactor) as fallback
    """
    e = ElmShnt()
    e.ID = new_id
    e.loc_name = shunt.name

    g_mw = float(shunt.get_G_at(t, scn_idx=scn_idx))
    b_mvar = float(shunt.get_B_at(t, scn_idx=scn_idx))

    # Nominal voltage of the connection bus (kV)
    e.ushnm = float(ushnm_kv)

    # Technology / type (match typical PF export style)
    e.ctech = 1

    # Capacitor vs reactor (sign convention)
    if b_mvar >= 0.0:
        e.shtype = 2  # capacitor
        e.qcapn = abs(b_mvar)
        e.ncapx = 1
        e.ncapa = 1
        e.qrean = 0.0
    else:
        e.shtype = 1  # reactor
        e.qcapn = 0.0
        e.ncapx = 1
        e.ncapa = 1
        e.qrean = abs(b_mvar)

    # Total MVAr magnitude (importer prefers this when != 0)
    e.qtotn = abs(b_mvar)

    # Fixed shunt (not switchable by default)
    e.iswitch = 0

    # Frequency (optional but sane)
    e.fres = 50.0

    # Active losses are not represented in this common PF DGS shunt model.
    e.greaf0 = 0.0
    e.grea = 0.0

    if b_mvar > 0.0:
        if abs(b_mvar) > 1e-12:
            e.tandc = abs(g_mw) / abs(b_mvar)
        else:
            e.tandc = 0.0
    else:
        e.tandc = 0.0
        if abs(g_mw) > 1e-12:
            e.grea = abs(b_mvar) / abs(g_mw)
        else:
            e.grea = 0.0

    e.outserv = 0 if shunt.get_active_at(t, scn_idx=scn_idx) else 1
    return e


def convert_load(load: dev.Load, new_id: str, t: int | None,
                 scn_idx: int) -> ElmLod:
    """

    :param load:
    :param new_id:
    :param t:
    :return:
    """
    e = ElmLod()
    e.ID = new_id
    e.loc_name = load.name
    e.plini = float(load.get_P_at(t, scn_idx=scn_idx))
    e.qlini = float(load.get_Q_at(t, scn_idx=scn_idx))
    e.scale0 = 1.0
    e.outserv = 0 if load.get_active_at(t, scn_idx=scn_idx) else 1

    return e


def convert_static_gen(stagen: dev.StaticGenerator, new_id: str, t: int | None,
                       scn_idx: int) -> ElmGenstat:
    """

    :param stagen:
    :param new_id:
    :param t:
    :return:
    """
    e = ElmGenstat()
    e.ID = new_id
    e.loc_name = stagen.name
    e.pgini = float(stagen.get_P_at(t, scn_idx=scn_idx))
    e.qgini = float(stagen.get_Q_at(t, scn_idx=scn_idx))
    e.scale0 = 1.0
    e.outserv = 0 if stagen.get_active_at(t, scn_idx=scn_idx) else 1
    e.ngnum = 1
    e.cosn = stagen.get_Pf_at(t, scn_idx=scn_idx)
    e.sgn = stagen.Snom if stagen.Snom > 0 else 9999.0

    return e


def convert_gen_to_static_gen(gen: dev.Generator, new_id: str, t: int | None,
                              scn_idx: int) -> ElmGenstat:
    """

    :param gen:
    :param new_id:
    :param t:
    :return:
    """
    e = ElmGenstat()
    e.ID = new_id
    e.loc_name = gen.name
    e.pgini = float(gen.get_P_at(t, scn_idx=scn_idx))
    e.qgini = float(gen.get_Q_at(t, scn_idx=scn_idx))
    e.scale0 = 1.0
    e.outserv = 0 if gen.get_active_at(t, scn_idx=scn_idx) else 1
    e.ngnum = 1
    e.cosn = gen.get_Pf_at(t, scn_idx=scn_idx)
    e.sgn = gen.Snom if gen.Snom > 0 else 9999.0

    return e


def convert_battery(batt: dev.Battery, new_id: str, t: int | None,
                    scn_idx: int) -> ElmGenstat:
    """

    :param batt:
    :param new_id:
    :param t:
    :return:
    """
    e = ElmGenstat()
    e.ID = new_id
    e.loc_name = batt.name
    e.pgini = float(batt.get_P_at(t, scn_idx=scn_idx))
    e.qgini = float(batt.get_Q_at(t, scn_idx=scn_idx))
    e.scale0 = 1.0
    e.outserv = 0 if batt.get_active_at(t, scn_idx=scn_idx) else 1
    e.cCategory = "stor"
    e.ngnum = 1
    e.cosn = batt.get_Pf_at(t, scn_idx=scn_idx)
    e.sgn = batt.Snom if batt.Snom > 0 else 9999.0

    return e


def convert_generator(gen: dev.Generator, tpe_new_id: str, new_id: str,
                      Sbase: float, t: int | None,
                      scn_idx: int = 0) -> Tuple[TypSym, ElmSym]:
    """


    :param gen:
    :param tpe_new_id:
    :param new_id:
    :param Sbase:
    :param t:
    :param scn_idx:
    :return:
    """
    # Generate a fake TypSym
    tpe = TypSym()
    tpe.ID = tpe_new_id
    tpe.loc_name = gen.name
    tpe.ugn = gen.bus.Vnom
    tpe.cosn = gen.get_Pf_at(t, scn_idx=scn_idx)
    tpe.nphase = 3
    tpe.sgn = 0.01 if gen.Snom == 0 else gen.Snom

    e = ElmSym()
    e.ID = new_id
    e.loc_name = gen.name
    e.ngnum = 1
    e.outserv = 0 if gen.get_active_at(t, scn_idx=scn_idx) else 1
    e.pgini = gen.get_P_at(t, scn_idx=scn_idx)

    # DGS/PowerFactory convention: qgini is reactive power injection.
    q = float(gen.get_Q_at(t, scn_idx=scn_idx))

    # If Q is not stored in VeraGrid (often 0.0), approximate it from P and power factor.
    if abs(q) < 1e-12:
        p = float(e.pgini)
        pf = abs(gen.get_Pf_at(t, scn_idx=scn_idx))
        if 0.0 < pf < 1.0 and abs(p) > 0.0:
            q_abs = abs(p) * math.tan(math.acos(pf))
            q = q_abs
        else:
            pass
    else:
        pass

    e.qgini = q

    e.q_min = gen.get_Qmin_at(t, scn_idx=scn_idx) / tpe.sgn
    e.q_max = gen.get_Qmax_at(t, scn_idx=scn_idx) / tpe.sgn
    e.usetp = gen.get_Vset_at(t, scn_idx=scn_idx)
    if gen.bus is not None:
        e.ip_ctrl = 1 if gen.bus.get_is_slack_at(t, scn_idx=scn_idx) else 0
    else:
        e.ip_ctrl = 0
    e.typ_id = tpe.ID
    e.Pmin_uc = gen.get_Pmin_at(t, scn_idx=scn_idx)
    e.Pmax_uc = gen.get_Pmax_at(t, scn_idx=scn_idx)

    e.av_mode = "constv" if gen.control_mode == GeneratorControlMode.V else "constq"
    if gen.control_mode == GeneratorControlMode.QVDroop:
        slope: float = gen.k_droop * gen.get_Qmax_at(t, scn_idx=scn_idx)
        if not math.isfinite(slope) or slope <= 0.0 or gen.Snom <= 0.0 or gen.dead_band != 0.0:
            raise ValueError(f'{gen.name}: DGS voltage droop requires a positive gain/rating and zero dead band.')
        e.av_mode = "vdroop"
        e.ddroop = 100.0 * gen.Snom / slope
        e.qgini = 0.0  # VeraGrid's Vset is the zero-Q intercept, including any imported Q reference.

    return tpe, e


def convert_sequence_line(seq: dev.SequenceLineType, new_id: str) -> TypLne:
    """

    :param seq:
    :param new_id:
    :return:
    """
    typlne = TypLne()
    typlne.ID = new_id

    typlne.loc_name = seq.name
    typlne.rline = seq.R
    typlne.xline = seq.X
    typlne.bline = seq.B
    typlne.gline = seq.G

    if seq.use_conductance:
        typlne.cline = seq.Cnf
    else:
        typlne.cline = 0.0

    typlne.bline0 = seq.B0 if seq.B0 > 0 else 2 * seq.B
    typlne.gline0 = seq.G0 if seq.G0 > 0 else 2 * seq.G

    if seq.use_conductance:
        typlne.cline0 = seq.Cnf0 if seq.Cnf0 > 0 else 2 * seq.Cnf
    else:
        typlne.cline0 = 0.0

    typlne.rline0 = seq.R0 if seq.R0 > 0 else 2 * seq.R
    typlne.xline0 = seq.X0 if seq.X0 > 0 else 2 * seq.X

    typlne.uline = seq.Vnom
    typlne.sline = seq.Imax
    typlne.InomAir = seq.Imax
    typlne.aohl_ = "cab"

    return typlne


def convert_dc_cable_type(cable_type: dev.UndergroundLineType,
                          new_id: str,
                          frequency_hz: float, conductor: int = 1) -> TypLne:
    """
    Convert one Cable System DC equivalent to PowerFactory quantities.

    The DGS representation stores inductive and capacitive construction data
    as reactance and susceptance at its declared reference frequency. VeraGrid
    obtains H/km and F/km from the common Cable System DC parameter API.

    :param cable_type: Common Cable System.
    :param conductor: One-based global conductor number.
    :param new_id: Destination DGS identifier.
    :param frequency_hz: Positive DGS reference frequency in Hz.
    :return: PowerFactory DC line type.
    """
    resistance, inductance, capacitance = cable_type.get_dc_parameters(conductor)
    typlne: TypLne = TypLne()
    typlne.ID = new_id
    typlne.loc_name = cable_type.name
    typlne.uline = float(cable_type.Vnom)
    typlne.sline = float(cable_type.Imax)
    typlne.InomAir = float(cable_type.Imax)
    typlne.aohl_ = "cab"
    typlne.aohl_declared = True
    typlne.cohl_ = 0
    typlne.cohl_declared = True
    typlne.rline = resistance
    typlne.systp = 1
    typlne.nlnph = 1
    typlne.frnom = float(frequency_hz)

    has_valid_frequency: bool = (
            math.isfinite(frequency_hz)
            and frequency_hz > 0.0
    )
    if has_valid_frequency:
        angular_frequency: float = 2.0 * math.pi * frequency_hz
        typlne.xline = angular_frequency * inductance
        typlne.cline = capacitance * 1.0e6
        typlne.bline = (
                angular_frequency * capacitance * 1.0e6
        )
    else:
        typlne.xline = None
        typlne.cline = None
        typlne.bline = None
    return typlne


def build_resistive_dc_line_type(line: dev.DcLine,
                                 new_id: str,
                                 system_base_mva: float,
                                 frequency_hz: float) -> TypLne:
    """
    Build a DGS type for a resistive DC line without inventing cable energy.

    :param line: DC line without a registered physical cable template.
    :param new_id: Destination DGS identifier.
    :param system_base_mva: VeraGrid system power base in MVA.
    :param frequency_hz: DGS reference frequency in Hz.
    :return: DC line type containing resistance and blank L/C source fields.
    """
    typlne: TypLne = TypLne()
    typlne.ID = new_id
    typlne.loc_name = f"{line.name} resistive type"
    line_voltage: float = line.get_max_bus_nominal_voltage()
    line_length: float = float(line.length)
    has_valid_base: bool = (
            math.isfinite(system_base_mva)
            and system_base_mva > 0.0
            and math.isfinite(line_voltage)
            and line_voltage > 0.0
            and math.isfinite(line_length)
            and line_length > 0.0
    )
    if has_valid_base:
        impedance_base: float = line_voltage * line_voltage / system_base_mva
        typlne.rline = float(line.R) * impedance_base / line_length
        typlne.uline = line_voltage
    else:
        typlne.rline = None
        typlne.uline = None
    typlne.sline = None
    typlne.InomAir = None
    typlne.aohl_ = "cab"
    typlne.xline = None
    typlne.cline = None
    typlne.bline = None
    typlne.systp = 1
    typlne.nlnph = 1
    typlne.frnom = float(frequency_hz)
    return typlne


def convert_transformer_type(tr: dev.TransformerType, new_id: str) -> TypTr2:
    """

    :param tr:
    :param new_id:
    :return:
    """
    typtr2 = TypTr2()
    typtr2.ID = new_id

    typtr2.utrn_h = tr.HV
    typtr2.utrn_l = tr.LV
    typtr2.strn = tr.Sn
    typtr2.pcutr = tr.Pcu
    typtr2.pfe = tr.Pfe
    typtr2.curmg = tr.I0
    typtr2.uktr = tr.Vsc
    typtr2.loc_name = tr.name
    typtr2.nt2ph = 3  # 3 phase

    typtr2.tr2cn_h = winding_type_to_pf_code(tr.conn_hv)
    typtr2.tr2cn_l = winding_type_to_pf_code(tr.conn_lv)

    return typtr2


def set_tr2_tap_fields_from_vgrid(tr: dev.Transformer2W, tpe: TypTr2, e: ElmTr2, t: int | None,
                                   scn_idx: int,
                                   logger: Logger) -> None:
    """Set tap fields in TypTr2 and ElmTr2.

    This makes the exported DGS coherent with the importer (dgs_to_veragrid),
    which reconstructs tap_module from:
      - TypTr2.dutap, TypTr2.nntap0, TypTr2.ntpmn, TypTr2.ntpmx, TypTr2.tap_side, TypTr2.itapch
      - ElmTr2.nntap

    Notes:
    - VeraGrid Transformer2W exposes tap_module, tap_module_min, tap_module_max.
    - We must NOT choose step = max_dev. That makes most taps round to 0.
    - If tap_min/max look like garbage defaults, we ignore them.
    """
    # The importer takes the high voltage side from the buses
    if float(tr.bus_from.Vnom) >= float(tr.bus_to.Vnom):
        tpe.tap_side = 0
    else:
        tpe.tap_side = 1

    tap_changer = tr.tap_changer
    total_positions: int = int(tap_changer.total_positions)
    has_discrete_tap: bool = (
            tap_changer.tc_type != TapChangerTypes.NoRegulation
            or int(tap_changer.tap_position) != int(tap_changer.neutral_position)
    )

    if has_discrete_tap:
        minimum_position: int = 0
        maximum_position: int = total_positions - 1
        neutral_position: int = int(tap_changer.neutral_position)
        current_position: int = int(tap_changer.tap_position)

        tpe.itapch = 1
        tpe.ntpmn = minimum_position
        tpe.ntpmx = maximum_position
        e.nntap = current_position

        if tap_changer.tc_type in (TapChangerTypes.NoRegulation, TapChangerTypes.VoltageRegulation):
            step: float = float(tap_changer.dV)
            tap_on_to_bus: bool = False
            regulates: bool = tap_changer.tc_type == TapChangerTypes.VoltageRegulation
            if regulates and tap_changer.uses_explicit_table and total_positions > 1:
                step, neutral_position, tap_on_to_bus = get_table_tap_law(tr=tr, logger=logger)
            else:
                pass
            tpe.dutap = abs(step) * 100.0
            # PowerFactory writes a falling tap as a positive step at 180 degrees
            if step < 0.0:
                tpe.phitr = 180.0
            else:
                tpe.phitr = 0.0
            if tap_on_to_bus:
                tpe.tap_side = 1 - tpe.tap_side
            else:
                pass
            # DGS carries the position, so a module off the table at that position does not survive
            if not regulates:
                pass
            elif 0 <= current_position < total_positions and np.isclose(
                    float(tr.get_tap_module_at(t, scn_idx=scn_idx)),
                    float(tap_changer.tap_modules_array[current_position]),
                    rtol=0.0, atol=1e-9):
                pass
            else:
                logger.add_warning(msg="Tap module off its table position, the position is exported",
                                   device=tr.name, value=float(tr.get_tap_module_at(t, scn_idx=scn_idx)))
        else:
            tpe.dutap = float(tap_changer.dV) * 100.0
            tpe.phitr = get_tap_phase_step_angle(
                tc_type=tap_changer.tc_type,
                asymmetry_angle_deg=float(tap_changer.asymmetry_angle),
            )
        tpe.nntap0 = neutral_position
        return
    else:
        pass

    tap = float(tr.get_tap_module_at(t, scn_idx=scn_idx))
    tol = 1e-12
    tap_dev = abs(tap - 1.0)

    tpe.phitr = 0.0
    tpe.nntap0 = 0

    if tap_dev < tol:
        tpe.itapch = 0
        tpe.dutap = 0.0
        tpe.ntpmn = 0
        tpe.ntpmx = 0
        e.nntap = 0
        return
    else:
        pass

    step = tap_dev
    if tap < 1.0:
        neutral_position = 1
        current_position = 0
    else:
        neutral_position = 0
        current_position = 1

    tpe.itapch = 1
    tpe.dutap = float(step * 100.0)
    tpe.nntap0 = int(neutral_position)
    tpe.ntpmn = 0
    tpe.ntpmx = 1
    e.nntap = int(current_position)


def build_typtr3_and_elmtr3(
        tr3: dev.Transformer3W,
        type_id: str,
        element_id: str,
        fold_id: str,
        t: int | None,
        sbase_mva: float = 100.0,
        scn_idx: int = 0,
) -> Tuple[TypTr3, ElmTr3, List[dev.Bus]]:
    """
    Convert a VeraGrid 3W transformer into DGS ``TypTr3`` and ``ElmTr3`` objects.

    :param tr3: VeraGrid 3W transformer
    :param type_id: DGS type ID
    :param element_id: DGS element ID
    :param fold_id: Parent folder ID
    :param t: Optional profile index.
    :param sbase_mva: Network power base, MVA.
    :return: Tuple with TypTr3, ElmTr3, and the ordered buses [HV, MV, LV]
    """
    ordered_sides: List[Tuple[dev.Bus, dev.Winding, float, float, float, float, float, float]] = list()
    ordered_sides.append((tr3.bus1, tr3.winding1, float(tr3.V1), float(tr3.rate1),
                          float(tr3.Pcu12), float(tr3.Vsc12), float(tr3.Pcu31), float(tr3.Vsc31)))
    ordered_sides.append((tr3.bus2, tr3.winding2, float(tr3.V2), float(tr3.rate2),
                          float(tr3.Pcu23), float(tr3.Vsc23), float(tr3.Pcu12), float(tr3.Vsc12)))
    ordered_sides.append((tr3.bus3, tr3.winding3, float(tr3.V3), float(tr3.rate3),
                          float(tr3.Pcu31), float(tr3.Vsc31), float(tr3.Pcu23), float(tr3.Vsc23)))
    ordered_sides = sorted(ordered_sides, key=get_transformer3w_side_sort_key, reverse=True)

    bus_hv, winding_hv, rated_voltage_hv, rated_power_hv, pcu_hv, vsc_hv, _, _ = ordered_sides[0]
    bus_mv, winding_mv, rated_voltage_mv, rated_power_mv, pcu_mv, vsc_mv, _, _ = ordered_sides[1]
    bus_lv, winding_lv, rated_voltage_lv, rated_power_lv, pcu_lv, vsc_lv, _, _ = ordered_sides[2]

    typtr3 = TypTr3()
    typtr3.ID = type_id
    typtr3.loc_name = tr3.name
    typtr3.fold_id = fold_id
    typtr3.curm3 = float(tr3.I0)
    typtr3.pfe = float(tr3.Pfe)
    typtr3.utrn3_h = rated_voltage_hv
    typtr3.utrn3_m = rated_voltage_mv
    typtr3.utrn3_l = rated_voltage_lv
    typtr3.strn3_h = rated_power_hv
    typtr3.strn3_m = rated_power_mv
    typtr3.strn3_l = rated_power_lv
    typtr3.pcut3_h = pcu_hv
    typtr3.pcut3_m = pcu_mv
    typtr3.pcut3_l = pcu_lv
    typtr3.uktr3_h = vsc_hv
    typtr3.uktr3_m = vsc_mv
    typtr3.uktr3_l = vsc_lv
    typtr3.tr3cn_h = winding_type_to_pf_code(winding_hv.get_winding_connections()[0])
    typtr3.tr3cn_m = winding_type_to_pf_code(winding_mv.get_winding_connections()[0])
    typtr3.tr3cn_l = winding_type_to_pf_code(winding_lv.get_winding_connections()[0])
    typtr3.nt3ag_h = float(winding_hv.vector_group_number)
    typtr3.nt3ag_m = float(winding_mv.vector_group_number)
    typtr3.nt3ag_l = float(winding_lv.vector_group_number)

    # PF stores pairwise tests, whereas the existing Winding objects store legs.
    z0_hm: complex = complex(winding_hv.R0 + winding_mv.R0, winding_hv.X0 + winding_mv.X0)
    z0_ml: complex = complex(winding_mv.R0 + winding_lv.R0, winding_mv.X0 + winding_lv.X0)
    z0_hl: complex = complex(winding_hv.R0 + winding_lv.R0, winding_hv.X0 + winding_lv.X0)
    base_hm: float = 100.0 * min(rated_power_hv, rated_power_mv) / sbase_mva
    base_ml: float = 100.0 * min(rated_power_mv, rated_power_lv) / sbase_mva
    base_hl: float = 100.0 * min(rated_power_hv, rated_power_lv) / sbase_mva
    typtr3.uk0hm, typtr3.ur0hm = abs(z0_hm) * base_hm, z0_hm.real * base_hm
    typtr3.uk0ml, typtr3.ur0ml = abs(z0_ml) * base_ml, z0_ml.real * base_ml
    typtr3.uk0hl, typtr3.ur0hl = abs(z0_hl) * base_hl, z0_hl.real * base_hl

    hv_current_position, hv_minimum_position, hv_maximum_position, hv_neutral_position, hv_step_percent, hv_phase_angle = (
        get_tr3_winding_tap_fields_from_vgrid(winding=winding_hv)
    )
    mv_current_position, mv_minimum_position, mv_maximum_position, mv_neutral_position, mv_step_percent, mv_phase_angle = (
        get_tr3_winding_tap_fields_from_vgrid(winding=winding_mv)
    )
    lv_current_position, lv_minimum_position, lv_maximum_position, lv_neutral_position, lv_step_percent, lv_phase_angle = (
        get_tr3_winding_tap_fields_from_vgrid(winding=winding_lv)
    )

    typtr3.n3tmn_h = hv_minimum_position
    typtr3.n3tmx_h = hv_maximum_position
    typtr3.n3tp0_h = hv_neutral_position
    typtr3.du3tp_h = hv_step_percent
    typtr3.ph3tr_h = hv_phase_angle

    typtr3.n3tmn_m = mv_minimum_position
    typtr3.n3tmx_m = mv_maximum_position
    typtr3.n3tp0_m = mv_neutral_position
    typtr3.du3tp_m = mv_step_percent
    typtr3.ph3tr_m = mv_phase_angle

    typtr3.n3tmn_l = lv_minimum_position
    typtr3.n3tmx_l = lv_maximum_position
    typtr3.n3tp0_l = lv_neutral_position
    typtr3.du3tp_l = lv_step_percent
    typtr3.ph3tr_l = lv_phase_angle

    elmtr3 = ElmTr3()
    elmtr3.ID = element_id
    elmtr3.loc_name = tr3.name
    elmtr3.fold_id = fold_id
    elmtr3.typ_id = typtr3.ID
    elmtr3.outserv = 0 if tr3.get_active_at(t, scn_idx=scn_idx) else 1
    elmtr3.nt3nm = 1
    elmtr3.n3tap_h = hv_current_position
    elmtr3.n3tap_m = mv_current_position
    elmtr3.n3tap_l = lv_current_position
    elmtr3.i_auto_hl = 0
    elmtr3.t3ldc = 0
    elmtr3.usp_low = 0.99
    elmtr3.usp_up = 1.01
    typtr3.i3loc = 0

    controlled_side: int | None = None
    for side_index, winding in enumerate((winding_hv, winding_mv, winding_lv)):
        if winding.get_tap_module_control_mode_at(t, scn_idx=scn_idx) == TapModuleControl.Vm:
            controlled_side = side_index
            break
        else:
            pass

    if controlled_side is not None:
        elmtr3.ntrcn = 1
        elmtr3.ictrlside = int(controlled_side)
        control_winding: dev.Winding = tr3.get_winding(controlled_side)
        regulation_bus: dev.Bus | None = control_winding.regulation_bus
        if regulation_bus is tr3.bus1:
            elmtr3.t3ldc = 0
        elif regulation_bus is tr3.bus2:
            elmtr3.t3ldc = 1
        elif regulation_bus is tr3.bus3:
            elmtr3.t3ldc = 2
        else:
            elmtr3.t3ldc = 3
        if controlled_side == 0:
            elmtr3.usetp = float(winding_hv.get_vset_at(t, scn_idx=scn_idx))
        elif controlled_side == 1:
            elmtr3.usetp = float(winding_mv.get_vset_at(t, scn_idx=scn_idx))
        else:
            elmtr3.usetp = float(winding_lv.get_vset_at(t, scn_idx=scn_idx))
    else:
        elmtr3.ntrcn = 0
        elmtr3.ictrlside = 0
        elmtr3.usetp = 1.0

    return typtr3, elmtr3, [bus_hv, bus_mv, bus_lv]


def convert_external_grid(external_grid: dev.ExternalGrid, new_id: str, fold_id: str, t: int | None,
                           scn_idx: int) -> ElmXnet:
    """
    Convert a VeraGrid external grid into a DGS ``ElmXnet``.

    :param external_grid: VeraGrid external grid
    :param new_id: DGS element ID
    :param fold_id: Parent folder ID
    :param t: Optional time index
    :return: DGS external grid element
    """
    element = ElmXnet()
    element.ID = new_id
    element.loc_name = external_grid.name
    element.fold_id = fold_id
    element.outserv = 0 if external_grid.get_active_at(t, scn_idx=scn_idx) else 1
    element.pgini = float(external_grid.get_P_at(t, scn_idx=scn_idx))
    element.qgini = float(external_grid.get_Q_at(t, scn_idx=scn_idx))
    element.usetp = float(external_grid.get_Vm_at(t, scn_idx=scn_idx))
    element.phiini = math.degrees(float(external_grid.get_Va_at(t, scn_idx=scn_idx)))

    if external_grid.mode == ExternalGridMode.VD:
        element.bustp = "SL"
    elif external_grid.mode == ExternalGridMode.PV:
        element.bustp = "PV"
    else:
        element.bustp = "PQ"

    return element


def convert_controllable_shunt_to_dgs(
        shunt: dev.ControllableShunt,
        new_id: str,
        fold_id: str,
        t: int | None,
        scn_idx: int,
) -> Tuple[ElmShnt | None, ElmSvs | None]:
    """
    Convert a VeraGrid controllable shunt into a DGS ``ElmShnt`` or ``ElmSvs``.

    :param shunt: VeraGrid controllable shunt
    :param new_id: DGS element ID
    :param fold_id: Parent folder ID
    :return: Tuple ``(ElmShnt, ElmSvs)``, one side being ``None``
    """
    b_steps = np.asarray(shunt.b_steps, dtype=float)
    if len(b_steps) > 1:
        step_increments = b_steps[1:]
    else:
        step_increments = np.zeros(0, dtype=float)

    if len(step_increments) > 0:
        first_increment = float(step_increments[0])
        uniform_steps = bool(np.allclose(step_increments, first_increment))
    else:
        uniform_steps = False

    if uniform_steps:
        element = ElmShnt()
        element.ID = new_id
        element.loc_name = shunt.name
        element.fold_id = fold_id
        element.ushnm = 0.0
        element.ncapx = int(len(step_increments))
        element.ncapa = int(shunt.step)
        element.iswitch = 0 if shunt.control_mode == ShuntControlMode.Locked else 1
        element.usetp = float(shunt.get_Vset_at(t, scn_idx=scn_idx))
        element.outserv = 0 if shunt.get_active_at(t, scn_idx=scn_idx) else 1
        element.qtotn = abs(float(np.sum(step_increments)))

        if first_increment >= 0.0:
            element.shtype = 2
            element.qcapn = abs(first_increment)
            element.qrean = 0.0
        else:
            element.shtype = 1
            element.qcapn = 0.0
            element.qrean = abs(first_increment)

        return element, None
    else:
        pass

    element_svs = ElmSvs()
    element_svs.ID = new_id
    element_svs.loc_name = shunt.name
    element_svs.fold_id = fold_id
    element_svs.qmin = float(shunt.Bmin)
    element_svs.qmax = float(shunt.Bmax)
    element_svs.usetp = float(shunt.get_Vset_at(t, scn_idx=scn_idx))
    element_svs.outserv = 0 if shunt.get_active_at(t, scn_idx=scn_idx) else 1

    positive_steps = step_increments[step_increments > 0.0]
    negative_steps = step_increments[step_increments < 0.0]
    element_svs.nxcap = int(len(positive_steps))
    element_svs.nfixcap = 0
    element_svs.Qfixcap = 0.0
    element_svs.tcrmax = abs(float(np.sum(negative_steps)))

    return None, element_svs


def convert_svc_to_dgs(
        svc: dev.SVC,
        new_id: str,
        fold_id: str,
        t: int | None,
        scn_idx: int,
) -> ElmSvs:
    """Convert a VeraGrid ``SVC`` into a DGS ``ElmSvs``."""
    element_svs = ElmSvs()
    element_svs.ID = new_id
    element_svs.loc_name = svc.name
    element_svs.fold_id = fold_id
    element_svs.qmin = float(svc.Bmin)
    element_svs.qmax = float(svc.Bmax)
    element_svs.usetp = float(svc.get_Vset_at(t, scn_idx=scn_idx))
    element_svs.outserv = 0 if svc.get_active_at(t, scn_idx=scn_idx) else 1
    element_svs.i_ctrl = 1 if svc.get_is_controlled_at(t, scn_idx=scn_idx) else 0
    element_svs.nxcap = 1
    element_svs.nfixcap = 0
    element_svs.Qfixcap = 0.0
    element_svs.tcrmax = max(0.0, float(svc.Bmax))
    if svc.droop > 0.0:
        element_svs.i_droop = 1
        srated = max(abs(float(svc.Bmin)), abs(float(svc.Bmax)), 1.0)
        element_svs.Srated = srated
        element_svs.ddroop = srated * 100.0 / float(svc.droop)
    else:
        element_svs.i_droop = 0
    return element_svs


def convert_statcom_to_dgs(
        statcom: dev.STATCOM,
        new_id: str,
        fold_id: str,
        t: int | None,
        scn_idx: int,
) -> ElmGenstat:
    """Convert a VeraGrid ``STATCOM`` into a DGS ``ElmGenstat``."""
    e = ElmGenstat()
    e.ID = new_id
    e.loc_name = statcom.name
    e.fold_id = fold_id
    e.pgini = 0.0
    e.qgini = float(statcom.get_Qset_at(t, scn_idx=scn_idx))
    e.scale0 = 1.0
    e.outserv = 0 if statcom.get_active_at(t, scn_idx=scn_idx) else 1
    e.ngnum = 1
    e.sgn = statcom.Snom if statcom.Snom > 0 else max(abs(statcom.Qmin), abs(statcom.Qmax), 100.0)
    e.q_min = float(statcom.Qmin) / e.sgn
    e.q_max = float(statcom.Qmax) / e.sgn
    e.usetp = float(statcom.get_Vset_at(t, scn_idx=scn_idx))
    e.av_mode = "constv" if statcom.get_is_controlled_at(t, scn_idx=scn_idx) else "constq"
    e.cCategory = "STATCOM"
    return e


def convert_synchronous_compensator(
        sc: dev.SynchronousCompensator,
        tpe_new_id: str,
        new_id: str,
        t: int | None,
        scn_idx: int = 0,
) -> Tuple[TypSym, ElmSym]:
    """Convert a VeraGrid ``SynchronousCompensator`` into a DGS ``TypSym`` and ``ElmSym``."""
    tpe = TypSym()
    tpe.ID = tpe_new_id
    tpe.loc_name = sc.name
    tpe.ugn = sc.bus.Vnom if sc.bus is not None else 0.0
    tpe.cosn = 0.0
    tpe.nphase = 3
    tpe.sgn = 0.01 if sc.Snom == 0 else sc.Snom

    e = ElmSym()
    e.ID = new_id
    e.loc_name = sc.name
    e.ngnum = 1
    e.outserv = 0 if sc.get_active_at(t, scn_idx=scn_idx) else 1
    e.pgini = 0.0
    e.qgini = float(sc.get_Qset_at(t, scn_idx=scn_idx))
    e.q_min = float(sc.Qmin) / tpe.sgn
    e.q_max = float(sc.Qmax) / tpe.sgn
    e.usetp = float(sc.get_Vset_at(t, scn_idx=scn_idx))
    e.ip_ctrl = 0
    e.typ_id = tpe.ID
    e.Pmin_uc = 0.0
    e.Pmax_uc = 0.0
    e.av_mode = "constv" if sc.get_is_controlled_at(t, scn_idx=scn_idx) else "constq"
    return tpe, e
