# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsshuntconnection import DgsShuntConnection
from VeraGridEngine.IO.dgs.devices.base.dgsshuntneutral import DgsShuntNeutral
from VeraGridEngine.IO.dgs.devices.base.powerfactoryvsctype import PowerFactoryVscType
from VeraGridEngine.IO.dgs.devices.branches.staswitch import StaSwitch
from VeraGridEngine.IO.dgs.devices.injections.elmasm import ElmAsm
from VeraGridEngine.IO.dgs.devices.injections.elmbattery import ElmBattery
from VeraGridEngine.IO.dgs.devices.injections.elmdcibi import ElmDcibi
from VeraGridEngine.IO.dgs.devices.injections.elmgenstat import ElmGenstat
from VeraGridEngine.IO.dgs.devices.injections.elmshnt import ElmShnt
from VeraGridEngine.IO.dgs.devices.injections.elmsvs import ElmSvs
from VeraGridEngine.IO.dgs.devices.injections.elmsym import ElmSym
from VeraGridEngine.IO.dgs.devices.injections.elmvac import ElmVac
from VeraGridEngine.IO.dgs.devices.injections.elmvsc import ElmVsc
from VeraGridEngine.IO.dgs.devices.injections.elmvscmono import ElmVscmono
from VeraGridEngine.IO.dgs.devices.injections.elmxnet import ElmXnet
from VeraGridEngine.IO.dgs.devices.internal.intqlim import IntQlim
from VeraGridEngine.IO.dgs.devices.other.elmstactrl import ElmStactrl
from VeraGridEngine.IO.dgs.devices.other.elmvalve import ElmValve
from VeraGridEngine.IO.dgs.devices.substations.elmterm import ElmTerm
from VeraGridEngine.IO.dgs.devices.substations.stacubic import StaCubic
from VeraGridEngine.IO.dgs.devices.types.typasmo import TypAsmo
from VeraGridEngine.IO.dgs.devices.types.typlod import TypLod
from VeraGridEngine.IO.dgs.devices.types.typsind import TypSind
from VeraGridEngine.IO.dgs.devices.types.typswitch import TypSwitch
from VeraGridEngine.IO.dgs.devices.types.typsym import TypSym

from VeraGridEngine.IO.dgs.devices.dgs_circuit import DgsCircuit

import copy
import math
import numpy as np
from typing import Set, Tuple, Dict, List

from VeraGridEngine.IO.dgs.parser.equipment.dgs_battery_import import add_native_battery
from VeraGridEngine.enumerations import ExternalGridMode, StationReactivePowerDistribution, StationControlMode, StationVoltageSetpointMode, ShuntControlMode, ConverterControlType, ConverterFaultControlType, GeneratorType, GeneratorControlMode, ShuntConnectionType

import VeraGridEngine.Devices as dev



from VeraGridEngine.basic_structures import Logger

from VeraGridEngine.IO.dgs.parser.equipment.dgs_shunt_admittance import DgsShuntTopology, get_elmshnt_step_admittance




from VeraGridEngine.IO.dgs.parser.equipment.dgs_conversion_common import PhaseMap, is_element_closed_by_cubicle_switches, apply_cubicle_switch_state, ref_id, get_cubic_phase_names, get_element_phases, resolve_pointer_dict_value, get_non_empty_name, get_parallel_device_count, get_parallel_device_name, get_parallel_device_idtag, get_branch_buses, get_injection_bus
from VeraGridEngine.IO.dgs.parser.equipment.dgs_vsc_parameters import (
    get_powerfactory_vsc_loss_coefficients,
    get_powerfactory_vsc_series_impedance,
    get_powerfactory_mmc_arm_capacitance_uf,
    get_powerfactory_dc_link_capacitance_uf,
)























































from VeraGridEngine.IO.dgs.parser.equipment.dgs_network_conversions import (
    convert_dgs_to_switches_from_elmcoup,
    convert_dgs_common_impedance_to_series_reactance,
    convert_dgs_series_capacitor_to_reactance,
    convert_dgs_to_series_reactance,
    convert_dgs_ward_equivalent_to_load,
    convert_dgs_to_load,
    convert_dgs_staticgen_to_gen,
    convert_dgs_staticgen_to_battery,
    convert_dgs_to_static_gen,
    set_dgs_genstat_qv_droop,
)


def convert_dgs_staticgen_to_vsc(elmgenstat: ElmGenstat,
                                 stacubic_dict: Dict[str, List[int]],
                                 buses: List[dev.Bus],
                                 logger: Logger,
                                 cubics_by_objid: Dict[str, List[StaCubic]],
                                 bus_by_term_id: Dict[str, dev.Bus],
                                 parallel_index: int = 0,
                                 parallel_count: int = 1) -> Tuple[dev.Bus, dev.VSC]:
    """
    Convert dgs staticgen to vsc.

    :param elmgenstat: elmgenstat parameter.
    :param stacubic_dict: stacubic_dict parameter.
    :param buses: buses parameter.
    :param logger: logger parameter.
    :param cubics_by_objid: cubics_by_objid parameter.
    :param bus_by_term_id: bus_by_term_id parameter.
    :param parallel_index: parallel_index parameter.
    :param parallel_count: parallel_count parameter.
    :return: Function result.
    """
    ac_bus = get_injection_bus(elm_id=elmgenstat.ID,
                               stacubic_dict=stacubic_dict,
                               buses=buses,
                               cubics_by_objid=cubics_by_objid,
                               bus_by_term_id=bus_by_term_id)

    dc_bus = dev.Bus(name=f'{ref_id(ac_bus.name)}_DC',
                     is_dc=True,
                     is_slack=True,
                     xpos=ac_bus.x,
                     ypos=ac_bus.y - 200)

    vsc_name = get_non_empty_name(elmgenstat.loc_name, f"VSC_{ref_id(elmgenstat.ID)}")
    vsc_name = get_parallel_device_name(vsc_name, parallel_index, parallel_count)
    vsc_idtag = get_parallel_device_idtag(ref_id(elmgenstat.ID), parallel_index, parallel_count)

    if elmgenstat.av_mode == 'vdroop':
        vsc = dev.VSC(
            name=vsc_name,
            idtag=vsc_idtag,
            active=not bool(elmgenstat.outserv),
            bus_from=dc_bus,
            bus_to=ac_bus,
            rate=float(elmgenstat.sgn),
            alpha1=0.0,
            alpha2=0.0,
            alpha3=0.0,
            control1=ConverterControlType.Pac,
            control2=ConverterControlType.Q_droop,
            control1_val=-1.0 * float(elmgenstat.pgini),
            control2_val=-1.0 * float(elmgenstat.qgini),
            fault_control=ConverterFaultControlType.WECC_WT_Type_4B,
            control2_droop=float(elmgenstat.ddroop),
            control2_droop_val_min=float(elmgenstat.usp_min),
            control2_droop_val_max=float(elmgenstat.usp_max),
            control2_droop_val=float(elmgenstat.usetp),
            control2_val_min=float(elmgenstat.cQ_min),
            control2_val_max=float(elmgenstat.cQ_max)
        )

    elif elmgenstat.av_mode == 'constq':
        vsc = dev.VSC(
            name=vsc_name,
            idtag=vsc_idtag,
            active=not bool(elmgenstat.outserv),
            bus_from=dc_bus,
            bus_to=ac_bus,
            rate=float(elmgenstat.sgn),
            alpha1=0.0,
            alpha2=0.0,
            alpha3=0.0,
            control1=ConverterControlType.Pac,
            control2=ConverterControlType.Qac,
            control1_val=-1.0 * float(elmgenstat.pgini),
            control2_val=-1.0 * float(elmgenstat.qgini),
            fault_control=ConverterFaultControlType.WECC_WT_Type_4B
        )

    else:
        vsc = dev.VSC(
            name=vsc_name,
            idtag=vsc_idtag,
            active=not bool(elmgenstat.outserv),
            bus_from=dc_bus,
            bus_to=ac_bus,
            rate=float(elmgenstat.sgn),
            alpha1=0.0,
            alpha2=0.0,
            alpha3=0.0,
            control1=ConverterControlType.Pac,
            control2=ConverterControlType.Qac,
            control1_val=0.0,
            control2_val=0.0,
            fault_control=ConverterFaultControlType.WECC_WT_Type_4B
        )
        logger.add_warning(
            f"This wind turbine is not Const. Q or Voltage Q-droop.",
            device=vsc_name,
            device_class="ElmGenstat"
        )

    return dc_bus, vsc


def convert_dgs_external_grid_to_generator(elmxnet: ElmXnet,
                                           stacubic_dict: Dict[str, List[int]],
                                           buses: List[dev.Bus],
                                           logger: Logger,
                                           cubics_by_objid: Dict[str, List[StaCubic]],
                                           bus_by_term_id: Dict[str, dev.Bus],
                                           Sbase: float) -> Tuple[dev.Bus, dev.Generator]:
    """
    Convert dgs external grid to generator.

    :param elmxnet: elmxnet parameter.
    :param stacubic_dict: stacubic_dict parameter.
    :param buses: buses parameter.
    :param logger: logger parameter.
    :param cubics_by_objid: cubics_by_objid parameter.
    :param bus_by_term_id: bus_by_term_id parameter.
    :param Sbase: Sbase parameter.
    :return: Function result.
    """
    bus = get_injection_bus(elm_id=elmxnet.ID,
                            stacubic_dict=stacubic_dict,
                            buses=buses,
                            cubics_by_objid=cubics_by_objid,
                            bus_by_term_id=bus_by_term_id)

    bustype = str(elmxnet.bustp).strip().upper()

    k = elmxnet.rntxn  # R/X ratio
    Sk = elmxnet.snss  # Short-circuit power Sk''
    c = elmxnet.cmax  # Maximum voltage factor

    # Synchronous reactances
    xd = elmxnet.xd
    xq = elmxnet.xq
    if xd == xq:
        x = xd
    elif xd <= xq:
        x = xd
    else:
        x = xq

    Snom = x * np.sqrt(1 + k ** 2) * Sk / c  # Nominal Power of the external grid [MVA]
    r1 = x * k * Sbase / Snom  # Positive-sequence equivalent resistance [pu]
    x1 = x * Sbase / Snom  # Positive-sequence equivalent reactance [pu]

    gen = dev.Generator(
        name=elmxnet.loc_name or f"Gen_{ref_id(elmxnet.ID)}",
        idtag=ref_id(elmxnet.ID),
        active=not bool(elmxnet.outserv),
        r1=r1,
        x1=x1,
    )

    if bustype == 'SL':
        # An inactive source cannot anchor the island, but other sources may still declare this bus.
        if gen.active:
            bus.set_is_slack_at(t=None, val=True, scn_idx=0)
        else:
            pass

    elif bustype == 'PV':
        gen.Vset = elmxnet.usetp
        gen.P = elmxnet.pgini

    elif bustype == 'PQ':
        gen.P = elmxnet.pgini
        gen.power_factor = np.cos(np.atan(elmxnet.qgini / elmxnet.pgini))
    else:
        gen.P = elmxnet.pgini
        gen.power_factor = np.cos(np.atan(elmxnet.qgini / elmxnet.pgini))

    return bus, gen


def convert_dgs_to_external_grid(elmxnet: ElmXnet,
                                 stacubic_dict: Dict[str, List[int]],
                                 buses: List[dev.Bus],
                                 logger: Logger,
                                 cubics_by_objid: Dict[str, List[StaCubic]],
                                 bus_by_term_id: Dict[str, dev.Bus]) -> Tuple[dev.Bus, dev.ExternalGrid]:
    """
    Convert dgs to external grid.

    :param elmxnet: elmxnet parameter.
    :param stacubic_dict: stacubic_dict parameter.
    :param buses: buses parameter.
    :param logger: logger parameter.
    :param cubics_by_objid: cubics_by_objid parameter.
    :param bus_by_term_id: bus_by_term_id parameter.
    :return: Function result.
    """
    bus = get_injection_bus(elm_id=elmxnet.ID,
                            stacubic_dict=stacubic_dict,
                            buses=buses,
                            cubics_by_objid=cubics_by_objid,
                            bus_by_term_id=bus_by_term_id)

    bustype = str(elmxnet.bustp).strip().upper()

    xgrid = dev.ExternalGrid(
        name=elmxnet.loc_name or f"Load_{ref_id(elmxnet.ID)}",
        active=not bool(elmxnet.outserv)
    )

    if bustype == 'SL':
        bus.set_is_slack_at(t=None, val=True, scn_idx=0)
        xgrid.mode = ExternalGridMode.VD
        xgrid.Vm = elmxnet.usetp
        xgrid.Va = math.radians(float(elmxnet.phiini))

    elif bustype == 'PV':
        xgrid.mode = ExternalGridMode.PV
        xgrid.Vm = elmxnet.usetp
        xgrid.P = elmxnet.pgini

    elif bustype == 'PQ':
        xgrid.mode = ExternalGridMode.PQ
        xgrid.P = elmxnet.pgini
        xgrid.Q = elmxnet.qgini
    else:
        xgrid.mode = ExternalGridMode.PQ
        xgrid.P = elmxnet.pgini
        xgrid.Q = elmxnet.qgini

    return bus, xgrid


def extract_shunt_gb(elmshnt: ElmShnt, f: float, logger: Logger) -> Tuple[float, float]:
    """
    Extract shunt gb.

    :param elmshnt: elmshnt parameter.
    :param f: f parameter.
    :param logger: logger parameter.
    :return: Function result.
    :raises ValueError: If neither explicit circuit data nor usable legacy ratings exist.
    """
    # A missing base cannot define either an explicit admittance or legacy
    # rating conversion. Reject it before evaluating electrical denominators.
    if not math.isfinite(f) or f <= 0.0 or not math.isfinite(elmshnt.ushnm) or elmshnt.ushnm <= 0.0:
        raise ValueError("ElmShnt requires positive finite frequency and nominal voltage ushnm")
    else:
        pass
    # Explicit native circuit data avoid reconstructing lossy filters from Q ratings.
    step_admittance: complex | None = get_elmshnt_step_admittance(element=elmshnt, frequency=f, logger=logger)
    if step_admittance is not None:
        connected: int = max(0, int(elmshnt.ncapa))
        # Preserve a per-step value for an OFF controllable bank so its future steps remain usable.
        multiplier: int = max(1, connected) if elmshnt.ncapx > 1 else connected
        rated_power: complex = elmshnt.ushnm ** 2 * step_admittance * multiplier
        return rated_power.real, rated_power.imag
    else:
        pass
    name = elmshnt.loc_name or ref_id(elmshnt.ID) or "Shunt"

    shtype: int = elmshnt.shtype
    topology: DgsShuntTopology | None
    if shtype in tuple(DgsShuntTopology):
        topology = DgsShuntTopology(shtype)
    else:
        topology = None
    # Prefer individual C/L design ratings when legacy exports mix per-bank and per-step Q.
    rating_mvar: float = elmshnt.qtotn
    if shtype == 2 and elmshnt.qcapn != 0.0:
        rating_mvar = elmshnt.qcapn
    elif shtype == 1 and elmshnt.qrean != 0.0:
        rating_mvar = abs(elmshnt.qrean)
    else:
        pass
    # Legacy RLC equations need ratings and tuning data that a partial export
    # may omit. Let the per-device handler report the omitted shunt instead
    # of allowing a division by zero to abort the whole file-open operation.
    if topology is not None and (not math.isfinite(rating_mvar) or rating_mvar == 0.0):
        raise ValueError("ElmShnt requires finite nonzero qtotn, qcapn or qrean when explicit circuit data are absent")
    else:
        pass
    if (topology in (DgsShuntTopology.SeriesRlc, DgsShuntTopology.DampedRlc, DgsShuntTopology.CtypeFilter)
            and (not math.isfinite(elmshnt.fres) or elmshnt.fres <= 0.0 or elmshnt.fres == f)):
        raise ValueError("ElmShnt RLC conversion requires positive finite fres different from the network frequency")
    else:
        pass
    Q: float = rating_mvar * 1e6  # Rated per-step reactive power [MVAr] -> [var]
    U: float = elmshnt.ushnm * 1e3  # Rated Voltage [kV] -> [V]
    fres: float = elmshnt.fres  # Resonance Frequency [Hz]
    h = fres / f  # Tuning Order
    conn: int | None = elmshnt.ctech  # Connection
    quality_factor: float = elmshnt.grea  # Quality Factor

    w = 2 * np.pi * f  # Electrical angular speed [rad/s]
    if conn == 0:
        d_y = 3.0  # conn==0 -> 3PH-D
    else:
        d_y = 1.0  # 3PH-Y/YN

    if shtype == 0:  # R-L-C

        C = Q / (d_y * w * U ** 2) * (1 - 1 / h ** 2)
        L = 1 / ((h * w) ** 2 * C)
        if quality_factor == 0.0:
            R = 0.0
        else:
            R = (w * L) / quality_factor

        Z = R + 1j * (w * L - 1 / (w * C))
        S = d_y * U ** 2 / np.conj(Z)

        g_mw = np.real(S) / 1e6
        b_mvar = -np.imag(S) / 1e6

    elif shtype == 1:  # R-L

        L = d_y * U ** 2 / (w * Q)
        if quality_factor == 0.0:
            R = 0.0
        else:
            R = (w * L) / quality_factor

        Z = R + 1j * w * L
        S = d_y * U ** 2 / np.conj(Z)

        g_mw = np.real(S) / 1e6
        b_mvar = -np.imag(S) / 1e6

    elif shtype == 2:  # C

        C = Q / (d_y * w * U ** 2)
        G = w * C * elmshnt.tandc

        Y = G + 1j * w * C
        S = d_y * U ** 2 * np.conj(Y)

        g_mw = np.real(S) / 1e6
        b_mvar = -np.imag(S) / 1e6

    elif shtype == 3:  # R-L-C,Rp

        C = Q / (d_y * w * U ** 2) * (1 - 1 / h ** 2)
        L = 1 / ((h * w) ** 2 * C)
        if quality_factor == 0.0:
            R = 0.0
        else:
            R = (w * L) / quality_factor
        Rp = elmshnt.rpara

        try:
            Z = ((R + 1j * w * L) * Rp) / ((R + 1j * w * L) + Rp) + 1 / (1j * w * C)
            S = d_y * U ** 2 / np.conj(Z)

            g_mw = np.real(S) / 1e6
            b_mvar = -np.imag(S) / 1e6
        except ZeroDivisionError:
            g_mw = 0.0
            b_mvar = 0.0
            logger.add_warning(
                f"Cannot be computed because of zero division.",
                device=name,
                device_class="ElmShnt"
            )

    elif shtype == 4:  # R-L-C1-C2,Rp

        C2 = Q / (d_y * w * U ** 2)
        C1 = C2 * (h ** 2 - 1)
        L = 1 / (w ** 2 * C1)
        if quality_factor == 0.0:
            R = 0.0
        else:
            R = w * L / quality_factor
        Rp = elmshnt.rpara

        try:
            Z = ((R + 1j * w * L + 1 / (1j * w * C1)) * Rp) / ((R + 1j * w * L + 1 / (1j * w * C1)) + Rp) + 1 / (
                    1j * w * C2)
            S = d_y * U ** 2 / np.conj(Z)

            g_mw = np.real(S) / 1e6
            b_mvar = -np.imag(S) / 1e6
        except ZeroDivisionError:
            g_mw = 0.0
            b_mvar = 0.0
            logger.add_warning(
                f"Cannot be computed because of zero division.",
                device=name,
                device_class="ElmShnt"
            )
    else:
        g_mw = 0.0
        b_mvar = 0.0
        logger.add_warning(
            f"Cannot be computed because of type not recognized.",
            device=name,
            device_class="ElmShnt",
            value=shtype
        )

    if elmshnt.ncapa == 0 and elmshnt.ncapx <= 1:
        g_mw = 0.0
        b_mvar = 0.0

    # Native design ratings are per step, just like the explicit component layout.
    multiplier: int = max(1, int(elmshnt.ncapa))
    return g_mw * multiplier, b_mvar * multiplier


