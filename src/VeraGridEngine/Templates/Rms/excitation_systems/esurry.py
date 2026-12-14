# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL ESURRY, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""ESURRY (IEEE Type AC1A) excitation system model."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Templates.Rms.excitation_systems.rotating_exciter_base import (
    build_saturation_expr,
)
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def _inv_fex_expr(k_c: Expr, efd0: Expr, ifd0: Expr) -> Expr:
    """Build symbolic inverse rectifier regulation ``invFEX(K_C, Efd0, Ifd0)``.

    Matches ``Electrical.Controls.PSSE.ES.BaseClasses.invFEX`` across
    all four piecewise operating regions.

    :param k_c: Rectifier regulation factor symbol.
    :param efd0: Initial generator field voltage expression.
    :param ifd0: Initial generator field current expression.
    :return: Initial internal exciter voltage ``VE0`` expression.
    """
    kc_ifd: Expr = k_c * ifd0
    is_pos: Expr = sym.heaviside(ifd0)

    # Region 2: K_C * Ifd0 / (Efd0 + 0.577 * K_C * Ifd0) <= 0.433.
    ve_2: Expr = efd0 + Const(0.577) * kc_ifd
    r2: Expr = sym.safe_divide(kc_ifd, ve_2, Const(1.0))
    in_b2: Expr = Const(1.0) - sym.heaviside(r2 - Const(0.433))

    # Region 3: 0.433 < K_C * Ifd0 / sqrt((Efd0^2 + (K_C * Ifd0)^2) / 0.75) < 0.75.
    ve_3: Expr = sym.sqrt((efd0 ** 2 + kc_ifd ** 2) / Const(0.75))
    r3: Expr = sym.safe_divide(kc_ifd, ve_3, Const(1.0))
    in_b3: Expr = sym.heaviside(r3 - Const(0.433)) * sym.heaviside(Const(0.75) - r3)

    # Region 4: (Efd0 + 1.732 * K_C * Ifd0) / 1.732.
    ve_4: Expr = (efd0 + Const(1.732) * kc_ifd) / Const(1.732)

    ve_pos: Expr = in_b2 * ve_2 + (Const(1.0) - in_b2) * (in_b3 * ve_3 + (Const(1.0) - in_b3) * ve_4)
    return (Const(1.0) - is_pos) * efd0 + is_pos * ve_pos


