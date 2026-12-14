# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Controls.Simulink.ES.ExcitationSystem,
# copyright 2016-2026 Luigi Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Simulink-style excitation system with OEL and PSS (Controls.Simulink.ES.ExcitationSystem)."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_oel_stage(c: ControlRealization, ifd: Var, vol_cont_input: Expr,
                     ifd_lim: float, r: float, f: float, l1: float) -> Var:
    """Build the Simulink over-excitation limiter (OEL) stage.

    Implements ``Controls.Simulink.OEL.OEL`` with ``init_OEL_Timer = 0``:
    a piecewise tangent saturation block on ``ifd - ifd_lim``, a non-windup
    timer integrator bounded on ``[L1, 10000.0]``, a relay switching to
    ``ifd_lim - ifd`` when ``Timer > 0``, and a minimum gate with the voltage
    control input.

    :param c: Controller realization builder.
    :param ifd: Field current input variable.
    :param vol_cont_input: Voltage control error signal.
    :param ifd_lim: Field current limit threshold.
    :param r: Tangent slope angle in radians.
    :param f: Tangent block offset when ``ifd >= ifd_lim``.
    :param l1: Lower limit of the OEL timer integrator.
    :return: Limited voltage control output signal.
    :raises ValueError: Nonfinite parameters, ``cos(r) == 0``, or ``L1 > 10000.0``.
    """
    values: tuple[float, ...] = (ifd_lim, r, f, l1)
    if not all(math.isfinite(value) for value in values):
        raise ValueError('OEL parameters must be finite')
    elif abs(math.cos(r)) <= 1e-12:
        raise ValueError('OEL parameter r must not make tan(r) singular')
    elif l1 > 10000.0:
        raise ValueError('OEL lower timer limit L1 must not exceed 10000.0')
    else:
        pass

    ifd_lim_param: Var = c.parameter('ifd_lim', ifd_lim)
    r_param: Var = c.parameter('r', r)
    f_param: Var = c.parameter('f', f)
    l1_param: Var = c.parameter('L1', l1)

    # Excess field current above the OEL pickup threshold.
    p1: Expr = ifd - ifd_lim_param

    # SaturationBlockTan: -1 for p1 <= -0.1, 0 for -0.1 < p1 < 0, tan(r)*p1 + f for p1 >= 0.
    below_deadband: Expr = Const(1.0) - sym.heaviside(p1 + Const(0.1))
    above_zero: Expr = Const(1.0) - sym.heaviside(-p1)
    n1: Expr = below_deadband * Const(-1.0) + above_zero * (sym.tan(r_param) * p1 + f_param)

    # Non-windup timer integrator initialized at 0.0 as specified by init_OEL_Timer=0.
    timer_state: Var = c.vf.add_var(name=f'OELTimer_{c.name}')
    c.differential(timer_state, n1, Const(0.0), lower=l1_param, upper=Const(10000.0))

    # Relay: y = (ifd_lim - ifd) if Timer > 0 else VolContinput.
    relay_active: Expr = sym.heaviside(timer_state)
    relay_out: Expr = relay_active * (-p1) + (Const(1.0) - relay_active) * vol_cont_input

    # Minimum gate ensures OEL can only reduce the excitation demand.
    return c.algebraic('OELOutput', sym.min(relay_out, vol_cont_input), vol_cont_input)


