# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL ThermostaticallyControlled, copyright
# 2016-2026 Luigi Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""PSAT ThermostaticallyControlled dynamic load model."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_thermostatically_controlled_template(
        vf: VarFactory,
        name: str | None = None,
        Kl: float = 2.0,
        Kp: float = 10.0,
        Ki: float = 25.0,
        Ti: float = 10.0,
        T1: float = 1200.0,
        T_ref: float = 70.0,
        T0: float = 10.0,
        K3: float = 1.0,
        P_0: float = 1e6,
        Q_0: float = 0.0,
        v_0: float = 1.0,
        angle_0: float = 0.0,
        S_b: float = 100e6,
) -> RmsModelTemplate:
    """Build the PSAT ThermostaticallyControlled load template.

    Models a thermostatically controlled load whose active conductance ``G`` is
    regulated by a PI controller with anti-windup and conductance limits
    ``[0, Kl * G0]`` around a first-order thermal load ``T1 * der(T) = t_a - T + K1 * P``,
    with ``P = G * v^2`` and constant ``Q = Q_0 / S_b``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param Kl: Ceiling conductance ratio ``Gmax / G0``.
    :param Kp: Proportional controller gain in pu/degC on system base.
    :param Ki: Integral controller gain in pu/degC on system base.
    :param Ti: Integral controller time constant in seconds.
    :param T1: Thermal load time constant in seconds.
    :param T_ref: Initial reference temperature in degC.
    :param T0: Initial ambient temperature in degC.
    :param K3: Auxiliary integrator input gain (1 reproduces PSAT).
    :param P_0: Initial active power in watts.
    :param Q_0: Initial reactive power in vars.
    :param v_0: Initial bus voltage magnitude in per unit.
    :param angle_0: Initial bus voltage angle in radians.
    :param S_b: System base apparent power in volt-amperes.
    :return: Configured RMS load template.
    :raises ValueError: If parameters are nonfinite or time/base/voltage/power bounds are invalid.
    """
    values: tuple[float, ...] = (Kl, Kp, Ki, Ti, T1, T_ref, T0, K3, P_0, Q_0, v_0, angle_0, S_b)
    if not all(math.isfinite(val) for val in values):
        raise ValueError('ThermostaticallyControlled parameters must be finite')
    elif Ti <= 0.0 or T1 < 0.0 or v_0 <= 0.0 or S_b <= 0.0 or P_0 == 0.0:
        raise ValueError('ThermostaticallyControlled requires Ti > 0, T1 >= 0, v_0 > 0, S_b > 0, and P_0 != 0')
    else:
        pass

    instance_name: str = 'ThermostaticallyControlled' if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    # Declare model parameters.
    kl_var: Var = c.parameter('Kl', Kl)
    kp_var: Var = c.parameter('Kp', Kp)
    ki_var: Var = c.parameter('Ki', Ki)
    ti_var: Var = c.parameter('Ti', Ti)
    t1_var: Var = c.parameter('T1', T1)
    t_ref_param: Var = c.parameter('T_ref', T_ref)
    t0_param: Var = c.parameter('T0', T0)
    k3_var: Var = c.parameter('K3', K3)
    p0_var: Var = c.parameter('P_0', P_0)
    q0_var: Var = c.parameter('Q_0', Q_0)
    v0_var: Var = c.parameter('v_0', v_0)
    angle0_var: Var = c.parameter('angle_0', angle_0)
    sb_var: Var = c.parameter('S_b', S_b)

    # Terminal voltage ports and thermal temperature inputs.
    vm: Var = vf.add_var('Vm_' + instance_name, reference=VarPowerFlowReferenceType.Vm)
    va: Var = vf.add_var('Va_' + instance_name, reference=VarPowerFlowReferenceType.Va)
    c.block.in_vars.append(vm)
    c.block.in_vars.append(va)
    c.block.init_eqs[vm] = v0_var
    c.block.init_eqs[va] = angle0_var

    t_ref_in: Var = c.input('t_ref', t_ref_param)
    t_a_in: Var = c.input('t_a', t0_param)

    # Derived steady-state conductance limits and thermal power gain K1.
    p0_pu: Expr = p0_var / sb_var
    q0_pu: Expr = q0_var / sb_var
    g0_expr: Expr = p0_pu / (v0_var ** Const(2.0))
    gmax_expr: Expr = kl_var * g0_expr
    gmin_expr: Expr = Const(0.0)
    g0_clipped: Expr = sym.hard_sat(g0_expr, gmin_expr, gmax_expr)
    k1_expr: Expr = (t_ref_param - t0_param) / p0_pu

    # Predeclare temperature and output active power to wire the thermal feedback loop.
    temp: Var = vf.add_var('T_' + instance_name)
    p_out: Var = vf.add_var('P_' + instance_name, reference=VarPowerFlowReferenceType.P)
    q_out: Var = vf.add_var('Q_' + instance_name, reference=VarPowerFlowReferenceType.Q)

    # PI controller: anti-windup limited integrator x_int and limited conductance G.
    error: Expr = t_ref_in - temp
    x_int: Var = vf.add_var('x_' + instance_name)
    c.differential(
        x_int,
        (ki_var / ti_var) * k3_var * error,
        g0_clipped,
        gmin_expr,
        gmax_expr,
    )
    g_cond: Var = c.algebraic(
        'G',
        sym.hard_sat(kp_var * error + x_int, gmin_expr, gmax_expr),
        g0_clipped,
    )

    # Active and reactive power outputs.
    c.block.algebraic_vars.append(p_out)
    c.block.algebraic_eqs.append(p_out - g_cond * (vm ** Const(2.0)))
    c.block.init_eqs[p_out] = g0_clipped * (v0_var ** Const(2.0))

    c.block.algebraic_vars.append(q_out)
    c.block.algebraic_eqs.append(q_out - q0_pu)
    c.block.init_eqs[q_out] = q0_pu

    # First-order thermal lag (or algebraic steady state when T1 == 0).
    thermal_input: Expr = t_a_in + k1_expr * p_out
    if T1 == 0.0:
        c.block.algebraic_vars.append(temp)
        c.block.algebraic_eqs.append(temp - thermal_input)
        c.block.init_eqs[temp] = t_ref_param
    else:
        c.differential(temp, (thermal_input - temp) / t1_var, t_ref_param)

    template: RmsModelTemplate = c.finish((p_out, q_out), 'OpenIPSL PSAT ThermostaticallyControlled load')
    template.tpe = DeviceType.LoadDevice
    template.block.external_mapping = dict([
        (VarPowerFlowReferenceType.Vm, vm),
        (VarPowerFlowReferenceType.Va, va),
        (VarPowerFlowReferenceType.P, p_out),
        (VarPowerFlowReferenceType.Q, q_out),
    ])
    return template