def convert_dgs_to_shunt(elmshnt: ElmShnt,
                         stacubic_dict: Dict[str, List[int]],
                         buses: List[dev.Bus],
                         logger: Logger,
                         cubics_by_objid: Dict[str, List[StaCubic]],
                         bus_by_term_id: Dict[str, dev.Bus],
                         phase_map: PhaseMap,
                         frequency: float) -> Tuple[dev.Bus, dev.Shunt]:
    """
    Convert dgs to shunt.

    :param elmshnt: elmshnt parameter.
    :param stacubic_dict: stacubic_dict parameter.
    :param buses: buses parameter.
    :param logger: logger parameter.
    :param cubics_by_objid: cubics_by_objid parameter.
    :param bus_by_term_id: bus_by_term_id parameter.
    :param phase_map: Resolved terminal-conductor phase map.
    :param frequency: frequency parameter.
    :return: Function result.
    """
    name = elmshnt.loc_name or f"Shunt_{ref_id(elmshnt.ID)}"

    bus = get_injection_bus(elm_id=elmshnt.ID,
                            stacubic_dict=stacubic_dict,
                            buses=buses,
                            cubics_by_objid=cubics_by_objid,
                            bus_by_term_id=bus_by_term_id)

    g_mw, b_mvar = extract_shunt_gb(elmshnt=elmshnt, f=frequency, logger=logger)
    voltage_scale: float = (bus.Vnom / elmshnt.ushnm) ** 2 if elmshnt.ushnm > 0.0 else 1.0
    g_mw *= voltage_scale
    b_mvar *= voltage_scale
    phases = [phase for phase in get_element_phases(elmshnt.ID, cubics_by_objid, phase_map) if phase != 0]

    # Unbalanced
    if elmshnt.ctech == DgsShuntConnection.ThreePhaseDelta:
        g_abc = [g_mw / 3] * 3
        b_abc = [b_mvar / 3] * 3
        connection = ShuntConnectionType.Delta
    elif elmshnt.ctech in (3, 5):  # 2PH-'Y' or 1PH PH-PH
        phase_pair = tuple(sorted(phases[:2])) if len(phases) >= 2 else (1, 2)
        branch_idx = {(1, 2): 0, (2, 3): 1, (1, 3): 2}[phase_pair]
        g_abc = [0.0] * 3
        b_abc = [0.0] * 3
        g_abc[branch_idx] = g_mw
        b_abc[branch_idx] = b_mvar
        connection = ShuntConnectionType.Delta
    else:
        phase_count = {1: 3, 2: 3, 4: 2, 6: 1, 7: 1}.get(elmshnt.ctech, 3)
        active_phases = phases[:phase_count] if len(phases) >= phase_count else list(range(1, phase_count + 1))
        g_abc = [0.0] * 3
        b_abc = [0.0] * 3
        for phase in active_phases:
            g_abc[phase - 1] = g_mw / phase_count
            b_abc[phase - 1] = b_mvar / phase_count

        if elmshnt.ctech == DgsShuntConnection.ThreePhaseStar:
            connection = ShuntConnectionType.FloatingStar
        elif elmshnt.ctech in (DgsShuntConnection.ThreePhaseNeutralStar, 4):  # 3PH-'YN' or 2PH-'YN'
            connection = (ShuntConnectionType.GroundedStar if elmshnt.cgnd == DgsShuntNeutral.Grounded
                          else ShuntConnectionType.NeutralStar)
        elif elmshnt.ctech == 6:  # 1PH PH-N
            connection = ShuntConnectionType.NeutralStar
        else:  # 1PH PH-E and backwards-compatible fallback
            connection = ShuntConnectionType.GroundedStar

    shunt = dev.Shunt(name=name,
                      idtag=ref_id(elmshnt.ID),
                      G=g_mw,
                      G1=g_abc[0],
                      G2=g_abc[1],
                      G3=g_abc[2],
                      B=b_mvar,
                      B1=b_abc[0],
                      B2=b_abc[1],
                      B3=b_abc[2],
                      active=(elmshnt.outserv == 0))
    shunt.conn = connection
    shunt.phN = (elmshnt.ctech == 6
                 or any("N" in get_cubic_phase_names(cubic)
                        for cubic in cubics_by_objid.get(ref_id(elmshnt.ID), [])))

    return bus, shunt


def convert_dgs_to_controllable_shunt_from_elmshnt(elmshnt: ElmShnt,
                                                   stacubic_dict: Dict[str, List[int]],
                                                   buses: List[dev.Bus],
                                                   logger: Logger,
                                                   cubics_by_objid: Dict[str, List[StaCubic]],
                                                   bus_by_term_id: Dict[str, dev.Bus],
                                                   frequency: float) -> Tuple[dev.Bus, dev.ControllableShunt]:
    """Preserve one bank's component losses, connected units and control selector.

    :param elmshnt: Native shunt source record.
    :param stacubic_dict: Terminal indices by equipment identifier.
    :param buses: Imported network buses.
    :param logger: Import diagnostics.
    :param cubics_by_objid: Source cubicles grouped by equipment.
    :param bus_by_term_id: Imported bus lookup by native terminal.
    :param frequency: Network frequency in hertz.
    :return: Connected bus and initialized shunt bank.
    """
    name: str = elmshnt.loc_name or f"ElmShnt_{ref_id(elmshnt.ID)}"
    bus: dev.Bus = get_injection_bus(elm_id=elmshnt.ID,
                                    stacubic_dict=stacubic_dict,
                                    buses=buses,
                                    cubics_by_objid=cubics_by_objid,
                                    bus_by_term_id=bus_by_term_id)
    # OFF is an explicit zero step; each following entry adds one physical unit.
    count: int = max(1, int(elmshnt.ncapx))
    connected: int = min(count, max(0, int(elmshnt.ncapa)))
    conductance: float
    susceptance: float
    conductance, susceptance = extract_shunt_gb(elmshnt=elmshnt, f=frequency, logger=logger)
    voltage_scale: float = (bus.Vnom / elmshnt.ushnm) ** 2 if elmshnt.ushnm > 0.0 else 1.0
    denominator: int = max(1, connected)
    g_step: float = conductance * voltage_scale / denominator
    b_step: float = susceptance * voltage_scale / denominator
    mode: ShuntControlMode = ShuntControlMode.Locked
    if int(elmshnt.iswitch) != 0:
        if elmshnt.i_cont == 1:
            mode = ShuntControlMode.Continuous
        else:
            mode = ShuntControlMode.Discrete
    else:
        pass
    # Shared electrical conversion prevents continuous banks losing reactor sign or losses.
    shunt: dev.ControllableShunt = dev.ControllableShunt(
        name=name, idtag=ref_id(elmshnt.ID), number_of_steps=count + 1,
        step=connected, active=elmshnt.outserv == 0,
        vset=0.5 * (elmshnt.usetp_mn + elmshnt.usetp_mx), vmin=elmshnt.usetp_mn, vmax=elmshnt.usetp_mx,
        Gmin=min(0.0, count * g_step), Gmax=max(0.0, count * g_step),
        Bmin=min(0.0, count * b_step), Bmax=max(0.0, count * b_step),
        control_mode=mode, control_bus=bus,
    )
    # Allocate the final arrays once, then set the initial index after installation.
    g_steps: np.ndarray = np.full(count + 1, g_step, dtype=float)
    b_steps: np.ndarray = np.full(count + 1, b_step, dtype=float)
    g_steps[0] = 0.0
    b_steps[0] = 0.0
    shunt.g_steps = g_steps
    shunt.b_steps = b_steps
    shunt.active_steps = np.ones(count + 1, dtype=int)
    shunt.step = connected
    return bus, shunt

def convert_dgs_svs_to_vsc(elmsvs: ElmSvs,
                           stacubic_dict: Dict[str, List[int]],
                           buses: List[dev.Bus],
                           logger: Logger,
                           cubics_by_objid: Dict[str, List[StaCubic]],
                           bus_by_term_id: Dict[str, dev.Bus]) -> Tuple[dev.Bus, dev.VSC]:
    """
    Convert dgs svs to vsc.

    :param elmsvs: elmsvs parameter.
    :param stacubic_dict: stacubic_dict parameter.
    :param buses: buses parameter.
    :param logger: logger parameter.
    :param cubics_by_objid: cubics_by_objid parameter.
    :param bus_by_term_id: bus_by_term_id parameter.
    :return: Function result.
    """
    name = elmsvs.loc_name or f"ElmSvs_{ref_id(elmsvs.ID)}"

    ac_bus = get_injection_bus(elm_id=elmsvs.ID,
                               stacubic_dict=stacubic_dict,
                               buses=buses,
                               cubics_by_objid=cubics_by_objid,
                               bus_by_term_id=bus_by_term_id)

    dc_bus = dev.Bus(name=f'{ref_id(ac_bus.name)}_SVS_DC',
                     is_dc=True,
                     is_slack=True,
                     xpos=ac_bus.x,
                     ypos=ac_bus.y - 200, )

    vsc_name = get_non_empty_name(elmsvs.loc_name, f"SVS_{ref_id(elmsvs.ID)}")

    control_mode = elmsvs.i_ctrl

    if control_mode == 2:  # Reactive Power Control

        control1 = ConverterControlType.Pac
        control1_val = 0.0  # Active power injection of the SVS [MW]

        control2 = ConverterControlType.Qac
        control2_val = elmsvs.qsetp  # Reactive power injection of the SVS [MVAr]

        rate = max(np.abs(elmsvs.tcrmax), np.abs(elmsvs.qmin))
        kpd = 0.0  # Droop [%]
        ysvs = 0.0  # Fixed admittance based on 1 MVA / Ub^2
        u_setpoint = 1.0  # Voltage Setpoint [pu]

    elif control_mode == 1:  # Voltage Control
        if elmsvs.i_droop == 0:  # No droop, just sets the voltage to the given setpoint

            control1 = ConverterControlType.Pac
            control1_val = 0.0  # Active power injection of the SVS [MW]

            control2 = ConverterControlType.Vm_ac
            control2_val = elmsvs.usetp  # Voltage setpoint [pu]

            ysvs = 0.0  # Fixed admittance based on 1 MVA / Ub^2
            rate = max(np.abs(elmsvs.tcrmax), np.abs(elmsvs.qmin))
            kpd = 0.0  # Droop [%]
            u_setpoint = 1.0  # Voltage Setpoint [pu]

        else:  # Droop Control

            kpd = elmsvs.ddroop  # Droop [%]
            rate = elmsvs.Srated  # Rated Power [MVA]
            u_setpoint = elmsvs.usetp  # Voltage Setpoint [pu]

            control1 = ConverterControlType.Pac
            control1_val = 0.0  # Active power injection of the SVS [MW]

            control2 = ConverterControlType.Q_droop
            control2_val = 0.0  # Reactive power injection of the SVS [MVAr]

            ysvs = 0.0  # Fixed admittance based on 1 MVA / Ub^2

    else:  # No Control
        control1 = ConverterControlType.Pac
        control2 = ConverterControlType.Qac

        # Fixed admittance based on 1 MVA / Ub^2
        ysvs = elmsvs.qmin * elmsvs.nncap + elmsvs.tcrqact + elmsvs.Qfixcap * elmsvs.nfixcap

        # SVS Range
        ymin = elmsvs.qmin * elmsvs.nxcap + elmsvs.Qfixcap * elmsvs.nfixcap
        ymax = elmsvs.tcrmax + elmsvs.Qfixcap * elmsvs.nfixcap
        ysvs = max(min(ysvs, ymax), ymin)

        control1_val = 0.0  # Active power injection of the SVS [MW]
        control2_val = np.abs(1.0 ** 2) * np.conj(ysvs)  # Reactive power injection of the SVS [MVAr]

        rate = max(np.abs(elmsvs.tcrmax), np.abs(elmsvs.qmin))
        kpd = 0.0  # Droop [%]
        u_setpoint = 1.0  # Voltage Setpoint [pu]

    vsc = dev.VSC(
        name=vsc_name,
        idtag=ref_id(elmsvs.ID),
        active=not bool(elmsvs.outserv),
        bus_from=dc_bus,
        bus_to=ac_bus,
        rate=rate,
        alpha1=0.0,
        alpha2=0.0,
        alpha3=0.0,
        control1=control1,
        control2=control2,
        control1_val=control1_val,
        control2_val=control2_val,
        ysvs=ysvs,
        control2_droop=kpd,
        control2_droop_val=u_setpoint
    )

    return dc_bus, vsc


def convert_dgs_to_controllable_shunt_from_svs(elmsvs: ElmSvs,
                                               stacubic_dict: Dict[str, List[int]],
                                               buses: List[dev.Bus],
                                               logger: Logger,
                                               cubics_by_objid: Dict[str, List[StaCubic]],
                                               bus_by_term_id: Dict[str, dev.Bus]) -> Tuple[
    dev.Bus, dev.ControllableShunt]:
    """
    Convert dgs to controllable shunt from svs.

    :param elmsvs: elmsvs parameter.
    :param stacubic_dict: stacubic_dict parameter.
    :param buses: buses parameter.
    :param logger: logger parameter.
    :param cubics_by_objid: cubics_by_objid parameter.
    :param bus_by_term_id: bus_by_term_id parameter.
    :return: Function result.
    """
    name: str = elmsvs.loc_name or f"ElmSvs_{ref_id(elmsvs.ID)}"

    bus: dev.Bus = get_injection_bus(elm_id=elmsvs.ID,
                                     stacubic_dict=stacubic_dict,
                                     buses=buses,
                                     cubics_by_objid=cubics_by_objid,
                                     bus_by_term_id=bus_by_term_id)

    # Native ratings use consumption convention. API B is positive capacitive.
    fixed: float = float(elmsvs.Qfixcap) * float(elmsvs.nfixcap)
    has_bank_data: bool = any((
        float(elmsvs.tcrmax) != 0.0,
        int(elmsvs.nxcap) != 0,
        int(elmsvs.nfixcap) != 0,
        float(elmsvs.Qfixcap) != 0.0,
        int(elmsvs.nncap) != 0,
        float(elmsvs.tcrqact) != 0.0,
    ))
    if has_bank_data:
        bmin: float = float(elmsvs.qmin) * float(elmsvs.nxcap) + fixed
        bmax: float = float(elmsvs.tcrmax) + fixed
        actual: float = float(elmsvs.qmin) * float(elmsvs.nncap) - float(elmsvs.tcrqact) + fixed
    else:
        # Some DGS producers export only the direct SVC limits rather than
        # the physical capacitor/reactor-bank decomposition.
        bmin = float(elmsvs.qmin)
        bmax = float(elmsvs.qmax)
        actual = 0.0
    control_mode: ShuntControlMode
    if elmsvs.i_ctrl == 0:
        control_mode = ShuntControlMode.Locked
    else:
        control_mode = ShuntControlMode.Continuous
    cshunt: dev.ControllableShunt = dev.ControllableShunt(
        name=name, idtag=ref_id(elmsvs.ID), number_of_steps=1, step=0,
        G=0.0, B=actual, Bmin=bmin, Bmax=bmax, Gmin=0.0, Gmax=0.0,
        active=(elmsvs.outserv == 0), vset=float(elmsvs.usetp),
        control_mode=control_mode, control_bus=bus)
    # Voltage-controlled Q is solved by the PV equation; do not also stamp
    # the native starting susceptance as an independent fixed injection.
    if control_mode == ShuntControlMode.Continuous:
        cshunt.B = 0.0
        actual = 0.0
    else:
        pass
    cshunt.b_steps = np.array((actual,), dtype=float)
    cshunt.g_steps = np.zeros(1, dtype=float)
    cshunt.active_steps = np.ones(1, dtype=int)
    cshunt.step = 0
    cshunt.conn = ShuntConnectionType.Delta
    return bus, cshunt