def build_exciter_stage(c: ControlRealization, oel_output: Var, vfd0: float,
                         g: float, ta: float, tb: float, l2: float,
                         initial_tgr_input: Expr) -> Var:
    """Build the transient gain reduction and limited integrator exciter stage.

    Implements the forward path ``LeadLag(K=G, T1=Ta, T2=Tb)`` followed by
    feedback subtraction of ``vfd``, gain ``Ka = 10``, and non-windup
    integrator ``LimIntegrator(outMin=0, outMax=L2, y_start=vfd0)``.

    :param c: Controller realization builder.
    :param oel_output: Output from the OEL stage.
    :param vfd0: Initial field voltage.
    :param g: Exciter steady-state gain.
    :param ta: Transient gain reduction lead time constant in seconds.
    :param tb: Transient gain reduction lag time constant in seconds.
    :param l2: Upper field voltage limit.
    :param initial_tgr_input: Equilibrium input to the transient gain reduction block.
    :return: Field voltage output variable ``vfd``.
    :raises ValueError: Invalid exciter gains, time constants, or initial bounds.
    """
    values: tuple[float, ...] = (vfd0, g, ta, tb, l2)
    if not all(math.isfinite(value) for value in values):
        raise ValueError('Exciter parameters must be finite')
    elif g <= 0.0:
        raise ValueError('Exciter gain G must be positive')
    elif l2 < 0.0:
        raise ValueError('Exciter upper limit L2 must be nonnegative')
    elif not 0.0 <= vfd0 <= l2:
        raise ValueError('Initial field voltage vfd0 must lie within [0, L2]')
    elif ta < 0.0 or tb < 0.0:
        raise ValueError('Exciter time constants Ta and Tb must be nonnegative')
    elif tb == 0.0 and ta != 0.0:
        raise ValueError('Zero lag Tb requires zero lead Ta')
    else:
        pass

    g_param: Var = c.parameter('G', g)
    ta_param: Var = c.parameter('Ta', ta)
    tb_param: Var = c.parameter('Tb', tb)
    l2_param: Var = c.parameter('L2', l2)
    vfd0_param: Var = c.parameter('vfd0', vfd0)

    # Pre-declare vfd so the feedback summing junction can reference it.
    vfd: Var = c.vf.add_var(name=f'vfd_{c.name}')

    # Transient gain reduction LeadLag(K=G, T1=Ta, T2=Tb, y_start=vfd0).
    tgr_signal: Expr = g_param * oel_output
    tgr_init: Expr = g_param * initial_tgr_input
    tgr_out: Var
    if abs(ta - tb) < 1e-12:
        tgr_out = c.algebraic('Tgr', tgr_signal, tgr_init)
    else:
        tgr_out = c.lead_lag('Tgr', tgr_signal, ta_param, tb_param, ta, tb, tgr_init)

    # Error between TGR output and field voltage drives the Ka=10 limited integrator.
    ka_out: Expr = Const(10.0) * (tgr_out - vfd)
    return c.differential(vfd, ka_out, vfd0_param, lower=Const(0.0), upper=l2_param)


def _build_pss_stage(c: ControlRealization, omega: Var, kp: float, tw: float,
                     t1: float, t2: float, c_lim: float) -> Var:
    """Build the Simulink power system stabilizer (PSS) stage.

    Implements ``Controls.Simulink.PSS.PSS``: washout filter
    ``Kp * s / (1 + Tw * s)``, two cascaded ``LeadLag(K=1, T1=T1, T2=T2)``
    filters, and symmetric output saturation ``[-C, C]``.

    :param c: Controller realization builder.
    :param omega: Rotor speed input variable.
    :param kp: Washout gain.
    :param tw: Washout time constant in seconds.
    :param t1: Lead time constant in seconds.
    :param t2: Lag time constant in seconds.
    :param c_lim: Symmetric PSS output limit.
    :return: Stabilizer output variable ``Upss``.
    :raises ValueError: Nonfinite parameters, nonpositive ``Tw``, or invalid lead-lag times.
    """
    values: tuple[float, ...] = (kp, tw, t1, t2, c_lim)
    if not all(math.isfinite(value) for value in values):
        raise ValueError('PSS parameters must be finite')
    elif tw <= 0.0:
        raise ValueError('PSS washout time constant Tw must be positive')
    elif t1 < 0.0 or t2 < 0.0:
        raise ValueError('PSS time constants T1 and T2 must be nonnegative')
    elif t2 == 0.0 and t1 != 0.0:
        raise ValueError('Zero PSS lag T2 requires zero lead T1')
    elif c_lim < 0.0:
        raise ValueError('PSS output limit C must be nonnegative')
    else:
        pass

    kp_param: Var = c.parameter('Kp', kp)
    tw_param: Var = c.parameter('Tw', tw)
    t1_param: Var = c.parameter('T1', t1)
    t2_param: Var = c.parameter('T2', t2)
    c_param: Var = c.parameter('C', c_lim)

    # Washout transfer Kp * s / (1 + Tw * s) = (Kp / Tw) * (Tw * s / (1 + Tw * s)).
    washed: Var = c.washout('PssWashout', omega, tw_param, tw, kp_param / tw_param, omega)

    # Two cascaded unit-gain lead-lag compensators; bypass when T1 == T2.
    leadlag1: Var
    leadlag2: Var
    if abs(t1 - t2) < 1e-12:
        leadlag1 = c.algebraic('PssLeadLag1', washed, Const(0.0))
        leadlag2 = c.algebraic('PssLeadLag2', leadlag1, Const(0.0))
    else:
        leadlag1 = c.lead_lag('PssLeadLag1', washed, t1_param, t2_param, t1, t2, Const(0.0))
        leadlag2 = c.lead_lag('PssLeadLag2', leadlag1, t1_param, t2_param, t1, t2, Const(0.0))

    return c.algebraic('Upss', sym.hard_sat(leadlag2, -c_param, c_param), Const(0.0))


