# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL ZIP_Jimma, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""PSAT ZIP_Jimma (Jimma's) dynamic load model."""
from __future__ import annotations

import math
import warnings

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_zip_jimma_template(
        vf: VarFactory,
        name: str | None = None,
        Tf: float = 0.01,
        Pz: float = 0.33,
        Pi: float = 0.33,
        Pp: float | None = None,
        Qz: float = 0.33,
        Qi: float = 0.33,
        Qp: float | None = None,
        Kv: float = 100.0,
        P_0: float = 1e6,
        Q_0: float = 0.0,
        v_0: float = 1.0,
        angle_0: float = 0.0,
        S_b: float = 100e6,
) -> RmsModelTemplate:
    """Build the PSAT ZIP_Jimma load template.

    Models a ZIP load whose reactive power also responds to the time
    derivative of bus voltage magnitude through a high-pass filter of time
    constant ``T`` (``Tf`` if ``Tf > 0``, or ``0.001`` s when ``Tf == 0``,
    matching PSAT): ``der(x) = (-v / T - x) / T``, ``b = x + v / T``, and
    ``Q = (Q_0 / S_b) * (Qz * a^2 + Qi * a + Qp) + Kv * b``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param Tf: High-pass filter time constant in seconds.
    :param Pz: Active power constant-impedance share.
    :param Pi: Active power constant-current share.
    :param Pp: Active power constant-power share; defaults to ``1 - Pz - Pi``.
    :param Qz: Reactive power constant-impedance share.
    :param Qi: Reactive power constant-current share.
    :param Qp: Reactive power constant-power share; defaults to ``1 - Qz - Qi``.
    :param Kv: Voltage derivative reactive power coefficient in seconds (system base).
    :param P_0: Initial active power in watts.
    :param Q_0: Initial reactive power in vars.
    :param v_0: Initial bus voltage magnitude in per unit.
    :param angle_0: Initial bus voltage angle in radians.
    :param S_b: System base apparent power in volt-amperes.
    :return: Configured RMS load template.
    :raises ValueError: If parameters are nonfinite or time/voltage/base bounds are invalid.
    """
    pp_val: float = 1.0 - Pz - Pi if Pp is None else Pp
    qp_val: float = 1.0 - Qz - Qi if Qp is None else Qp
    values: tuple[float, ...] = (Tf, Pz, Pi, pp_val, Qz, Qi, qp_val, Kv, P_0, Q_0, v_0, angle_0, S_b)
    if not all(math.isfinite(val) for val in values):
        raise ValueError('ZIP_Jimma parameters must be finite')
    elif Tf < 0.0 or v_0 <= 0.0 or S_b <= 0.0:
        raise ValueError('ZIP_Jimma requires Tf >= 0, v_0 > 0, and S_b > 0')
    else:
        pass

    # Match PSAT (@JIclass/setx0.m) and : replace Tf == 0 with 0.001 s.
    t_eff: float
    if Tf > 0.0:
        t_eff = Tf
    else:
        warnings.warn('ZIP_Jimma: Tf cannot be zero; Tf = 0.001 s is used, as PSAT does.', RuntimeWarning)
        t_eff = 0.001

    instance_name: str = 'ZIP_Jimma' if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    # Declare filter, ZIP, and power-flow base parameters.
    t_var: Var = c.parameter('T', t_eff)
    pz_var: Var = c.parameter('Pz', Pz)
    pi_var: Var = c.parameter('Pi', Pi)
    pp_var: Var = c.parameter('Pp', pp_val)
    qz_var: Var = c.parameter('Qz', Qz)
    qi_var: Var = c.parameter('Qi', Qi)
    qp_var: Var = c.parameter('Qp', qp_val)
    kv_var: Var = c.parameter('Kv', Kv)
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

    # High-pass filter state x initialized in steady state (der(x) = 0, b = 0).
    x: Var = vf.add_var('x_' + instance_name)
    c.differential(x, ((-vm / t_var) - x) / t_var, -v0_var / t_var)
    b: Var = c.algebraic('b', x + vm / t_var, Const(0.0))

    # Normalized voltage ratio and per-unit base power.
    v_ratio: Expr = vm / v0_var
    p0_pu: Expr = p0_var / sb_var
    q0_pu: Expr = q0_var / sb_var

    # Active and reactive ZIP polynomial equations with dv/dt term on Q.
    p_poly: Expr = pz_var * (v_ratio ** Const(2.0)) + pi_var * v_ratio + pp_var
    q_poly: Expr = qz_var * (v_ratio ** Const(2.0)) + qi_var * v_ratio + qp_var

    p_out: Var = vf.add_var('P_' + instance_name, reference=VarPowerFlowReferenceType.P)
    c.block.algebraic_vars.append(p_out)
    c.block.algebraic_eqs.append(p_out - p0_pu * p_poly)
    c.block.init_eqs[p_out] = p0_pu * (pz_var + pi_var + pp_var)

    q_out: Var = vf.add_var('Q_' + instance_name, reference=VarPowerFlowReferenceType.Q)
    c.block.algebraic_vars.append(q_out)
    c.block.algebraic_eqs.append(q_out - (q0_pu * q_poly + kv_var * b))
    c.block.init_eqs[q_out] = q0_pu * (qz_var + qi_var + qp_var)

    template: RmsModelTemplate = c.finish((p_out, q_out), 'OpenIPSL PSAT ZIP_Jimma load')
    template.tpe = DeviceType.LoadDevice
    template.block.external_mapping = dict([
        (VarPowerFlowReferenceType.Vm, vm),
        (VarPowerFlowReferenceType.Va, va),
        (VarPowerFlowReferenceType.P, p_out),
        (VarPowerFlowReferenceType.Q, q_out),
    ])
    return template