def convert_dgs_svs_to_droop_shunt(elmsvs: ElmSvs,
                                   bus: dev.Bus,
                                   terms_by_id: Dict[str, ElmTerm],
                                   bus_by_term_id: Dict[str, dev.Bus]) -> dev.ControllableShunt:
    """
    Convert a voltage-controlled ElmSvs with droop into a Q-V droop controllable shunt.

    PowerFactory keeps the SVS susceptance within [ymin, ymax] (MVAr at 1 p.u., capacitive positive) and moves it
    by Srated * 100 / ddroop MVAr per p.u. of control voltage below the setpoint. The setpoint is the target of the
    controlled node when uset_mode is 1, and usetp otherwise (TechRef SVS, eq. 15-16).

    :param elmsvs: Voltage-controlled ElmSvs with droop
    :param bus: Bus of the SVS terminal
    :param terms_by_id: DGS terminals by reference id
    :param bus_by_term_id: VeraGrid buses by terminal reference id
    :return: Controllable shunt in ShuntControlMode.QVDroop
    """
    fixed: float = float(elmsvs.Qfixcap) * float(elmsvs.nfixcap)
    ymin: float = -(float(elmsvs.tcrmax) + fixed)
    ymax: float = -(float(elmsvs.qmin) * float(elmsvs.nxcap) + fixed)
    ysvs: float = -(float(elmsvs.qmin) * float(elmsvs.nncap) + float(elmsvs.tcrqact) + fixed)

    node_id: str | None = ref_id(elmsvs.cpCtrlNode)
    node: ElmTerm | None = terms_by_id.get(node_id, None) if node_id else None
    control_bus: dev.Bus = bus
    vset: float = float(elmsvs.usetp)
    if node is not None and node_id in bus_by_term_id:
        control_bus = bus_by_term_id[node_id]
        if elmsvs.uset_mode == 1:
            vset = float(node.vtarget)
        else:
            pass
    else:
        pass

    cshunt: dev.ControllableShunt = dev.ControllableShunt(
        name=get_non_empty_name(elmsvs.loc_name, f"SVS_{ref_id(elmsvs.ID)}"),
        idtag=ref_id(elmsvs.ID),
        number_of_steps=1,
        step=0,
        Bmin=ymin,
        Bmax=ymax,
        Gmin=0.0,
        Gmax=0.0,
        active=(elmsvs.outserv == 0),
        vset=vset,
        qdroop=float(elmsvs.Srated) * 100.0 / float(elmsvs.ddroop) if float(elmsvs.ddroop) > 0.0 else 0.0,
        control_mode=ShuntControlMode.QVDroop,
        control_bus=control_bus
    )
    # The operating susceptance is what the studies without the droop law see
    cshunt.b_steps = np.array([ysvs], dtype=float)
    cshunt.g_steps = np.zeros(1, dtype=float)
    cshunt.active_steps = np.ones(1, dtype=int)
    cshunt.step = 0
    # ElmSvs susceptances connect AB, BC and CA, including with balanced control.
    cshunt.conn = ShuntConnectionType.Delta

    return cshunt


def _pf_from_pq(p_mw: float, q_mvar: float, default: float = 0.8) -> float:
    """
    Pf from pq.

    :param p_mw: p_mw parameter.
    :param q_mvar: q_mvar parameter.
    :param default: default parameter.
    :return: Function result.
    """
    s = math.sqrt(p_mw * p_mw + q_mvar * q_mvar)
    if s <= 0.0:
        return default
    pf = abs(p_mw) / s
    return max(0.0, min(1.0, pf))


def _interpret_pu_limit(value: float,
                        baseMVA: float,
                        reference_abs: float,
                        logger: Logger,
                        name: str,
                        field: str) -> float:
    """
    Interpret pu limit.

    :param value: value parameter.
    :param baseMVA: baseMVA parameter.
    :param reference_abs: reference_abs parameter.
    :param logger: logger parameter.
    :param name: name parameter.
    :param field: field parameter.
    :return: Function result.
    """
    v = value

    # If reference is small too, do not guess
    if abs(reference_abs) <= 5.0:
        return v

    # Heuristic: if |value| is small while reference magnitude is clearly in MW/MVAr,
    # then it is very likely a p.u. value and we scale by baseMVA.
    if abs(v) <= 5.0 and baseMVA > 0.0:
        logger.add_warning(
            f"Interpreting set point as not in p.u.",
            device=name,
            device_class="Generator",
            value=v * baseMVA
        )

        return v * baseMVA

    return v


def convert_dgs_to_generator(elmsym: ElmSym,
                             stacubic_dict: Dict[str, List[int]],
                             buses: List[dev.Bus],
                             typsym_dict: Dict[str, TypSym],
                             baseMVA: float,
                             logger: Logger,
                             cubics_by_objid: Dict[str, List[StaCubic]],
                             bus_by_term_id: Dict[str, dev.Bus],
                             parallel_index: int = 0,
                             parallel_count: int = 1,
                             switch_by_cubic_id: Dict[str, StaSwitch] | None = None) -> Tuple[dev.Bus, dev.Generator]:
    """
    Convert dgs to generator.

    :param elmsym: elmsym parameter.
    :param stacubic_dict: stacubic_dict parameter.
    :param buses: buses parameter.
    :param typsym_dict: typsym_dict parameter.
    :param baseMVA: baseMVA parameter.
    :param logger: logger parameter.
    :param cubics_by_objid: cubics_by_objid parameter.
    :param bus_by_term_id: bus_by_term_id parameter.
    :param parallel_index: parallel_index parameter.
    :param parallel_count: parallel_count parameter.
    :param switch_by_cubic_id: Imported cubicle switches, or None when unavailable.
    :return: Function result.
    """
    name = get_non_empty_name(elmsym.loc_name, f"Gen_{ref_id(elmsym.ID)}")
    name = get_parallel_device_name(name, parallel_index, parallel_count)
    generator_idtag = get_parallel_device_idtag(ref_id(elmsym.ID), parallel_index, parallel_count)

    bus = get_injection_bus(elm_id=elmsym.ID,
                            stacubic_dict=stacubic_dict,
                            buses=buses,
                            cubics_by_objid=cubics_by_objid,
                            bus_by_term_id=bus_by_term_id)

    # Resolve type
    typsym = typsym_dict.get(elmsym.typ_id, None)
    if typsym is None:
        typsym = typsym_dict.get(ref_id(elmsym.typ_id), None)

    # PF's synchronous motor (i_mot=1) is load oriented (TechRef Synchronous Machine): its dispatch, Q limits
    # and capability curve are consumption. VeraGrid generators inject, so the motor's values change sign.
    motor_sign: float = -1.0 if elmsym.i_mot == 1 else 1.0
    p_mw = motor_sign * float(elmsym.pgini)
    q_mvar = motor_sign * float(elmsym.qgini)

    # Voltage control
    vset = elmsym.usetp

    if elmsym.av_mode != "":
        if elmsym.av_mode == "constv":
            control_mode = GeneratorControlMode.V
        elif elmsym.av_mode == "vdroop":
            if elmsym.ddroop is None:
                control_mode = GeneratorControlMode.Q
                logger.add_warning(
                    'Missing ElmSym ddroop; using the configured fixed Q from qgini. '
                    'Export with DGS Export Definitions 8 - VeraGrid to enable voltage droop.',
                    device=name, device_class='ElmSym', device_property='ddroop',
                )
            elif not np.isfinite(elmsym.ddroop) or elmsym.ddroop <= 0.0:
                raise ValueError(f'{name}: voltage droop requires a positive ElmSym ddroop; '
                                 'export it with DGS Export Definitions 8 - VeraGrid.')
            else:
                control_mode = GeneratorControlMode.QVDroop
        else:
            control_mode = GeneratorControlMode.Q
            if elmsym.av_mode == "constq":
                # Const. Q has an exact VeraGrid equivalent.
                pass
            elif elmsym.av_mode == "constc":
                # TechRef Synchronous Machine 2.1.6: cos(phi) is kept while P changes; a fixed Q keeps it only here.
                logger.add_warning(
                    "ElmSym local controller Const. cosphi has no VeraGrid equivalent; imported as Const. Q with "
                    "fixed qgini, which holds cos(phi) only at the exported operating point and does not follow P "
                    "changes (slack, distributed slack, secondary control or time series)",
                    device=name, device_class='ElmSym', device_property='av_mode', value=elmsym.av_mode)
            elif elmsym.av_mode == "qpchar":
                # TechRef Synchronous Machine 2.1.5: Q follows the P characteristic; a fixed Q matches it only at constant P.
                logger.add_warning(
                    "ElmSym local controller Q(P)-Characteristic has no VeraGrid equivalent; imported as Const. Q "
                    "with fixed qgini, which matches PowerFactory while P is constant but does not follow P changes "
                    "(slack, distributed slack, secondary control or time series)",
                    device=name, device_class='ElmSym', device_property='av_mode', value=elmsym.av_mode)
            else:
                # Voltage Iq-Droop (TechRef Synchronous Machine 2.1.3) and any other or unknown selector.
                logger.add_warning(
                    f"ElmSym local controller av_mode='{elmsym.av_mode}' (e.g. Voltage Iq-Droop) has no VeraGrid "
                    f"equivalent; imported as Const. Q with fixed qgini, so Q does not react to voltage or P "
                    f"changes as in PowerFactory",
                    device=name, device_class='ElmSym', device_property='av_mode', value=elmsym.av_mode)
    else:
        if elmsym.iv_mode != 0:
            control_mode = GeneratorControlMode.V
        else:
            control_mode = GeneratorControlMode.Q

    # Power factor (used mainly when not controlled)
    pf = elmsym.cosgini
    if pf == 0.0 and typsym is not None:
        pf = typsym.cosn
    if pf == 0.0:
        pf = _pf_from_pq(p_mw=p_mw, q_mvar=q_mvar, default=0.8)

    # Nominal power
    snom = 9999.0
    if typsym is not None:
        snom = float(typsym.sgn)
    else:
        pass

    if control_mode == GeneratorControlMode.QVDroop and (
            typsym is None or not np.isfinite(snom) or snom <= 0.0):
        raise ValueError(f'{name}: percentage Q-V droop requires a positive TypSym sgn rating.')

    # PF fixed q_min/q_max are pu on one machine's nominal MVA, independent of
    # qgini and the network base. iqtype selects type limits; zero is a valid limit.
    q_source: ElmSym | TypSym = typsym if elmsym.iqtype == 1 and typsym is not None else elmsym
    q_scale: float = snom if typsym is not None else 1.0
    if typsym is None:
        logger.add_warning('Missing synchronous generator type; cannot convert Q limits to MVAr, retaining raw values',
                           device=name, device_class='ElmSym')
    qmin = float(q_source.q_min) * q_scale
    qmax = float(q_source.q_max) * q_scale
    if elmsym.i_mot == 1:
        # A consumed-Q range [qmin, qmax] is the injected range [-qmax, -qmin].
        qmin, qmax = -qmax, -qmin
    else:
        pass

    k_droop: float = 1.0
    if control_mode == GeneratorControlMode.QVDroop:
        if not np.isfinite(qmax) or qmax <= 0.0:
            raise ValueError(f'{name}: converting voltage droop to k_droop requires a positive finite Qmax.')
        # PF uses percent on Snom; VeraGrid uses a gain on Qmax, centred on Q=0.
        slope: float = 100.0 * snom / float(elmsym.ddroop)
        k_droop = slope / qmax
        vset += q_mvar / slope

    # Optional P limits if present in schema
    pmin = float(elmsym.Pmin_uc)
    pmax = float(elmsym.Pmax_uc)

    # Interpret P limits if they look like p.u. too
    pmin = _interpret_pu_limit(value=pmin, baseMVA=baseMVA, reference_abs=abs(p_mw),
                               logger=logger, name=name, field="Pmin_uc")
    pmax = _interpret_pu_limit(value=pmax, baseMVA=baseMVA, reference_abs=abs(p_mw),
                               logger=logger, name=name, field="Pmax_uc")

    gen = dev.Generator(name=name,
                        idtag=generator_idtag,
                        P=p_mw,
                        Q=q_mvar,
                        power_factor=pf,
                        vset=vset,
                        control_mode=control_mode,
                        k_droop=k_droop,
                        Qmin=qmin,
                        Qmax=qmax,
                        Snom=snom,
                        active=(elmsym.outserv == 0),
                        Pmin=pmin,
                        Pmax=pmax,
                        Sbase=baseMVA)

    # Optional sequence data from type (best-effort, may not exist in all exports)
    if typsym is not None:
        # All three sequences use the machine base in PF and the system base in VG.
        impedance_scale: float = baseMVA / snom
        if typsym.ugn > 0.0 and bus.Vnom > 0.0:
            impedance_scale *= (typsym.ugn / bus.Vnom) ** 2
        else:
            pass
        r1 = typsym.rstr * impedance_scale
        x1 = float(typsym.xstr or 0.0) * impedance_scale

        if r1 != 0.0 or x1 != 0.0:
            gen.R1 = float(r1)
            gen.X1 = float(x1)
        else:
            pass

        if typsym.r0sy is not None and typsym.x0sy is not None:
            gen.R0 = float(typsym.r0sy) * impedance_scale
            gen.X0 = float(typsym.x0sy) * impedance_scale
        else:
            logger.add_warning('Missing synchronous generator Z0; export TypSym r0sy/x0sy for ABC',
                               device=name, device_class='ElmSym')

        if typsym.r2sy is not None and typsym.x2sy is not None:
            gen.R2 = float(typsym.r2sy) * impedance_scale
            gen.X2 = float(typsym.x2sy) * impedance_scale
        else:
            logger.add_warning('Missing synchronous generator Z2; export TypSym r2sy/x2sy for ABC',
                               device=name, device_class='ElmSym')

        if typsym.nslty == 0:
            gen.conn = ShuntConnectionType.Delta
        elif typsym.nslty == 1:
            gen.conn = ShuntConnectionType.FloatingStar
        elif typsym.nslty == 2:
            if elmsym.iintgnd not in (None, 0) or ref_id(elmsym.bus1n):
                gen.conn = ShuntConnectionType.NeutralStar
                logger.add_warning('Synchronous generator explicit neutral is not supported in ABC',
                                   device=name, device_class='ElmSym')
            elif elmsym.cgnd == 1:
                gen.conn = ShuntConnectionType.FloatingStar
            else:
                gen.conn = ShuntConnectionType.GroundedStar
                if elmsym.cgnd is None:
                    logger.add_warning('YN grounding was not exported; retaining the legacy grounded connection',
                                       device=name, device_class='ElmSym')
                elif elmsym.cgnd != 0:
                    raise ValueError('Unsupported synchronous generator grounding: ' + name)
                else:
                    pass
                if (elmsym.resy is not None and elmsym.xesy is not None
                        and typsym.r0sy is not None and typsym.x0sy is not None):
                    # Neutral current is 3*I0; PF grounding impedances are in ohms.
                    gen.R0 += 3.0 * elmsym.resy * baseMVA / bus.Vnom ** 2
                    gen.X0 += 3.0 * elmsym.xesy * baseMVA / bus.Vnom ** 2
                else:
                    pass
        elif typsym.nslty is None:
            logger.add_warning('Generator connection was not exported; retaining the legacy grounded connection',
                               device=name, device_class='ElmSym')
        else:
            raise ValueError('Unsupported synchronous generator connection: ' + name)

    apply_cubicle_switch_state(device=gen, element_id=elmsym.ID,
                               cubics_by_objid=cubics_by_objid, switch_by_cubic_id=switch_by_cubic_id)
    # Only a connected, in-service source can declare a reference. Leave other declarations intact.
    if gen.active and int(elmsym.ip_ctrl) == 1:
        bus.set_is_slack_at(t=None, val=True, scn_idx=0)
    else:
        pass

    return bus, gen


