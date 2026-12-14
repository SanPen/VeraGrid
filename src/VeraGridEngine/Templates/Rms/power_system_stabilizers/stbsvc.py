# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL STBSVC, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Two-input supplementary control for a static var compensator."""
from __future__ import annotations

import math
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_stbsvc_template(vf: VarFactory, name: str | None = None,
                          gains: tuple[float, float, float] = (1., 1., 1.),
                          first_times: tuple[float, float, float] = (1., 1., 1.),
                          second_times: tuple[float, float, float] = (1., 1., 1.),
                          washout_times: tuple[float, float] = (1., 1.),
                          output_limit: float = 2.) -> RmsModelTemplate:
    """Build the two filtered inputs, common washout and output limiter.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param gains: First input, second input and output gains.
    :param first_times: First input lag, lead and phase lag in seconds.
    :param second_times: Second input lag, lead and phase lag in seconds.
    :param washout_times: Washout numerator and denominator times in seconds.
    :param output_limit: Symmetric absolute output limit.
    :return: Two-input, one-output controller template.
    :raises ValueError: Invalid coefficients or nonpositive washout denominator.
    """
    values: tuple[float, ...] = (*gains, *first_times, *second_times, *washout_times, output_limit)
    if not all(math.isfinite(value) for value in values):
        raise ValueError('STBSVC coefficients must be finite')
    elif min(*first_times, *second_times, *washout_times, output_limit) < 0 or washout_times[1] == 0:
        raise ValueError('STBSVC times and output limit must be nonnegative and washout lag positive')
    else:
        pass
    c: ControlRealization = ControlRealization(vf, 'STBSVC' if name is None else name)
    inputs: tuple[Var, Var] = (c.input('Signal1Pu', Const(0.)), c.input('Signal2Pu', Const(0.)))
    phases: list[Var] = list()
    input_gains: list[Var] = list()
    for index, (signal, gain, times) in enumerate(zip(inputs, gains[:2], (first_times, second_times)), 1):
        prefix: str = 'Input' + str(index)
        k: Var = c.parameter(prefix + 'Gain', gain)
        input_gains.append(k)
        lag: Var = c.parameter(prefix + 'Lag', times[0])
        lead: Var = c.parameter(prefix + 'Lead', times[1])
        phase_lag: Var = c.parameter(prefix + 'PhaseLag', times[2])
        filtered: Var = c.lag(prefix + 'Filtered', k * signal, lag, times[0], k * signal)
        phases.append(c.lead_lag(prefix + 'Phase', filtered, lead, phase_lag, times[1], times[2], k * signal))
    numerator: Var = c.parameter('WashoutNumerator', washout_times[0])
    denominator: Var = c.parameter('WashoutDenominator', washout_times[1])
    gain_out: Var = c.parameter('OutputGain', gains[2])
    limit: Var = c.parameter('OutputLimit', output_limit)
    combined: Expr = phases[0] + phases[1]
    initial: Expr = inputs[0] * input_gains[0] + inputs[1] * input_gains[1]
    washed: Var = c.washout('Washout', combined, denominator, washout_times[1], numerator / denominator, initial)
    output: Var = c.algebraic('OutputPu', sym.hard_sat(gain_out * washed, -limit, limit), Const(0.))
    return c.finish((output,), 'Two-input static var compensator stabilizer')
