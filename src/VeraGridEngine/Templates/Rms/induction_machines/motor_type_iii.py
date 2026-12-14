# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL MotorTypeIII, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""PSAT third-order induction motor RMS model."""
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


def _motor_type_iii_residual(
    state_vec: list[float],
    omegab: float,
    x0: float,
    xp: float,
    tp0: float,
    a13: float,
    a23: float,
    cap_a: float,
    cap_b: float,
    cap_c: float,
) -> list[float]:
    """Evaluate steady-state residuals at ``Vm = 1.0, Va = 0.0``.

    :param state_vec: State vector ``[s, epr, epm]``.
    :param omegab: Base angular frequency in rad/s.
    :param x0: Open-circuit reactance ``Xs + Xm`` in per unit.
    :param xp: Transient reactance in per unit.
    :param tp0: Open-circuit transient time constant in seconds.
    :param a13: Conductance-like stator admittance term.
    :param a23: Susceptance-like stator admittance term.
    :param cap_a: Slip polynomial constant term.
    :param cap_b: Slip polynomial linear term.
    :param cap_c: Slip polynomial quadratic term.
    :return: Three-element steady-state residual list.
    """
    slip: float = float(state_vec[0])
    epr_val: float = float(state_vec[1])
    epm_val: float = float(state_vec[2])
    i_m: float = -a23 * (-epr_val) + a13 * (1.0 - epm_val)
    i_r: float = a13 * (-epr_val) + a23 * (1.0 - epm_val)
    te_val: float = epr_val * i_r + epm_val * i_m
    tm_val: float = cap_a + cap_b * slip + cap_c * slip * slip
    d_s: float = tm_val - te_val
    d_epr: float = omegab * slip * epm_val - (epr_val + (x0 - xp) * i_m) / tp0
    d_epm: float = -omegab * slip * epr_val - (epm_val - (x0 - xp) * i_r) / tp0
    return list((d_s, d_epr, d_epm))


def _solve_motor_type_iii_operating_point(
    rs: float,
    xs: float,
    rr1: float,
    xr1: float,
    xm: float,
    fn: float,
    a_coef: float,
    b_coef: float,
    c_coef: float,
) -> tuple[float, float, float]:
    """Compute steady-state ``(s, epr, epm)`` at 1.0 pu terminal voltage.

    :param rs: Stator resistance in per unit.
    :param xs: Stator reactance in per unit.
    :param rr1: Rotor resistance in per unit.
    :param xr1: Rotor reactance in per unit.
    :param xm: Magnetizing reactance in per unit.
    :param fn: Nominal frequency in hertz.
    :param a_coef: First torque polynomial coefficient.
    :param b_coef: Second torque polynomial coefficient.
    :param c_coef: Third torque polynomial coefficient.
    :return: Equilibrium ``(s0, epr0, epm0)``.
    """
    omegab: float = 2.0 * math.pi * fn
    x0: float = xs + xm
    xp: float = xs + xr1 * xm / (xr1 + xm)
    tp0: float = (xr1 + xm) / (omegab * rr1)
    a03: float = rs * rs + xp * xp
    a13: float = rs / a03
    a23: float = xp / a03
    cap_a: float = a_coef + b_coef + c_coef
    cap_b: float = -b_coef - 2.0 * c_coef
    cap_c: float = c_coef

    result: OptimizeResult = root(
        _motor_type_iii_residual,
        list((0.02, 0.0, 0.95)),
        args=(omegab, x0, xp, tp0, a13, a23, cap_a, cap_b, cap_c),
        tol=1e-13,
    )
    if result.success:
        return (float(result.x[0]), float(result.x[1]), float(result.x[2]))
    else:
        return (0.02, 0.0, 0.95)