def convert_dgs_to_asm_generator(elmasm: ElmAsm,
                                 stacubic_dict: Dict[str, List[int]],
                                 buses: List[dev.Bus],
                                 typasmo_dict: Dict[str, TypAsmo],
                                 logger: Logger,
                                 cubics_by_objid: Dict[str, List[StaCubic]],
                                 bus_by_term_id: Dict[str, dev.Bus],
                                 parallel_index: int = 0,
                                 parallel_count: int = 1) -> Tuple[dev.Bus, dev.Generator]:
    """
    Convert dgs to asm generator.

    :param elmasm: elmasm parameter.
    :param stacubic_dict: stacubic_dict parameter.
    :param buses: buses parameter.
    :param typasmo_dict: typasmo_dict parameter.
    :param logger: logger parameter.
    :param cubics_by_objid: cubics_by_objid parameter.
    :param bus_by_term_id: bus_by_term_id parameter.
    :param parallel_index: parallel_index parameter.
    :param parallel_count: parallel_count parameter.
    :return: Function result.
    """

    name = get_non_empty_name(elmasm.loc_name, f"ElmAsm_{ref_id(elmasm.ID)}")
    name = get_parallel_device_name(name, parallel_index, parallel_count)
    generator_idtag = get_parallel_device_idtag(ref_id(elmasm.ID), parallel_index, parallel_count)

    # TechRef Asynchronous Machine 3.1.1.2: a static converter-fed drive only changes the IEC/VDE
    # short circuit, a method VeraGrid does not have. Report it once per source, not per parallel unit.
    if elmasm.iconfed == 1 and parallel_index == 0:
        logger.add_warning(
            "ElmAsm static converter-fed drive (iconfed = 1) cannot be used: it only applies to the PowerFactory "
            "IEC/VDE short circuit (Z1 = Ur^2/(3*Sr), R/X = 0.1, contribution to I''k and ip only, neglected for "
            "unbalanced faults), which VeraGrid does not implement. The VeraGrid short circuit starts from the "
            "pre-fault load flow (closest to the PowerFactory Complete method) and models the machine as an "
            "ordinary asynchronous machine",
            device=name, device_class='ElmAsm', device_property='iconfed', value=elmasm.iconfed)
    else:
        pass
    # TechRef Asynchronous Machine 2.1: with variable rotor resistance (idfig = 2) the target slip is either
    # constant (iopt_slip = 0, slipset) or a P-dependent characteristic. The balanced load flow is the same
    # either way (only Rr/s enters), but the RMS model only supports the constant slip.
    if elmasm.idfig == 2 and elmasm.iopt_slip not in (None, 0) and parallel_index == 0:
        logger.add_warning(
            "ElmAsm variable rotor resistance with a P-dependent slip characteristic (iopt_slip != 0) is not "
            "modelled: the balanced load flow is unaffected, but the RMS model only supports a constant slip "
            "(iopt_slip = 0, slipset), so the machine gets no dynamic model, and the negative sequence "
            "(unbalanced load flow, short circuit) does not include the additional rotor resistance rradd",
            device=name, device_class='ElmAsm', device_property='iopt_slip', value=elmasm.iopt_slip)
    else:
        pass

    # Bus resolution must be StaCubic-based (PowerFactory connectivity)
    bus = get_injection_bus(elm_id=elmasm.ID,
                            stacubic_dict=stacubic_dict,
                            buses=buses,
                            cubics_by_objid=cubics_by_objid,
                            bus_by_term_id=bus_by_term_id)

    if elmasm.i_mot in (0, 1):  # Both roles use signed network injections.

        if elmasm.bustp == 'PQ':
            # A native PQ machine fixes its load-flow P and Q. The slip-based
            # asynchronous Q law applies only to an AS-controlled machine;
            # applying it here discards the exported setpoints and can fail
            # before the network equations are solved.
            pq_power: float = float(elmasm.pgini) if elmasm.i_mot == 0 else -float(elmasm.pgini)
            pq_reactive_power: float = float(elmasm.qgini) if elmasm.i_mot == 0 else -float(elmasm.qgini)
            gen = dev.Generator(name=name,
                                idtag=generator_idtag,
                                P=pq_power,
                                Q=pq_reactive_power,
                                control_mode=GeneratorControlMode.Q,
                                active=(elmasm.outserv == 0),
                                is_static_generator=True)

        elif elmasm.idfig in (0, 2):  # The single-cage PF Q law depends on resistance/slip.

            if elmasm.bustp == 'AS' and elmasm.pmode == 0:  # Finally, check the bus type and the power input mode

                P: float = float(elmasm.pgini) if elmasm.i_mot == 0 else -float(elmasm.pgini)

                typasmo: TypAsmo | None = typasmo_dict.get(elmasm.typ_id, None)  # AG type

                if typasmo is not None:

                    Sr = float(typasmo.sgn) * 1e-3  # Rated apparent power [MVA]
                    Rs = float(typasmo.rstr)  # Stator resistance [pu]
                    Xs = float(typasmo.xstr)  # Stator reactance [pu]
                    Xm = float(typasmo.xm)  # Magnetising reactance [pu]
                    Rr = float(typasmo.rrtrA)  # Rotor resistance [pu]
                    Xr = float(typasmo.xrtrA)  # Rotor reactance [pu]

                    gen = dev.Generator(name=name,
                                        idtag=generator_idtag,
                                        P=P,
                                        power_factor=1.0,
                                        control_mode=GeneratorControlMode.Q,
                                        Snom=Sr,
                                        active=(elmasm.outserv == 0),
                                        Rs=Rs,
                                        Xs=Xs,
                                        Xm=Xm,
                                        Rr=Rr,
                                        Xr=Xr,
                                        tpe=GeneratorType.Asynchronous)

                    # TODO: Add other rotor/saturation injection laws in the PF
                    # formulation without introducing device/data-structure fields.
                    if typasmo.i_cage != 0 or typasmo.i_cdisp not in (None, 0) or typasmo.i_sat not in (None, 0):
                        raise ValueError('ElmAsm import currently supports only an unsaturated single cage without current displacement')
                    else:
                        pass

                    # TypAsmo nslty is D:Y:YN. Do not give a delta machine the
                    # default grounded-star homopolar path of a generic generator.
                    if typasmo.nslty == 0:
                        gen.conn = ShuntConnectionType.Delta
                    elif typasmo.nslty == 1:
                        gen.conn = ShuntConnectionType.FloatingStar
                    else:
                        gen.conn = ShuntConnectionType.NeutralStar
                        logger.add_warning('Asynchronous YN import requires explicit neutral/grounding data for ABC',
                                           device=name, device_class='ElmAsm')

                else:
                    logger.add_warning(
                        msg=f"The Asynchronous Generator does not have an assigned type (TypAsmo).",
                        device=name,
                        device_class="ElmAsm",
                        value=typasmo
                    )

                    gen = dev.Generator(name=name,
                                        idtag=generator_idtag,
                                        P=P,
                                        power_factor=1.0,
                                        control_mode=GeneratorControlMode.Q,
                                        Snom=P,
                                        active=(elmasm.outserv == 0),
                                        tpe=GeneratorType.Asynchronous)

            else:
                logger.add_warning(
                    msg=f"Bus type is not AS or the input mode is not Electrical power.",
                    device=name,
                    device_class="ElmAsm",
                    value=elmasm.bustp
                )

                gen = dev.Generator(name=name,
                                    idtag=generator_idtag,
                                    P=0.0,
                                    power_factor=1.0,
                                    control_mode=GeneratorControlMode.Q,
                                    active=(elmasm.outserv == 0),
                                    tpe=GeneratorType.Asynchronous)

        else:
            logger.add_warning(
                msg=f"The AG is not an Standard Asynchronous Machine.",
                device=name,
                device_class="ElmAsm",
                value=elmasm.idfig
            )

            gen = dev.Generator(name=name,
                                idtag=generator_idtag,
                                P=0.0,
                                power_factor=1.0,
                                control_mode=GeneratorControlMode.Q,
                                active=(elmasm.outserv == 0),
                                tpe=GeneratorType.Asynchronous)

    else:
        logger.add_warning(
            msg="Unsupported asynchronous machine generator/motor role",
            device=name,
            device_class="ElmAsm",
            value=elmasm.i_mot
        )

        gen = dev.Generator(name=name,
                            idtag=generator_idtag,
                            P=0.0,
                            power_factor=1.0,
                            control_mode=GeneratorControlMode.Q,
                            active=(elmasm.outserv == 0),
                            tpe=GeneratorType.Asynchronous)

    return bus, gen


def add_elmsym_generators(dgs_grid: DgsCircuit,
                           grid: dev.MultiCircuit,
                           stacubic_dict: Dict[str, List[int]],
                           typsym_dict: Dict[str, TypSym],
                           baseMVA: float,
                           logger: Logger,
                           cubics_by_objid: Dict[str, List[StaCubic]],
                           bus_by_term_id: Dict[str, dev.Bus],
                           switch_by_cubic_id: Dict[str, StaSwitch] | None = None) -> None:
    """
    Add elmsym generators.

    :param dgs_grid: dgs_grid parameter.
    :param grid: grid parameter.
    :param stacubic_dict: stacubic_dict parameter.
    :param typsym_dict: typsym_dict parameter.
    :param baseMVA: baseMVA parameter.
    :param logger: logger parameter.
    :param cubics_by_objid: cubics_by_objid parameter.
    :param bus_by_term_id: bus_by_term_id parameter.
    :param switch_by_cubic_id: Cubicle switches by cubicle identifier.
    :return: Function result.
    """
    for elmsym in dgs_grid.elmsyms:
        # Isolate native conversion failures so independent equipment still imports.
        try:
            parallel_count = get_parallel_device_count(count=int(elmsym.ngnum))
            for parallel_index in range(parallel_count):
                bus, gen = convert_dgs_to_generator(
                    elmsym=elmsym,
                    stacubic_dict=stacubic_dict,
                    buses=grid.buses,
                    typsym_dict=typsym_dict,
                    baseMVA=baseMVA,
                    logger=logger,
                    cubics_by_objid=cubics_by_objid,
                    bus_by_term_id=bus_by_term_id,
                    parallel_index=parallel_index,
                    parallel_count=parallel_count,
                    switch_by_cubic_id=switch_by_cubic_id
                )
                grid.add_generator(bus=bus, api_obj=gen)
        except (ValueError, NotImplementedError) as error:
            logger.add_warning(
                msg="DGS equipment skipped: " + str(error),
                device=elmsym.loc_name, device_class=elmsym.element_type,
                value=elmsym.ID,
            )


def add_elmasm_generators(dgs_grid: DgsCircuit,
                           grid: dev.MultiCircuit,
                           stacubic_dict: Dict[str, List[int]],
                           typasmo_dict: Dict[str, TypAsmo],
                           logger: Logger,
                           cubics_by_objid: Dict[str, List[StaCubic]],
                           bus_by_term_id: Dict[str, dev.Bus]) -> None:
    """
    Add elmasm generators.

    :param dgs_grid: dgs_grid parameter.
    :param grid: grid parameter.
    :param stacubic_dict: stacubic_dict parameter.
    :param typasmo_dict: typasmo_dict parameter.
    :param logger: logger parameter.
    :param cubics_by_objid: cubics_by_objid parameter.
    :param bus_by_term_id: bus_by_term_id parameter.
    :return: Function result.
    """
    for elmasm in dgs_grid.elmasms:
        # Isolate native conversion failures so independent equipment still imports.
        try:
            parallel_count = get_parallel_device_count(count=int(elmasm.ngnum))
            for parallel_index in range(parallel_count):
                bus, gen = convert_dgs_to_asm_generator(
                    elmasm=elmasm,
                    stacubic_dict=stacubic_dict,
                    buses=grid.buses,
                    typasmo_dict=typasmo_dict,
                    logger=logger,
                    cubics_by_objid=cubics_by_objid,
                    bus_by_term_id=bus_by_term_id,
                    parallel_index=parallel_index,
                    parallel_count=parallel_count
                )
                # Publish the physical machine; RMS preparation owns its equations.
                grid.add_generator(bus=bus, api_obj=gen)
        except (ValueError, NotImplementedError) as error:
            logger.add_warning(
                msg="DGS equipment skipped: " + str(error),
                device=elmasm.loc_name, device_class=elmasm.element_type,
                value=elmasm.ID,
            )


def add_elmvac_voltage_source(
        source: ElmVac,
        grid: dev.MultiCircuit,
        terminal: dev.Bus,
        controlled_bus: dev.Bus | None,
        logger: Logger,
) -> None:
    """Represent an AC source and its explicit impedance in PF and RMS.

    PowerFactory fixes one of two voltages for a source with impedance:

    - When ``contbar`` is the source's own terminal, the terminal is held at
      ``usetp``/``phisetp`` and the impedance sits behind it. A slack Generator
      on the terminal reproduces this; its sequence impedances drive the
      Thevenin RMS source, whose internal voltage comes from the power flow.
    - Otherwise ``usetp``/``phisetp`` is the internal voltage. An internal
      slack bus behind a SeriesReactance reproduces this.

    An ideal source (R1 = X1 = 0) has no difference between both voltages and
    is a plain ExternalGrid on its terminal.

    :param source: Native voltage source with impedances in ohms.
    :param grid: Receiving circuit, whose RMS preparation runs after import.
    :param terminal: Physical source terminal resolved through its cubicle.
    :param controlled_bus: Bus resolved from ``contbar``, or None when unset.
    :param logger: Import diagnostics.
    :return: None.
    """
    active: bool = source.outserv == 0
    nominal_kv: float = source.Unom if source.Unom > 0.0 else terminal.Vnom
    if terminal.Vnom <= 0.0 or grid.Sbase <= 0.0:
        logger.add_warning(
            msg="DGS equipment skipped: AC voltage source requires positive voltage and power bases",
            device=source.loc_name, device_class=source.element_type, value=source.ID,
        )
        return
    else:
        pass
    impedance_base: float = terminal.Vnom * terminal.Vnom / grid.Sbase
    angle: float = math.radians(source.phisetp)
    magnitude: float = source.usetp * nominal_kv / terminal.Vnom
    has_impedance: bool = source.R1 != 0.0 or source.X1 != 0.0
    if has_impedance and controlled_bus is terminal:
        # The terminal is the fixed voltage: make it the slack at the setpoint.
        # The impedance does not enter the power flow; RMS initialization derives
        # the internal voltage E = V + Z I from the solved terminal power.
        terminal.Vm0 = magnitude
        terminal.Va0 = angle
        if active:
            terminal.set_is_slack_at(t=None, val=True, scn_idx=0)
        else:
            # An inactive source cannot anchor the island.
            pass
        # The sequence impedances, on the system base, are what the Thevenin RMS
        # template and the short-circuit study read from the generator.
        generator: dev.Generator = dev.Generator(
            name=source.loc_name, idtag=ref_id(source.ID), code=source.for_name, active=active,
            P=0.0, vset=magnitude, control_mode=GeneratorControlMode.V, Pmin=-9999.0,
            r1=source.R1 / impedance_base, x1=source.X1 / impedance_base,
            r0=source.R0 / impedance_base, x0=source.X0 / impedance_base,
            r2=source.R2 / impedance_base, x2=source.X2 / impedance_base)
        grid.add_generator(bus=terminal, api_obj=generator)
    else:
        source_bus: dev.Bus = terminal
        if has_impedance:
            # The internal voltage is the fixed one: it needs its own slack bus.
            # Both endpoints use the terminal voltage base. The internal source
            # target carries the nominal-voltage conversion, avoiding a fictitious tap.
            source_bus = dev.Bus(
                name=f"{source.loc_name} internal", idtag=f"{ref_id(source.ID)}:internal",
                Vnom=terminal.Vnom, Vm0=magnitude, Va0=angle,
                active=active, is_slack=active)
            grid.add_bus(source_bus)
            impedance: dev.SeriesReactance = dev.SeriesReactance(
                name=f"{source.loc_name} impedance", idtag=f"{ref_id(source.ID)}:impedance",
                bus_from=source_bus, bus_to=terminal, active=active,
                r=source.R1 / impedance_base, x=source.X1 / impedance_base,
                r0=source.R0 / impedance_base, x0=source.X0 / impedance_base,
                r2=source.R2 / impedance_base, x2=source.X2 / impedance_base)
            grid.add_series_reactance(impedance)
        else:
            # An ideal source attaches directly; never manufacture an impedance.
            pass
        boundary: dev.ExternalGrid = dev.ExternalGrid(
            name=source.loc_name, idtag=ref_id(source.ID), code=source.for_name, active=active,
            mode=ExternalGridMode.VD, Vm=magnitude, Va=angle)
        grid.add_external_grid(bus=source_bus, api_obj=boundary)
    if source.freq > 0.0 and abs(source.freq - grid.fBase) > 1.0e-9:
        logger.add_warning(msg="AC voltage source nominal frequency differs from the circuit base frequency",
                           device=source.loc_name, value=source.freq, expected_value=grid.fBase)
    else:
        pass


def add_elmvac_loads(dgs_grid: DgsCircuit,
                      grid: dev.MultiCircuit,
                      stacubic_dict: Dict[str, List[int]],
                      logger: Logger,
                      cubics_by_objid: Dict[str, List[StaCubic]],
                      bus_by_term_id: Dict[str, dev.Bus]) -> None:
    """
    Add elmvac loads.

    :param dgs_grid: dgs_grid parameter.
    :param grid: grid parameter.
    :param stacubic_dict: stacubic_dict parameter.
    :param logger: logger parameter.
    :param cubics_by_objid: cubics_by_objid parameter.
    :param bus_by_term_id: bus_by_term_id parameter.
    :return: Function result.
    """
    for elmvac in dgs_grid.elmvacs:
        # Isolate native conversion failures so independent equipment still imports.
        try:
            if elmvac.itype == 0:
                terminal: dev.Bus = get_injection_bus(
                    elm_id=elmvac.ID, stacubic_dict=stacubic_dict, buses=grid.buses,
                    cubics_by_objid=cubics_by_objid, bus_by_term_id=bus_by_term_id)
                # The controlled node decides which voltage PowerFactory fixes.
                controlled_bus: dev.Bus | None = bus_by_term_id.get(ref_id(elmvac.contbar), None)
                add_elmvac_voltage_source(source=elmvac, grid=grid, terminal=terminal,
                                          controlled_bus=controlled_bus, logger=logger)
            elif elmvac.itype == 2:
                bus, load = convert_dgs_ward_equivalent_to_load(
                    elmvac=elmvac,
                    stacubic_dict=stacubic_dict,
                    buses=grid.buses,
                    logger=logger,
                    cubics_by_objid=cubics_by_objid,
                    bus_by_term_id=bus_by_term_id
                )
                grid.add_load(bus=bus, api_obj=load)
            else:
                logger.add_warning(msg="Unsupported AC voltage source type", device=elmvac.loc_name,
                                   value=elmvac.itype)
        except (ValueError, NotImplementedError) as error:
            logger.add_warning(
                msg="DGS equipment skipped: " + str(error),
                device=elmvac.loc_name, device_class=elmvac.element_type,
                value=elmvac.ID,
            )


def add_elmbattery_devices(dgs_grid: DgsCircuit,
                            grid: dev.MultiCircuit,
                            stacubic_dict: Dict[str, List[int]],
                            logger: Logger,
                            cubics_by_objid: Dict[str, List[StaCubic]],
                            bus_by_term_id: Dict[str, dev.Bus],
                            switch_by_cubic_id: Dict[str, StaSwitch],
                            use_dynamic_information: bool) -> None:
    """
    Add native ElmBattery voltage sources with their series R/L.

    :param dgs_grid: dgs_grid parameter.
    :param grid: grid parameter.
    :param stacubic_dict: stacubic_dict parameter.
    :param logger: logger parameter.
    :param cubics_by_objid: cubics_by_objid parameter.
    :param bus_by_term_id: bus_by_term_id parameter.
    :param switch_by_cubic_id: Cubicle switches by cubicle identifier.
    :param use_dynamic_information: Attach the RMS source and R/L realization.
    :return: None.
    """
    battery: ElmBattery
    for battery in dgs_grid.elmbatteries:
        # Isolate native conversion failures so independent equipment still imports.
        try:
            terminal: dev.Bus = get_injection_bus(
                elm_id=battery.ID, stacubic_dict=stacubic_dict, buses=grid.buses,
                cubics_by_objid=cubics_by_objid, bus_by_term_id=bus_by_term_id)
            active: bool = (battery.outserv == 0 and is_element_closed_by_cubicle_switches(
                element_id=battery.ID, cubics_by_objid=cubics_by_objid,
                switch_by_cubic_id=switch_by_cubic_id))
            add_native_battery(battery, grid, terminal, active, use_dynamic_information, logger)
        except (ValueError, NotImplementedError) as error:
            logger.add_warning(
                msg="DGS equipment skipped: " + str(error),
                device=battery.loc_name, device_class=battery.element_type,
                value=battery.ID,
            )


