# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Mixed, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""PSAT Mixed load model."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_mixed_template(
        vf: VarFactory,
        name: str | None = None,
        Kpf: float = 0.0,
        alpha: float = 0.0,
        Tpv: float = 0.12,
        Kqf: float = 0.0,
        beta: float = 0.0,
        Tqv: float = 0.075,
        Tfv: float = 0.005,
        Tft: float = 0.007,
        P_0: float = 1e6,
        Q_0: float = 0.0,
        v_0: float = 1.0,
        angle_0: float = 0.0,
        S_b: float = 100e6,
        fn: float = 50.0,
) -> RmsModelTemplate:
    """Build the PSAT Mixed load template.

    Combines exponential voltage dependence, filtered voltage-magnitude
    derivative terms, and washout-filtered frequency deviation.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param Kpf: Active power frequency sensitivity coefficient.
    :param alpha: Active power voltage exponent.
    :param Tpv: Active power dV/dt time constant in seconds.
    :param Kqf: Reactive power frequency sensitivity coefficient.
    :param beta: Reactive power voltage exponent.
    :param Tqv: Reactive power dV/dt time constant in seconds.
    :param Tfv: Voltage magnitude derivative filter time constant in seconds.
    :param Tft: Voltage angle washout filter time constant in seconds.
    :param P_0: Initial active power in watts.
    :param Q_0: Initial reactive power in vars.
    :param v_0: Initial bus voltage magnitude in per unit.
    :param angle_0: Initial bus voltage angle in radians.
    :param S_b: System base apparent power in volt-amperes.
    :param fn: Nominal system frequency in hertz.
    :return: Configured RMS load template.
    :raises ValueError: If parameters are nonfinite or time/base/frequency/voltage bounds are invalid.
    """
    values: tuple[float, ...] = (
        Kpf, alpha, Tpv, Kqf, beta, Tqv, Tfv, Tft, P_0, Q_0, v_0, angle_0, S_b, fn
    )
    if not all(math.isfinite(val) for val in values):
        raise ValueError('Mixed load parameters must be finite')
    elif Tfv <= 0.0 or Tft <= 0.0 or v_0 <= 0.0 or S_b <= 0.0 or fn <= 0.0:
        raise ValueError('Mixed load requires Tfv > 0, Tft > 0, v_0 > 0, S_b > 0, and fn > 0')
    else:
        pass

    instance_name: str = 'Mixed' if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    # Declare model parameters.
    kpf_var: Var = c.parameter('Kpf', Kpf)
    alpha_var: Var = c.parameter('alpha', alpha)
    tpv_var: Var = c.parameter('Tpv', Tpv)
    kqf_var: Var = c.parameter('Kqf', Kqf)
    beta_var: Var = c.parameter('beta', beta)
    tqv_var: Var = c.parameter('Tqv', Tqv)
    tfv_var: Var = c.parameter('Tfv', Tfv)
    tft_var: Var = c.parameter('Tft', Tft)
    p0_var: Var = c.parameter('P_0', P_0)
    q0_var: Var = c.parameter('Q_0', Q_0)
    v0_var: Var = c.parameter('v_0', v_0)
    angle0_var: Var = c.parameter('angle_0', angle_0)
    sb_var: Var = c.parameter('S_b', S_b)
    fn_var: Var = c.parameter('fn', fn)

    # Terminal voltage magnitude and angle ports owned by the connected bus.
    vm: Var = vf.add_var('Vm_' + instance_name, reference=VarPowerFlowReferenceType.Vm)
    va: Var = vf.add_var('Va_' + instance_name, reference=VarPowerFlowReferenceType.Va)
    c.block.in_vars.append(vm)
    c.block.in_vars.append(va)
    c.block.init_eqs[vm] = v0_var
    c.block.init_eqs[va] = angle0_var

    # Filtered voltage magnitude derivative: b = s*V / (1 + s*Tfv).
    a_var: Var = c.algebraic('a', vm / v0_var, Const(1.0))
    x_var: Var = vf.add_var('x_' + instance_name)
    c.differential(x_var, ((-vm / tfv_var) - x_var) / tfv_var, -v0_var / tfv_var)
    b_var: Var = c.algebraic('b', x_var + vm / tfv_var, Const(0.0))

    # Frequency deviation from rotated phasor angle washout with time constant Tft.
    vr: Expr = vm * sym.cos(va)
    vi: Expr = vm * sym.sin(va)
    omega0: Expr = Const(2.0 * math.pi) * fn_var
    phi: Var = vf.add_var('phi_' + instance_name)
    rotated_angle: Expr = sym.atan2(
        vi * sym.cos(phi) - vr * sym.sin(phi),
        vr * sym.cos(phi) + vi * sym.sin(phi),
    )
    deltaw: Var = c.algebraic('deltaw', rotated_angle / (omega0 * tft_var), Const(0.0))
    c.differential(phi, omega0 * deltaw, angle0_var)

    # Active and reactive power outputs.
    p0_pu: Expr = p0_var / sb_var
    q0_pu: Expr = q0_var / sb_var

    p_out: Var = vf.add_var('P_' + instance_name, reference=VarPowerFlowReferenceType.P)
    c.block.algebraic_vars.append(p_out)
    c.block.algebraic_eqs.append(
        p_out - (kpf_var * deltaw + p0_pu * (a_var ** alpha_var + tpv_var * b_var))
    )
    c.block.init_eqs[p_out] = p0_pu

    q_out: Var = vf.add_var('Q_' + instance_name, reference=VarPowerFlowReferenceType.Q)
    c.block.algebraic_vars.append(q_out)
    c.block.algebraic_eqs.append(
        q_out - (kqf_var * deltaw + q0_pu * (a_var ** beta_var + tqv_var * b_var))
    )
    c.block.init_eqs[q_out] = q0_pu

    template: RmsModelTemplate = c.finish((p_out, q_out), 'OpenIPSL PSAT Mixed load')
    template.tpe = DeviceType.LoadDevice
    template.block.external_mapping = dict([
        (VarPowerFlowReferenceType.Vm, vm),
        (VarPowerFlowReferenceType.Va, va),
        (VarPowerFlowReferenceType.P, p_out),
        (VarPowerFlowReferenceType.Q, q_out),
    ])
    return template