def build_esurry_template(
    vf: VarFactory,
    name: str | None = None,
    T_R: float = 0.0,
    T_1: float = 0.0,
    T_A: float = 0.0,
    T_B: float = 0.0,
    T_C: float = 0.0,
    T_D: float = 0.0,
    T_E: float = 0.8,
    K_10: float = 1.0,
    K_16: float = 1.0,
    K_F: float = 0.03,
    T_F: float = 1.0,
    K_C: float = 0.2,
    K_D: float = 0.48,
    K_E: float = 1.0,
    E_1: float = 5.25,
    E_2: float = 7.0,
    S_EE_1: float = 0.03,
    S_EE_2: float = 0.1,
    V_RMAX: float = 6.03,
    V_RMIN: float = -5.43,
) -> RmsModelTemplate:
    """Build the ESURRY (IEEE AC1A) excitation system template.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param T_R: Transducer time constant in seconds.
    :param T_1: Feedback filter time constant in seconds.
    :param T_A: First lead-lag numerator time constant in seconds.
    :param T_B: First lead-lag denominator time constant in seconds.
    :param T_C: Second lead-lag numerator time constant in seconds.
    :param T_D: Second lead-lag denominator time constant in seconds.
    :param T_E: Exciter time constant in seconds (must be positive).
    :param K_10: Forward regulator gain (must be nonzero).
    :param K_16: Feedback gain.
    :param K_F: Rate feedback gain.
    :param T_F: Rate feedback time constant in seconds (must be positive).
    :param K_C: Rectifier regulation factor (nonnegative).
    :param K_D: Exciter internal reactance / demagnetizing factor.
    :param K_E: Exciter field resistance constant.
    :param E_1: Field voltage saturation point 1.
    :param E_2: Field voltage saturation point 2.
    :param S_EE_1: Saturation factor at E_1.
    :param S_EE_2: Saturation factor at E_2.
    :param V_RMAX: Voltage regulator maximum output.
    :param V_RMIN: Voltage regulator minimum output.
    :return: BaseExciter-compatible IEEE AC1A excitation system template.
    :raises ValueError: Invalid parameter values.
    """
    all_params: tuple[float, ...] = (
        T_R, T_1, T_A, T_B, T_C, T_D, T_E, K_10, K_16, K_F, T_F,
        K_C, K_D, K_E, E_1, E_2, S_EE_1, S_EE_2, V_RMAX, V_RMIN,
    )
    if not all(math.isfinite(val) for val in all_params):
        raise ValueError("ESURRY parameters must be finite")
    elif min(T_R, T_1, T_A, T_B, T_C, T_D, K_C) < 0.0:
        raise ValueError("ESURRY filter times and K_C must be nonnegative")
    elif T_E <= 0.0 or T_F <= 0.0:
        raise ValueError("ESURRY T_E and T_F must be strictly positive")
    elif K_10 == 0.0:
        raise ValueError("ESURRY K_10 must be nonzero")
    elif V_RMIN > V_RMAX:
        raise ValueError("ESURRY requires V_RMIN <= V_RMAX")
    else:
        pass

    label: str = "ESURRY" if name is None else name
    c: ControlRealization = ControlRealization(vf, label)

    # Declare runtime parameters in order.
    t_r_var: Var = c.parameter("T_R", T_R)
    t_1_var: Var = c.parameter("T_1", T_1)
    t_a_var: Var = c.parameter("T_A", T_A)
    t_b_var: Var = c.parameter("T_B", T_B)
    t_c_var: Var = c.parameter("T_C", T_C)
    t_d_var: Var = c.parameter("T_D", T_D)
    t_e_var: Var = c.parameter("T_E", T_E)
    k_10_var: Var = c.parameter("K_10", K_10)
    k_16_var: Var = c.parameter("K_16", K_16)
    k_f_var: Var = c.parameter("K_F", K_F)
    t_f_var: Var = c.parameter("T_F", T_F)
    k_c_var: Var = c.parameter("K_C", K_C)
    k_d_var: Var = c.parameter("K_D", K_D)
    k_e_var: Var = c.parameter("K_E", K_E)
    e_1_var: Var = c.parameter("E_1", E_1)
    e_2_var: Var = c.parameter("E_2", E_2)
    s_ee_1_var: Var = c.parameter("S_EE_1", S_EE_1)
    s_ee_2_var: Var = c.parameter("S_EE_2", S_EE_2)
    v_rmax_var: Var = c.parameter("V_RMAX", V_RMAX)
    v_rmin_var: Var = c.parameter("V_RMIN", V_RMIN)

    # Declare BaseExciter input ports; ECOMP is first for terminal-voltage linearization.
    ecomp: Var = c.input("ECOMP", Const(1.0))
    vothsg: Var = c.input("VOTHSG", Const(0.0))
    vuel: Var = c.input("VUEL", Const(0.0))
    voel: Var = c.input("VOEL", Const(0.0))
    xadifd: Var = c.input("XADIFD", Const(0.0))
    efd0: Var = c.input("EFD0", Const(1.0))
    _ = voel

    # Equilibrium initialization: VE0 = invFEX(K_C, EFD0, XADIFD), VFE0 = VR0.
    ve0_init: Expr = _inv_fex_expr(k_c_var, efd0, xadifd)
    se0_init: Expr = build_saturation_expr(
        ve0_init, e_1_var, e_2_var, s_ee_1_var, s_ee_2_var, S_EE_1, S_EE_2, E_1, E_2,
    )
    vfe0_init: Expr = ve0_init * (se0_init + k_e_var) + xadifd * k_d_var
    vr0_init: Expr = vfe0_init

    # Fixed reference parameters determined at initialization.
    v_ref: Var = vf.add_var(name=f"V_REF_{label}")
    c.block.event_dict[v_ref] = vf.add_const(value=None)
    c.block.init_eqs[v_ref] = vr0_init / k_10_var + ecomp

    i_ref: Var = vf.add_var(name=f"I_REF_{label}")
    c.block.event_dict[i_ref] = vf.add_const(value=None)
    c.block.init_eqs[i_ref] = k_16_var * vfe0_init

    # Pre-declare exciter internal voltage state V_EX (limited rotating exciter).
    v_ex: Var = vf.add_var(name=f"VEX_{label}")
    se_runtime: Expr = build_saturation_expr(
        v_ex, e_1_var, e_2_var, s_ee_1_var, s_ee_2_var, S_EE_1, S_EE_2, E_1, E_2,
    )
    v_fe: Var = c.algebraic("V_FE", v_ex * (k_e_var + se_runtime) + k_d_var * xadifd, vfe0_init)

    # Feedback path: simpleLag1 -> gain1 & washout -> add3_3.
    v_fe_filtered: Var = c.lag("FeedbackFilter", v_fe, t_1_var, T_1, vfe0_init)
    v_fe_washout: Var = c.washout("RateFeedback", v_fe_filtered, t_f_var, T_F, k_f_var / t_f_var, vfe0_init)
    add3_3: Expr = i_ref - k_16_var * v_fe_filtered + vuel

    # Forward voltage error and dual lead-lag compensation.
    sensed: Var = c.lag("Transducer", ecomp, t_r_var, T_R, ecomp)
    ll_init: Expr = vr0_init / k_10_var
    v_err: Var = c.algebraic("Verr", v_ref - sensed + vothsg, ll_init)
    ll1: Var = c.lead_lag("LeadLag1", v_err, t_a_var, t_b_var, T_A, T_B, ll_init)
    ll2: Var = c.lead_lag("LeadLag2", ll1, t_c_var, t_d_var, T_C, T_D, ll_init)

    # Regulator summer and static limiter producing field control I_C.
    i_c: Var = c.algebraic(
        "I_C",
        sym.hard_sat(k_10_var * ll2 + add3_3 - v_fe_washout, v_rmin_var, v_rmax_var),
        vr0_init,
    )

    # Rotating exciter with demagnetization and non-windup lower limit at 0.
    raw_deriv: Expr = (i_c - v_fe) / t_e_var
    at_or_below_zero: Expr = Const(1.0) - sym.heaviside(v_ex)
    moving_down: Expr = sym.heaviside(-raw_deriv)
    c.differential(v_ex, raw_deriv * (Const(1.0) - at_or_below_zero * moving_down), ve0_init)

    # Rectifier commutation voltage drop: EFD = V_EX * FEX(max(0, K_C * XADIFD / V_EX)).
    i_n: Expr = sym.safe_divide(k_c_var * xadifd, v_ex, Const(1.0))
    efd_expr: Expr = v_ex * sym.f_exc(sym.max(i_n, Const(0.0)))
    efd: Var = c.algebraic("EFD", efd_expr, efd0)

    return c.finish((efd,), "AC1A Excitation System")