def add_dgs_dc_sources_and_valves(
        dgs_grid: DgsCircuit,
        grid: dev.MultiCircuit,
        stacubic_dict: Dict[str, List[int]],
        cubics_by_objid: Dict[str, List[StaCubic]],
        bus_by_term_id: Dict[str, dev.Bus],
        logger: Logger,
) -> None:
    """Import supported DC devices and warn about omitted native equipment.

    :param dgs_grid: Typed native source declarations.
    :param grid: Destination circuit owning the canonical devices.
    :param stacubic_dict: Legacy terminal index lookup.
    :param cubics_by_objid: Cubicles grouped by source FID.
    :param bus_by_term_id: Canonical buses indexed by terminal FID.
    :param logger: Import summary receiving unsupported equipment warnings.
    :return: None.
    """
    current_source: ElmDcibi
    for current_source in dgs_grid.elmdcibis:
        # Two opposite fixed-axis currents preserve the two-terminal source;
        # no solved power or fixed-power approximation enters this mapping.
        # Isolate native conversion failures so independent equipment still imports.
        try:
            if (current_source.Inom is None or current_source.isetp is None
                    or current_source.Gi != 0.0 or current_source.Ci != 0.0
                    or not math.isfinite(current_source.Inom)
                    or not math.isfinite(current_source.isetp)
                    or current_source.Inom <= 0.0):
                # Missing native data must leave an explicit omission in the import
                # summary while independent equipment continues to be converted.
                logger.add_warning(
                    msg="DGS equipment skipped: requires finite Inom > 0, finite isetp and Gi = Ci = 0",
                    device=current_source.loc_name, device_class=current_source.element_type,
                    value=current_source.ID,
                )
            else:
                source_bus1: dev.Bus
                source_bus2: dev.Bus
                source_bus1, source_bus2 = get_branch_buses(
                    elm_id=current_source.ID, stacubic_dict=stacubic_dict,
                    buses=grid.buses, cubics_by_objid=cubics_by_objid,
                    bus_by_term_id=bus_by_term_id,
                )
                if (not source_bus1.is_dc or not source_bus2.is_dc
                        or source_bus1.Vnom <= 0.0 or source_bus2.Vnom <= 0.0):
                    logger.add_warning(
                        msg="DGS equipment skipped: current source requires two positive DC voltage bases",
                        device=current_source.loc_name, device_class=current_source.element_type,
                        value=current_source.ID,
                    )
                else:
                    configured_current_ka: float = current_source.Inom * current_source.isetp / 1000.0
                    injection1: dev.CurrentInjection = dev.CurrentInjection(
                        name=current_source.loc_name + ' / terminal 1',
                        idtag=str(ref_id(current_source.ID)) + ':1',
                        code=current_source.for_name,
                        active=not bool(current_source.outserv),
                        Ir=configured_current_ka * source_bus1.Vnom,
                    )
                    injection2: dev.CurrentInjection = dev.CurrentInjection(
                        name=current_source.loc_name + ' / terminal 2',
                        idtag=str(ref_id(current_source.ID)) + ':2',
                        code=current_source.for_name,
                        active=not bool(current_source.outserv),
                        Ir=-configured_current_ka * source_bus2.Vnom,
                    )
                    grid.add_current_injection(bus=source_bus1, api_obj=injection1)
                    grid.add_current_injection(bus=source_bus2, api_obj=injection2)
                    if current_source.iBlock == 1:
                        # The imported injections keep their current after an island split.
                        logger.add_warning(
                            msg="DGS current source blocking in an isolated area (iBlock) is not represented",
                            device=current_source.loc_name, device_class=current_source.element_type,
                            value=current_source.ID,
                        )
                    else:
                        pass
        except (ValueError, NotImplementedError) as error:
            logger.add_warning(
                msg="DGS equipment skipped: " + str(error),
                device=current_source.loc_name, device_class=current_source.element_type,
                value=current_source.ID,
            )

    valve: ElmValve
    for valve in dgs_grid.elmvalves:
        # The supported state is an explicitly blocked IGBT without a DC
        # leakage path. Conducting devices require a separate physical proof.
        # Isolate native conversion failures so independent equipment still imports.
        try:
            if (valve.swtch != 2 or valve.iblock != 1 or valve.igate != 0
                    or valve.iopt_apdiode != 0 or valve.Goff != 0.0
                    or valve.iopt_snubber not in (0, 1)
                    or (valve.iopt_snubber == 1 and valve.Gp != 0.0)
                    or valve.inom is None or not math.isfinite(valve.inom)
                    or valve.inom <= 0.0):
                logger.add_warning(
                    msg="DGS equipment skipped: valve is not an explicitly ideal blocked IGBT with positive rated current",
                    device=valve.loc_name, device_class=valve.element_type, value=valve.ID,
                )
            else:
                valve_bus1: dev.Bus
                valve_bus2: dev.Bus
                valve_bus1, valve_bus2 = get_branch_buses(
                    elm_id=valve.ID, stacubic_dict=stacubic_dict,
                    buses=grid.buses, cubics_by_objid=cubics_by_objid,
                    bus_by_term_id=bus_by_term_id,
                )
                if not valve_bus1.is_dc or not valve_bus2.is_dc:
                    logger.add_warning(
                        msg="DGS equipment skipped: blocked valve requires two DC terminals",
                        device=valve.loc_name, device_class=valve.element_type, value=valve.ID,
                    )
                else:
                    open_valve: dev.Switch = dev.Switch(
                        bus_from=valve_bus1, bus_to=valve_bus2,
                        name=valve.loc_name, idtag=ref_id(valve.ID), code=valve.for_name,
                        active=False, normal_open=True, r=0.0, x=0.0,
                        rated_current=valve.inom / 1000.0,
                        rate=valve.inom * max(valve_bus1.Vnom, valve_bus2.Vnom) / 1000.0,
                    )
                    grid.add_switch(obj=open_valve)
        except (ValueError, NotImplementedError) as error:
            logger.add_warning(
                msg="DGS equipment skipped: " + str(error),
                device=valve.loc_name, device_class=valve.element_type,
                value=valve.ID,
            )


def add_elmlod_loads(dgs_grid: DgsCircuit,
                      grid: dev.MultiCircuit,
                      stacubic_dict: Dict[str, List[int]],
                      logger: Logger,
                      cubics_by_objid: Dict[str, List[StaCubic]],
                      bus_by_term_id: Dict[str, dev.Bus],
                      phase_map: PhaseMap,
                      switch_by_cubic_id: Dict[str, StaSwitch] | None = None) -> None:
    """
    Add elmlod loads.

    :param dgs_grid: dgs_grid parameter.
    :param grid: grid parameter.
    :param stacubic_dict: stacubic_dict parameter.
    :param logger: logger parameter.
    :param cubics_by_objid: cubics_by_objid parameter.
    :param bus_by_term_id: bus_by_term_id parameter.
    :param phase_map: Resolved terminal-conductor phase map.
    :param switch_by_cubic_id: Cubicle switches by cubicle identifier.
    :return: Function result.
    """
    comldf = dgs_grid.comldfs[0] if len(dgs_grid.comldfs) > 0 else None

    typlod_by_id: Dict[str, TypLod] = dict()
    for typlod in dgs_grid.typlods:
        typlod_by_id[typlod.ID] = typlod
        typlod_id = ref_id(typlod.ID)
        if typlod_id is not None:
            typlod_by_id[typlod_id] = typlod

    for elmlod in dgs_grid.elmlods:
        # Isolate native conversion failures so independent equipment still imports.
        try:
            typlod = resolve_pointer_dict_value(key=elmlod.typ_id, mapping=typlod_by_id)
            bus, load = convert_dgs_to_load(
                elmlod=elmlod,
                stacubic_dict=stacubic_dict,
                buses=grid.buses,
                logger=logger,
                cubics_by_objid=cubics_by_objid,
                bus_by_term_id=bus_by_term_id,
                phase_map=phase_map,
                comldf=comldf,
                typlod=typlod,
            )
            apply_cubicle_switch_state(device=load, element_id=elmlod.ID, cubics_by_objid=cubics_by_objid,
                                        switch_by_cubic_id=switch_by_cubic_id)
            grid.add_load(bus=bus, api_obj=load)
        except (ValueError, NotImplementedError) as error:
            logger.add_warning(
                msg="DGS equipment skipped: " + str(error),
                device=elmlod.loc_name, device_class=elmlod.element_type,
                value=elmlod.ID,
            )


# Alex review required: convert native losses exactly once into the canonical VSC model.


# Dynamic contract: collapse Pcu/uk/Rarm/Larm without duplicating adapter impedance.


# Dynamic contract: store Cmod/Nsm, the MMC quantity consumed by the adapter.




# Alex review required: map configured setpoints only; solved m:* values never control the VSC.
def get_native_vsc_controls(
        source: ElmVsc | ElmVscmono,
        logger: Logger,
) -> Tuple[ConverterControlType, float, ConverterControlType, float, bool]:
    """Translate one configured PowerFactory VSC control pair.

    Solved ``m:*`` values are deliberately excluded. They are optional oracle
    evidence for validation and never replace configured control targets.

    :param source: Parsed monopolar or three-terminal converter row.
    :param logger: Import diagnostic sink.
    :return: Two control modes, their configured targets and exactness flag.
    """
    mode: int = int(source.i_acdc)
    # PowerFactory equipment setpoints are positive when injected into the AC
    # bus. VeraGrid VSC terminal powers are positive from the bus into the
    # converter, so configured AC power targets cross the boundary negated.
    active_power_target: float = -float(source.psetp)
    reactive_power_target: float = -float(source.qsetp)
    if source.usetpdc is None:
        dc_voltage_target: float = float(source.usetp)
    else:
        dc_voltage_target = float(source.usetpdc)
    ac_voltage_target: float = float(source.usetp)

    if mode in (0, 1) and source.phisetp is not None and math.isfinite(source.phisetp):
        # PF2024 PWM section 2: Vac-phi and Vdc-phi refer to the AC
        # terminal phase, exported in degrees. VeraGrid stores angle targets
        # in radians. Missing phase data cannot establish this contract.
        control1: ConverterControlType = (ConverterControlType.Vm_ac if mode == 0
                                          else ConverterControlType.Vm_dc)
        control1_value: float = ac_voltage_target if mode == 0 else dc_voltage_target
        control2: ConverterControlType = ConverterControlType.Va_ac
        control2_value: float = math.radians(float(source.phisetp))
        is_exact: bool = True
    elif mode == 3:
        control1 = ConverterControlType.Vm_dc
        control1_value: float = dc_voltage_target
        control2: ConverterControlType = ConverterControlType.Qac
        control2_value: float = reactive_power_target
        is_exact: bool = True
    elif mode == 4:
        control1 = ConverterControlType.Pac
        control1_value = active_power_target
        control2 = ConverterControlType.Vm_ac
        control2_value = ac_voltage_target
        is_exact = True
    elif mode == 5:
        control1 = ConverterControlType.Pac
        control1_value = active_power_target
        control2 = ConverterControlType.Qac
        control2_value = reactive_power_target
        is_exact = True
    elif mode == 6:
        control1 = ConverterControlType.Vm_dc
        control1_value = dc_voltage_target
        control2 = ConverterControlType.Vm_ac
        control2_value = ac_voltage_target
        is_exact = True
    else:
        control1 = ConverterControlType.Pac
        control1_value = active_power_target
        control2 = ConverterControlType.Qac
        control2_value = reactive_power_target
        is_exact = False
        logger.add_warning(
            msg="Native VSC control pair is not represented exactly; converter kept inactive",
            device=source.loc_name,
            device_class=source.element_type,
            value=f"i_acdc={mode}",
        )
    return control1, control1_value, control2, control2_value, is_exact


# Alex review required: build the final three-phase VSC directly from its FID and cubicles.
def convert_dgs_to_vsc(
        elmvsc: ElmVsc,
        cubics_by_objid: Dict[str, List[StaCubic]],
        bus_by_term_id: Dict[str, dev.Bus],
        switch_by_cubic_id: Dict[str, StaSwitch],
        system_base_mva: float,
        frequency_hz: float,
        logger: Logger,
) -> dev.VSC | None:
    """Convert one native three-terminal PowerFactory converter.

    Cubicle role zero is AC, role one is DC positive and role two is DC
    negative. Duplicate or unresolved required roles fail closed.

    :param elmvsc: Source converter row.
    :param cubics_by_objid: Cubicles grouped by converter FID.
    :param bus_by_term_id: Imported buses keyed by terminal FID.
    :param switch_by_cubic_id: Cubicle switches keyed by cubicle FID.
    :param system_base_mva: VeraGrid system power base in MVA.
    :param frequency_hz: Network nominal frequency in Hz.
    :param logger: Import diagnostic sink.
    :return: Final VSC, or ``None`` when required topology is unresolved.
    """
    converter_id: str | None = ref_id(elmvsc.ID)
    if converter_id is None or converter_id == "":
        converter_cubics: List[StaCubic] = list()
    else:
        converter_cubics = cubics_by_objid.get(converter_id, list())

    ac_bus: dev.Bus | None = None
    dc_positive_bus: dev.Bus | None = None
    dc_negative_bus: dev.Bus | None = None
    duplicate_role: bool = False
    invalid_cubicle: bool = False
    cubic: StaCubic
    for cubic in converter_cubics:
        terminal_id: str | None = ref_id(cubic.fold_id)
        if terminal_id is None or terminal_id == "":
            terminal_bus: dev.Bus | None = None
        else:
            terminal_bus = bus_by_term_id.get(terminal_id, None)
        terminal_role: int = int(cubic.obj_bus)
        if terminal_bus is None:
            invalid_cubicle = True
        elif terminal_role == 0:
            if ac_bus is None:
                ac_bus = terminal_bus
            else:
                duplicate_role = True
        elif terminal_role == 1:
            if dc_positive_bus is None:
                dc_positive_bus = terminal_bus
            else:
                duplicate_role = True
        elif terminal_role == 2:
            if dc_negative_bus is None:
                dc_negative_bus = terminal_bus
            else:
                duplicate_role = True
        else:
            invalid_cubicle = True

    topology_is_complete: bool = bool(
        ac_bus is not None
        and dc_positive_bus is not None
        and dc_negative_bus is not None
        and not duplicate_role
        and not invalid_cubicle
        and len(converter_cubics) == 3
    )
    if not topology_is_complete:
        logger.add_warning(
            msg=(
                "ElmVsc skipped because AC/DC+/DC- cubicles are incomplete, "
                "unexpected or ambiguous"
            ),
            device=elmvsc.loc_name,
            device_class="ElmVsc",
        )
        converter: dev.VSC | None = None
    else:
        dc_positive_bus.is_dc = True
        dc_negative_bus.is_dc = True
        control1: ConverterControlType
        control1_value: float
        control2: ConverterControlType
        control2_value: float
        control_is_exact: bool
        control1, control1_value, control2, control2_value, control_is_exact = (
            get_native_vsc_controls(source=elmvsc, logger=logger)
        )
        # Native DC targets use the converter pole-to-pole rating. Canonical
        # Vm_dc equations use the DC bus voltage base, including both poles.
        if control1 == ConverterControlType.Vm_dc or control2 == ConverterControlType.Vm_dc:
            if elmvsc.Unomdc is not None:
                if (not math.isfinite(elmvsc.Unomdc) or elmvsc.Unomdc <= 0.0
                        or dc_positive_bus.Vnom <= 0.0
                        or dc_positive_bus.Vnom != dc_negative_bus.Vnom):
                    raise ValueError(f"{elmvsc.loc_name}: bipolar voltage control requires compatible DC bases")
                else:
                    dc_voltage_scale: float = elmvsc.Unomdc / dc_positive_bus.Vnom
                    if control1 == ConverterControlType.Vm_dc:
                        control1_value *= dc_voltage_scale
                    else:
                        control2_value *= dc_voltage_scale
            else:
                # Older exports lacked the native DC rating and retain their
                # historical interpretation on the already canonical bus base.
                pass
        else:
            pass
        converter_active: bool = bool(
            not bool(elmvsc.outserv)
            and control_is_exact
            and is_element_closed_by_cubicle_switches(
                element_id=elmvsc.ID,
                cubics_by_objid=cubics_by_objid,
                switch_by_cubic_id=switch_by_cubic_id,
            )
        )
        rated_power_mva: float = (
            0.0 if elmvsc.Snom is None else abs(float(elmvsc.Snom))
        )
        converter_rate: float = max(
            abs(float(elmvsc.P_max)),
            rated_power_mva,
            math.hypot(float(elmvsc.psetp), float(elmvsc.qsetp)),
            1.0,
        )
        alpha1: float
        alpha2: float
        alpha3: float
        alpha1, alpha2, alpha3 = get_powerfactory_vsc_loss_coefficients(
            source=elmvsc,
            system_base_mva=system_base_mva,
        )
        resistance_pu: float
        reactance_pu: float
        resistance_pu, reactance_pu = get_powerfactory_vsc_series_impedance(
            source=elmvsc,
            frequency_hz=frequency_hz,
        )
        converter = dev.VSC(
            name=get_non_empty_name(
                name=elmvsc.loc_name,
                default_value=f"VSC_{converter_id}",
            ),
            idtag=converter_id,
            code=elmvsc.for_name,
            active=converter_active,
            bus_from=dc_positive_bus,
            bus_to=ac_bus,
            bus_dc_n=dc_negative_bus,
            design_rate=converter_rate,
            rate=converter_rate,
            alpha1=alpha1,
            alpha2=alpha2,
            alpha3=alpha3,
            r_series=resistance_pu,
            x_series=reactance_pu,
            dc_voltage_base=(
                0.0 if elmvsc.Unomdc is None else float(elmvsc.Unomdc)
            ),
            dc_link_capacitance_uf=(
                get_powerfactory_dc_link_capacitance_uf(source=elmvsc)
            ),
            mmc_arm_capacitance_uf=(
                get_powerfactory_mmc_arm_capacitance_uf(source=elmvsc)
            ),
            mmc_consider_arm_reactor_dc=(
                elmvsc.vsctype in (PowerFactoryVscType.HalfBridgeMmc, PowerFactoryVscType.FullBridgeMmc)
                and elmvsc.iZarmDCside is not None and bool(elmvsc.iZarmDCside)
            ),
            control1=control1,
            control1_val=control1_value,
            control2=control2,
            control2_val=control2_value,
        )
    return converter


