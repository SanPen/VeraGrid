# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL URST5T, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""URST5T (IEEE Proposed Type ST5B) excitation system model."""
from __future__ import annotations

import math
import sys

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.procedural_logic import ResetOnRisingEdgeLogic, reset
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_urst5t_template(
    vf: VarFactory,
    name: str | None = None,
    T_R: float = 0.025,
    T_C1: float = 0.1,
    T_B1: float = 0.2,
    T_C2: float = 1.0,
    T_B2: float = 1.0,
    KR: float = 1.0,
    V_RMAX: float = 10.0,
    V_RMIN: float = -10.0,
    T_1: float = 0.58,
    K_C: float = 0.3,
) -> RmsModelTemplate:
    """Build the URST5T (IEEE ST5B) excitation system template.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param T_R: Regulator input filter time constant in seconds.
    :param T_C1: First lead-lag numerator time constant in seconds.
    :param T_B1: First lead-lag denominator time constant in seconds.
    :param T_C2: Second lead-lag numerator time constant in seconds.
    :param T_B2: Second lead-lag denominator time constant in seconds.
    :param KR: Voltage regulator gain (must be positive).
    :param V_RMAX: Maximum regulator output.
    :param V_RMIN: Minimum regulator output.
    :param T_1: Thyristor bridge firing control equivalent time constant in seconds.
    :param K_C: Rectifier loading factor proportional to commutating reactance.
    :return: BaseExciter-compatible IEEE ST5B excitation system template.
    :raises ValueError: Invalid parameter values.
    """
    all_params: tuple[float, ...] = (T_R, T_C1, T_B1, T_C2, T_B2, KR, V_RMAX, V_RMIN, T_1, K_C)
    if not all(math.isfinite(val) for val in all_params):
        raise ValueError("URST5T parameters must be finite")
    elif min(T_R, T_C1, T_B1, T_C2, T_B2, T_1, K_C) < 0.0:
        raise ValueError("URST5T time constants and K_C must be nonnegative")
    elif KR <= 0.0:
        raise ValueError("URST5T KR must be strictly positive")
    elif V_RMIN > V_RMAX:
        raise ValueError("URST5T requires V_RMIN <= V_RMAX")
    else:
        pass

    label: str = "URST5T" if name is None else name
    c: ControlRealization = ControlRealization(vf, label)

    # Declare runtime parameters in order.
    t_r_var: Var = c.parameter("T_R", T_R)
    t_c1_var: Var = c.parameter("T_C1", T_C1)
    t_b1_var: Var = c.parameter("T_B1", T_B1)
    t_c2_var: Var = c.parameter("T_C2", T_C2)
    t_b2_var: Var = c.parameter("T_B2", T_B2)
    kr_var: Var = c.parameter("KR", KR)
    v_rmax_var: Var = c.parameter("V_RMAX", V_RMAX)
    v_rmin_var: Var = c.parameter("V_RMIN", V_RMIN)
    t_1_var: Var = c.parameter("T_1", T_1)
    k_c_var: Var = c.parameter("K_C", K_C)

    # Declare BaseExciter inputs and VT; VUEL/VOEL are seeded at inactive gate bounds.
    ecomp: Var = c.input("ECOMP", Const(1.0))
    vothsg: Var = c.input("VOTHSG", Const(0.0))
    vuel: Var = c.input("VUEL", Const(-1.0e6))
    voel: Var = c.input("VOEL", Const(1.0e6))
    xadifd: Var = c.input("XADIFD", Const(0.0))
    efd0: Var = c.input("EFD0", Const(1.0))
    vt: Var = c.input("VT", Const(1.0))

    # Equilibrium initialization: VR0 = EFD0 + K_C * XADIFD, V_REF = VR0 / KR + ECOMP.
    vr0_init: Expr = efd0 + k_c_var * xadifd
    ll_init: Expr = vr0_init / kr_var

    v_ref: Var = vf.add_var(name=f"V_REF_{label}")
    c.block.event_dict[v_ref] = vf.add_const(value=None)
    c.block.init_eqs[v_ref] = ll_init + ecomp

    # Transducer delay and voltage error with HV/LV gate limits.
    sensed: Var = c.lag("Transducer", ecomp, t_r_var, T_R, ecomp)
    diff_v: Expr = v_ref - sensed
    hv_gate: Expr = sym.max(diff_v, vuel)
    lv_gate: Expr = sym.min(hv_gate, voel)
    verr1: Var = c.algebraic("Verr1", vothsg + lv_gate, ll_init)

    # Dual non-windup bounded lead-lag compensators with scaled limits.
    ll_min: Expr = v_rmin_var / kr_var
    ll_max: Expr = v_rmax_var / kr_var
    ll1: Var = c.bounded_lead_lag("LL1", verr1, t_c1_var, t_b1_var, T_C1, T_B1, ll_init, ll_min, ll_max)
    ll2: Var = c.bounded_lead_lag("LL2", ll1, t_c2_var, t_b2_var, T_C2, T_B2, ll_init, ll_min, ll_max)

    # Regulator gain and static limiter.
    vr_limited: Var = c.algebraic("VrLimited", sym.hard_sat(kr_var * ll2, v_rmin_var, v_rmax_var), vr0_init)

    # Variable-limit firing control lag (SimpleLagLimVar) bounded by [V_RMIN * VT, V_RMAX * VT].
    v_min_expr: Expr = v_rmin_var * vt
    v_max_expr: Expr = v_rmax_var * vt
    firing_init: Expr = sym.hard_sat(vr0_init, v_min_expr, v_max_expr)
    firing_out: Var
    if T_1 == 0.0:
        firing_out = c.algebraic("FiringLag", sym.hard_sat(vr_limited, v_min_expr, v_max_expr), firing_init)
    else:
        firing_state: Var = vf.add_var(name=f"FiringLagState_{label}")
        firing_out = c.algebraic("FiringLag", sym.hard_sat(firing_state, v_min_expr, v_max_expr), firing_init)
        # Track the clipped output and reset wound-up memory when the drive reverses.
        c.differential(firing_state, (vr_limited - firing_out) / t_1_var, firing_init)
        eps: Const = Const(sys.float_info.epsilon)
        upper_reversal: Expr = sym.heaviside(firing_out - v_max_expr + eps) * sym.heaviside(firing_out - vr_limited)
        lower_reversal: Expr = sym.heaviside(v_min_expr - firing_out + eps) * sym.heaviside(vr_limited - firing_out)
        reset_logic: ResetOnRisingEdgeLogic = reset(
            firing_state, upper_reversal + lower_reversal > Const(0.), firing_out,
            name='FiringLagRecovery_' + label)
        # Runtime discontinuities are committed only after an accepted step.
        reset_logic.accepted_boundary_only = True
        c.block.procedural_logic.append(reset_logic)

    # Subtract rectifier commutation drop K_C * XADIFD to obtain EFD.
    efd: Var = c.algebraic("EFD", firing_out - k_c_var * xadifd, efd0)
    return c.finish((efd,), "IEEE Proposed Type ST5B Excitation System")
