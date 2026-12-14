# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL PQ, copyright 2016-2026 Luigi Vanfretti,
# ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""PSAT PQ constant-power load model."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_pq_template(
        vf: VarFactory,
        name: str | None = None,
        Vmax: float = 1.2,
        Vmin: float = 0.8,
        forcePQ: bool = True,
        P_0: float = 1e6,
        Q_0: float = 0.0,
        v_0: float = 1.0,
        angle_0: float = 0.0,
        S_b: float = 100e6,
) -> RmsModelTemplate:
    """Build the PSAT PQ load template.

    Maintains constant active and reactive power when ``forcePQ`` is ``True``
    or when bus voltage magnitude lies within ``[Vmin, Vmax]``. When
    ``forcePQ`` is ``False`` and voltage exits ``[Vmin, Vmax]``, power scales
    quadratically with ``(v / Vmax)^2`` or ``(v / Vmin)^2``.

    Note: Modelica's ``initial()`` guard is omitted because VeraGrid DAE
    initialization satisfies the active algebraic equations at ``t = 0``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param Vmax: Upper voltage threshold in per unit.
    :param Vmin: Lower voltage threshold in per unit.
    :param forcePQ: Force constant PQ behavior regardless of voltage.
    :param P_0: Initial active power in watts.
    :param Q_0: Initial reactive power in vars.
    :param v_0: Initial bus voltage magnitude in per unit.
    :param angle_0: Initial bus voltage angle in radians.
    :param S_b: System base apparent power in volt-amperes.
    :return: Configured RMS load template.
    :raises ValueError: If parameters are nonfinite or voltage/base bounds are invalid.
    """
    values: tuple[float, ...] = (Vmax, Vmin, P_0, Q_0, v_0, angle_0, S_b)
    if not all(math.isfinite(val) for val in values):
        raise ValueError('PQ load parameters must be finite')
    elif Vmin <= 0.0 or Vmax <= Vmin or v_0 <= 0.0 or S_b <= 0.0:
        raise ValueError('PQ load requires 0 < Vmin < Vmax, v_0 > 0, and S_b > 0')
    else:
        pass

    instance_name: str = 'PQ' if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    # Declare model parameters.
    vmax_var: Var = c.parameter('Vmax', Vmax)
    vmin_var: Var = c.parameter('Vmin', Vmin)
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

    p0_pu: Expr = p0_var / sb_var
    q0_pu: Expr = q0_var / sb_var

    # Select constant PQ or voltage-clamped quadratic scaling.
    factor: Expr
    init_factor: Expr
    if forcePQ:
        factor = Const(1.0)
        init_factor = Const(1.0)
    else:
        above: Expr = sym.heaviside(vm - vmax_var)
        below: Expr = sym.heaviside(vmin_var - vm)
        factor = (
            above * ((vm / vmax_var) ** Const(2.0))
            + below * ((vm / vmin_var) ** Const(2.0))
            + (Const(1.0) - above - below)
        )
        init_above: Expr = sym.heaviside(v0_var - vmax_var)
        init_below: Expr = sym.heaviside(vmin_var - v0_var)
        init_factor = (
            init_above * ((v0_var / vmax_var) ** Const(2.0))
            + init_below * ((v0_var / vmin_var) ** Const(2.0))
            + (Const(1.0) - init_above - init_below)
        )

    p_out: Var = vf.add_var('P_' + instance_name, reference=VarPowerFlowReferenceType.P)
    c.block.algebraic_vars.append(p_out)
    c.block.algebraic_eqs.append(p_out - p0_pu * factor)
    c.block.init_eqs[p_out] = p0_pu * init_factor

    q_out: Var = vf.add_var('Q_' + instance_name, reference=VarPowerFlowReferenceType.Q)
    c.block.algebraic_vars.append(q_out)
    c.block.algebraic_eqs.append(q_out - q0_pu * factor)
    c.block.init_eqs[q_out] = q0_pu * init_factor

    template: RmsModelTemplate = c.finish((p_out, q_out), 'OpenIPSL PSAT PQ load')
    template.tpe = DeviceType.LoadDevice
    template.block.external_mapping = dict([
        (VarPowerFlowReferenceType.Vm, vm),
        (VarPowerFlowReferenceType.Va, va),
        (VarPowerFlowReferenceType.P, p_out),
        (VarPowerFlowReferenceType.Q, q_out),
    ])
    return template