# Alex review required: build the final monopolar VSC directly from its FID and cubicles.
def convert_dgs_to_monopolar_vsc(
        source: ElmVscmono,
        cubics_by_objid: Dict[str, List[StaCubic]],
        bus_by_term_id: Dict[str, dev.Bus],
        switch_by_cubic_id: Dict[str, StaSwitch],
        system_base_mva: float,
        frequency_hz: float,
        logger: Logger,
) -> dev.VSC | None:
    """Convert one native two-terminal PowerFactory converter.

    :param source: Source monopolar converter row.
    :param cubics_by_objid: Cubicles grouped by converter FID.
    :param bus_by_term_id: Imported buses keyed by terminal FID.
    :param switch_by_cubic_id: Cubicle switches keyed by cubicle FID.
    :param system_base_mva: VeraGrid system power base in MVA.
    :param frequency_hz: Network nominal frequency in Hz.
    :param logger: Import diagnostic sink.
    :return: Final VSC, or ``None`` when required topology is unresolved.
    """
    source_id: str | None = ref_id(source.ID)
    if source_id is None or source_id == "":
        source_cubics: List[StaCubic] = list()
    else:
        source_cubics = cubics_by_objid.get(source_id, list())

    ac_bus: dev.Bus | None = None
    dc_bus: dev.Bus | None = None
    duplicate_role: bool = False
    invalid_cubicle: bool = False
    cubic: StaCubic
    for cubic in source_cubics:
        terminal_id: str | None = ref_id(cubic.fold_id)
        if terminal_id is None or terminal_id == "":
            terminal_bus: dev.Bus | None = None
        else:
            terminal_bus = bus_by_term_id.get(terminal_id, None)
        terminal_role: int = int(cubic.obj_bus)
        if terminal_bus is None:
            invalid_cubicle = True
        elif terminal_role == 0:
            if ac_bus is None:
                ac_bus = terminal_bus
            else:
                duplicate_role = True
        elif terminal_role == 1:
            if dc_bus is None:
                dc_bus = terminal_bus
            else:
                duplicate_role = True
        else:
            invalid_cubicle = True

    topology_is_complete: bool = bool(
        ac_bus is not None
        and dc_bus is not None
        and not duplicate_role
        and not invalid_cubicle
        and len(source_cubics) == 2
    )
    if not topology_is_complete:
        logger.add_warning(
            msg=(
                "ElmVscmono skipped because AC/DC cubicles are incomplete, "
                "unexpected or ambiguous"
            ),
            device=source.loc_name,
            device_class="ElmVscmono",
        )
        converter: dev.VSC | None = None
    else:
        dc_bus.is_dc = True
        control1: ConverterControlType
        control1_value: float
        control2: ConverterControlType
        control2_value: float
        control_is_exact: bool
        control1, control1_value, control2, control2_value, control_is_exact = (
            get_native_vsc_controls(source=source, logger=logger)
        )
        converter_active: bool = bool(
            not bool(source.outserv)
            and control_is_exact
            and is_element_closed_by_cubicle_switches(
                element_id=source.ID,
                cubics_by_objid=cubics_by_objid,
                switch_by_cubic_id=switch_by_cubic_id,
            )
        )
        converter_rate: float = max(
            abs(float(source.P_max)),
            0.0 if source.Snom is None else abs(float(source.Snom)),
            math.hypot(float(source.psetp), float(source.qsetp)),
            1.0,
        )
        alpha1: float
        alpha2: float
        alpha3: float
        alpha1, alpha2, alpha3 = get_powerfactory_vsc_loss_coefficients(
            source=source,
            system_base_mva=system_base_mva,
        )
        resistance_pu: float
        reactance_pu: float
        resistance_pu, reactance_pu = get_powerfactory_vsc_series_impedance(
            source=source,
            frequency_hz=frequency_hz,
        )
        converter = dev.VSC(
            name=get_non_empty_name(
                name=source.loc_name,
                default_value=f"VSC_MONO_{source_id}",
            ),
            idtag=source_id,
            code=source.for_name,
            active=converter_active,
            bus_from=dc_bus,
            bus_to=ac_bus,
            bus_dc_n=None,
            design_rate=converter_rate,
            rate=converter_rate,
            alpha1=alpha1,
            alpha2=alpha2,
            alpha3=alpha3,
            r_series=resistance_pu,
            x_series=reactance_pu,
            dc_voltage_base=(
                0.0 if source.Unomdc is None else float(source.Unomdc)
            ),
            dc_link_capacitance_uf=(
                get_powerfactory_dc_link_capacitance_uf(source=source)
            ),
            mmc_arm_capacitance_uf=(
                get_powerfactory_mmc_arm_capacitance_uf(source=source)
            ),
            mmc_consider_arm_reactor_dc=(
                source.vsctype in (PowerFactoryVscType.HalfBridgeMmc, PowerFactoryVscType.FullBridgeMmc)
                and source.iZarmDCside is not None and bool(source.iZarmDCside)
            ),
            control1=control1,
            control1_val=control1_value,
            control2=control2,
            control2_val=control2_value,
        )
    return converter


# Alex review required: register already-canonical three-phase VSC devices in MultiCircuit.
def add_elmvsc_devices(
        dgs_grid: DgsCircuit,
        grid: dev.MultiCircuit,
        logger: Logger,
        cubics_by_objid: Dict[str, List[StaCubic]],
        bus_by_term_id: Dict[str, dev.Bus],
        switch_by_cubic_id: Dict[str, StaSwitch],
        frequency_hz: float,
) -> None:
    """Add every structurally valid native three-terminal converter.

    :param dgs_grid: Parsed DGS circuit.
    :param grid: Target VeraGrid circuit.
    :param logger: Import diagnostic sink.
    :param cubics_by_objid: Cubicles grouped by source object FID.
    :param bus_by_term_id: Imported buses keyed by terminal FID.
    :param switch_by_cubic_id: Cubicle switches keyed by cubicle FID.
    :param frequency_hz: Network nominal frequency in Hz.
    :return: None.
    """
    elmvsc: ElmVsc
    for elmvsc in dgs_grid.elmvscs:
        # Isolate native conversion failures so independent equipment still imports.
        try:
            converter: dev.VSC | None = convert_dgs_to_vsc(
                elmvsc=elmvsc,
                cubics_by_objid=cubics_by_objid,
                bus_by_term_id=bus_by_term_id,
                switch_by_cubic_id=switch_by_cubic_id,
                system_base_mva=float(grid.Sbase),
                frequency_hz=frequency_hz,
                logger=logger,
            )
            if converter is None:
                pass
            else:
                grid.add_vsc(obj=converter)
        except (ValueError, NotImplementedError) as error:
            logger.add_warning(
                msg="DGS equipment skipped: " + str(error),
                device=elmvsc.loc_name, device_class=elmvsc.element_type,
                value=elmvsc.ID,
            )


# Alex review required: register already-canonical monopolar VSC devices in MultiCircuit.
def add_elmvscmono_devices(
        dgs_grid: DgsCircuit,
        grid: dev.MultiCircuit,
        logger: Logger,
        cubics_by_objid: Dict[str, List[StaCubic]],
        bus_by_term_id: Dict[str, dev.Bus],
        switch_by_cubic_id: Dict[str, StaSwitch],
        frequency_hz: float,
) -> None:
    """Add every structurally valid native monopolar converter.

    :param dgs_grid: Parsed DGS circuit.
    :param grid: Target VeraGrid circuit.
    :param logger: Import diagnostic sink.
    :param cubics_by_objid: Cubicles grouped by source object FID.
    :param bus_by_term_id: Imported buses keyed by terminal FID.
    :param switch_by_cubic_id: Cubicle switches keyed by cubicle FID.
    :param frequency_hz: Network nominal frequency in Hz.
    :return: None.
    """
    source: ElmVscmono
    for source in dgs_grid.elmvscmonos:
        # Isolate native conversion failures so independent equipment still imports.
        try:
            converter: dev.VSC | None = convert_dgs_to_monopolar_vsc(
                source=source,
                cubics_by_objid=cubics_by_objid,
                bus_by_term_id=bus_by_term_id,
                switch_by_cubic_id=switch_by_cubic_id,
                system_base_mva=float(grid.Sbase),
                frequency_hz=frequency_hz,
                logger=logger,
            )
            if converter is None:
                pass
            else:
                grid.add_vsc(obj=converter)
        except (ValueError, NotImplementedError) as error:
            logger.add_warning(
                msg="DGS equipment skipped: " + str(error),
                device=source.loc_name, device_class=source.element_type,
                value=source.ID,
            )


def get_capability_points(curve: IntQlim, source: ElmSym | ElmGenstat, snom: float) -> np.ndarray:
    """
    Get the capability points of one machine in MW and Mvar, in generator orientation.

    :param curve: Capability curve the machine points to.
    :param source: Machine that scales the reactive limits in percent.
    :param snom: Nominal power of the machine in MVA.
    :return: Points (P, Qmin, Qmax) ordered by active power.
    """
    base: float
    if curve.inputmod == 1:
        base = snom
    else:
        base = 1.0
    points: np.ndarray = base * np.column_stack((curve.active_power, curve.reactive_power_min, curve.reactive_power_max))
    if source.scaleQmin is None:
        pass
    else:
        points[:, 1] *= source.scaleQmin / 100.0
    if source.scaleQmax is None:
        pass
    else:
        points[:, 2] *= source.scaleQmax / 100.0
    if isinstance(source, ElmSym) and source.i_mot == 1:
        # A synchronous motor's curve is load oriented: consumed (P, Qmin, Qmax) is injected (-P, -Qmax, -Qmin).
        points = np.column_stack((-points[:, 0], -points[:, 2], -points[:, 1]))
    else:
        pass
    return points[np.argsort(points[:, 0], kind="stable")]


def set_generator_capability_curves(grid: dev.MultiCircuit, dgs_grid: DgsCircuit, logger: Logger) -> None:
    """
    Give every imported machine the capability curve its source element points to.

    :param grid: Circuit holding the imported generators and batteries.
    :param dgs_grid: Parsed DGS circuit.
    :param logger: Logger receiving the curves that cannot be applied as declared.
    :return: None.
    """
    curves: Dict[str, IntQlim] = {ref_id(curve.ID): curve for curve in dgs_grid.intqlims}
    sources: Dict[str, ElmSym | ElmGenstat] = dict()
    source: ElmSym | ElmGenstat
    for source in dgs_grid.elmsyms + dgs_grid.elmgenstats:
        parallel_count: int = get_parallel_device_count(count=int(source.ngnum))
        parallel_index: int
        for parallel_index in range(parallel_count):
            sources[get_parallel_device_idtag(ref_id(source.ID), parallel_index, parallel_count)] = source

    generator: dev.Generator | dev.Battery
    for generator in grid.generators + grid.batteries:
        source_element: ElmSym | ElmGenstat | None = sources.get(generator.idtag, None)
        if source_element is None or not source_element.pQlimType:
            curve: IntQlim | None = None
        else:
            curve = curves.get(ref_id(source_element.pQlimType), None)
            if curve is None or len(curve.active_power) == 0:
                curve = None
                logger.add_warning(msg="DGS capability curve unavailable, the declared limits stay",
                                   device=generator.name, value=source_element.pQlimType)
            else:
                pass

        if curve is None:
            pass
        else:
            if curve.voltagedep != 0:
                logger.add_warning(msg="DGS capability curve read without its voltage dependency",
                                   device=generator.name, value=curve.loc_name)
            else:
                pass
            generator.q_curve.set(get_capability_points(curve=curve, source=source_element, snom=float(generator.Snom)))
            generator.Qmin = generator.q_curve.get_Qmin()
            generator.Qmax = generator.q_curve.get_Qmax()
            generator.use_reactive_power_curve = True


def set_generators_nominal_frequency(grid: dev.MultiCircuit, frequency: float) -> None:
    """
    Give every imported machine the nominal frequency of the DGS network.

    :param grid: Circuit holding the imported generators and batteries.
    :param frequency: Nominal frequency of the source ElmNet in Hz.
    :return: None.
    """
    for generator in grid.generators:
        generator.freq = frequency
    for battery in grid.batteries:
        battery.freq = frequency


def _get_voltage_station_controlled_ids(dgs_grid: DgsCircuit, logger: Logger) -> Set[str]:
    """
    Get the sources driven by an in-service station controller in voltage control.

    :param dgs_grid: Parsed DGS circuit.
    :param logger: Diagnostics for source controls that are not fully represented.
    :return: Identifiers of the reactive power sources those controllers act on.
    """
    controlled: Set[str] = set()
    controller: ElmStactrl
    for controller in dgs_grid.elmstactrls:
        if bool(controller.outserv) or controller.i_ctrl != 0:
            pass
        else:
            # Source ownership alone does not impose a shared remote-bus target.
            if controller.imode not in (StationReactivePowerDistribution.MaximiseReactiveReserve.idx(),
                                         StationReactivePowerDistribution.AccordingToRatedPower.idx()):
                logger.add_warning(
                    "Station common-bus reactive sharing is not implemented; "
                    "individual source voltage controls are retained",
                    device=controller.loc_name, device_class="ElmStactrl",
                    device_property="imode", value=controller.imode)
            else:
                pass
            source_id: str
            for source_id in controller.psym:
                controlled.add(ref_id(source_id))
    return controlled


def bind_dgs_station_voltage_controls(
        dgs_grid: DgsCircuit, grid: dev.MultiCircuit,
        bus_by_term_id: Dict[str, dev.Bus], logger: Logger) -> None:
    """Bind rated-power station sharing to the existing remote-generator controls.

    :param dgs_grid: Parsed station definitions and their source ownership.
    :param grid: Imported physical devices, including parallel-source expansion.
    :param bus_by_term_id: Physical buses indexed by native terminal identifier.
    :param logger: Diagnostics for unresolved station targets or members.
    :return: None.
    """
    terms: Dict[str, ElmTerm] = dict((ref_id(term.ID), term) for term in dgs_grid.elmterms)
    controller: ElmStactrl
    for controller in dgs_grid.elmstactrls:
        if (controller.outserv == 0 and controller.i_ctrl == StationControlMode.Voltage.idx()
                and controller.imode == StationReactivePowerDistribution.AccordingToRatedPower.idx()):
            node_id: str = ref_id(controller.cpCtrlNode)
            if node_id == "":
                node_id = ref_id(controller.rembar)
            else:
                pass
            if node_id == "":
                node_id = ref_id(controller.refbar)
            else:
                pass
            target: dev.Bus | None = bus_by_term_id.get(node_id, None)
            native_target: ElmTerm | None = terms.get(node_id, None)
            vset: float = float(controller.usetp)
            if (controller.uset_mode == StationVoltageSetpointMode.BusTargetVoltage.idx()
                    and native_target is not None):
                vset = float(native_target.vtarget)
            else:
                pass
            if target is None or not math.isfinite(vset) or vset <= 0.0:
                logger.add_warning("Station rated-power control has no valid voltage target",
                                   device=controller.loc_name, value=node_id)
            else:
                # Preserve exact source identifiers for both expanded and native aggregate hosts.
                owned: Set[str] = set(ref_id(source_id) for source_id in controller.psym)
                source: ElmGenstat | ElmSym
                source_id: str | None
                parallel_count: int
                parallel_index: int
                for source_collection in (dgs_grid.elmgenstats, dgs_grid.elmsyms):
                    for source in source_collection:
                        if ref_id(source.ID) in owned:
                            parallel_count = get_parallel_device_count(int(source.ngnum))
                            for parallel_index in range(parallel_count):
                                source_id = get_parallel_device_idtag(
                                    ref_id(source.ID), parallel_index, parallel_count)
                                if source_id is not None:
                                    owned.add(source_id)
                                else:
                                    pass
                        else:
                            pass
                assigned: int = 0
                generator: dev.Generator | dev.Battery
                for device_collection in (grid.generators, grid.batteries):
                    for generator in device_collection:
                        if (generator.idtag in owned
                                and math.isfinite(generator.Snom) and generator.Snom > 0.0):
                            # The PF solver supplies the sharing equations using compiled ratings.
                            # Out-of-service members keep the station control, as in PowerFactory,
                            # so switching them on reproduces the station behaviour.
                            generator.control_mode = GeneratorControlMode.V
                            generator.control_bus = target
                            generator.Vset = vset
                            if generator.active:
                                assigned += 1
                            else:
                                pass
                        else:
                            pass
                if assigned == 0:
                    logger.add_warning("Station rated-power control has no active rated source",
                                       device=controller.loc_name)
                else:
                    pass
        else:
            pass


def _genstat_qv_droop_is_defined(elmgenstat: ElmGenstat) -> bool:
    """Tell whether the ElmGenstat data define a usable PowerFactory Q-V droop.

    The checks mirror the ones of set_dgs_genstat_qv_droop, so a source that passes
    here is converted without raising and is never skipped from the grid.

    :param elmgenstat: Static generator row from the DGS file.
    :return: True when ddroop, sgn and the upper Q limit give a finite droop.
    """
    # The droop slope Sr*100/ddroop needs a positive rating and droop value (TechRef 3.1.2, eq. 4).
    slope_defined: bool = (math.isfinite(elmgenstat.ddroop) and elmgenstat.ddroop > 0.0
                           and math.isfinite(elmgenstat.sgn) and elmgenstat.sgn > 0.0)
    # The VeraGrid droop gain is expressed on Qmax, which must then be positive.
    qmax: float
    if elmgenstat.q_min is not None and elmgenstat.q_max is not None:
        qmax = float(elmgenstat.q_max) * float(elmgenstat.sgn)
    elif elmgenstat.cQ_min != 0.0 or elmgenstat.cQ_max != 0.0:
        qmax = float(elmgenstat.cQ_max)
    else:
        qmax = float(elmgenstat.sgn)
    return slope_defined and math.isfinite(qmax) and qmax > 0.0


def _uses_generic_qv_droop(elmgenstat: ElmGenstat,
                           use_vsc_for_injections: bool,
                           use_complete_models_for_injections: bool,
                           has_wecc_vdl_lookup: bool,
                           station_controlled: Set[str]) -> bool:
    """Tell whether a Q-V droop source is imported as a Generator with the PowerFactory droop law.

    Storage and HVDC terminals keep their own representations. Wind units that are imported
    as VSCs or carry a complete dynamic model keep their own paths as well. A station
    controller has priority over the local droop (TechRef Static Generator, 3.3), also for
    out-of-service members, which keep the station control as in PowerFactory.

    :param elmgenstat: Static generator row from the DGS file.
    :param use_vsc_for_injections: Wind units are imported as VSCs.
    :param use_complete_models_for_injections: Wind units host complete dynamic models.
    :param has_wecc_vdl_lookup: Wind units host a WECC model with a VDL lookup.
    :param station_controlled: IDs of sources under a voltage station controller.
    :return: True when the source takes the generic Generator Q-V droop path.
    """
    in_service: bool = not bool(elmgenstat.outserv)
    # Wind units with an explicit VSC or dynamic host keep that representation.
    wind_special_path: bool = (elmgenstat.cCategory == 'Wind' and in_service
                               and (use_vsc_for_injections or use_complete_models_for_injections
                                    or has_wecc_vdl_lookup))
    station_override: bool = ref_id(elmgenstat.ID) in station_controlled
    return (elmgenstat.av_mode == 'vdroop'
            and elmgenstat.cCategory not in ('Storage', 'HVDC Terminal')
            and not wind_special_path
            and not station_override
            and _genstat_qv_droop_is_defined(elmgenstat))


