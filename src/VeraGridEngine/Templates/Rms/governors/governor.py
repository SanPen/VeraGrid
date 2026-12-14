# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL WEHGOV Governor, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Controls/PSSE/TG/BaseClasses/WEHGOV/Governor template."""
from __future__ import annotations

from enum import IntEnum
import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


class WehgovFeedbackMode(IntEnum):
    """Feedback control switch ``M`` for WEHGOV governor."""

    GATE_AND_POWER = 0
    PID_OUTPUT = 1


def _segment_expr(
    x: Expr,
    x_low: float,
    x_high: float,
    y_low: float,
    y_high: float,
) -> Expr:
    """Build a linear interpolation segment guarded against zero denominator.

    :param x: Input symbolic expression.
    :param x_low: Lower breakpoint abscissa.
    :param x_high: Upper breakpoint abscissa.
    :param y_low: Lower breakpoint ordinate.
    :param y_high: Upper breakpoint ordinate.
    :return: Linear segment expression or constant ``y_low`` when degenerate.
    """
    dx: float = x_high - x_low
    if dx == 0.0:
        return Const(y_low)
    else:
        slope: float = (y_high - y_low) / dx
        return (x - Const(x_low)) * Const(slope) + Const(y_low)


def _f0_from_pmech0(
    p0: Expr,
    pmech_pts: tuple[float, ...],
    flwp_pts: tuple[float, ...],
) -> Expr:
    """Compute initial water flow ``f0`` from ``PMECH0`` matching ``Governor.mo``.

    :param p0: Initial mechanical power expression.
    :param pmech_pts: Breakpoints ``(Pmech2, ..., Pmech10)``.
    :param flwp_pts: Flow ordinates ``(FLWP2, ..., FLWP9, 1.0)``.
    :return: Symbolic initial flow expression ``f0``.
    """
    heavisides: list[Expr] = list()
    for idx in range(len(pmech_pts) - 1):
        heavisides.append(sym.heaviside(p0 - Const(pmech_pts[idx])))

    bottom_seg: Expr = Const(0.0) if pmech_pts[0] == 0.0 else p0 * Const(flwp_pts[0] / pmech_pts[0])
    total: Expr = (Const(1.0) - heavisides[0]) * bottom_seg

    for idx in range(len(heavisides) - 1):
        weight: Expr = heavisides[idx] * (Const(1.0) - heavisides[idx + 1])
        seg: Expr = _segment_expr(p0, pmech_pts[idx], pmech_pts[idx + 1], flwp_pts[idx], flwp_pts[idx + 1])
        total = total + weight * seg

    top_seg: Expr = _segment_expr(p0, pmech_pts[-2], pmech_pts[-1], flwp_pts[-1], 1.0)
    return total + heavisides[-1] * top_seg


def _sg_from_f0(
    f0: Expr,
    flwg_pts: tuple[float, float, float],
    g_pts: tuple[float, float, float],
) -> Expr:
    """Compute initial gate position ``sG`` from ``f0`` matching ``Governor.mo``.

    :param f0: Initial water flow expression.
    :param flwg_pts: Flow breakpoints ``(FLWG2, FLWG3, FLWG4)``.
    :param g_pts: Gate ordinates ``(G2, G3, G4)``.
    :return: Symbolic initial gate position expression ``sG``.
    """
    h2: Expr = sym.heaviside(f0 - Const(flwg_pts[0]))
    h3: Expr = sym.heaviside(f0 - Const(flwg_pts[1]))
    h4: Expr = sym.heaviside(f0 - Const(flwg_pts[2]))

    seg_low: Expr = Const(0.0) if flwg_pts[0] == 0.0 else f0 * Const(g_pts[0] / flwg_pts[0])
    seg_23: Expr = _segment_expr(f0, flwg_pts[0], flwg_pts[1], g_pts[0], g_pts[1])
    seg_34: Expr = _segment_expr(f0, flwg_pts[1], flwg_pts[2], g_pts[1], g_pts[2])
    seg_high: Expr = _segment_expr(f0, flwg_pts[2], 1.0, g_pts[2], 1.0)

    return (
        (Const(1.0) - h2) * seg_low
        + h2 * (Const(1.0) - h3) * seg_23
        + h3 * (Const(1.0) - h4) * seg_34
        + h4 * seg_high
    )


