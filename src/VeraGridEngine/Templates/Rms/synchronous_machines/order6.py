# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Order6, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""PSAT sixth-order synchronous machine RMS model."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import DeviceType, ParamPowerFlowReferenceType, VarPowerFlowReferenceType


def build_order6_template(
    vf: VarFactory,
    name: str | None = None,
    sn: float = 100e6,
    vn: float = 400e3,
    ra: float = 0.0,
    x1d: float = 0.3,
    m: float = 6.0,
    d: float = 0.0,
    xd: float = 1.9,
    xq: float = 1.7,
    x1q: float = 0.5,
    x2d: float = 0.204,
    x2q: float = 0.3,
    t1d0: float = 8.0,
    t1q0: float = 0.8,
    t2d0: float = 0.04,
    t2q0: float = 0.02,
    taa: float = 2e-3,
    s_b: float = 100e6,
    v_b: float = 400e3,
    fn: float = 50.0,
) -> RmsModelTemplate:
    """Build the PSAT Order6 synchronous machine template.

    Implements the sixth-order synchronous machine from ``Order6.mo`` and
    ``BaseClasses.baseMachine`` with rotor angle ``delta``, per-unit speed ``w``,
    q-axis transient voltage ``e1q``, d-axis transient voltage ``e1d``, q-axis
    sub-transient voltage ``e2q``, and d-axis sub-transient voltage ``e2d`` as
    differential states. Inputs are terminal ``Vm``, ``Va``, mechanical power
    ``pm`` (system base), and field voltage ``vf`` (system base).

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param sn: Machine apparent power rating in VA.
    :param vn: Machine rated voltage in V.
    :param ra: Armature resistance in per unit (machine base).
    :param x1d: Direct-axis transient reactance in per unit (machine base).
    :param m: Mechanical starting time ``2H`` in seconds.
    :param d: Damping coefficient in per unit.
    :param xd: Direct-axis synchronous reactance in per unit (machine base).
    :param xq: Quadrature-axis synchronous reactance in per unit (machine base).
    :param x1q: Quadrature-axis transient reactance in per unit (machine base).
    :param x2d: Direct-axis sub-transient reactance in per unit (machine base).
    :param x2q: Quadrature-axis sub-transient reactance in per unit (machine base).
    :param t1d0: Direct-axis open-circuit transient time constant in seconds.
    :param t1q0: Quadrature-axis open-circuit transient time constant in seconds.
    :param t2d0: Direct-axis open-circuit sub-transient time constant in seconds.
    :param t2q0: Quadrature-axis open-circuit sub-transient time constant in seconds.
    :param taa: Direct-axis additional leakage time constant in seconds.
    :param s_b: System base apparent power in VA.
    :param v_b: System base voltage in V.
    :param fn: System frequency in hertz.
    :return: Network-ready GeneratorDevice RMS template.
    :raises ValueError: Nonfinite or physically invalid machine parameters.
    """
    values: tuple[float, ...] = (
        sn, vn, ra, x1d, m, d, xd, xq, x1q, x2d, x2q, t1d0, t1q0, t2d0, t2q0, taa, s_b, v_b, fn,
    )
    if not all(math.isfinite(value) for value in values):
        raise ValueError('Order6 parameters must be finite')
    elif (
        sn <= 0.0 or vn <= 0.0 or x1d <= 0.0 or m <= 0.0 or xd <= 0.0
        or xq <= 0.0 or x1q <= 0.0 or x2d <= 0.0 or x2q <= 0.0
        or t1d0 <= 0.0 or t1q0 <= 0.0 or t2d0 <= 0.0 or t2q0 <= 0.0
        or s_b <= 0.0 or v_b <= 0.0 or fn <= 0.0
        or ra < 0.0 or d < 0.0 or taa < 0.0 or abs(t1d0 - taa) <= 1e-12
    ):
        raise ValueError(
            'Order6 ratings, reactances, inertia, time constants and frequency must be positive; '
            'ra, d, taa nonnegative; T1d0 != Taa'
        )
    else:
        pass

    label: str = 'Order6' if name is None else name
    realization: ControlRealization = ControlRealization(vf, label)
    block: Block = realization.block

    # Declare machine and base-conversion parameters.
    sn_p: Var = realization.parameter('Sn', sn)
    vn_p: Var = realization.parameter('Vn', vn)
    ra_p: Var = realization.parameter('ra', ra)
    x1d_p: Var = realization.parameter('x1d', x1d)
    m_p: Var = realization.parameter('M', m)
    d_p: Var = realization.parameter('D', d)
    xd_p: Var = realization.parameter('xd', xd)
    xq_p: Var = realization.parameter('xq', xq)
    x1q_p: Var = realization.parameter('x1q', x1q)
    x2d_p: Var = realization.parameter('x2d', x2d)
    x2q_p: Var = realization.parameter('x2q', x2q)
    t1d0_p: Var = realization.parameter('T1d0', t1d0)
    t1q0_p: Var = realization.parameter('T1q0', t1q0)
    t2d0_p: Var = realization.parameter('T2d0', t2d0)
    t2q0_p: Var = realization.parameter('T2q0', t2q0)
    taa_p: Var = realization.parameter('Taa', taa)
    sb_p: Var = realization.parameter('S_b', s_b)
    vb_p: Var = realization.parameter('V_b', v_b)
    fn_p: Var = realization.parameter('fn', fn)
    block.api_obj_mapping[ParamPowerFlowReferenceType.freq] = fn_p

    # Base conversions between system base (SB) and machine base (MB).
    s_sb_to_mb: Expr = sb_p / sn_p
    i_mb_to_sb: Expr = (sn_p * vb_p) / (sb_p * vn_p)
    v_mb_to_sb: Expr = vn_p / vb_p
    z_mb_to_sb: Expr = (sb_p * vn_p * vn_p) / (sn_p * vb_p * vb_p)
    w_b: Expr = Const(2.0 * math.pi) * fn_p

    # Ports: network boundary (Vm, Va, P, Q) and controller inputs (pm, vf).
    vm: Var = vf.add_var('Vm_' + label, reference=VarPowerFlowReferenceType.Vm)
    va: Var = vf.add_var('Va_' + label, reference=VarPowerFlowReferenceType.Va)
    pg: Var = vf.add_var('Pg_' + label, reference=VarPowerFlowReferenceType.P)
    qg: Var = vf.add_var('Qg_' + label, reference=VarPowerFlowReferenceType.Q)
    pm_in: Var = vf.add_var('pm_' + label)
    vf_in: Var = vf.add_var('vf_' + label)
    block.in_vars = list((vm, va, pm_in, vf_in))

    delta: Var = vf.add_var('delta_' + label)
    w: Var = vf.add_var('w_' + label)
    e1q: Var = vf.add_var('e1q_' + label)
    e1d: Var = vf.add_var('e1d_' + label)
    e2q: Var = vf.add_var('e2q_' + label)
    e2d: Var = vf.add_var('e2d_' + label)

    # Initialization from terminal power flow (Vm, Va, Pg, Qg).
    block.init_eqs[vm] = Const(1.0)
    block.init_eqs[va] = Const(0.0)
    block.init_eqs[pg] = Const(0.8)
    block.init_eqs[qg] = Const(0.2)

    voltage_complex: Expr = vm * sym.exp(Const(1j) * va)
    current_complex: Expr = sym.conj((pg + Const(1j) * qg) / voltage_complex)
    internal_complex: Expr = voltage_complex + (ra_p + Const(1j) * xq_p) * z_mb_to_sb * current_complex
    delta0: Expr = sym.imag(sym.log(internal_complex))

    dq_rot: Expr = sym.exp(Const(1j) * (-delta + Const(math.pi / 2.0)))
    vd0: Expr = sym.real(voltage_complex * dq_rot / v_mb_to_sb)
    vq0: Expr = sym.imag(voltage_complex * dq_rot / v_mb_to_sb)
    id0: Expr = sym.real(current_complex * dq_rot / i_mb_to_sb)
    iq0: Expr = sym.imag(current_complex * dq_rot / i_mb_to_sb)

    d_coupling: Expr = (t2d0_p * x2d_p * (xd_p - x1d_p)) / (t1d0_p * x1d_p)
    q_coupling: Expr = (t2q0_p * x2q_p * (xq_p - x1q_p)) / (t1q0_p * x1q_p)
    k1: Expr = xd_p - x1d_p - d_coupling
    k2: Expr = x1d_p - x2d_p + d_coupling
    taa_ratio: Expr = taa_p / t1d0_p
    e2q0: Expr = vq0 + ra_p * iq0 + x2d_p * id0
    e2d0: Expr = vd0 + ra_p * id0 - x2q_p * iq0
    e1d0: Expr = (xq_p - x1q_p - q_coupling) * iq0
    e1q0: Expr = e2q0 + k2 * id0 - taa_ratio * ((k1 + k2) * id0 + e2q0)

    # Stator dq voltages (machine base).
    vd_expr: Expr = vm * sym.sin(delta - va) / v_mb_to_sb
    vq_expr: Expr = vm * sym.cos(delta - va) / v_mb_to_sb
    vd: Var = realization.algebraic('vd', vd_expr, vd0)
    vq: Var = realization.algebraic('vq', vq_expr, vq0)

    # Order6 stator algebraic equations solved explicitly for id, iq:
    # e2q = vq + ra*iq + x2d*id, e2d = vd + ra*id - x2q*iq.
    denom: Expr = ra_p * ra_p + x2d_p * x2q_p
    id_expr: Expr = (ra_p * (e2d - vd) + x2q_p * (e2q - vq)) / denom
    iq_expr: Expr = (ra_p * (e2q - vq) - x2d_p * (e2d - vd)) / denom
    id_var: Var = realization.algebraic('id', id_expr, id0)
    iq_var: Var = realization.algebraic('iq', iq_expr, iq0)

    # Air-gap electrical power (machine base) and terminal power (system base).
    pe_expr: Expr = (vq + ra_p * iq_var) * iq_var + (vd + ra_p * id_var) * id_var
    pe: Var = realization.algebraic('pe', pe_expr, pe_expr)
    pg_expr: Expr = (vd * id_var + vq * iq_var) / s_sb_to_mb
    qg_expr: Expr = (vq * id_var - vd * iq_var) / s_sb_to_mb
    block.algebraic_vars.extend(list((pg, qg)))
    block.algebraic_eqs.extend(list((pg - pg_expr, qg - qg_expr)))

    vf0_expr: Expr = v_mb_to_sb * (k1 * id0 + e1q0) / (Const(1.0) - taa_ratio)
    pm0_expr: Expr = ((vq0 + ra_p * iq0) * iq0 + (vd0 + ra_p * id0) * id0) / s_sb_to_mb
    vf0_var: Var = realization.algebraic('vf0', vf0_expr, vf0_expr)
    pm0_var: Var = realization.algebraic('pm0', pm0_expr, pm0_expr)

    # Differential equations: swing + transient and sub-transient fluxes on d and q axes.
    vf_mb: Expr = vf_in / v_mb_to_sb
    realization.differential(delta, w_b * (w - Const(1.0)), delta0)
    realization.differential(w, (pm_in * s_sb_to_mb - pe - d_p * (w - Const(1.0))) / m_p, Const(1.0))
    realization.differential(e1q, (-e1q - k1 * id_var + (Const(1.0) - taa_ratio) * vf_mb) / t1d0_p, e1q0)
    realization.differential(e1d, (-e1d + (xq_p - x1q_p - q_coupling) * iq_var) / t1q0_p, e1d0)
    realization.differential(e2d, (-e2d + e1d + (x1q_p - x2q_p + q_coupling) * iq_var) / t2q0_p, e2d0)
    realization.differential(e2q, (-e2q + e1q - k2 * id_var + taa_ratio * vf_mb) / t2d0_p, e2q0)

    block.init_eqs[pm_in] = pm0_expr
    block.init_eqs[vf_in] = vf0_expr

    block.out_vars = list((pg, qg, delta, w, vm, vf0_var, pm0_var))
    block.external_mapping = dict((
        (VarPowerFlowReferenceType.Vm, vm),
        (VarPowerFlowReferenceType.Va, va),
        (VarPowerFlowReferenceType.P, pg),
        (VarPowerFlowReferenceType.Q, qg),
    ))

    template: RmsModelTemplate = RmsModelTemplate(name=label)
    template.tpe = DeviceType.GeneratorDevice
    template.comment = 'OpenIPSL PSAT Order6 sixth-order synchronous machine'
    template.block.children = list((block,))
    template.block.in_vars = list((vm, va))
    template.block.out_vars = list((pg, qg))
    template.block.external_mapping = dict(block.external_mapping)
    return template
