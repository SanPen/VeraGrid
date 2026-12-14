# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL LTC_quantizer, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Quantizer block for load tap changing transformer implementation."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def default_ltc_ratios() -> tuple[float, ...]:
    """Return the default 33 discrete tap ratios from 0.88 to 1.20.

    :return: Tuple of 33 ascending tap ratios.
    """
    return tuple(round(0.88 + 0.01 * index, 2) for index in range(33))


def ltc_quantizer_expression(p: Expr, ratio_vars: tuple[Var, ...]) -> Expr:
    """Build the symbolic piecewise-constant quantizer expression.

    Matches Modelica's ``if 0.77 <= p and p < Ratio[2] then Ratio[1] ... else
    Ratio[end]`` staircase using strict ``heaviside`` half-open interval
    indicators.

    :param p: Continuous tap ratio input expression.
    :param ratio_vars: Ordered tap ratio parameter symbols (at least 2).
    :return: Symbolic quantized tap ratio expression.
    """
    # Start from the fallback branch (Ratio[end]) and add each half-open bin's offset.
    # For any bin [lower, upper), (1 - heaviside(lower - p)) * heaviside(upper - p)
    # evaluates to 1 iff lower <= p < upper because heaviside(0) == 0.
    result: Expr = ratio_vars[-1]
    bin_count: int = len(ratio_vars) - 1
    for index in range(bin_count):
        lower: Expr = Const(0.77) if index == 0 else ratio_vars[index]
        upper: Expr = ratio_vars[index + 1]
        in_bin: Expr = (Const(1.0) - sym.heaviside(lower - p)) * sym.heaviside(upper - p)
        result = result + (ratio_vars[index] - ratio_vars[-1]) * in_bin
    return result


def build_ltc_quantizer_template(
    vf: VarFactory,
    name: str | None = None,
    ratio: tuple[float, ...] = (
        0.88, 0.89, 0.90, 0.91, 0.92, 0.93, 0.94, 0.95,
        0.96, 0.97, 0.98, 0.99, 1.00, 1.01, 1.02, 1.03,
        1.04, 1.05, 1.06, 1.07, 1.08, 1.09, 1.10, 1.11,
        1.12, 1.13, 1.14, 1.15, 1.16, 1.17, 1.18, 1.19,
        1.20,
    ),
) -> RmsModelTemplate:
    """Build the ``LTC_quantizer`` symbolic RMS template.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param ratio: Ordered tap ratio table (33 entries by default).
    :return: Single-input, single-output quantizer template.
    :raises ValueError: Too few ratios, nonfinite entries, or non-ascending table.
    """
    if len(ratio) < 2:
        raise ValueError('LTC_quantizer requires at least two tap ratios')
    elif not all(math.isfinite(value) for value in ratio):
        raise ValueError('LTC_quantizer ratios must be finite')
    elif any(ratio[index] > ratio[index + 1] for index in range(len(ratio) - 1)):
        raise ValueError('LTC_quantizer ratios must be non-decreasing')
    elif ratio[1] < 0.77:
        raise ValueError('LTC_quantizer second ratio must be at least 0.77')
    else:
        pass

    c: ControlRealization = ControlRealization(vf, 'LTC_quantizer' if name is None else name)
    p: Var = c.input('p', Const(1.0))

    # Declare each discrete tap position as a parameter so the table is inspectable.
    ratio_list: list[Var] = list()
    for index, value in enumerate(ratio, 1):
        ratio_list.append(c.parameter('Ratio' + str(index), value))
    ratio_vars: tuple[Var, ...] = tuple(ratio_list)

    expr: Expr = ltc_quantizer_expression(p, ratio_vars)
    n: Var = c.algebraic('n', expr, expr)
    return c.finish((n,), 'Quantizer block for load tap changing transformer implementation')
