# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL WEHGOV Turbine, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Controls/PSSE/TG/BaseClasses/WEHGOV/Turbine template."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def _segment_expr(
    x: Expr,
    x_low: float,
    x_high: float,
    y_low: float,
    y_high: float,
) -> Expr:
    """Build a linear interpolation segment guarded against zero denominator.

    :param x: Input symbolic expression.
    :param x_low: Lower breakpoint abscissa.
    :param x_high: Upper breakpoint abscissa.
    :param y_low: Lower breakpoint ordinate.
    :param y_high: Upper breakpoint ordinate.
    :return: Linear segment expression or constant ``y_low`` when degenerate.
    """
    dx: float = x_high - x_low
    if dx == 0.0:
        return Const(y_low)
    else:
        slope: float = (y_high - y_low) / dx
        return (x - Const(x_low)) * Const(slope) + Const(y_low)


def piecewise_linear_expr(
    x: Expr,
    xs: tuple[float, ...],
    ys: tuple[float, ...],
) -> Expr:
    """Build a continuous piecewise-linear lookup with linear end extrapolation.

    :param x: Input symbolic expression.
    :param xs: Monotonically nondecreasing abscissa breakpoints (length >= 2).
    :param ys: Corresponding ordinate values.
    :return: Piecewise-linear symbolic expression.
    :raises ValueError: Fewer than two points or mismatched lengths.
    """
    n_pts: int = len(xs)
    if n_pts < 2 or n_pts != len(ys):
        raise ValueError('Piecewise-linear table requires at least two matching points')
    elif n_pts == 2:
        return _segment_expr(x, xs[0], xs[1], ys[0], ys[1])
    else:
        heavisides: list[Expr] = list()
        for idx in range(1, n_pts - 1):
            heavisides.append(sym.heaviside(x - Const(xs[idx])))

        total: Expr = (Const(1.0) - heavisides[0]) * _segment_expr(x, xs[0], xs[1], ys[0], ys[1])
        for idx in range(len(heavisides) - 1):
            weight: Expr = heavisides[idx] * (Const(1.0) - heavisides[idx + 1])
            seg: Expr = _segment_expr(x, xs[idx + 1], xs[idx + 2], ys[idx + 1], ys[idx + 2])
            total = total + weight * seg

        last_seg: Expr = _segment_expr(x, xs[-2], xs[-1], ys[-2], ys[-1])
        return total + heavisides[-1] * last_seg


