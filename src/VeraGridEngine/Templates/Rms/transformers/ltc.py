# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL LTC, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Load tap changing transformer controller from """
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Templates.Rms.transformers.ltc_deadband import ltc_deadband_expression
from VeraGridEngine.Templates.Rms.transformers.ltc_lookup import ltc_lookup_expression
from VeraGridEngine.Templates.Rms.transformers.ltc_quantizer import (
    default_ltc_ratios,
    ltc_quantizer_expression,
)
from VeraGridEngine.Templates.Rms.transformers.ltc_switch import ltc_switch_expression
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var


def build_ltc_template(
    vf: VarFactory,
    name: str | None = None,
    uplim: float = 0.01,
    downlim: float = -0.01,
    ymin: float = 0.88,
    ymax: float = 1.2,
    delay1: float = 1.0,
    delay2: float = 1.0,
    position_no: float = 33.0,
    r0: float = 1.0,
) -> RmsModelTemplate:
    """Build the ``LTC`` symbolic RMS template.

    Composes the voltage error deadband, initial delay limited integrator,
    directional lookup, switching logic, tap-ramp limited integrator, and
    discrete tap quantizer.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param uplim: Upper voltage-error deadband threshold.
    :param downlim: Lower voltage-error deadband threshold.
    :param ymin: Minimum continuous tap ratio.
    :param ymax: Maximum continuous tap ratio.
    :param delay1: Initial delay integrator lower bound magnitude in seconds.
    :param delay2: Subsequent tap-step delay in seconds.
    :param position_no: Number of tap positions across ``[ymin, ymax]``.
    :param r0: Initial transformer tap ratio.
    :return: Single-input, single-output LTC controller template.
    :raises ValueError: Invalid, nonfinite, or out-of-range parameters.
    """
    params: tuple[float, ...] = (uplim, downlim, ymin, ymax, delay1, delay2, position_no, r0)
    if not all(math.isfinite(value) for value in params):
        raise ValueError('LTC parameters must be finite')
    elif downlim > uplim:
        raise ValueError('LTC requires downlim <= uplim')
    elif ymin >= ymax or not ymin <= r0 <= ymax:
        raise ValueError('LTC requires ymin < ymax and ymin <= r0 <= ymax')
    elif delay1 < 0.0 or delay2 <= 0.0 or position_no <= 0.0:
        raise ValueError('LTC requires delay1 >= 0, delay2 > 0 and position_no > 0')
    else:
        pass

    c: ControlRealization = ControlRealization(vf, 'LTC' if name is None else name)
    u: Var = c.input('u', Const(1.0))

    uplim_var: Var = c.parameter('Uplim', uplim)
    downlim_var: Var = c.parameter('Downlim', downlim)
    ymin_var: Var = c.parameter('Ymin', ymin)
    ymax_var: Var = c.parameter('Ymax', ymax)
    delay1_var: Var = c.parameter('delay1', delay1)
    delay2_var: Var = c.parameter('delay2', delay2)
    position_no_var: Var = c.parameter('positionNo', position_no)
    r0_var: Var = c.parameter('r0', r0)

    # Declare the 33 discrete tap ratios used by the internal LTC_quantizer.
    ratio_list: list[Var] = list()
    for index, value in enumerate(default_ltc_ratios(), 1):
        ratio_list.append(c.parameter('Ratio' + str(index), value))
    ratio_vars: tuple[Var, ...] = tuple(ratio_list)

    # 1. Voltage deviation from 1.0 pu setpoint (add with k2=-1 and imSetPoint1=1).
    error_expr: Expr = u - Const(1.0)
    error: Var = c.algebraic('error', error_expr, error_expr)

    # 2. Deadband detector driving the initial delay timer integrator.
    db_expr: Expr = ltc_deadband_expression(error, uplim_var, downlim_var)
    deadband_signal: Var = c.algebraic('deadband_signal', db_expr, db_expr)

    # 3. Initial delay limited integrator (outMin=-delay1, outMax=1, k=1, y_start=-delay1).
    timer_state: Var = c.vf.add_var(name='timer_' + c.name)
    c.differential(timer_state, deadband_signal, -delay1_var, lower=-delay1_var, upper=Const(1.0))

    # 4. Directional lookup (+1, 0, -1) and switch selecting 0 while timer <= 0.
    lookup_expr: Expr = ltc_lookup_expression(error, uplim_var, downlim_var)
    lookup_out: Var = c.algebraic('lookup_out', lookup_expr, lookup_expr)
    switch_expr: Expr = ltc_switch_expression(timer_state, lookup_out, Const(0.0))
    switch_out: Var = c.algebraic('switch_out', switch_expr, switch_expr)

    # 5. Tap-ramp limited integrator (k=(Ymax-Ymin)/(positionNo*delay2), y_start=r0).
    tap_state: Var = c.vf.add_var(name='tap_continuous_' + c.name)
    tap_gain: Expr = (ymax_var - ymin_var) / (position_no_var * delay2_var)
    c.differential(tap_state, tap_gain * switch_out, r0_var, lower=ymin_var, upper=ymax_var)

    # 6. Quantize the continuous tap ratio to the nearest lower discrete tap step.
    quant_expr: Expr = ltc_quantizer_expression(tap_state, ratio_vars)
    r: Var = c.algebraic('r', quant_expr, quant_expr)
    return c.finish((r,), 'Load tap changing transformer branch')
