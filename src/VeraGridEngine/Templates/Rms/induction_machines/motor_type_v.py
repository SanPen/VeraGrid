# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL MotorTypeV, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""PSAT fifth-order double-cage induction motor RMS model."""
from __future__ import annotations

import math
from scipy.optimize import OptimizeResult, root

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import DeviceType, ParamPowerFlowReferenceType, VarPowerFlowReferenceType


def _motor_type_v_residual(
    state_vec: list[float],
    omegab: float,
    t10: float,
    t20: float,
    a15: float,
    a25: float,
    a35: float,
    a45: float,
    cap_a: float,
    cap_b: float,
    cap_c: float,
) -> list[float]:
    """Evaluate steady-state residuals at ``Vm = 1.0, Va = 0.0``.

    :param state_vec: State vector ``[s, e1r, e1m, e2r, e2m]``.
    :param omegab: Base angular frequency in rad/s.
    :param t10: First-cage open-circuit time constant in seconds.
    :param t20: Second-cage open-circuit time constant in seconds.
    :param a15: Conductance-like stator admittance term.
    :param a25: Susceptance-like stator admittance term.
    :param a35: Difference ``X0 - X1`` in per unit.
    :param a45: Difference ``X1 - X2`` in per unit.
    :param cap_a: Slip polynomial constant term.
    :param cap_b: Slip polynomial linear term.
    :param cap_c: Slip polynomial quadratic term.
    :return: Five-element steady-state residual list.
    """
    slip: float = float(state_vec[0])
    e1r_v: float = float(state_vec[1])
    e1m_v: float = float(state_vec[2])
    e2r_v: float = float(state_vec[3])
    e2m_v: float = float(state_vec[4])
    i_r: float = a15 * (-e2r_v) + a25 * (1.0 - e2m_v)
    i_m: float = -a25 * (-e2r_v) + a15 * (1.0 - e2m_v)
    te_v: float = e2r_v * i_r + e2m_v * i_m
    tm_v: float = cap_a + cap_b * slip + cap_c * slip * slip
    d_s: float = tm_v - te_v
    d_e1r: float = omegab * slip * e1m_v - (e1r_v + a35 * i_m) / t10
    d_e1m: float = -omegab * slip * e1r_v - (e1m_v - a35 * i_r) / t10
    d_e2r: float = -omegab * slip * (e1m_v - e2m_v) + d_e1r + (e1r_v - e2r_v - a45 * i_m) / t20
    d_e2m: float = omegab * slip * (e1r_v - e2r_v) + d_e1m + (e1m_v - e2m_v + a45 * i_r) / t20
    return list((d_s, d_e1r, d_e1m, d_e2r, d_e2m))


def _solve_motor_type_v_operating_point(
    rs: float,
    xs: float,
    rr1: float,
    xr1: float,
    rr2: float,
    xr2: float,
    xm: float,
    fn: float,
    a_coef: float,
    b_coef: float,
    c_coef: float,
) -> tuple[float, float, float, float, float]:
    """Compute steady-state ``(s, e1r, e1m, e2r, e2m)`` at 1.0 pu voltage.

    :param rs: Stator resistance in per unit.
    :param xs: Stator reactance in per unit.
    :param rr1: First cage rotor resistance in per unit.
    :param xr1: First cage rotor reactance in per unit.
    :param rr2: Second cage rotor resistance in per unit.
    :param xr2: Second cage rotor reactance in per unit.
    :param xm: Magnetizing reactance in per unit.
    :param fn: Nominal frequency in hertz.
    :param a_coef: First torque polynomial coefficient.
    :param b_coef: Second torque polynomial coefficient.
    :param c_coef: Third torque polynomial coefficient.
    :return: Equilibrium ``(s0, e1r0, e1m0, e2r0, e2m0)``.
    """
    omegab: float = 2.0 * math.pi * fn
    x0: float = xs + xm
    x1: float = xs + xr1 * xm / (xr1 + xm)
    t10: float = (xr1 + xm) / (omegab * rr1)
    x2: float = xs + xr1 * xm * xr2 / (xr1 * xr2 + xr1 * xm + xr2 * xm)
    t20: float = (xr2 + xr1 * xm / (xr1 + xm)) / (omegab * rr2)
    a05: float = rs * rs + x2 * x2
    a15: float = rs / a05
    a25: float = x2 / a05
    a35: float = x0 - x1
    a45: float = x1 - x2
    cap_a: float = a_coef + b_coef + c_coef
    cap_b: float = -b_coef - 2.0 * c_coef
    cap_c: float = c_coef

    result: OptimizeResult = root(
        _motor_type_v_residual,
        list((0.02, 0.0, 0.95, 0.0, 0.95)),
        args=(omegab, t10, t20, a15, a25, a35, a45, cap_a, cap_b, cap_c),
        tol=1e-13,
    )
    if result.success:
        return (
            float(result.x[0]),
            float(result.x[1]),
            float(result.x[2]),
            float(result.x[3]),
            float(result.x[4]),
        )
    else:
        return (0.02, 0.0, 0.95, 0.0, 0.95)


