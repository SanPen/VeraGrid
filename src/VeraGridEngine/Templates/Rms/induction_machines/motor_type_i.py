# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL MotorTypeI, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""PSAT first-order induction motor RMS model."""
from __future__ import annotations

import math
from scipy.optimize import OptimizeResult, root

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def _motor_type_i_slip_residual(
    slip_vec: list[float],
    rs: float,
    rr1: float,
    xe: float,
    cap_a: float,
    cap_b: float,
    cap_c: float,
) -> list[float]:
    """Evaluate ``Tm(s) - P(s)`` at 1.0 pu terminal voltage.

    :param slip_vec: Single-element vector containing rotor slip.
    :param rs: Stator resistance in per unit.
    :param rr1: First cage rotor resistance in per unit.
    :param xe: Total series reactance ``Xs + Xr1`` in per unit.
    :param cap_a: Slip polynomial constant term.
    :param cap_b: Slip polynomial linear term.
    :param cap_c: Slip polynomial quadratic term.
    :return: Single-element residual list.
    """
    slip: float = float(slip_vec[0])
    re_val: float = rs + rr1 / slip
    p_val: float = re_val / (re_val * re_val + xe * xe)
    tm_val: float = cap_a + cap_b * slip + cap_c * slip * slip
    return list((tm_val - p_val,))


def _solve_motor_type_i_slip(
    rs: float,
    xs: float,
    rr1: float,
    xr1: float,
    a_coef: float,
    b_coef: float,
    c_coef: float,
) -> float:
    """Compute steady-state slip at nominal 1.0 pu terminal voltage.

    Balances the quadratic mechanical load torque ``Tm(s)`` against the
    electromagnetic active power ``P(s)`` at ``Vm = 1.0`` pu so that
    ``der(s) = 0`` at initialization.

    :param rs: Stator resistance in per unit.
    :param xs: Stator leakage reactance in per unit.
    :param rr1: First cage rotor resistance in per unit.
    :param xr1: First cage rotor reactance in per unit.
    :param a_coef: Polynomial torque constant term.
    :param b_coef: Polynomial torque linear speed coefficient.
    :param c_coef: Polynomial torque quadratic speed coefficient.
    :return: Equilibrium rotor slip in per unit.
    """
    cap_a: float = a_coef + b_coef + c_coef
    cap_b: float = -b_coef - 2.0 * c_coef
    cap_c: float = c_coef
    xe: float = xs + xr1

    result: OptimizeResult = root(
        _motor_type_i_slip_residual,
        list((0.02,)),
        args=(rs, rr1, xe, cap_a, cap_b, cap_c),
        tol=1e-13,
    )
    if result.success:
        return float(result.x[0])
    else:
        return 0.02


