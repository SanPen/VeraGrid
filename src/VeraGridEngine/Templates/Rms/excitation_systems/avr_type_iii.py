# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL AVRtypeIII, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""PSAT AVR Type III excitation system."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_avr_type_iii_template(
        vf: VarFactory,
        name: str | None = None,
        vfmax: float = 5.0,
        vfmin: float = -5.0,
        K0: float = 20.0,
        T2: float = 0.1,
        T1: float = 0.45,
        Te: float = 0.1,
        Tr: float = 0.0015,
        busFed: bool = False,
        useWindupGuard: bool = True,
) -> RmsModelTemplate:
    """Build the PSAT AVRtypeIII excitation system template.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param vfmax: Maximum field voltage in per unit.
    :param vfmin: Minimum field voltage in per unit.
    :param K0: Regulator gain in pu/pu.
    :param T2: Regulator pole time constant in seconds.
    :param T1: Regulator zero time constant in seconds.
    :param Te: Field circuit time constant in seconds.
    :param Tr: Voltage measurement time constant in seconds.
    :param busFed: True to scale the field circuit input by ``v / v0``.
    :param useWindupGuard: True for non-windup field lag, False for unbounded lag + output limiter.
    :return: AVRtypeIII controller template with ``v``, ``vs``, ``vf0`` inputs and ``vf`` output.
    :raises ValueError: Invalid parameter values or improper zero-pole pair.
    """
    values: tuple[float, ...] = (vfmax, vfmin, K0, T2, T1, Te, Tr)
    if not all(math.isfinite(value) for value in values):
        raise ValueError('AVRtypeIII parameters must be finite')
    elif min(T2, T1, Te, Tr) < 0.0:
        raise ValueError('AVRtypeIII time constants must be nonnegative')
    elif vfmin >= vfmax:
        raise ValueError('AVRtypeIII field limits must satisfy vfmin < vfmax')
    elif T2 == 0.0 and T1 != 0.0:
        raise ValueError('AVRtypeIII requires T1 == 0 when T2 == 0')
    else:
        pass

    template_name: str = 'AVRtypeIII' if name is None else name
    c: ControlRealization = ControlRealization(vf, template_name)

    # Declare runtime parameters matching the AVRtypeIII surface.
    p_vfmax: Var = c.parameter('vfmax', vfmax)
    p_vfmin: Var = c.parameter('vfmin', vfmin)
    p_k0: Var = c.parameter('K0', K0)
    p_t2: Var = c.parameter('T2', T2)
    p_t1: Var = c.parameter('T1', T1)
    p_te: Var = c.parameter('Te', Te)
    p_tr: Var = c.parameter('Tr', Tr)

    # Declare external inputs and equilibrium-locked reference parameters (vref = v, v0 = v).
    v_in: Var = c.input('v', Const(1.0))
    vs_in: Var = c.input('vs', Const(0.0))
    vf0_in: Var = c.input('vf0', Const(1.0))
    vref_var: Var = vf.add_var(f'vref_{template_name}')
    v0_var: Var = vf.add_var(f'v0_{template_name}')
    c.block.event_dict[vref_var] = v_in
    c.block.event_dict[v0_var] = v_in

    # Measurement first-order lag: vm(s) = v(s) / (1 + Tr * s).
    vm: Var = c.lag('vm', v_in, p_tr, Tr, v_in)

    # Parallel lead-lag realization of K0 * (1 + T1 * s) / (1 + T2 * s) on (vref + vs - vm).
    verr: Expr = vref_var + vs_in - vm
    reg_out: Var
    if T2 == 0.0:
        reg_out = c.algebraic('RegulatorOutput', p_k0 * verr, p_k0 * verr)
    else:
        vr_gain: Expr = p_k0 * (Const(1.0) - p_t1 / p_t2)
        vr: Var = c.lag('vr', vr_gain * verr, p_t2, T2, vr_gain * verr)
        reg_out = c.algebraic('RegulatorOutput', vr + p_k0 * (p_t1 / p_t2) * verr, p_k0 * verr)

    # Field command with optional bus-fed scaling (v / v0).
    field_cmd_expr: Expr
    if busFed:
        field_cmd_expr = (reg_out + vf0_in) * (v_in / v0_var)
    else:
        field_cmd_expr = reg_out + vf0_in
    field_cmd: Var = c.algebraic('fieldCommand', field_cmd_expr, vf0_in)

    # Field circuit lag with either non-windup guard or unbounded lag + output limiter.
    vf_init: Expr = sym.hard_sat(vf0_in, p_vfmin, p_vfmax)
    vf_out: Var
    if useWindupGuard:
        vf_out = c.lag('vf', field_cmd, p_te, Te, vf_init, lower=p_vfmin, upper=p_vfmax)
    else:
        vf_state: Var = c.lag('vf_state', field_cmd, p_te, Te, vf0_in)
        vf_out = c.algebraic('vf', sym.hard_sat(vf_state, p_vfmin, p_vfmax), vf_init)

    return c.finish((vf_out,), 'OpenIPSL PSAT AVR Type III excitation system')
