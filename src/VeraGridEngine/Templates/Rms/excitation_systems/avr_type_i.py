# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL AVRTypeI, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""PSAT AVR Type I (IEEE Type II) excitation system."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_avr_type_i_template(
        vf: VarFactory,
        name: str | None = None,
        vrmax: float = 7.57,
        vrmin: float = 0.0,
        K0: float = 7.04,
        T1: float = 6.67,
        T2: float = 1.0,
        T3: float = 1.0,
        T4: float = 1.0,
        Te: float = 0.4,
        Tr: float = 0.05,
        Ae: float = 0.0006,
        Be: float = 0.9,
        v0: float = 1.0,
) -> RmsModelTemplate:
    """Build the PSAT AVRTypeI excitation system template.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param vrmax: Maximum regulator voltage in per unit.
    :param vrmin: Minimum regulator voltage in per unit.
    :param K0: Regulator gain in pu/pu.
    :param T1: First pole time constant in seconds.
    :param T2: First zero time constant in seconds.
    :param T3: Second pole time constant in seconds.
    :param T4: Second zero time constant in seconds.
    :param Te: Field circuit time constant in seconds.
    :param Tr: Voltage measurement time constant in seconds.
    :param Ae: First ceiling coefficient.
    :param Be: Second ceiling coefficient.
    :param v0: Initial terminal voltage in per unit.
    :return: AVRTypeI controller template with ``v``, ``vref``, ``vf0`` inputs and ``vf``, ``vref0`` outputs.
    :raises ValueError: Invalid parameter values, negative times, or improper zero-pole pairs.
    """
    values: tuple[float, ...] = (vrmax, vrmin, K0, T1, T2, T3, T4, Te, Tr, Ae, Be, v0)
    if not all(math.isfinite(value) for value in values):
        raise ValueError('AVRTypeI parameters must be finite')
    elif min(T1, T2, T3, T4, Te, Tr) < 0.0:
        raise ValueError('AVRTypeI time constants must be nonnegative')
    elif vrmin >= vrmax:
        raise ValueError('AVRTypeI regulator limits must satisfy vrmin < vrmax')
    elif K0 == 0.0:
        raise ValueError('AVRTypeI regulator gain K0 must be nonzero')
    elif T1 == 0.0 and T2 != 0.0:
        raise ValueError('AVRTypeI requires T2 == 0 when T1 == 0')
    elif T3 == 0.0 and T4 != 0.0:
        raise ValueError('AVRTypeI requires T4 == 0 when T3 == 0')
    else:
        pass

    template_name: str = 'AVRTypeI' if name is None else name
    c: ControlRealization = ControlRealization(vf, template_name)

    # Declare runtime parameters matching the AVRTypeI surface.
    p_vrmax: Var = c.parameter('vrmax', vrmax)
    p_vrmin: Var = c.parameter('vrmin', vrmin)
    p_k0: Var = c.parameter('K0', K0)
    p_t1: Var = c.parameter('T1', T1)
    p_t2: Var = c.parameter('T2', T2)
    p_t3: Var = c.parameter('T3', T3)
    p_t4: Var = c.parameter('T4', T4)
    p_te: Var = c.parameter('Te', Te)
    p_tr: Var = c.parameter('Tr', Tr)
    p_ae: Var = c.parameter('Ae', Ae)
    p_be: Var = c.parameter('Be', Be)
    p_v0: Var = c.parameter('v0', v0)

    # Declare external inputs and equilibrium initialization expressions.
    v_in: Var = c.input('v', p_v0)
    vf0_in: Var = c.input('vf0', Const(1.0))
    vr0_expr: Expr = vf0_in + p_ae * sym.exp(p_be * sym.abs(vf0_in)) * vf0_in
    vref0_expr: Expr = p_v0 + vr0_expr / p_k0
    vref_in: Var = c.input('vref', vref0_expr)

    # Measurement first-order lag: vm(s) = v(s) / (1 + Tr * s).
    vm: Var = c.lag('vm', v_in, p_tr, Tr, p_v0)

    # Voltage error and cascaded lead-lag regulator transfer function.
    verr: Expr = vref_in - vm
    stage1: Var = c.lead_lag('LeadLag1', p_k0 * verr, p_t2, p_t1, T2, T1, vr0_expr)
    stage2: Var = c.lead_lag('LeadLag2', stage1, p_t4, p_t3, T4, T3, vr0_expr)

    # Static regulator output limiter (placed after the transfer function in AVRTypeI).
    vr_lim: Var = c.algebraic('vr', sym.hard_sat(stage2, p_vrmin, p_vrmax), sym.hard_sat(vr0_expr, p_vrmin, p_vrmax))

    # Field circuit lag with exponential ceiling feedback: Te * der(vf) = vr - Ae * exp(Be * |vf|) * vf - vf.
    vf_out: Var = vf.add_var(f'vf_{template_name}')
    ceiling: Expr = p_ae * sym.exp(p_be * sym.abs(vf_out)) * vf_out
    c.lag('vf', vr_lim - ceiling, p_te, Te, vf0_in, output=vf_out)

    # Expose initial voltage reference output vref0 = v0 + vr0 / K0.
    vref0_out: Var = c.algebraic('vref0', vref0_expr, vref0_expr)
    return c.finish((vf_out, vref0_out), 'OpenIPSL PSAT AVR Type I excitation system')