def build_motor_type_iii_template(
    vf: VarFactory,
    name: str | None = None,
    sup: int = 1,
    rs: float = 0.01,
    xs: float = 0.15,
    rr1: float = 0.05,
    xr1: float = 0.15,
    xm: float = 5.0,
    hm: float = 3.0,
    a: float = 0.25,
    b: float = 0.0,
    c: float = 0.0,
    tup: float = 0.0,
    fn: float = 50.0,
) -> RmsModelTemplate:
    """Build the PSAT MotorTypeIII (Order III) induction motor template.

    Models single-cage rotor flux dynamics ``(epr, epm)`` and rotor slip ``s``.
    Positive ``P`` and ``Q`` denote power absorbed from the network (load
    convention). Parameters ``sup`` and ``tup`` are retained for the source model
    interface compatibility; they do not enter the continuous equations.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param sup: Start-up control flag (0 or 1, retained for compatibility).
    :param rs: Stator resistance in per unit.
    :param xs: Stator reactance in per unit.
    :param rr1: First cage rotor resistance in per unit.
    :param xr1: First cage rotor reactance in per unit.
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
    values: tuple[float, ...] = (rs, xs, rr1, xr1, xm, hm, a, b, c, tup, fn)
    if not all(math.isfinite(value) for value in values):
        raise ValueError('MotorTypeIII parameters must be finite')
    elif rs < 0.0 or xs < 0.0 or rr1 <= 0.0 or xr1 < 0.0 or xm <= 0.0 or hm <= 0.0 or fn <= 0.0:
        raise ValueError('MotorTypeIII parameters must satisfy positive Rr1, Xm, Hm, fn and nonnegative Rs, Xs, Xr1')
    else:
        pass

    label: str = 'MotorTypeIII' if name is None else name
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
    fn_p: Var = realization.parameter('fn', fn)
    block.api_obj_mapping[ParamPowerFlowReferenceType.freq] = fn_p
    del sup_p, tup_p

    # Terminal bus voltage magnitude and angle are network-owned inputs.
    vm: Var = vf.add_var('Vm_' + label, reference=VarPowerFlowReferenceType.Vm)
    va: Var = vf.add_var('Va_' + label, reference=VarPowerFlowReferenceType.Va)
    block.in_vars = list((vm, va))

    # Solve nominal 1.0 pu equilibrium for standalone initialization.
    s0, epr0, epm0 = _solve_motor_type_iii_operating_point(rs, xs, rr1, xr1, xm, fn, a, b, c)

    slip: Var = vf.add_var('s_' + label)
    epr: Var = vf.add_var('epr_' + label)
    epm: Var = vf.add_var('epm_' + label)

    # Derived electrical parameters matching MotorTypeIII.
    omegab: Expr = Const(2.0 * math.pi) * fn_p
    x0: Expr = xs_p + xm_p
    xp: Expr = xs_p + xr1_p * xm_p / (xr1_p + xm_p)
    tp0: Expr = (xr1_p + xm_p) / (omegab * rr1_p)
    a03: Expr = rs_p * rs_p + xp * xp
    a13: Expr = rs_p / a03
    a23: Expr = xp / a03
    cap_a: Expr = a_p + b_p + c_p
    cap_b: Expr = -b_p - Const(2.0) * c_p
    cap_c: Expr = c_p

    # Rectangular terminal voltage components: Vm = p.vr, Vr = p.vi.
    v_re: Expr = vm * sym.cos(va)
    v_im: Expr = vm * sym.sin(va)

    im_expr: Expr = -a23 * (-v_im - epr) + a13 * (v_re - epm)
    ir_expr: Expr = a13 * (-v_im - epr) + a23 * (v_re - epm)

    im_var: Var = realization.algebraic('Im', im_expr, im_expr)
    ir_var: Var = realization.algebraic('Ir', ir_expr, ir_expr)
    tm_var: Var = realization.algebraic(
        'Tm',
        cap_a + cap_b * slip + cap_c * slip * slip,
        cap_a + cap_b * Const(s0) + cap_c * Const(s0 * s0),
    )
    te_var: Var = realization.algebraic(
        'Te',
        epr * ir_var + epm * im_var,
        epr * ir_var + epm * im_var,
    )

    p_load: Var = vf.add_var('PLoadPu_' + label, reference=VarPowerFlowReferenceType.P)
    q_load: Var = vf.add_var('QLoadPu_' + label, reference=VarPowerFlowReferenceType.Q)
    p_expr: Expr = v_re * im_var - v_im * ir_var
    q_expr: Expr = v_re * ir_var + v_im * im_var
    block.algebraic_vars.extend(list((p_load, q_load)))
    block.algebraic_eqs.extend(list((p_load - p_expr, q_load - q_expr)))

    # Differential equations for slip and rotor transient voltages.
    realization.differential(slip, (tm_var - te_var) / (Const(2.0) * hm_p), Const(s0))
    realization.differential(epr, omegab * slip * epm - (epr + (x0 - xp) * im_var) / tp0, Const(epr0))
    realization.differential(epm, -omegab * slip * epr - (epm - (x0 - xp) * ir_var) / tp0, Const(epm0))

    block.init_eqs[vm] = Const(1.0)
    block.init_eqs[va] = Const(0.0)
    block.init_eqs[p_load] = p_expr
    block.init_eqs[q_load] = q_expr

    block.out_vars = list((p_load, q_load, slip, te_var, epr, epm))
    block.external_mapping = dict((
        (VarPowerFlowReferenceType.Vm, vm),
        (VarPowerFlowReferenceType.Va, va),
        (VarPowerFlowReferenceType.P, p_load),
        (VarPowerFlowReferenceType.Q, q_load),
    ))

    template: RmsModelTemplate = RmsModelTemplate(name=label)
    template.tpe = DeviceType.LoadDevice
    template.comment = 'OpenIPSL PSAT MotorTypeIII third-order induction motor'
    template.block.children = list((block,))
    template.block.in_vars = list((vm, va))
    template.block.out_vars = list((p_load, q_load))
    template.block.external_mapping = dict(block.external_mapping)
    return template
