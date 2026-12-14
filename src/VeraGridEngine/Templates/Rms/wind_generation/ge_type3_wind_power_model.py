# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Wind.GE.Type_3.Turbine.Wind_Power_Model,
# copyright 2016-2026 Luigi Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Aerodynamic wind power conversion model for GE Type 3 wind turbine."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Templates.Rms.excitation_systems.ac9c_power_exciter import substitute_component_input
from VeraGridEngine.Templates.Rms.wind_generation.ge_type3_cp_function import (
    build_ge_type3_cp_function_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_ge_type3_wind_power_model_template(
        vf: VarFactory,
        name: str | None = None,
        KI: float = 1.0,
        wndtge_kp: float = 1.0,
) -> RmsModelTemplate:
    """Build the ``Wind.GE.Type_3.Turbine.Wind_Power_Model`` template.

    Computes mechanical wind power ``Pm = wndtge_kp * Cp(Lambda, Theta) * Wind_Speed^3``
    where ``Lambda = max(KI * omega / max(Wind_Speed, 0.1), 0.1)``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param KI: Tip-speed ratio scaling constant.
    :param wndtge_kp: Aerodynamic power coefficient scaling constant.
    :return: Three-input, one-output aerodynamic wind power template.
    :raises ValueError: Nonfinite parameters.
    """
    if not math.isfinite(KI) or not math.isfinite(wndtge_kp):
        raise ValueError('Wind_Power_Model parameters must be finite')
    else:
        pass

    template_name: str = 'Wind_Power_Model' if name is None else name
    ctrl: ControlRealization = ControlRealization(vf, template_name)

    ki_var: Var = ctrl.parameter('KI', KI)
    kp_var: Var = ctrl.parameter('wndtge_kp', wndtge_kp)

    # Declare open inputs with realistic standalone equilibrium seeds.
    wind_speed_in: Var = ctrl.input('Wind_Speed', Const(10.0))
    theta_in: Var = ctrl.input('Theta', Const(0.0))
    omega_in: Var = ctrl.input('omega', Const(1.2))

    # Guard wind speed and tip-speed ratio from division-by-zero or below-0.1 values.
    wind_limited: Expr = sym.max(wind_speed_in, Const(0.1))
    lambda_expr: Expr = sym.max(ki_var * (omega_in / wind_limited), Const(0.1))

    # Instantiate and wire the Cp_function polynomial sub-block.
    cp_block: Block = build_ge_type3_cp_function_template(vf, name=f'{template_name}_cp').block
    cp_lambda_port: Var = cp_block.in_vars[0]
    cp_theta_port: Var = cp_block.in_vars[1]
    substitute_component_input(cp_block, cp_lambda_port, lambda_expr)
    substitute_component_input(cp_block, cp_theta_port, theta_in)
    cp_out: Var = cp_block.out_vars[0]

    # Compute aerodynamic power Pm = wndtge_kp * Cp(Lambda, Theta) * Wind_Speed^3.
    wind_cubed: Expr = wind_speed_in * (wind_speed_in * wind_speed_in)
    pm_expr: Expr = kp_var * (cp_out * wind_cubed)
    pm_out: Var = ctrl.algebraic('Pm', pm_expr, pm_expr)

    # Unify the Cp sub-block into the Wind_Power_Model block while preserving ports.
    ctrl.block.children.append(cp_block)
    in_vars_saved: list[Var] = list(ctrl.block.in_vars)
    ctrl.block.unify_blocks()
    ctrl.block.in_vars = in_vars_saved

    return ctrl.finish((pm_out,), 'GE Type 3 wind power aerodynamic conversion model')
