# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL AVRTypeII, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""PSAT AVR Type II (IEEE Type I) excitation system."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Templates.Rms.common.simple_lag import add_lag_recovery
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_avr_type_ii_template(
        vf: VarFactory,
        name: str | None = None,
        vrmin: float = -5.0,
        vrmax: float = 5.0,
        useWindupGuard: bool = True,
        Ka: float = 100.0,
        Ta: float = 0.5,
        Kf: float = 0.15,
        Tf: float = 0.1,
        Ke: float = 0.0,
        Te: float = 0.2,
        Tr: float = 0.001,
        Ae: float = 0.0006,
        Be: float = 0.9,
        v0: float = 1.0,
) -> RmsModelTemplate:
    """Build the PSAT AVRTypeII excitation system template.

    Note on ``useWindupGuard=False``: uses ``SimpleLagLim`` which
    resets wound-up lag memory when its derivative reverses beyond a limit.
    Resets are committed at accepted step boundaries.
    The default ``useWindupGuard=True`` uses directional non-windup limits
    matching ``LagLimWindupGuard``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param vrmin: Minimum regulator voltage in per unit.
    :param vrmax: Maximum regulator voltage in per unit.
    :param useWindupGuard: True for non-windup regulator lag, False for windup lag + output limiter.
    :param Ka: Amplifier gain in pu/pu.
    :param Ta: Amplifier time constant in seconds.
    :param Kf: Stabilizer derivative feedback gain in pu/pu.
    :param Tf: Stabilizer time constant in seconds.
    :param Ke: Field circuit integral deviation in pu/pu.
    :param Te: Field circuit time constant in seconds.
    :param Tr: Voltage measurement time constant in seconds.
    :param Ae: First ceiling coefficient.
    :param Be: Second ceiling coefficient.
    :param v0: Initial measured voltage in per unit.
    :return: AVRTypeII controller template with ``v``, ``vref``, ``vf0`` inputs and ``vf``, ``vref0`` outputs.
    :raises ValueError: Invalid parameter values or improper zero-time configurations.
    """
    values: tuple[float, ...] = (vrmin, vrmax, Ka, Ta, Kf, Tf, Ke, Te, Tr, Ae, Be, v0)
    if not all(math.isfinite(value) for value in values):
        raise ValueError('AVRTypeII parameters must be finite')
    elif min(Ta, Tf, Te, Tr) < 0.0:
        raise ValueError('AVRTypeII time constants must be nonnegative')
    elif vrmin >= vrmax:
        raise ValueError('AVRTypeII regulator limits must satisfy vrmin < vrmax')
    elif Ka == 0.0:
        raise ValueError('AVRTypeII amplifier gain Ka must be nonzero')
    elif Tf == 0.0 and Kf != 0.0:
        raise ValueError('AVRTypeII requires Kf == 0 when Tf == 0')
    elif Te == 0.0 and Ke == 0.0:
        raise ValueError('AVRTypeII requires Ke != 0 when Te == 0')
    else:
        pass

    template_name: str = 'AVRTypeII' if name is None else name
    c: ControlRealization = ControlRealization(vf, template_name)

    # Declare runtime parameters matching the AVRTypeII surface.
    p_vrmin: Var = c.parameter('vrmin', vrmin)
    p_vrmax: Var = c.parameter('vrmax', vrmax)
    p_ka: Var = c.parameter('Ka', Ka)
    p_ta: Var = c.parameter('Ta', Ta)
    p_kf: Var = c.parameter('Kf', Kf)
    p_tf: Var = c.parameter('Tf', Tf)
    p_ke: Var = c.parameter('Ke', Ke)
    p_te: Var = c.parameter('Te', Te)
    p_tr: Var = c.parameter('Tr', Tr)
    p_ae: Var = c.parameter('Ae', Ae)
    p_be: Var = c.parameter('Be', Be)
    p_v0: Var = c.parameter('v0', v0)

    # Declare external inputs and equilibrium initialization expressions.
    v_in: Var = c.input('v', p_v0)
    vf0_in: Var = c.input('vf0', Const(1.0))
    vr10_expr: Expr = p_ke * vf0_in + p_ae * sym.exp(p_be * sym.abs(vf0_in)) * vf0_in
    vref0_expr: Expr = p_v0 + vr10_expr / p_ka
    vref_in: Var = c.input('vref', vref0_expr)

    # Measurement first-order lag: vm(s) = v(s) / (1 + Tr * s).
    vm: Var = c.lag('vm', v_in, p_tr, Tr, p_v0)

    # Predeclare field voltage so stabilizing washout and ceiling feedback can reference it.
    vf_out: Var = vf.add_var(f'vf_{template_name}')

    # Rate feedback derivative block: vr2(s) = (Kf * s / (1 + Tf * s)) * vf(s).
    vr2: Var
    if Tf > 0.0:
        vr2 = c.washout('vr2', vf_out, p_tf, Tf, p_kf / p_tf, vf0_in)
    else:
        vr2 = c.algebraic('vr2', Const(0.0), Const(0.0))

    # Voltage error minus rate feedback drives the regulator amplifier lag.
    reg_input: Expr = p_ka * (vref_in - vm - vr2)
    vr1_init: Expr = sym.hard_sat(vr10_expr, p_vrmin, p_vrmax)
    vr1: Var
    if useWindupGuard:
        vr1 = c.lag('vr1', reg_input, p_ta, Ta, vr1_init, lower=p_vrmin, upper=p_vrmax)
    else:
        vr1_state: Var = c.lag('vr1_state', reg_input, p_ta, Ta, vr10_expr)
        vr1 = c.algebraic('vr1', sym.hard_sat(vr1_state, p_vrmin, p_vrmax), vr1_init)
        if Ta > 0.0:
            add_lag_recovery(c.block, vr1_state, reg_input, p_vrmin, p_vrmax,
                             name='RegulatorRecovery_' + template_name)
        else:
            pass

    # Exciter field circuit: Te * der(vf) = vr1 - Ae * exp(Be * |vf|) * vf - Ke * vf.
    ceiling: Expr = p_ae * sym.exp(p_be * sym.abs(vf_out)) * vf_out
    if Te == 0.0:
        c.block.algebraic_vars.append(vf_out)
        c.block.algebraic_eqs.append(vf_out - (vr1 - ceiling) / p_ke)
        c.block.init_eqs[vf_out] = vf0_in
    else:
        c.differential(vf_out, (vr1 - ceiling - p_ke * vf_out) / p_te, vf0_in)

    # Expose initial voltage reference output vref0 = v0 + vr10 / Ka.
    vref0_out: Var = c.algebraic('vref0', vref0_expr, vref0_expr)
    return c.finish((vf_out, vref0_out), 'OpenIPSL PSAT AVR Type II excitation system')
