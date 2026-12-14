# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL ExponentialRecovery, copyright 2016-2026
# Luigi Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""PSAT ExponentialRecovery dynamic load model."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_exponential_recovery_template(
        vf: VarFactory,
        name: str | None = None,
        Tp: float = 1.0,
        Tq: float = 1.0,
        alpha_s: float = 2.0,
        alpha_t: float = 1.5,
        beta_s: float = 2.0,
        beta_t: float = 1.5,
        P_0: float = 1e6,
        Q_0: float = 0.0,
        v_0: float = 1.0,
        angle_0: float = 0.0,
        S_b: float = 100e6,
) -> RmsModelTemplate:
    """Build the PSAT ExponentialRecovery load template.

    Models dynamic active and reactive power recovery after a voltage step using
    first-order recovery states ``xp`` and ``xq`` when ``Tp > 0`` and ``Tq > 0``,
    reducing to static steady-state exponents when either time constant is zero.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param Tp: Active power recovery time constant in seconds.
    :param Tq: Reactive power recovery time constant in seconds.
    :param alpha_s: Static active power voltage exponent.
    :param alpha_t: Transient active power voltage exponent.
    :param beta_s: Static reactive power voltage exponent.
    :param beta_t: Transient reactive power voltage exponent.
    :param P_0: Initial active power in watts.
    :param Q_0: Initial reactive power in vars.
    :param v_0: Initial bus voltage magnitude in per unit.
    :param angle_0: Initial bus voltage angle in radians.
    :param S_b: System base apparent power in volt-amperes.
    :return: Configured RMS load template.
    :raises ValueError: If parameters are nonfinite or time/base/voltage bounds are invalid.
    """
    values: tuple[float, ...] = (Tp, Tq, alpha_s, alpha_t, beta_s, beta_t, P_0, Q_0, v_0, angle_0, S_b)
    if not all(math.isfinite(val) for val in values):
        raise ValueError('ExponentialRecovery parameters must be finite')
    elif Tp < 0.0 or Tq < 0.0 or v_0 <= 0.0 or S_b <= 0.0:
        raise ValueError('ExponentialRecovery requires Tp >= 0, Tq >= 0, v_0 > 0, and S_b > 0')
    else:
        pass

    instance_name: str = 'ExponentialRecovery' if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    # Declare power-flow base and exponential-recovery parameters.
    tp_var: Var = c.parameter('Tp', Tp)
    tq_var: Var = c.parameter('Tq', Tq)
    alpha_s_var: Var = c.parameter('alpha_s', alpha_s)
    alpha_t_var: Var = c.parameter('alpha_t', alpha_t)
    beta_s_var: Var = c.parameter('beta_s', beta_s)
    beta_t_var: Var = c.parameter('beta_t', beta_t)
    p0_var: Var = c.parameter('P_0', P_0)
    q0_var: Var = c.parameter('Q_0', Q_0)
    v0_var: Var = c.parameter('v_0', v_0)
    angle0_var: Var = c.parameter('angle_0', angle_0)
    sb_var: Var = c.parameter('S_b', S_b)

    # Terminal voltage magnitude and angle ports owned by the connected bus.
    vm: Var = vf.add_var('Vm_' + instance_name, reference=VarPowerFlowReferenceType.Vm)
    va: Var = vf.add_var('Va_' + instance_name, reference=VarPowerFlowReferenceType.Va)
    c.block.in_vars.append(vm)
    c.block.in_vars.append(va)
    c.block.init_eqs[vm] = v0_var
    c.block.init_eqs[va] = angle0_var

    # Static and transient power laws normalized to the initial operating point.
    v_ratio: Expr = vm / v0_var
    p0_pu: Expr = p0_var / sb_var
    q0_pu: Expr = q0_var / sb_var
    ps: Var = c.algebraic('ps', p0_pu * (v_ratio ** alpha_s_var), p0_pu)
    pt: Var = c.algebraic('pt', p0_pu * (v_ratio ** alpha_t_var), p0_pu)
    qs: Var = c.algebraic('qs', q0_pu * (v_ratio ** beta_s_var), q0_pu)
    qt: Var = c.algebraic('qt', q0_pu * (v_ratio ** beta_t_var), q0_pu)

    # Active power recovery state (or static reduction when Tp == 0).
    p_out: Var = vf.add_var('P_' + instance_name, reference=VarPowerFlowReferenceType.P)
    if Tp == 0.0:
        c.block.algebraic_vars.append(p_out)
        c.block.algebraic_eqs.append(p_out - ps)
        c.block.init_eqs[p_out] = p0_pu
    else:
        xp: Var = vf.add_var('xp_' + instance_name)
        c.differential(xp, (-xp / tp_var) + ps - pt, Const(0.0))
        c.block.algebraic_vars.append(p_out)
        c.block.algebraic_eqs.append(p_out - (xp / tp_var + pt))
        c.block.init_eqs[p_out] = p0_pu

    # Reactive power recovery state (or static reduction when Tq == 0).
    q_out: Var = vf.add_var('Q_' + instance_name, reference=VarPowerFlowReferenceType.Q)
    if Tq == 0.0:
        c.block.algebraic_vars.append(q_out)
        c.block.algebraic_eqs.append(q_out - qs)
        c.block.init_eqs[q_out] = q0_pu
    else:
        xq: Var = vf.add_var('xq_' + instance_name)
        c.differential(xq, (-xq / tq_var) + qs - qt, Const(0.0))
        c.block.algebraic_vars.append(q_out)
        c.block.algebraic_eqs.append(q_out - (xq / tq_var + qt))
        c.block.init_eqs[q_out] = q0_pu

    template: RmsModelTemplate = c.finish((p_out, q_out), 'OpenIPSL PSAT ExponentialRecovery load')
    template.tpe = DeviceType.LoadDevice
    template.block.external_mapping = dict([
        (VarPowerFlowReferenceType.Vm, vm),
        (VarPowerFlowReferenceType.Va, va),
        (VarPowerFlowReferenceType.P, p_out),
        (VarPowerFlowReferenceType.Q, q_out),
    ])
    return template