def build_wehgov_turbine_template(
    vf: VarFactory,
    name: str | None = None,
    S_b: float = 100e6,
    M_b: float = 100e6,
    G1: float = 0.0,
    G2: float = 0.25,
    FLWG1: float = 0.0,
    FLWG2: float = 0.25,
    TW: float = 0.2,
    FLWP1: float = 0.0,
    FLWP2: float = 0.2,
    FLWP3: float = 0.23,
    FLWP4: float = 0.4,
    FLWP5: float = 0.6,
    FLWP6: float = 0.8,
    Pmech1: float = 0.0,
    Pmech2: float = 0.0,
    Pmech3: float = 0.05,
    Pmech4: float = 0.35,
    Pmech5: float = 0.66,
    Pmech6: float = 0.82,
    D_TURB: float = 0.0,
) -> RmsModelTemplate:
    """Build the ``WEHGOV.Turbine`` hydraulic turbine template.

    Implements the gate-to-flow lookup ``Lookup_Gate_Flow``, water-column
    inertia integrator ``1/TW`` driven by ``1 - (q / q_gate)^2``, flow-to-power
    lookup ``Lookup_Flow_Pmech`` scaled by head ``(q / q_gate)^2``, and speed
    damping ``D_TURB * SPEED * Gate_Position``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name, defaulting to ``Turbine``.
    :param S_b: System base MVA (retained for API parity).
    :param M_b: Machine base MVA (retained for API parity).
    :param G1: Gate position breakpoint 1.
    :param G2: Gate position breakpoint 2.
    :param FLWG1: Water flow breakpoint 1 for gate curve.
    :param FLWG2: Water flow breakpoint 2 for gate curve.
    :param TW: Water inertia time constant in seconds.
    :param FLWP1: Water flow breakpoint 1 for power curve.
    :param FLWP2: Water flow breakpoint 2 for power curve.
    :param FLWP3: Water flow breakpoint 3 for power curve.
    :param FLWP4: Water flow breakpoint 4 for power curve.
    :param FLWP5: Water flow breakpoint 5 for power curve.
    :param FLWP6: Water flow breakpoint 6 for power curve.
    :param Pmech1: Mechanical power breakpoint 1.
    :param Pmech2: Mechanical power breakpoint 2.
    :param Pmech3: Mechanical power breakpoint 3.
    :param Pmech4: Mechanical power breakpoint 4.
    :param Pmech5: Mechanical power breakpoint 5.
    :param Pmech6: Mechanical power breakpoint 6.
    :param D_TURB: Turbine damping coefficient.
    :return: Three-input, one-output WEHGOV Turbine template.
    :raises ValueError: Nonfinite parameters or nonpositive ``TW``.
    """
    scalar_params: tuple[float, ...] = (
        S_b, M_b, G1, G2, FLWG1, FLWG2, TW,
        FLWP1, FLWP2, FLWP3, FLWP4, FLWP5, FLWP6,
        Pmech1, Pmech2, Pmech3, Pmech4, Pmech5, Pmech6, D_TURB,
    )
    if not all(math.isfinite(val) for val in scalar_params):
        raise ValueError('WEHGOV Turbine parameters must be finite')
    elif TW <= 0.0:
        raise ValueError('WEHGOV Turbine requires TW > 0')
    else:
        pass

    instance_name: str = 'Turbine' if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    # Declare runtime parameters.
    tw: Var = c.parameter('TW', TW)
    d_turb: Var = c.parameter('D_TURB', D_TURB)

    # Initialize PMECH0 first so initial flow f0 and gate sG resolve cleanly.
    pmech0: Var = c.input('PMECH0', Const(0.5))
    speed: Var = c.input('SPEED', Const(0.0))

    flwp_pts: tuple[float, ...] = (FLWP1, FLWP2, FLWP3, FLWP4, FLWP5, FLWP6)
    pmech_pts: tuple[float, ...] = (Pmech1, Pmech2, Pmech3, Pmech4, Pmech5, Pmech6)
    # The source falls back to the second segment above its last breakpoint.
    above_last: Expr = sym.heaviside(pmech0 - Const(Pmech6))
    f0_expr: Expr = ((Const(1.0) - above_last) * piecewise_linear_expr(pmech0, pmech_pts, flwp_pts)
                     + above_last * _segment_expr(pmech0, Pmech2, Pmech3, FLWP2, FLWP3))
    sg_expr: Expr = _segment_expr(f0_expr, FLWG1, FLWG2, G1, G2)

    gate_pos: Var = c.input('Gate_Position', sg_expr)

    # Gate-to-flow lookup and water column inertia integrator.
    gate_flow: Var = c.algebraic(
        'GateFlow',
        _segment_expr(gate_pos, G1, G2, FLWG1, FLWG2),
        f0_expr,
    )
    flow_var: Var = vf.add_var(name=f'WaterFlow_{instance_name}')
    head_expr: Expr = (flow_var / gate_flow) ** 2
    c.differential(flow_var, (Const(1.0) - head_expr) / tw, f0_expr)

    # Flow-to-power lookup scaled by head, minus speed-gate damping.
    flow_power_expr: Expr = piecewise_linear_expr(flow_var, flwp_pts, pmech_pts)
    p_flow: Var = c.algebraic('FlowPower', flow_power_expr, flow_power_expr)
    pmech: Var = c.algebraic(
        'PMECH',
        p_flow * head_expr - d_turb * speed * gate_pos,
        pmech0,
    )
    return c.finish((pmech,), 'WEHGOV hydraulic turbine dynamics')