def _warn_elmgenstat_local_controller(elmgenstat: ElmGenstat,
                                      generic_qv_droop: bool,
                                      use_vsc_for_injections: bool,
                                      use_complete_models_for_injections: bool,
                                      has_wecc_vdl_lookup: bool,
                                      voltage_controlled: bool,
                                      logger: Logger) -> None:
    """Report how the imported reactive-power control differs from the PowerFactory local controller.

    PowerFactory offers eight local controllers for a static generator (TechRef Static
    Generator, 3.1). VeraGrid represents Const. V, Const. Q and Voltage Q-Droop; every other
    mode, and every limitation of the droop representation, is reported here once per source.

    :param elmgenstat: Static generator row from the DGS file.
    :param generic_qv_droop: The source takes the generic Generator Q-V droop path.
    :param use_vsc_for_injections: Wind and storage units are imported as VSCs.
    :param use_complete_models_for_injections: Wind and storage units host complete dynamic models.
    :param has_wecc_vdl_lookup: Wind units host a WECC model with a VDL lookup.
    :param voltage_controlled: The source is imported as a PV generator.
    :param logger: Import diagnostic sink.
    :return: None.
    """
    in_service: bool = not bool(elmgenstat.outserv)
    wind_vsc: bool = elmgenstat.cCategory == 'Wind' and in_service and use_vsc_for_injections
    wind_complete: bool = (elmgenstat.cCategory == 'Wind' and in_service
                           and not use_vsc_for_injections and use_complete_models_for_injections)
    wind_wecc: bool = (elmgenstat.cCategory == 'Wind' and in_service and not use_vsc_for_injections
                       and not use_complete_models_for_injections and has_wecc_vdl_lookup)
    storage_converter: bool = (elmgenstat.cCategory == 'Storage'
                               and (use_vsc_for_injections or use_complete_models_for_injections))
    fixed_q_text: str = ("Q is fixed at the exported load-flow result (m:Q) when available, "
                         "otherwise at the dispatch qgini")
    if elmgenstat.av_mode in ('constv', 'constq'):
        # Const. V and Const. Q have exact VeraGrid equivalents.
        pass
    elif voltage_controlled:
        # A station controller overrides the local mode and is reported by the station import.
        pass
    elif elmgenstat.av_mode == 'vdroop':
        if generic_qv_droop or elmgenstat.cCategory == 'HVDC Terminal':
            # The Generator droop follows TechRef 3.1.2 eq. 1-4 with the Q limits, but has no setpoint band.
            logger.add_warning(
                msg="ElmGenstat Voltage Q-Droop imported as a Generator Q-V droop with Q limits; the voltage "
                    "setpoint band usp_min/usp_max is not modelled, so outside it Q keeps following the droop "
                    "instead of holding the band voltage as PowerFactory does with reactive power limits enabled",
                device=elmgenstat.loc_name, device_class="ElmGenstat", device_property="usp_min/usp_max",
                value=f"{elmgenstat.usp_min}/{elmgenstat.usp_max}")
        elif elmgenstat.cCategory == 'Storage' and not storage_converter:
            # The static-generator droop has no Q limits and clamps the measured voltage instead of the setpoint.
            logger.add_warning(
                msg="ElmGenstat Voltage Q-Droop imported as a StaticGenerator Q-V droop: the Q limits are not "
                    "applied, and outside usp_min/usp_max Q is held at the band edge value instead of PowerFactory's "
                    "voltage control at the band edge",
                device=elmgenstat.loc_name, device_class="ElmGenstat", device_property="av_mode",
                value=elmgenstat.av_mode)
        elif wind_wecc:
            # The WECC host is solved with constant Q in the load flow.
            logger.add_warning(
                msg="ElmGenstat Voltage Q-Droop not applied in the load flow of a WECC wind host; " + fixed_q_text,
                device=elmgenstat.loc_name, device_class="ElmGenstat", device_property="av_mode",
                value=elmgenstat.av_mode)
        elif wind_vsc or wind_complete or storage_converter:
            # The VSC or complete-model host carries its own droop representation.
            pass
        else:
            # Only invalid droop data reach this branch: the source keeps a fixed Q.
            logger.add_warning(
                msg="ElmGenstat Voltage Q-Droop has no valid ddroop, sgn or Q limit and is imported without "
                    "droop; " + fixed_q_text,
                device=elmgenstat.loc_name, device_class="ElmGenstat", device_property="ddroop",
                value=elmgenstat.ddroop)
    elif elmgenstat.cCategory == 'HVDC Terminal':
        # The HVDC terminal generator path keeps voltage control for every non-Const. Q mode.
        logger.add_warning(
            msg=f"ElmGenstat local controller av_mode='{elmgenstat.av_mode}' has no VeraGrid equivalent; "
                f"the HVDC terminal is imported with voltage control at usetp instead",
            device=elmgenstat.loc_name, device_class="ElmGenstat", device_property="av_mode",
            value=elmgenstat.av_mode)
    elif elmgenstat.av_mode in ('qpchar', 'cpchar'):
        # With a fixed P the characteristic gives a constant Q, so only the P dependence is lost.
        logger.add_warning(
            msg=f"ElmGenstat local controller av_mode='{elmgenstat.av_mode}' (Q(P) or cos(phi)(P) characteristic) "
                f"has no VeraGrid equivalent; {fixed_q_text}, which matches PowerFactory while P is constant "
                f"but does not follow P changes (slack, distributed slack, secondary control or time series)",
            device=elmgenstat.loc_name, device_class="ElmGenstat", device_property="av_mode",
            value=elmgenstat.av_mode)
    elif elmgenstat.av_mode == '':
        # Some DGS files written by scripts omit the selector.
        logger.add_warning(
            msg="ElmGenstat local controller av_mode not exported; " + fixed_q_text,
            device=elmgenstat.loc_name, device_class="ElmGenstat", device_property="av_mode",
            value=elmgenstat.av_mode)
    else:
        # Voltage Iq-Droop, Q(V)-Characteristic, Const. cosphi and any other mode.
        logger.add_warning(
            msg=f"ElmGenstat local controller av_mode='{elmgenstat.av_mode}' has no VeraGrid equivalent; "
                f"{fixed_q_text}, so Q does not react to voltage or P changes as in PowerFactory",
            device=elmgenstat.loc_name, device_class="ElmGenstat", device_property="av_mode",
            value=elmgenstat.av_mode)


def add_elmgenstat_devices(dgs_grid: DgsCircuit,
                            grid: dev.MultiCircuit,
                            stacubic_dict: Dict[str, List[int]],
                            use_vsc_for_injections: bool,
                            logger: Logger,
                            cubics_by_objid: Dict[str, List[StaCubic]],
                            bus_by_term_id: Dict[str, dev.Bus],
                            use_complete_models_for_injections: bool = False,
                            has_wecc_vdl_lookup: bool = False,
                            complete_injection_hosts: List[dev.DynamicDevice] | None = None,
                            aggregate_native_sources: bool = False,
                            switch_by_cubic_id: Dict[str, StaSwitch] | None = None) -> None:
    """
    Add elmgenstat devices.

    :param dgs_grid: dgs_grid parameter.
    :param grid: grid parameter.
    :param stacubic_dict: stacubic_dict parameter.
    :param use_vsc_for_injections: use_vsc_for_injections parameter.
    :param logger: logger parameter.
    :param cubics_by_objid: cubics_by_objid parameter.
    :param bus_by_term_id: bus_by_term_id parameter.
    :param switch_by_cubic_id: Cubicle switches by cubicle identifier.
    :return: Function result.
    """
    station_controlled: Set[str] = _get_voltage_station_controlled_ids(dgs_grid=dgs_grid, logger=logger)
    controlled_sources = {str(fid).lstrip('#') for root in dgs_grid.elmcomps
                          for fid in root.pelm if fid is not None}
    for elmgenstat in dgs_grid.elmgenstats:
        # Isolate conversion failure to this equipment row.
        try:
            # Decide on the exported row, before any operating-point substitution, whether this
            # source keeps the PowerFactory Q-V droop law as a Generator (TechRef 3.1.2).
            generic_qv_droop: bool = _uses_generic_qv_droop(
                elmgenstat=elmgenstat, use_vsc_for_injections=use_vsc_for_injections,
                use_complete_models_for_injections=use_complete_models_for_injections,
                has_wecc_vdl_lookup=has_wecc_vdl_lookup, station_controlled=station_controlled)
            # A terminal's configured HVDC P/Q and droop reference remain authoritative.
            # Exported m:P/m:Q may describe a previous study point, before a setpoint edit.
            if (elmgenstat.cCategory != 'HVDC Terminal'
                    and elmgenstat.load_flow_p_mw is not None
                    and elmgenstat.load_flow_q_mvar is not None):
                elmgenstat = copy.copy(elmgenstat)
                unit_count = max(1, int(elmgenstat.ngnum))
                elmgenstat.pgini = elmgenstat.load_flow_p_mw / unit_count
                if generic_qv_droop:
                    # The droop law is anchored at the dispatch Qsetpoint (qgini, TechRef 3.1.2 eq. 3);
                    # the solved m:Q is the droop result and would shift the characteristic.
                    pass
                else:
                    elmgenstat.qgini = elmgenstat.load_flow_q_mvar / unit_count
            if (aggregate_native_sources and not use_vsc_for_injections
                    and elmgenstat.ID in controlled_sources and elmgenstat.ngnum > 1):
                # One native common model controls the aggregate parallel source.
                # Keep its exact FID and total rating/injections instead of inventing
                # independent controller state copies for each static expansion.
                unit_count = int(elmgenstat.ngnum)
                elmgenstat = copy.copy(elmgenstat)
                elmgenstat.ngnum = 1
                elmgenstat.pgini *= unit_count
                elmgenstat.qgini *= unit_count
                elmgenstat.sgn *= unit_count
                if elmgenstat.Pcu is not None:
                    elmgenstat.Pcu *= unit_count
            # A station controller has priority over the local voltage controller (TechRef Static Generator, 3.3).
            # It selects the static PV path only: VSC, complete-model and storage hosts keep their av_mode law.
            # Out-of-service members keep the station control, as in PowerFactory, so they behave as the
            # station dictates when they are switched on in VeraGrid.
            voltage_controlled: bool = (elmgenstat.av_mode == 'constv'
                                        or ref_id(elmgenstat.ID) in station_controlled)
            # Report, once per source, every difference with the PowerFactory local controller.
            _warn_elmgenstat_local_controller(
                elmgenstat=elmgenstat, generic_qv_droop=generic_qv_droop,
                use_vsc_for_injections=use_vsc_for_injections,
                use_complete_models_for_injections=use_complete_models_for_injections,
                has_wecc_vdl_lookup=has_wecc_vdl_lookup, voltage_controlled=voltage_controlled,
                logger=logger)
            parallel_count = get_parallel_device_count(count=int(elmgenstat.ngnum))
            for parallel_index in range(parallel_count):
                if generic_qv_droop:
                    # Any category other than Storage and HVDC (Wind, PV, Marine, compensators...) with
                    # Voltage Q-Droop: the Generator droop applies the PowerFactory law with its Q limits.
                    bus, droop_gen = convert_dgs_staticgen_to_gen(
                        elmgenstat=elmgenstat, stacubic_dict=stacubic_dict,
                        buses=grid.buses, logger=logger,
                        cubics_by_objid=cubics_by_objid,
                        bus_by_term_id=bus_by_term_id,
                        parallel_index=parallel_index, parallel_count=parallel_count,
                        Sbase=grid.Sbase,
                        switch_by_cubic_id=switch_by_cubic_id)
                    set_dgs_genstat_qv_droop(gen=droop_gen, elmgenstat=elmgenstat, logger=logger)
                    # A static generator is not dispatched by an OPF in PowerFactory; keep it fixed.
                    droop_gen.enabled_dispatch = False
                    grid.add_generator(bus=bus, api_obj=droop_gen)
                # Without explicit VSC import, voltage-controlled wind units use the PV path below.
                elif (elmgenstat.cCategory == 'Wind' and not bool(elmgenstat.outserv)
                        and (use_vsc_for_injections or use_complete_models_for_injections
                             or has_wecc_vdl_lookup
                             or not voltage_controlled)):
                    if use_vsc_for_injections:
                        dc_bus, vsc = convert_dgs_staticgen_to_vsc(
                            elmgenstat=elmgenstat,
                            stacubic_dict=stacubic_dict,
                            buses=grid.buses,
                            logger=logger,
                            cubics_by_objid=cubics_by_objid,
                            bus_by_term_id=bus_by_term_id,
                            parallel_index=parallel_index,
                            parallel_count=parallel_count
                        )
                        grid.add_bus(dc_bus)
                        apply_cubicle_switch_state(device=vsc, element_id=elmgenstat.ID, cubics_by_objid=cubics_by_objid,
                                                    switch_by_cubic_id=switch_by_cubic_id)
                        grid.add_vsc(vsc)
                    else:
                        if use_complete_models_for_injections or has_wecc_vdl_lookup:
                            bus, host = convert_dgs_staticgen_to_gen(
                                elmgenstat=elmgenstat, stacubic_dict=stacubic_dict,
                                buses=grid.buses, logger=logger,
                                cubics_by_objid=cubics_by_objid,
                                bus_by_term_id=bus_by_term_id,
                                parallel_index=parallel_index, parallel_count=parallel_count,
                                Sbase=grid.Sbase,
                                switch_by_cubic_id=switch_by_cubic_id)
                            host.Q = float(elmgenstat.qgini)
                            # This is the PF law. The imported dynamic template keeps
                            # its own controller equations and receives the solved Q.
                            if voltage_controlled:
                                host.control_mode = GeneratorControlMode.V
                            elif (elmgenstat.av_mode == 'vdroop'
                                  and use_complete_models_for_injections):
                                host.control_mode = GeneratorControlMode.QVDroop
                                host.k_droop = float(elmgenstat.ddroop)
                            else:
                                host.control_mode = GeneratorControlMode.Q
                            grid.add_generator(bus=bus, api_obj=host)
                        else:
                            bus, host = convert_dgs_to_static_gen(
                                elmgenstat=elmgenstat, stacubic_dict=stacubic_dict,
                                buses=grid.buses, logger=logger,
                                cubics_by_objid=cubics_by_objid,
                                bus_by_term_id=bus_by_term_id,
                                parallel_index=parallel_index, parallel_count=parallel_count,
                                Sbase=grid.Sbase,
                                switch_by_cubic_id=switch_by_cubic_id)
                            grid.add_static_generator(bus=bus, api_obj=host)
                        if use_complete_models_for_injections and complete_injection_hosts is not None:
                            complete_injection_hosts.append(host)
                elif elmgenstat.cCategory == 'HVDC Terminal':
                    # Generator path for every terminal law: its Q-V droop clips to the Q capability.
                    bus, gen = convert_dgs_staticgen_to_gen(
                        elmgenstat=elmgenstat,
                        stacubic_dict=stacubic_dict,
                        buses=grid.buses,
                        logger=logger,
                        cubics_by_objid=cubics_by_objid,
                        bus_by_term_id=bus_by_term_id,
                        parallel_index=parallel_index,
                        parallel_count=parallel_count,
                        Sbase=grid.Sbase,
                        switch_by_cubic_id=switch_by_cubic_id
                    )
                    if elmgenstat.av_mode == 'vdroop':
                        set_dgs_genstat_qv_droop(gen=gen, elmgenstat=elmgenstat, logger=logger)
                    else:
                        pass
                    grid.add_generator(bus=bus, api_obj=gen)

                elif elmgenstat.cCategory == 'Storage' and elmgenstat.av_mode == 'constq':
                    bus, battery = convert_dgs_staticgen_to_battery(
                        elmgenstat=elmgenstat,
                        stacubic_dict=stacubic_dict,
                        buses=grid.buses,
                        logger=logger,
                        cubics_by_objid=cubics_by_objid,
                        bus_by_term_id=bus_by_term_id,
                        parallel_index=parallel_index,
                        parallel_count=parallel_count,
                        Sbase=grid.Sbase
                    )
                    apply_cubicle_switch_state(device=battery, element_id=elmgenstat.ID, cubics_by_objid=cubics_by_objid,
                                                switch_by_cubic_id=switch_by_cubic_id)
                    grid.add_battery(bus=bus, api_obj=battery)

                elif (elmgenstat.cCategory == 'Storage' and elmgenstat.av_mode == 'vdroop'
                      and (use_vsc_for_injections or use_complete_models_for_injections)):
                    if use_complete_models_for_injections:
                        bus, host = convert_dgs_staticgen_to_gen(
                            elmgenstat=elmgenstat, stacubic_dict=stacubic_dict,
                            buses=grid.buses, logger=logger,
                            cubics_by_objid=cubics_by_objid,
                            bus_by_term_id=bus_by_term_id,
                            parallel_index=parallel_index, parallel_count=parallel_count,
                            Sbase=grid.Sbase,
                            switch_by_cubic_id=switch_by_cubic_id)
                        host.Q = float(elmgenstat.qgini)
                        host.control_mode = GeneratorControlMode.QVDroop
                        host.k_droop = float(elmgenstat.ddroop)
                        grid.add_generator(bus=bus, api_obj=host)
                        if complete_injection_hosts is not None:
                            complete_injection_hosts.append(host)
                        continue
                    dc_bus, vsc = convert_dgs_staticgen_to_vsc(
                        elmgenstat=elmgenstat,
                        stacubic_dict=stacubic_dict,
                        buses=grid.buses,
                        logger=logger,
                        cubics_by_objid=cubics_by_objid,
                        bus_by_term_id=bus_by_term_id,
                        parallel_index=parallel_index,
                        parallel_count=parallel_count
                    )
                    grid.add_bus(dc_bus)
                    apply_cubicle_switch_state(device=vsc, element_id=elmgenstat.ID, cubics_by_objid=cubics_by_objid,
                                                switch_by_cubic_id=switch_by_cubic_id)
                    grid.add_vsc(vsc)

                elif voltage_controlled:
                    bus, gen = convert_dgs_staticgen_to_gen(
                        elmgenstat=elmgenstat,
                        stacubic_dict=stacubic_dict,
                        buses=grid.buses,
                        logger=logger,
                        cubics_by_objid=cubics_by_objid,
                        bus_by_term_id=bus_by_term_id,
                        parallel_index=parallel_index,
                        parallel_count=parallel_count,
                        Sbase=grid.Sbase,
                        switch_by_cubic_id=switch_by_cubic_id
                    )
                    gen.control_mode = GeneratorControlMode.V
                    grid.add_generator(bus=bus, api_obj=gen)
                else:
                    bus, stagen = convert_dgs_to_static_gen(
                        elmgenstat=elmgenstat,
                        stacubic_dict=stacubic_dict,
                        buses=grid.buses,
                        logger=logger,
                        cubics_by_objid=cubics_by_objid,
                        bus_by_term_id=bus_by_term_id,
                        parallel_index=parallel_index,
                        parallel_count=parallel_count,
                        Sbase=grid.Sbase,
                        switch_by_cubic_id=switch_by_cubic_id
                    )
                    grid.add_static_generator(bus=bus, api_obj=stagen)
        except (ValueError, NotImplementedError) as error:
            logger.add_warning(
                msg="DGS equipment skipped: " + str(error),
                device=elmgenstat.loc_name, device_class=elmgenstat.element_type,
                value=elmgenstat.ID,
            )