def build_motor_type_v_template(
    vf: VarFactory,
    name: str | None = None,
    sup: int = 1,
    rs: float = 0.01,
    xs: float = 0.15,
    rr1: float = 0.05,
    xr1: float = 0.15,
    rr2: float = 0.001,
    xr2: float = 0.04,
    xm: float = 5.0,
    hm: float = 3.0,
    a: float = 0.13,
    b: float = 0.02,
    c: float = 0.024,
    tup: float = 0.0,
    fn: float = 50.0,
) -> RmsModelTemplate:
    """Build the PSAT MotorTypeV (Order V) induction motor template.

    Models double-cage rotor flux dynamics ``(e1r, e1m, e2r, e2m)`` and rotor
    slip ``s``. Positive ``P`` and ``Q`` denote power absorbed from the network
    (load convention). Parameters ``sup`` and ``tup`` are retained for the source model
    interface compatibility; they do not enter the continuous equations.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param sup: Start-up control flag (0 or 1, retained for compatibility).
    :param rs: Stator resistance in per unit.
    :param xs: Stator reactance in per unit.
    :param rr1: First cage rotor resistance in per unit.
    :param xr1: First cage rotor reactance in per unit.
    :param rr2: Second cage rotor resistance in per unit.
    :param xr2: Second cage rotor reactance in per unit.
    :param xm: Magnetizing reactance in per unit.
    :param hm: Inertia constant in seconds.
    :param a: First coefficient of ``tau_m(w)``.
    :param b: Second coefficient of ``tau_m(w)``.
    :param c: Third coefficient of ``tau_m(w)``.
    :param tup: Start-up time in seconds (retained for compatibility).
    :param fn: System frequency in hertz.
    :return: Network-ready LoadDevice RMS template.
    :raises ValueError: Nonfinite or physically invalid machine parameters.
    """
    values: tuple[float, ...] = (rs, xs, rr1, xr1, rr2, xr2, xm, hm, a, b, c, tup, fn)
    if not all(math.isfinite(value) for value in values):
        raise ValueError('MotorTypeV parameters must be finite')
    elif rs < 0.0 or xs < 0.0 or rr1 <= 0.0 or xr1 < 0.0 or rr2 <= 0.0 or xr2 < 0.0 or xm <= 0.0 or hm <= 0.0 or fn <= 0.0:
        raise ValueError('MotorTypeV parameters must satisfy positive Rr1, Rr2, Xm, Hm, fn and nonnegative Rs, Xs, Xr1, Xr2')
    else:
        pass

    label: str = 'MotorTypeV' if name is None else name
    realization: ControlRealization = ControlRealization(vf, label)
    block: Block = realization.block

    # Declare runtime parameters in order.
    sup_p: Var = realization.parameter('Sup', float(sup))
    rs_p: Var = realization.parameter('Rs', rs)
    xs_p: Var = realization.parameter('Xs', xs)
    rr1_p: Var = realization.parameter('Rr1', rr1)
    xr1_p: Var = realization.parameter('Xr1', xr1)
    rr2_p: Var = realization.parameter('Rr2', rr2)
    xr2_p: Var = realization.parameter('Xr2', xr2)
    xm_p: Var = realization.parameter('Xm', xm)
    hm_p: Var = realization.parameter('Hm', hm)
    a_p: Var = realization.parameter('a', a)
    b_p: Var = realization.parameter('b', b)
    c_p: Var = realization.parameter('c', c)
    tup_p: Var = realization.parameter('tup', tup)
    fn_p: Var = realization.parameter('fn', fn)
    block.api_obj_mapping[ParamPowerFlowReferenceType.freq] = fn_p
    del sup_p, tup_p

    # Terminal bus voltage magnitude and angle are network-owned inputs.
    vm: Var = vf.add_var('Vm_' + label, reference=VarPowerFlowReferenceType.Vm)
    va: Var = vf.add_var('Va_' + label, reference=VarPowerFlowReferenceType.Va)
    block.in_vars = list((vm, va))

    # Solve nominal 1.0 pu equilibrium for standalone initialization.
    s0, e1r0, e1m0, e2r0, e2m0 = _solve_motor_type_v_operating_point(
        rs, xs, rr1, xr1, rr2, xr2, xm, fn, a, b, c,
    )

    slip: Var = vf.add_var('s_' + label)
    e1r: Var = vf.add_var('e1r_' + label)
    e1m: Var = vf.add_var('e1m_' + label)
    e2r: Var = vf.add_var('e2r_' + label)
    e2m: Var = vf.add_var('e2m_' + label)

    # Derived electrical parameters matching MotorTypeV.
    omegab: Expr = Const(2.0 * math.pi) * fn_p
    x0: Expr = xs_p + xm_p
    x1: Expr = xs_p + xr1_p * xm_p / (xr1_p + xm_p)
    t10: Expr = (xr1_p + xm_p) / (omegab * rr1_p)
    x2: Expr = xs_p + xr1_p * xm_p * xr2_p / (xr1_p * xr2_p + xr1_p * xm_p + xr2_p * xm_p)
    t20: Expr = (xr2_p + xr1_p * xm_p / (xr1_p + xm_p)) / (omegab * rr2_p)
    a05: Expr = rs_p * rs_p + x2 * x2
    a15: Expr = rs_p / a05
    a25: Expr = x2 / a05
    a35: Expr = x0 - x1
    a45: Expr = x1 - x2
    cap_a: Expr = a_p + b_p + c_p
    cap_b: Expr = -b_p - Const(2.0) * c_p
    cap_c: Expr = c_p

    # Rectangular terminal voltage components: Vm = p.vr, Vr = p.vi.
    v_re: Expr = vm * sym.cos(va)
    v_im: Expr = vm * sym.sin(va)

    ir_expr: Expr = a15 * (-v_im - e2r) + a25 * (v_re - e2m)
    im_expr: Expr = -a25 * (-v_im - e2r) + a15 * (v_re - e2m)

    ir_var: Var = realization.algebraic('Ir', ir_expr, ir_expr)
    im_var: Var = realization.algebraic('Im', im_expr, im_expr)
    tm_var: Var = realization.algebraic(
        'Tm',
        cap_a + cap_b * slip + cap_c * slip * slip,
        cap_a + cap_b * Const(s0) + cap_c * Const(s0 * s0),
    )
    te_var: Var = realization.algebraic(
        'Te',
        e2r * ir_var + e2m * im_var,
        e2r * ir_var + e2m * im_var,
    )

    p_load: Var = vf.add_var('PLoadPu_' + label, reference=VarPowerFlowReferenceType.P)
    q_load: Var = vf.add_var('QLoadPu_' + label, reference=VarPowerFlowReferenceType.Q)
    p_expr: Expr = v_re * im_var - v_im * ir_var
    q_expr: Expr = v_re * ir_var + v_im * im_var
    block.algebraic_vars.extend(list((p_load, q_load)))
    block.algebraic_eqs.extend(list((p_load - p_expr, q_load - q_expr)))

    # Explicit first-cage derivatives are substituted into second-cage equations.
    de1r_expr: Expr = omegab * slip * e1m - (e1r + a35 * im_var) / t10
    de1m_expr: Expr = -omegab * slip * e1r - (e1m - a35 * ir_var) / t10
    de2r_expr: Expr = -omegab * slip * (e1m - e2m) + de1r_expr + (e1r - e2r - a45 * im_var) / t20
    de2m_expr: Expr = omegab * slip * (e1r - e2r) + de1m_expr + (e1m - e2m + a45 * ir_var) / t20

    realization.differential(slip, (tm_var - te_var) / (Const(2.0) * hm_p), Const(s0))
    realization.differential(e1r, de1r_expr, Const(e1r0))
    realization.differential(e1m, de1m_expr, Const(e1m0))
    realization.differential(e2r, de2r_expr, Const(e2r0))
    realization.differential(e2m, de2m_expr, Const(e2m0))

    block.init_eqs[vm] = Const(1.0)
    block.init_eqs[va] = Const(0.0)
    block.init_eqs[p_load] = p_expr
    block.init_eqs[q_load] = q_expr

    block.out_vars = list((p_load, q_load, slip, te_var, e1r, e1m, e2r, e2m))
    block.external_mapping = dict((
        (VarPowerFlowReferenceType.Vm, vm),
        (VarPowerFlowReferenceType.Va, va),
        (VarPowerFlowReferenceType.P, p_load),
        (VarPowerFlowReferenceType.Q, q_load),
    ))

    template: RmsModelTemplate = RmsModelTemplate(name=label)
    template.tpe = DeviceType.LoadDevice
    template.comment = 'OpenIPSL PSAT MotorTypeV fifth-order double-cage induction motor'
    template.block.children = list((block,))
    template.block.in_vars = list((vm, va))
    template.block.out_vars = list((p_load, q_load))
    template.block.external_mapping = dict(block.external_mapping)
    return template
