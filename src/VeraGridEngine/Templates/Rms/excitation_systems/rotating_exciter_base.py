# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL RotatingExciterBase, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""RotatingExciterBase rotating exciter model.

Deviation from : 's ``RotatingExciterBase`` leaves ``sISO`` as a
replaceable ``Modelica.Blocks.Interfaces.SISO`` interface to be redeclared by
subclasses. To provide a standalone, square DAE template here, ``sISO`` is
realized as the standard ``1 / (s * T_E)`` integrator (matching
``RotatingExciter``).
"""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Templates.Rms.excitation_systems.ieeex1_ieeest_rms_template import (
    quadratic_saturation_coefficients,
)
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_saturation_expr(
    efd_expr: Expr,
    e_1: Var,
    e_2: Var,
    s_ee_1: Var,
    s_ee_2: Var,
    s_ee_1_val: float,
    s_ee_2_val: float,
    e_1_val: float,
    e_2_val: float,
) -> Expr:
    """Build the quadratic exciter saturation expression ``SE(EFD)``.

    Matches ``NonElectrical.Functions.SE``: returns zero when
    ``S_EE_1 == 0``, ``S_EE_2 == 0``, ``EFD <= 0``, or ``EFD <= A``; otherwise
    returns ``B * (EFD - A)^2 / EFD``.

    :param efd_expr: Exciter voltage expression.
    :param e_1: Saturation voltage point 1 symbol.
    :param e_2: Saturation voltage point 2 symbol.
    :param s_ee_1: Saturation factor at E_1 symbol.
    :param s_ee_2: Saturation factor at E_2 symbol.
    :param s_ee_1_val: Construction value of S_EE_1.
    :param s_ee_2_val: Construction value of S_EE_2.
    :param e_1_val: Construction value of E_1.
    :param e_2_val: Construction value of E_2.
    :return: Symbolic saturation factor ``SE(EFD)``.
    :raises ValueError: Invalid saturation points producing a degenerate curve.
    """
    if s_ee_1_val == 0.0 or s_ee_2_val == 0.0:
        return Const(0.0)
    elif abs(e_1_val - e_2_val) < 1e-12:
        raise ValueError("Rotating exciter saturation requires distinct E_1 and E_2 when saturation is active")
    elif e_1_val <= 0.0 or e_2_val <= 0.0 or s_ee_1_val < 0.0 or s_ee_2_val < 0.0:
        raise ValueError("Rotating exciter saturation points E_1, E_2 must be positive and S_EE_1, S_EE_2 nonnegative")
    elif math.isclose(s_ee_1_val * e_1_val, s_ee_2_val * e_2_val, rel_tol=1e-12, abs_tol=1e-12):
        raise ValueError("Rotating exciter saturation requires S_EE_1 * E_1 != S_EE_2 * E_2")
    else:
        threshold: Expr
        coefficient: Expr
        threshold, coefficient = quadratic_saturation_coefficients(e_1, s_ee_1, e_2, s_ee_2)
        # Gate out non-positive voltage and clamp excess above threshold A.
        positive_gate: Expr = sym.heaviside(efd_expr)
        excess: Expr = sym.max(efd_expr - threshold, Const(0.0))
        return sym.safe_divide(positive_gate * coefficient * excess ** 2, efd_expr, Const(1.0))


def build_rotating_exciter_core(
    vf: VarFactory,
    label: str,
    T_E: float,
    K_E: float,
    E_1: float,
    E_2: float,
    S_EE_1: float,
    S_EE_2: float,
    Efd0: float,
    limited: bool,
    with_demagnetization: bool,
    K_D: float,
    description: str,
) -> RmsModelTemplate:
    """Shared builder for the RotatingExciterBase family.

    :param vf: Shared symbolic variable factory.
    :param label: Instance label.
    :param T_E: Exciter time constant in seconds (must be positive).
    :param K_E: Exciter field gain.
    :param E_1: Exciter saturation voltage point 1.
    :param E_2: Exciter saturation voltage point 2.
    :param S_EE_1: Saturation factor at E_1.
    :param S_EE_2: Saturation factor at E_2.
    :param Efd0: Initial exciter output voltage.
    :param limited: Whether EFD integrator has a non-windup lower limit at 0.
    :param with_demagnetization: Whether armature demagnetization K_D * XADIFD is included.
    :param K_D: Exciter demagnetizing factor (used when with_demagnetization is True).
    :param description: Template comment description.
    :return: Configured RmsModelTemplate.
    :raises ValueError: Invalid parameter values.
    """
    params_to_check: tuple[float, ...] = (T_E, K_E, E_1, E_2, S_EE_1, S_EE_2, Efd0, K_D)
    if not all(math.isfinite(val) for val in params_to_check):
        raise ValueError("Rotating exciter parameters must be finite")
    elif T_E <= 0.0:
        raise ValueError("Rotating exciter T_E must be strictly positive")
    elif limited and Efd0 < 0.0:
        raise ValueError("Limited rotating exciter requires Efd0 >= 0")
    else:
        pass

    c: ControlRealization = ControlRealization(vf, label)

    # Declare parameters in order.
    t_e: Var = c.parameter("T_E", T_E)
    k_e: Var = c.parameter("K_E", K_E)
    e_1: Var = c.parameter("E_1", E_1)
    e_2: Var = c.parameter("E_2", E_2)
    s_ee_1: Var = c.parameter("S_EE_1", S_EE_1)
    s_ee_2: Var = c.parameter("S_EE_2", S_EE_2)
    efd0: Var = c.parameter("Efd0", Efd0)

    # Pre-allocate state EFD so feedback expressions can reference it directly.
    efd: Var = vf.add_var(name=f"EFD_{label}")

    # Saturation SE(EFD) at runtime and at initialization Efd0.
    se_runtime: Expr = build_saturation_expr(efd, e_1, e_2, s_ee_1, s_ee_2, S_EE_1, S_EE_2, E_1, E_2)
    se_init: Expr = build_saturation_expr(efd0, e_1, e_2, s_ee_1, s_ee_2, S_EE_1, S_EE_2, E_1, E_2)

    # Compute field feedback Sum.y = EFD * (K_E + SE(EFD)) [+ K_D * XADIFD].
    base_sum_runtime: Expr = efd * (k_e + se_runtime)
    base_sum_init: Expr = efd0 * (k_e + se_init)

    # Input I_C is always the first input port (matching RotatingExciterBase),
    # initialized to balance field losses at EFD = Efd0.
    i_c: Var = c.input("I_C", base_sum_init)

    if with_demagnetization:
        k_d: Var = c.parameter("K_D", K_D)
        xadifd: Var = c.input("XADIFD", Const(0.0))
        v_fe_expr: Expr = base_sum_runtime + k_d * xadifd
        v_fe_init: Expr = base_sum_init + k_d * xadifd
        v_fe: Var = c.algebraic("V_FE", v_fe_expr, v_fe_init)
        c.block.init_eqs[i_c] = v_fe_init
        feedback_term: Expr = v_fe
    else:
        v_fe = None
        feedback_term = base_sum_runtime

    # Integrator differential equation: d(EFD)/dt = (I_C - feedback_term) / T_E.
    raw_derivative: Expr = (i_c - feedback_term) / t_e
    if limited:
        # Non-windup lower stop at outMin = 0 (outMax = inf): block negative
        # derivative when EFD <= 0 while allowing immediate upward recovery.
        at_or_below_zero: Expr = Const(1.0) - sym.heaviside(efd)
        moving_down: Expr = sym.heaviside(-raw_derivative)
        derivative: Expr = raw_derivative * (Const(1.0) - at_or_below_zero * moving_down)
    else:
        derivative = raw_derivative

    c.differential(efd, derivative, efd0)

    if with_demagnetization and v_fe is not None:
        return c.finish((efd, v_fe), description)
    else:
        return c.finish((efd,), description)