def add_elmxnet_devices(dgs_grid: DgsCircuit,
                         grid: dev.MultiCircuit,
                         stacubic_dict: Dict[str, List[int]],
                         logger: Logger,
                         cubics_by_objid: Dict[str, List[StaCubic]],
                         bus_by_term_id: Dict[str, dev.Bus]) -> None:
    """
    Add elmxnet devices.

    :param dgs_grid: dgs_grid parameter.
    :param grid: grid parameter.
    :param stacubic_dict: stacubic_dict parameter.
    :param logger: logger parameter.
    :param cubics_by_objid: cubics_by_objid parameter.
    :param bus_by_term_id: bus_by_term_id parameter.
    :return: Function result.
    """
    for elmxnet in dgs_grid.elmxnets:
        # Isolate native conversion failures so independent equipment still imports.
        try:
            short_circuit: bool = True
            if short_circuit:
                bus, gen = convert_dgs_external_grid_to_generator(
                    elmxnet=elmxnet,
                    stacubic_dict=stacubic_dict,
                    buses=grid.buses,
                    logger=logger,
                    cubics_by_objid=cubics_by_objid,
                    bus_by_term_id=bus_by_term_id,
                    Sbase=grid.Sbase,
                )
                grid.add_generator(bus=bus, api_obj=gen)
            else:
                bus, ext_grd = convert_dgs_to_external_grid(
                    elmxnet=elmxnet,
                    stacubic_dict=stacubic_dict,
                    buses=grid.buses,
                    logger=logger,
                    cubics_by_objid=cubics_by_objid,
                    bus_by_term_id=bus_by_term_id
                )
                grid.add_external_grid(bus=bus, api_obj=ext_grd)
        except (ValueError, NotImplementedError) as error:
            logger.add_warning(
                msg="DGS equipment skipped: " + str(error),
                device=elmxnet.loc_name, device_class=elmxnet.element_type,
                value=elmxnet.ID,
            )


def add_elmshnt_devices(dgs_grid: DgsCircuit,
                         grid: dev.MultiCircuit,
                         stacubic_dict: Dict[str, List[int]],
                         logger: Logger,
                         cubics_by_objid: Dict[str, List[StaCubic]],
                         bus_by_term_id: Dict[str, dev.Bus],
                         phase_map: PhaseMap,
                         frequency: float,
                         switch_by_cubic_id: Dict[str, StaSwitch] | None = None) -> None:
    """
    Add elmshnt devices.

    :param dgs_grid: dgs_grid parameter.
    :param grid: grid parameter.
    :param stacubic_dict: stacubic_dict parameter.
    :param logger: logger parameter.
    :param cubics_by_objid: cubics_by_objid parameter.
    :param bus_by_term_id: bus_by_term_id parameter.
    :param phase_map: Resolved terminal-conductor phase map.
    :param frequency: frequency parameter.
    :param switch_by_cubic_id: Cubicle switches by cubicle identifier.
    :return: Function result.
    """
    for elmshnt in dgs_grid.elmshnts:
        # Isolate native conversion failures so independent equipment still imports.
        try:
            if int(elmshnt.ncapx) > 1:
                bus, cshunt = convert_dgs_to_controllable_shunt_from_elmshnt(
                    elmshnt=elmshnt,
                    stacubic_dict=stacubic_dict,
                    buses=grid.buses,
                    logger=logger,
                    cubics_by_objid=cubics_by_objid,
                    bus_by_term_id=bus_by_term_id,
                    frequency=frequency
                )
                apply_cubicle_switch_state(device=cshunt, element_id=elmshnt.ID, cubics_by_objid=cubics_by_objid,
                                            switch_by_cubic_id=switch_by_cubic_id)
                grid.add_controllable_shunt(bus=bus, api_obj=cshunt)
            else:
                bus, shunt = convert_dgs_to_shunt(
                    elmshnt=elmshnt,
                    stacubic_dict=stacubic_dict,
                    buses=grid.buses,
                    logger=logger,
                    cubics_by_objid=cubics_by_objid,
                    bus_by_term_id=bus_by_term_id,
                    phase_map=phase_map,
                    frequency=frequency
                )
                apply_cubicle_switch_state(device=shunt, element_id=elmshnt.ID, cubics_by_objid=cubics_by_objid,
                                            switch_by_cubic_id=switch_by_cubic_id)
                grid.add_shunt(bus=bus, api_obj=shunt)
        except (ValueError, NotImplementedError) as error:
            logger.add_warning(
                msg="DGS equipment skipped: " + str(error),
                device=elmshnt.loc_name, device_class=elmshnt.element_type,
                value=elmshnt.ID,
            )


def add_elmsvs_devices(dgs_grid: DgsCircuit,
                        grid: dev.MultiCircuit,
                        stacubic_dict: Dict[str, List[int]],
                        use_vsc_for_injections: bool,
                        logger: Logger,
                        cubics_by_objid: Dict[str, List[StaCubic]],
                        bus_by_term_id: Dict[str, dev.Bus],
                        use_complete_models_for_injections: bool = False,
                        complete_injection_hosts: List[dev.DynamicDevice] | None = None,
                        switch_by_cubic_id: Dict[str, StaSwitch] | None = None) -> None:
    """
    Add elmsvs devices.

    :param dgs_grid: dgs_grid parameter.
    :param grid: grid parameter.
    :param stacubic_dict: stacubic_dict parameter.
    :param use_vsc_for_injections: use_vsc_for_injections parameter.
    :param logger: logger parameter.
    :param cubics_by_objid: cubics_by_objid parameter.
    :param bus_by_term_id: bus_by_term_id parameter.
    :param switch_by_cubic_id: Cubicle switches by cubicle identifier.
    :return: Function result.
    """
    terms_by_id: Dict[str, ElmTerm] = {ref_id(elmterm.ID): elmterm for elmterm in dgs_grid.elmterms}
    for elmsvs in dgs_grid.elmsvss:
        # Isolate native conversion failures so independent equipment still imports.
        try:
            shunt: dev.ControllableShunt | dev.Shunt | dev.StaticGenerator | None = None
            if use_vsc_for_injections:
                dc_bus, vsc = convert_dgs_svs_to_vsc(
                    elmsvs=elmsvs,
                    stacubic_dict=stacubic_dict,
                    buses=grid.buses,
                    logger=logger,
                    cubics_by_objid=cubics_by_objid,
                    bus_by_term_id=bus_by_term_id
                )
                grid.add_bus(dc_bus)
                apply_cubicle_switch_state(device=vsc, element_id=elmsvs.ID, cubics_by_objid=cubics_by_objid,
                                            switch_by_cubic_id=switch_by_cubic_id)
                grid.add_vsc(vsc)
            elif elmsvs.i_ctrl == 1 and elmsvs.i_droop != 0:
                bus: dev.Bus = get_injection_bus(elm_id=elmsvs.ID, stacubic_dict=stacubic_dict,
                                                 buses=grid.buses, cubics_by_objid=cubics_by_objid,
                                                 bus_by_term_id=bus_by_term_id)
                droop_shunt: dev.ControllableShunt = convert_dgs_svs_to_droop_shunt(
                    elmsvs=elmsvs, bus=bus, terms_by_id=terms_by_id, bus_by_term_id=bus_by_term_id)
                apply_cubicle_switch_state(device=droop_shunt, element_id=elmsvs.ID, cubics_by_objid=cubics_by_objid,
                                            switch_by_cubic_id=switch_by_cubic_id)
                shunt = droop_shunt
                grid.add_controllable_shunt(bus=bus, api_obj=droop_shunt)
                if use_complete_models_for_injections and complete_injection_hosts is not None:
                    complete_injection_hosts.append(droop_shunt)
            else:
                bus, cshunt = convert_dgs_to_controllable_shunt_from_svs(
                    elmsvs=elmsvs,
                    stacubic_dict=stacubic_dict,
                    buses=grid.buses,
                    logger=logger,
                    cubics_by_objid=cubics_by_objid,
                    bus_by_term_id=bus_by_term_id
                )
                apply_cubicle_switch_state(device=cshunt, element_id=elmsvs.ID, cubics_by_objid=cubics_by_objid,
                                            switch_by_cubic_id=switch_by_cubic_id)
                # Retain every native SVS as a controllable-shunt object so its
                # limits, connection, and control route survive a DGS round trip.
                grid.add_controllable_shunt(bus=bus, api_obj=cshunt)
                shunt = cshunt
                if use_complete_models_for_injections and complete_injection_hosts is not None:
                    complete_injection_hosts.append(shunt)
                else:
                    pass


            if shunt is not None:
                if isinstance(shunt, dev.ControllableShunt):
                    # Both droop and ordinary voltage control resolve the same native
                    # controlled node and optional bus-target voltage selection.
                    node_id: str = ref_id(elmsvs.cpCtrlNode)
                    node: dev.Bus | None = bus_by_term_id.get(node_id, None)
                    if node is not None:
                        shunt.control_bus = node
                    else:
                        # An empty reference is local control. A named node that
                        # does not resolve must not become local control silently.
                        if node_id:
                            logger.add_warning(
                                msg=f'Controlled node {node_id} is not an imported terminal; using the local bus',
                                device=elmsvs.loc_name or elmsvs.ID,
                                device_class='ElmSvs',
                                device_property='cpCtrlNode',
                                value=node_id,
                            )
                        else:
                            pass
                        node = shunt.bus
                    if elmsvs.uset_mode == 1:
                        source_node: ElmTerm | None = terms_by_id.get(node_id, None)
                        if source_node is None:
                            source_node = next((term for term in dgs_grid.elmterms
                                                if bus_by_term_id.get(ref_id(term.ID), None) is node), None)
                        else:
                            pass
                        if source_node is not None:
                            shunt.Vset = float(source_node.vtarget)
                        else:
                            pass
                    else:
                        pass
                else:
                    pass
            else:
                pass
        except (ValueError, NotImplementedError) as error:
            logger.add_warning(
                msg="DGS equipment skipped: " + str(error),
                device=elmsvs.loc_name, device_class=elmsvs.element_type,
                value=elmsvs.ID,
            )


def add_elmcoup_switches(dgs_grid: DgsCircuit,
                          grid: dev.MultiCircuit,
                          cubics_by_objid: Dict[str, List[StaCubic]],
                          bus_by_term_id: Dict[str, dev.Bus],
                          switch_by_cubic_id: Dict[str, StaSwitch],
                          typ_switch_dict: Dict[str, TypSwitch],
                          baseMVA: float,
                          logger: Logger) -> None:
    """
    Add elmcoup switches.

    :param dgs_grid: dgs_grid parameter.
    :param grid: grid parameter.
    :param cubics_by_objid: cubics_by_objid parameter.
    :param bus_by_term_id: bus_by_term_id parameter.
    :param switch_by_cubic_id: switch_by_cubic_id parameter.
    :param typ_switch_dict: typ_switch_dict parameter.
    :param baseMVA: baseMVA parameter.
    :param logger: logger parameter.
    :return: Function result.
    """
    vg_switches: List[dev.Switch] = convert_dgs_to_switches_from_elmcoup(
        elmcoups=dgs_grid.elmcoups,
        cubics_by_objid=cubics_by_objid,
        bus_by_term_id=bus_by_term_id,
        switch_by_cubic_id=switch_by_cubic_id,
        typ_switch_by_id=typ_switch_dict,
        sbase_mva=baseMVA,
        logger=logger
    )
    for switch in vg_switches:
        grid.add_switch(obj=switch)


def add_elmzpu_series_reactances(dgs_grid: DgsCircuit,
                                  grid: dev.MultiCircuit,
                                  bus_by_term_id: Dict[str, dev.Bus],
                                  stacubic_dict: Dict[str, List[int]],
                                  cubics_by_objid: Dict[str, List[StaCubic]],
                                  logger: Logger,
                                  baseMVA: float,
                                  branch_group_by_id: Dict[str, dev.BranchGroup]) -> None:
    """
    Add elmzpu series reactances.

    :param dgs_grid: dgs_grid parameter.
    :param grid: grid parameter.
    :param bus_by_term_id: bus_by_term_id parameter.
    :param stacubic_dict: stacubic_dict parameter.
    :param cubics_by_objid: cubics_by_objid parameter.
    :param logger: logger parameter.
    :param baseMVA: baseMVA parameter.
    :param branch_group_by_id: branch_group_by_id parameter.
    :return: Function result.
    """
    for elmzpu in dgs_grid.elmzpus:
        # Isolate native conversion failures so independent equipment still imports.
        try:
            reactance = convert_dgs_common_impedance_to_series_reactance(
                element=elmzpu,
                buses=grid.buses,
                bus_by_terminal_id=bus_by_term_id,
                stacubic_dict=stacubic_dict,
                cubics_by_obj_id=cubics_by_objid,
                logger=logger,
                Sbase_vg=baseMVA
            )
            fold_id = ref_id(elmzpu.fold_id)
            if fold_id is not None and fold_id != "":
                branch_group = branch_group_by_id.get(fold_id)
                if branch_group is not None:
                    reactance.group = branch_group
            grid.add_series_reactance(reactance)
        except (ValueError, NotImplementedError) as error:
            logger.add_warning(
                msg="DGS equipment skipped: " + str(error),
                device=elmzpu.loc_name, device_class=elmzpu.element_type,
                value=elmzpu.ID,
            )


def add_elmscap_series_reactances(dgs_grid: DgsCircuit,
                                   grid: dev.MultiCircuit,
                                   bus_by_term_id: Dict[str, dev.Bus],
                                   stacubic_dict: Dict[str, List[int]],
                                   cubics_by_objid: Dict[str, List[StaCubic]],
                                   logger: Logger,
                                   baseMVA: float,
                                   branch_group_by_id: Dict[str, dev.BranchGroup]) -> None:
    """
    Add elmscap series reactances.

    :param dgs_grid: dgs_grid parameter.
    :param grid: grid parameter.
    :param bus_by_term_id: bus_by_term_id parameter.
    :param stacubic_dict: stacubic_dict parameter.
    :param cubics_by_objid: cubics_by_objid parameter.
    :param logger: logger parameter.
    :param baseMVA: baseMVA parameter.
    :param branch_group_by_id: branch_group_by_id parameter.
    :return: Function result.
    """
    for elmscap in dgs_grid.elmscaps:
        # Isolate conversion failure to this equipment row.
        try:
            reactance = convert_dgs_series_capacitor_to_reactance(
                element=elmscap,
                buses=grid.buses,
                bus_by_terminal_id=bus_by_term_id,
                stacubic_dict=stacubic_dict,
                cubics_by_obj_id=cubics_by_objid,
                logger=logger,
                sbase_mva=baseMVA,
                frequency_hz=grid.fBase
            )
            fold_id = ref_id(elmscap.fold_id)
            if fold_id is not None and fold_id != "":
                branch_group = branch_group_by_id.get(fold_id)
                if branch_group is not None:
                    reactance.group = branch_group
            if isinstance(reactance, dev.Switch):
                grid.add_switch(obj=reactance)
            else:
                grid.add_series_reactance(obj=reactance)
        except (ValueError, NotImplementedError) as error:
            logger.add_warning(
                msg="DGS equipment skipped: " + str(error),
                device=elmscap.loc_name, device_class=elmscap.element_type,
                value=elmscap.ID,
            )


def add_elmsind_series_reactances(dgs_grid: DgsCircuit,
                                   grid: dev.MultiCircuit,
                                   bus_by_term_id: Dict[str, dev.Bus],
                                   stacubic_dict: Dict[str, List[int]],
                                   cubics_by_objid: Dict[str, List[StaCubic]],
                                   typsind_raw_dict: Dict[str, TypSind],
                                   logger: Logger,
                                   baseMVA: float,
                                   branch_group_by_id: Dict[str, dev.BranchGroup],
                                   switch_by_cubic_id: Dict[str, StaSwitch]) -> None:
    """
    Add elmsind series reactances.

    :param dgs_grid: dgs_grid parameter.
    :param grid: grid parameter.
    :param bus_by_term_id: bus_by_term_id parameter.
    :param stacubic_dict: stacubic_dict parameter.
    :param cubics_by_objid: cubics_by_objid parameter.
    :param typsind_raw_dict: typsind_raw_dict parameter.
    :param logger: logger parameter.
    :param baseMVA: baseMVA parameter.
    :param branch_group_by_id: branch_group_by_id parameter.
    :param switch_by_cubic_id: Cubicle switches by cubicle identifier.
    :return: Function result.
    """
    for elmsind in dgs_grid.elmsinds:
        # Isolate conversion failure to this equipment row.
        try:
            reactance = convert_dgs_to_series_reactance(
                element=elmsind,
                buses=grid.buses,
                bus_by_terminal_id=bus_by_term_id,
                stacubic_dict=stacubic_dict,
                cubics_by_obj_id=cubics_by_objid,
                typsind_dict=typsind_raw_dict,
                logger=logger,
                sbase_mva=baseMVA
            )
            # A cubicle breaker disconnects the physical reactor even when its
            # own out-of-service flag remains clear in the DGS equipment row.
            apply_cubicle_switch_state(device=reactance, element_id=elmsind.ID,
                                        cubics_by_objid=cubics_by_objid,
                                        switch_by_cubic_id=switch_by_cubic_id)
            fold_id = ref_id(elmsind.fold_id)
            if fold_id is not None and fold_id != "":
                branch_group = branch_group_by_id.get(fold_id)
                if branch_group is not None:
                    reactance.group = branch_group
            if isinstance(reactance, dev.DcLine):
                grid.add_dc_line(obj=reactance)
            else:
                grid.add_series_reactance(obj=reactance)
        except (ValueError, NotImplementedError) as error:
            logger.add_warning(
                msg="DGS equipment skipped: " + str(error),
                device=elmsind.loc_name, device_class=elmsind.element_type,
                value=elmsind.ID,
            )
