# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL VoltageDependent, copyright 2016-2026
# Luigi Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""PSAT VoltageDependent static load model."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Expr, Var
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_voltage_dependent_template(
        vf: VarFactory,
        name: str | None = None,
        alphap: float = 2.0,
        alphaq: float = 2.0,
        P_0: float = 1e6,
        Q_0: float = 0.0,
        v_0: float = 1.0,
        angle_0: float = 0.0,
        S_b: float = 100e6,
) -> RmsModelTemplate:
    """Build the PSAT VoltageDependent load template.

    Models static active and reactive power as exponential functions of the
    normalized bus voltage magnitude ``a = v / v_0``:
    ``P = (P_0 / S_b) * a^alphap`` and ``Q = (Q_0 / S_b) * a^alphaq``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param alphap: Active power voltage exponent.
    :param alphaq: Reactive power voltage exponent.
    :param P_0: Initial active power in watts.
    :param Q_0: Initial reactive power in vars.
    :param v_0: Initial bus voltage magnitude in per unit.
    :param angle_0: Initial bus voltage angle in radians.
    :param S_b: System base apparent power in volt-amperes.
    :return: Configured RMS load template.
    :raises ValueError: If parameters are nonfinite or voltage/base bounds are invalid.
    """
    values: tuple[float, ...] = (alphap, alphaq, P_0, Q_0, v_0, angle_0, S_b)
    if not all(math.isfinite(val) for val in values):
        raise ValueError('VoltageDependent parameters must be finite')
    elif v_0 <= 0.0 or S_b <= 0.0:
        raise ValueError('VoltageDependent requires v_0 > 0 and S_b > 0')
    else:
        pass

    instance_name: str = 'VoltageDependent' if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    # Declare model and power-flow base parameters.
    alphap_var: Var = c.parameter('alphap', alphap)
    alphaq_var: Var = c.parameter('alphaq', alphaq)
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

    # Normalized voltage ratio and per-unit base power.
    v_ratio: Expr = vm / v0_var
    p0_pu: Expr = p0_var / sb_var
    q0_pu: Expr = q0_var / sb_var

    # Active and reactive power algebraic equations.
    p_out: Var = vf.add_var('P_' + instance_name, reference=VarPowerFlowReferenceType.P)
    c.block.algebraic_vars.append(p_out)
    c.block.algebraic_eqs.append(p_out - p0_pu * (v_ratio ** alphap_var))
    c.block.init_eqs[p_out] = p0_pu

    q_out: Var = vf.add_var('Q_' + instance_name, reference=VarPowerFlowReferenceType.Q)
    c.block.algebraic_vars.append(q_out)
    c.block.algebraic_eqs.append(q_out - q0_pu * (v_ratio ** alphaq_var))
    c.block.init_eqs[q_out] = q0_pu

    template: RmsModelTemplate = c.finish((p_out, q_out), 'OpenIPSL PSAT VoltageDependent load')
    template.tpe = DeviceType.LoadDevice
    template.block.external_mapping = dict([
        (VarPowerFlowReferenceType.Vm, vm),
        (VarPowerFlowReferenceType.Va, va),
        (VarPowerFlowReferenceType.P, p_out),
        (VarPowerFlowReferenceType.Q, q_out),
    ])
    return template
