# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL RotatingExciterWithDemagnetizationVarLim, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""RotatingExciterWithDemagnetizationVarLim model."""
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


def build_rotating_exciter_with_demagnetization_var_lim_template(
    vf: VarFactory,
    name: str | None = None,
    T_E: float = 0.8,
    K_E: float = 1.0,
    E_1: float = 5.25,
    E_2: float = 7.0,
    S_EE_1: float = 0.03,
    S_EE_2: float = 0.1,
    Efd0: float = 1.0,
    K_D: float = 0.48,
) -> RmsModelTemplate:
    """Build the RotatingExciterWithDemagnetizationVarLim template.

    Extends ``RotatingExciterWithDemagnetization`` by replacing the integrator
    with ``IntegratorLimVar`` driven by external ``outMin`` and ``outMax``
    variable output limit ports.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param T_E: Exciter time constant in seconds (must be positive).
    :param K_E: Exciter field resistance constant.
    :param E_1: Exciter saturation voltage point 1.
    :param E_2: Exciter saturation voltage point 2.
    :param S_EE_1: Saturation factor at E_1.
    :param S_EE_2: Saturation factor at E_2.
    :param Efd0: Initial exciter output voltage.
    :param K_D: Exciter demagnetizing factor.
    :return: Four-input (I_C, XADIFD, outMin, outMax), two-output (EFD, V_FE) template.
    :raises ValueError: Nonfinite parameters or nonpositive T_E.
    """
    params_to_check: tuple[float, ...] = (T_E, K_E, E_1, E_2, S_EE_1, S_EE_2, Efd0, K_D)
    if not all(math.isfinite(val) for val in params_to_check):
        raise ValueError("Rotating exciter parameters must be finite")
    elif T_E <= 0.0:
        raise ValueError("Rotating exciter T_E must be strictly positive")
    else:
        pass

    label: str = "RotatingExciterWithDemagnetizationVarLim" if name is None else name
    c: ControlRealization = ControlRealization(vf, label)

    # Declare runtime parameters matching RotatingExciterWithDemagnetization.
    t_e: Var = c.parameter("T_E", T_E)
    k_e: Var = c.parameter("K_E", K_E)
    e_1: Var = c.parameter("E_1", E_1)
    e_2: Var = c.parameter("E_2", E_2)
    s_ee_1: Var = c.parameter("S_EE_1", S_EE_1)
    s_ee_2: Var = c.parameter("S_EE_2", S_EE_2)
    efd0: Var = c.parameter("Efd0", Efd0)
    k_d: Var = c.parameter("K_D", K_D)

    # Pre-declare the internal integrator state w and variable limit inputs.
    w: Var = vf.add_var(name=f"EFDState_{label}")
    out_min: Var = c.input("outMin", sym.min(Const(0.0), efd0 - Const(1.0)))
    out_max: Var = c.input("outMax", sym.max(Const(10.0), efd0 + Const(1.0)))

    # Initial output follows IntegratorLimVar: clamp y_start=Efd0 to [outMin, outMax].
    efd_init: Expr = sym.hard_sat(efd0, out_min, out_max)

    # Clamped exciter output EFD = hard_sat(w, outMin, outMax).
    efd: Var = c.algebraic("EFD", sym.hard_sat(w, out_min, out_max), efd_init)

    # Saturation SE(EFD) at runtime and at initialization.
    se_runtime: Expr = build_saturation_expr(efd, e_1, e_2, s_ee_1, s_ee_2, S_EE_1, S_EE_2, E_1, E_2)
    se_init: Expr = build_saturation_expr(efd_init, e_1, e_2, s_ee_1, s_ee_2, S_EE_1, S_EE_2, E_1, E_2)

    # Armature reaction demagnetization input XADIFD and field feedback V_FE.
    xadifd: Var = c.input("XADIFD", Const(0.0))
    v_fe_expr: Expr = efd * (k_e + se_runtime) + k_d * xadifd
    v_fe_init: Expr = efd_init * (k_e + se_init) + k_d * xadifd
    v_fe: Var = c.algebraic("V_FE", v_fe_expr, v_fe_init)

    # Field control input I_C, initialized to balance V_FE at equilibrium.
    i_c: Var = c.input("I_C", v_fe_init)

    # Reorder in_vars to match inheritance: (I_C, XADIFD, outMin, outMax).
    c.block.in_vars = [i_c, xadifd, out_min, out_max]

    # Non-windup integrator state equation with variable bounds [outMin, outMax].
    raw_derivative: Expr = (i_c - v_fe) / t_e
    c.differential(w, raw_derivative, efd_init, lower=out_min, upper=out_max)

    return c.finish(
        (efd, v_fe),
        "Base model for a rotating exciter system with demagnetization effect and variable limits in output",
    )