def build_motor_type_i_template(
    vf: VarFactory,
    name: str | None = None,
    sup: int = 1,
    rs: float = 0.01,
    xs: float = 0.15,
    rr1: float = 0.05,
    xr1: float = 0.15,
    xm: float = 5.0,
    hm: float = 3.0,
    a: float = 0.5,
    b: float = 0.0,
    c: float = 0.0,
    tup: float = 0.0,
) -> RmsModelTemplate:
    """Build the PSAT MotorTypeI (Order I) induction motor template.

    Represents the stator and rotor equivalent circuit algebraically and tracks
    rotor slip ``s`` as the single differential state. Positive ``P`` and ``Q``
    denote power absorbed from the network (load convention). Parameters
    ``sup`` and ``tup`` are retained for interface compatibility; they
    do not enter the continuous Modelica equations.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param sup: Start-up control flag (0 or 1, retained for compatibility).
    :param rs: Stator resistance in per unit.
    :param xs: Stator reactance in per unit.
    :param rr1: First cage rotor resistance in per unit.
    :param xr1: First cage rotor reactance in per unit.
    :param xm: Magnetizing reactance in per unit.
    :param hm: Inertia constant in seconds (``Ws/VA``).
    :param a: First coefficient of ``tau_m(w)``.
    :param b: Second coefficient of ``tau_m(w)``.
    :param c: Third coefficient of ``tau_m(w)``.
    :param tup: Start-up time in seconds (retained for compatibility).
    :return: Network-ready LoadDevice RMS template.
    :raises ValueError: Nonfinite or physically invalid machine parameters.
    """
    values: tuple[float, ...] = (rs, xs, rr1, xr1, xm, hm, a, b, c, tup)
    if not all(math.isfinite(value) for value in values):
        raise ValueError('MotorTypeI parameters must be finite')
    elif rs < 0.0 or xs < 0.0 or rr1 <= 0.0 or xr1 < 0.0 or xm <= 0.0 or hm <= 0.0:
        raise ValueError('MotorTypeI resistances/reactances must be valid and Hm, Rr1, Xm positive')
    else:
        pass

    label: str = 'MotorTypeI' if name is None else name
    realization: ControlRealization = ControlRealization(vf, label)
    block: Block = realization.block

    # Declare runtime parameters in order.
    sup_p: Var = realization.parameter('Sup', float(sup))
    rs_p: Var = realization.parameter('Rs', rs)
    xs_p: Var = realization.parameter('Xs', xs)
    rr1_p: Var = realization.parameter('Rr1', rr1)
    xr1_p: Var = realization.parameter('Xr1', xr1)
    xm_p: Var = realization.parameter('Xm', xm)
    hm_p: Var = realization.parameter('Hm', hm)
    a_p: Var = realization.parameter('a', a)
    b_p: Var = realization.parameter('b', b)
    c_p: Var = realization.parameter('c', c)
    tup_p: Var = realization.parameter('tup', tup)
    del sup_p, tup_p

    # Terminal bus voltage magnitude and angle are network-owned inputs.
    vm: Var = vf.add_var('Vm_' + label, reference=VarPowerFlowReferenceType.Vm)
    va: Var = vf.add_var('Va_' + label, reference=VarPowerFlowReferenceType.Va)
    block.in_vars = list((vm, va))

    # Solve nominal 1.0 pu equilibrium slip for standalone initialization.
    s0: float = _solve_motor_type_i_slip(rs, xs, rr1, xr1, a, b, c)
    slip: Var = vf.add_var('s_' + label)

    # Compute polynomial torque coefficients A, B, C from speed-polynomial a, b, c.
    cap_a: Expr = a_p + b_p + c_p
    cap_b: Expr = -b_p - Const(2.0) * c_p
    cap_c: Expr = c_p
    xe: Expr = xs_p + xr1_p

    # Express terminal voltage in rectangular coordinates matching PwPin.
    v_re: Expr = vm * sym.cos(va)
    v_im: Expr = vm * sym.sin(va)

    re_var: Var = realization.algebraic(
        'Re',
        rs_p + rr1_p / slip,
        rs_p + rr1_p / Const(s0),
    )
    denom: Expr = re_var * re_var + xe * xe
    ir_expr: Expr = v_im / xm_p + (v_re * re_var + v_im * xe) / denom
    ii_expr: Expr = -v_re / xm_p + (v_im * re_var - v_re * xe) / denom

    tm_var: Var = realization.algebraic(
        'Tm',
        cap_a + cap_b * slip + cap_c * slip * slip,
        cap_a + cap_b * Const(s0) + cap_c * Const(s0 * s0),
    )

    p_load: Var = vf.add_var('PLoadPu_' + label, reference=VarPowerFlowReferenceType.P)
    q_load: Var = vf.add_var('QLoadPu_' + label, reference=VarPowerFlowReferenceType.Q)
    p_expr: Expr = v_re * ir_expr + v_im * ii_expr
    q_expr: Expr = -v_re * ii_expr + v_im * ir_expr
    block.algebraic_vars.extend(list((p_load, q_load)))
    block.algebraic_eqs.extend(list((p_load - p_expr, q_load - q_expr)))

    # Differential equation for rotor slip: der(s) = (Tm - P) / (2 * Hm).
    realization.differential(slip, (tm_var - p_load) / (Const(2.0) * hm_p), Const(s0))

    block.init_eqs[vm] = Const(1.0)
    block.init_eqs[va] = Const(0.0)
    block.init_eqs[p_load] = p_expr
    block.init_eqs[q_load] = q_expr

    block.out_vars = list((p_load, q_load, slip, tm_var))
    block.external_mapping = dict((
        (VarPowerFlowReferenceType.Vm, vm),
        (VarPowerFlowReferenceType.Va, va),
        (VarPowerFlowReferenceType.P, p_load),
        (VarPowerFlowReferenceType.Q, q_load),
    ))

    template: RmsModelTemplate = RmsModelTemplate(name=label)
    template.tpe = DeviceType.LoadDevice
    template.comment = 'OpenIPSL PSAT MotorTypeI first-order induction motor'
    template.block.children = list((block,))
    template.block.in_vars = list((vm, va))
    template.block.out_vars = list((p_load, q_load))
    template.block.external_mapping = dict(block.external_mapping)
    return template
