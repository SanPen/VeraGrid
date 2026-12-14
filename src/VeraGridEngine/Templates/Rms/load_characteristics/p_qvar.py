# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL PQvar, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""PSAT PQvar time-varying PQ load model."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_p_qvar_template(
        vf: VarFactory,
        name: str | None = None,
        t_start_1: float = 1.0,
        t_end_1: float = 2.0,
        dP1: float = 0.0,
        dQ1: float = 0.0,
        t_start_2: float = 2.0,
        t_end_2: float = 3.0,
        dP2: float = 0.0,
        dQ2: float = 0.0,
        Vmax: float = 1.2,
        Vmin: float = 0.8,
        forcePQ: bool = True,
        P_0: float = 1e6,
        Q_0: float = 0.0,
        v_0: float = 1.0,
        angle_0: float = 0.0,
        S_b: float = 100e6,
) -> RmsModelTemplate:
    """Build the PSAT PQvar time-varying load template.

    Applies two prioritized time-window power variations ``(dP1, dQ1)`` during
    ``[t_start_1, t_end_1)`` and ``(dP2, dQ2)`` during ``[t_start_2, t_end_2)``
    using VeraGrid's reserved ``glob_time`` symbol.

    Note: Reproduces ``PQvar.mo`` where the ``v > Vmax`` and
    ``v < Vmin`` branches (when ``forcePQ=False``) divide ``Pd`` and ``Qd`` by
    ``S_b`` in addition to the ``1 / S_b`` inside ``Pd`` and ``Qd``. Also omits
    Modelica's ``initial()`` guard as VeraGrid DAE initialization satisfies the
    active algebraic equations at ``t = 0``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param t_start_1: Start time of first load variation in seconds.
    :param t_end_1: End time of first load variation in seconds.
    :param dP1: First active power variation in watts.
    :param dQ1: First reactive power variation in vars.
    :param t_start_2: Start time of second load variation in seconds.
    :param t_end_2: End time of second load variation in seconds.
    :param dP2: Second active power variation in watts.
    :param dQ2: Second reactive power variation in vars.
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
    values: tuple[float, ...] = (
        t_start_1, t_end_1, dP1, dQ1, t_start_2, t_end_2, dP2, dQ2,
        Vmax, Vmin, P_0, Q_0, v_0, angle_0, S_b,
    )
    if not all(math.isfinite(val) for val in values):
        raise ValueError('PQvar parameters must be finite')
    elif Vmin <= 0.0 or Vmax <= Vmin or v_0 <= 0.0 or S_b <= 0.0:
        raise ValueError('PQvar requires 0 < Vmin < Vmax, v_0 > 0, and S_b > 0')
    else:
        pass

    instance_name: str = 'PQvar' if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    # Declare model parameters.
    t_start_1_var: Var = c.parameter('t_start_1', t_start_1)
    t_end_1_var: Var = c.parameter('t_end_1', t_end_1)
    dp1_var: Var = c.parameter('dP1', dP1)
    dq1_var: Var = c.parameter('dQ1', dQ1)
    t_start_2_var: Var = c.parameter('t_start_2', t_start_2)
    t_end_2_var: Var = c.parameter('t_end_2', t_end_2)
    dp2_var: Var = c.parameter('dP2', dP2)
    dq2_var: Var = c.parameter('dQ2', dQ2)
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

    # Reserved global simulation time symbol resolved by VeraGrid's RMS solver.
    glob_time: Var = vf.add_var('glob_time')

    # Symbolic heaviside(x) is 1 for x > 0 and 0 for x <= 0:
    # (t >= t_start) is (1 - heaviside(t_start - t)), and (t < t_end) is heaviside(t_end - t).
    in_win_1: Expr = (Const(1.0) - sym.heaviside(t_start_1_var - glob_time)) * sym.heaviside(t_end_1_var - glob_time)
    in_win_2: Expr = (
        (Const(1.0) - in_win_1)
        * (Const(1.0) - sym.heaviside(t_start_2_var - glob_time))
        * sym.heaviside(t_end_2_var - glob_time)
    )

    # Evaluate window indicators at t = 0 for explicit initialization without glob_time.
    t0_win_1: Expr = (
        (Const(1.0) - sym.heaviside(t_start_1_var))
        * sym.heaviside(t_end_1_var)
    )
    t0_win_2: Expr = (
        (Const(1.0) - t0_win_1)
        * (Const(1.0) - sym.heaviside(t_start_2_var))
        * sym.heaviside(t_end_2_var)
    )

    pd_init: Expr = (p0_var + t0_win_1 * dp1_var + t0_win_2 * dp2_var) / sb_var
    qd_init: Expr = (q0_var + t0_win_1 * dq1_var + t0_win_2 * dq2_var) / sb_var

    pd: Var = c.algebraic('Pd', (p0_var + in_win_1 * dp1_var + in_win_2 * dp2_var) / sb_var, pd_init)
    qd: Var = c.algebraic('Qd', (q0_var + in_win_1 * dq1_var + in_win_2 * dq2_var) / sb_var, qd_init)

    # Select constant PQ or voltage-clamped quadratic scaling.
    scale: Expr
    init_scale: Expr
    if forcePQ:
        scale = Const(1.0)
        init_scale = Const(1.0)
    else:
        above: Expr = sym.heaviside(vm - vmax_var)
        below: Expr = sym.heaviside(vmin_var - vm)
        # Reproduces PQvar.mo lines 47-51 (additional 1/S_b factor outside [Vmin, Vmax]).
        scale = (
            above * ((vm / vmax_var) ** Const(2.0)) / sb_var
            + below * ((vm / vmin_var) ** Const(2.0)) / sb_var
            + (Const(1.0) - above - below)
        )
        init_above: Expr = sym.heaviside(v0_var - vmax_var)
        init_below: Expr = sym.heaviside(vmin_var - v0_var)
        init_scale = (
            init_above * ((v0_var / vmax_var) ** Const(2.0)) / sb_var
            + init_below * ((v0_var / vmin_var) ** Const(2.0)) / sb_var
            + (Const(1.0) - init_above - init_below)
        )

    p_out: Var = vf.add_var('P_' + instance_name, reference=VarPowerFlowReferenceType.P)
    c.block.algebraic_vars.append(p_out)
    c.block.algebraic_eqs.append(p_out - pd * scale)
    c.block.init_eqs[p_out] = pd_init * init_scale

    q_out: Var = vf.add_var('Q_' + instance_name, reference=VarPowerFlowReferenceType.Q)
    c.block.algebraic_vars.append(q_out)
    c.block.algebraic_eqs.append(q_out - qd * scale)
    c.block.init_eqs[q_out] = qd_init * init_scale

    template: RmsModelTemplate = c.finish((p_out, q_out), 'OpenIPSL PSAT PQvar time-varying load')
    template.tpe = DeviceType.LoadDevice
    template.block.external_mapping = dict([
        (VarPowerFlowReferenceType.Vm, vm),
        (VarPowerFlowReferenceType.Va, va),
        (VarPowerFlowReferenceType.P, p_out),
        (VarPowerFlowReferenceType.Q, q_out),
    ])
    return template