def build_governor_template(
    vf: VarFactory,
    name: str | None = None,
    S_b: float = 100e6,
    M_b: float = 100e6,
    R_PERM_PE: float = 1.0,
    R_PERM_GATE: float = 1.0,
    T_PE: float = 0.5,
    M: int | WehgovFeedbackMode = WehgovFeedbackMode.PID_OUTPUT,
    SP_Band: float = 0.0,
    KP: float = 3.0,
    KI: float = 0.36,
    KD: float = 1.5,
    TD: float = 0.1,
    TP: float = 0.2,
    GMAX: float = 1.0,
    GMIN: float = 0.0,
    DICN: float = 0.05,
    DPV: float = 0.0,
    TDV: float = 0.2,
    GTMXOP: float = 0.1,
    GTMXCL: float = -0.2,
    Tg: float = 0.2,
    G1: float = 0.0,
    G2: float = 0.25,
    G3: float = 0.5,
    G4: float = 0.75,
    G5: float = 1.0,
    FLWG1: float = 0.0,
    FLWG2: float = 0.25,
    FLWG3: float = 0.5,
    FLWG4: float = 0.75,
    FLWG5: float = 1.0,
    FLWP1: float = 0.0,
    FLWP2: float = 0.2,
    FLWP3: float = 0.23,
    FLWP4: float = 0.4,
    FLWP5: float = 0.6,
    FLWP6: float = 0.8,
    FLWP7: float = 0.87,
    FLWP8: float = 0.9,
    FLWP9: float = 0.95,
    FLWP10: float = 1.0,
    Pmech1: float = 0.0,
    Pmech2: float = 0.0,
    Pmech3: float = 0.05,
    Pmech4: float = 0.35,
    Pmech5: float = 0.66,
    Pmech6: float = 0.82,
    Pmech7: float = 0.85,
    Pmech8: float = 0.86,
    Pmech9: float = 0.88,
    Pmech10: float = 0.9,
) -> RmsModelTemplate:
    """Build the WEHGOV governor and hydraulic actuators template.

    Implements the ``WEHGOV.Governor`` block: electrical power
    transducer ``PE_Transducer``, feedback mode switches (``M >= 1`` uses PID
    output feedback; ``M < 1`` uses electrical power and gate position), speed
    deadband ``DeadBand``, parallel PID with limited integrator ``limIntegrator1``,
    limited pilot valve ``Pilot_Valve``, rate-limited distribution valve
    ``Distribution_Valve``, and gate integrator ``limIntegrator2``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name, defaulting to ``Governor``.
    :param S_b: System base MVA (retained for API parity).
    :param M_b: Machine base MVA (retained for API parity).
    :param R_PERM_PE: Electrical power droop gain.
    :param R_PERM_GATE: Gate/PID feedback droop gain.
    :param T_PE: Electrical power transducer lag time constant in seconds.
    :param M: Feedback control switch (``>= 1`` PID output; ``< 1`` Pelec + Gate).
    :param SP_Band: Symmetric speed deadband half-width in per unit.
    :param KP: Governor proportional gain.
    :param KI: Governor integral gain.
    :param KD: Governor derivative gain.
    :param TD: Governor derivative filter time constant in seconds.
    :param TP: Pilot valve lag time constant in seconds.
    :param GMAX: Maximum gate position limit in per unit.
    :param GMIN: Minimum gate position limit in per unit.
    :param DICN: PID integral controller limit margin.
    :param DPV: Pilot valve limit margin.
    :param TDV: Distribution valve time constant in seconds.
    :param GTMXOP: Maximum gate opening rate in pu/s.
    :param GTMXCL: Maximum gate closing rate in pu/s.
    :param Tg: Distribution valve gain/time constant in seconds.
    :param G1: Gate position breakpoint 1.
    :param G2: Gate position breakpoint 2.
    :param G3: Gate position breakpoint 3.
    :param G4: Gate position breakpoint 4.
    :param G5: Gate position breakpoint 5.
    :param FLWG1: Water flow breakpoint 1 for gate curve.
    :param FLWG2: Water flow breakpoint 2 for gate curve.
    :param FLWG3: Water flow breakpoint 3 for gate curve.
    :param FLWG4: Water flow breakpoint 4 for gate curve.
    :param FLWG5: Water flow breakpoint 5 for gate curve.
    :param FLWP1: Water flow breakpoint 1 for power curve.
    :param FLWP2: Water flow breakpoint 2 for power curve.
    :param FLWP3: Water flow breakpoint 3 for power curve.
    :param FLWP4: Water flow breakpoint 4 for power curve.
    :param FLWP5: Water flow breakpoint 5 for power curve.
    :param FLWP6: Water flow breakpoint 6 for power curve.
    :param FLWP7: Water flow breakpoint 7 for power curve.
    :param FLWP8: Water flow breakpoint 8 for power curve.
    :param FLWP9: Water flow breakpoint 9 for power curve.
    :param FLWP10: Water flow breakpoint 10 for power curve.
    :param Pmech1: Mechanical power breakpoint 1.
    :param Pmech2: Mechanical power breakpoint 2.
    :param Pmech3: Mechanical power breakpoint 3.
    :param Pmech4: Mechanical power breakpoint 4.
    :param Pmech5: Mechanical power breakpoint 5.
    :param Pmech6: Mechanical power breakpoint 6.
    :param Pmech7: Mechanical power breakpoint 7.
    :param Pmech8: Mechanical power breakpoint 8.
    :param Pmech9: Mechanical power breakpoint 9.
    :param Pmech10: Mechanical power breakpoint 10.
    :return: Four-input, one-output WEHGOV Governor template.
    :raises ValueError: Invalid time constants, limits, or nonfinite parameters.
    """
    scalar_params: tuple[float, ...] = (
        S_b, M_b, R_PERM_PE, R_PERM_GATE, T_PE, SP_Band, KP, KI, KD, TD, TP,
        GMAX, GMIN, DICN, DPV, TDV, GTMXOP, GTMXCL, Tg,
        G1, G2, G3, G4, G5, FLWG1, FLWG2, FLWG3, FLWG4, FLWG5,
        FLWP1, FLWP2, FLWP3, FLWP4, FLWP5, FLWP6, FLWP7, FLWP8, FLWP9, FLWP10,
        Pmech1, Pmech2, Pmech3, Pmech4, Pmech5, Pmech6, Pmech7, Pmech8, Pmech9, Pmech10,
    )
    if not all(math.isfinite(val) for val in scalar_params):
        raise ValueError('WEHGOV Governor parameters must be finite')
    elif T_PE < 0.0 or TD <= 0.0 or TP < 0.0 or TDV <= 0.0 or Tg <= 0.0 or SP_Band < 0.0:
        raise ValueError('WEHGOV Governor requires T_PE >= 0, TP >= 0, SP_Band >= 0, and TD, TDV, Tg > 0')
    elif GMIN > GMAX or GTMXCL > GTMXOP:
        raise ValueError('WEHGOV Governor requires GMIN <= GMAX and GTMXCL <= GTMXOP')
    else:
        pass

    instance_name: str = 'Governor' if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    # Declare runtime parameters matching names and defaults.
    r_perm_pe: Var = c.parameter('R_PERM_PE', R_PERM_PE)
    r_perm_gate: Var = c.parameter('R_PERM_GATE', R_PERM_GATE)
    t_pe: Var = c.parameter('T_PE', T_PE)
    sp_band: Var = c.parameter('SP_Band', SP_Band)
    kp: Var = c.parameter('KP', KP)
    ki: Var = c.parameter('KI', KI)
    kd: Var = c.parameter('KD', KD)
    td: Var = c.parameter('TD', TD)
    tp: Var = c.parameter('TP', TP)
    gmax: Var = c.parameter('GMAX', GMAX)
    gmin: Var = c.parameter('GMIN', GMIN)
    dicn: Var = c.parameter('DICN', DICN)
    dpv: Var = c.parameter('DPV', DPV)
    tdv: Var = c.parameter('TDV', TDV)
    gtmxop: Var = c.parameter('GTMXOP', GTMXOP)
    gtmxcl: Var = c.parameter('GTMXCL', GTMXCL)
    tg: Var = c.parameter('Tg', Tg)

    # Declare open input ports; compute equilibrium gate sG from PMECH0.
    speed: Var = c.input('SPEED', Const(0.0))
    pelec: Var = c.input('PELEC', Const(0.5))
    pmech0: Var = c.input('PMECH0', Const(0.5))

    f0_expr: Expr = _f0_from_pmech0(
        pmech0,
        (Pmech2, Pmech3, Pmech4, Pmech5, Pmech6, Pmech7, Pmech8, Pmech9, Pmech10),
        (FLWP2, FLWP3, FLWP4, FLWP5, FLWP6, FLWP7, FLWP8, FLWP9),
    )
    sg_expr: Expr = _sg_from_f0(f0_expr, (FLWG2, FLWG3, FLWG4), (G2, G3, G4))

    use_pid_feedback: bool = int(M) >= int(WehgovFeedbackMode.PID_OUTPUT)
    pref_init: Expr = r_perm_gate * sg_expr if use_pid_feedback else r_perm_pe * pelec + r_perm_gate * sg_expr
    pref: Var = c.input('PREF', pref_init)

    # Electrical power transducer lag.
    pe_transducer: Var = c.lag('PE_Transducer', r_perm_pe * pelec, t_pe, T_PE, r_perm_pe * pelec)

    # Pre-declare PID output and gate position so feedback switches can reference them.
    pid_out: Var = vf.add_var(name=f'add3_1_{instance_name}')
    gate_pos: Var = vf.add_var(name=f'Gate_Position_{instance_name}')

    # Feedback switches controlled by M >= 1.
    switch1_out: Expr = Const(0.0) if use_pid_feedback else pe_transducer
    switch2_out: Expr = pid_out if use_pid_feedback else gate_pos

    # Speed-error summing junction and deadband.
    multi_sum: Var = c.algebraic(
        'multiSum',
        pref - speed - switch1_out - r_perm_gate * switch2_out,
        Const(0.0),
    )
    deadband_out: Expr
    if SP_Band > 0.0:
        deadband_out = sym.max(multi_sum - sp_band, Const(0.0)) + sym.min(multi_sum + sp_band, Const(0.0))
    else:
        deadband_out = multi_sum

    # Parallel PID controller with limited integral state.
    deriv_out: Var = c.washout('derivativeLag', deadband_out, td, TD, kd / td, Const(0.0))
    lim_int1_var: Var = vf.add_var(name=f'limIntegrator1_{instance_name}')
    lim_int1: Var = c.differential(
        lim_int1_var,
        ki * deadband_out,
        sg_expr,
        gmin - dicn,
        gmax + dicn,
    )
    c.block.algebraic_vars.append(pid_out)
    c.block.algebraic_eqs.append(pid_out - (deriv_out + kp * deadband_out + lim_int1))
    c.block.init_eqs[pid_out] = sg_expr

    # Limited pilot valve lag.
    pilot_valve: Var = c.lag('Pilot_Valve', pid_out, tp, TP, sg_expr, gmin - dpv, gmax + dpv)

    # Distribution valve limited integrator and gate position limited integrator.
    dist_valve_var: Var = vf.add_var(name=f'Distribution_Valve_{instance_name}')
    dist_valve: Var = c.differential(
        dist_valve_var,
        (pilot_valve - gate_pos - dist_valve_var) / tdv,
        Const(0.0),
        gtmxcl * tg,
        gtmxop * tg,
    )
    c.differential(gate_pos, dist_valve / tg, sg_expr, gmin, gmax)

    return c.finish((gate_pos,), 'WEHGOV governor and hydraulic actuators')