def build_simulink_excitation_system_template(
    vf: VarFactory,
    name: str | None = None,
    V0: float = 1.0,
    L2: float = 4.0,
    G: float = 70.0,
    Ta: float = 10.0,
    Tb: float = 20.0,
    vfd0: float = 1.0,
    r: float = 1.0,
    f: float = 0.0,
    L1: float = 0.0,
    ifd_lim: float = 2.0,
    Kp: float = 1.0,
    Tw: float = 10.0,
    T1: float = 0.1,
    T2: float = 0.02,
    C: float = 0.1,
) -> RmsModelTemplate:
    """Build the Simulink-style excitation system with OEL and PSS.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param V0: Reference terminal voltage in pu.
    :param L2: Upper field voltage limit in pu.
    :param G: Exciter steady-state gain.
    :param Ta: Transient gain reduction lead time constant in seconds.
    :param Tb: Transient gain reduction lag time constant in seconds.
    :param vfd0: Initial field voltage in pu.
    :param r: OEL tangent slope angle in radians.
    :param f: OEL tangent offset.
    :param L1: OEL timer lower limit.
    :param ifd_lim: OEL field current limit in pu.
    :param Kp: PSS washout gain.
    :param Tw: PSS washout time constant in seconds.
    :param T1: PSS lead time constant in seconds.
    :param T2: PSS lag time constant in seconds.
    :param C: Symmetric PSS output limit.
    :return: Three-input (``ifd``, ``V``, ``omega``), one-output (``vfd``) template.
    :raises ValueError: Invalid or nonfinite parameters.
    """
    if not math.isfinite(V0):
        raise ValueError('Reference voltage V0 must be finite')
    else:
        pass

    c: ControlRealization = ControlRealization(vf, 'SimulinkExcitationSystem' if name is None else name)
    v0_param: Var = c.parameter('V0', V0)

    # Standalone initialization places ifd below pickup and V at V0 - vfd0 / G for zero steady-state error.
    ifd: Var = c.input('ifd', Const(ifd_lim - 1.0))
    v_term: Var = c.input('V', v0_param - Const(vfd0 / G))
    omega: Var = c.input('omega', Const(1.0))

    upss: Var = _build_pss_stage(c, omega, Kp, Tw, T1, T2, C)
    vol_cont_input: Expr = v0_param - v_term + upss
    oel_out: Var = build_oel_stage(c, ifd, vol_cont_input, ifd_lim, r, f, L1)
    vfd: Var = build_exciter_stage(c, oel_out, vfd0, G, Ta, Tb, L2, v0_param - v_term)

    return c.finish((vfd,), 'Simulink-style excitation system with OEL and PSS')
