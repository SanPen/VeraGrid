# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Controls/PSSE/OEL/IF_comparisor, copyright
# 2016-2026 Luigi Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Controls/PSSE/OEL/IF_comparisor discrete current comparator."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def add_if_comparisor_stage(
    c: ControlRealization,
    p_signal: Expr,
    high_limit: Expr,
    medium_limit: Expr,
    low_limit: Expr,
    prefix: str = '',
) -> tuple[Var, Var, Var, Var]:
    """Add the four-branch IF_comparisor logic to a controller realization.

    :param c: Target controller realization owning the algebraic variables.
    :param p_signal: Input comparison signal ``p``.
    :param high_limit: High current limit symbol (maps to ``LL = 1 - HighCurrentLimit``).
    :param medium_limit: Medium current limit symbol (maps to ``ML = 1 - MediumCurrentLimit``).
    :param low_limit: Low current limit symbol (maps to ``HL = 1 - LowCurrentLimit``).
    :param prefix: Optional name prefix when embedded in a composite controller.
    :return: Tuple of the four mutually exclusive output variables ``(n1, n2, n3, n4)``.
    """
    # Compute the threshold offsets defined in IF_comparisor.
    ll: Expr = Const(1.0) - high_limit
    ml: Expr = Const(1.0) - medium_limit
    hl: Expr = Const(1.0) - low_limit

    # VeraGrid heaviside(x) is 1 for x > 0 and 0 for x <= 0.
    # Therefore (1 - heaviside(T - p)) is 1 iff p >= T, and heaviside(T - p) is 1 iff p < T.
    ge_hl: Expr = Const(1.0) - sym.heaviside(hl - p_signal)
    lt_hl: Expr = sym.heaviside(hl - p_signal)
    ge_ml: Expr = Const(1.0) - sym.heaviside(ml - p_signal)
    lt_ml: Expr = sym.heaviside(ml - p_signal)
    ge_ll: Expr = Const(1.0) - sym.heaviside(ll - p_signal)

    # Encode the mutually exclusive Modelica if / elseif / elseif / else branches.
    cond1: Expr = ge_hl
    cond2: Expr = (Const(1.0) - cond1) * ge_ml * lt_hl
    cond3: Expr = (Const(1.0) - cond1) * (Const(1.0) - cond2) * ge_ll * lt_ml
    cond4: Expr = Const(1.0) - cond1 - cond2 - cond3

    # Each branch activates exactly one output with its fixed step value.
    n1_expr: Expr = Const(100.0) * cond1
    n2_expr: Expr = Const(-0.1) * cond2
    n3_expr: Expr = Const(-0.2) * cond3
    n4_expr: Expr = Const(-0.5) * cond4

    n1: Var = c.algebraic(prefix + 'n1', n1_expr, n1_expr)
    n2: Var = c.algebraic(prefix + 'n2', n2_expr, n2_expr)
    n3: Var = c.algebraic(prefix + 'n3', n3_expr, n3_expr)
    n4: Var = c.algebraic(prefix + 'n4', n4_expr, n4_expr)
    return (n1, n2, n3, n4)


def build_if_comparisor_template(
    vf: VarFactory,
    name: str | None = None,
    high_current_limit: float = 1.5,
    medium_current_limit: float = 1.2,
    low_current_limit: float = 1.1,
) -> RmsModelTemplate:
    """Build the PSS/E IF_comparisor discrete current comparator template.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param high_current_limit: High current threshold (default 1.5 pu).
    :param medium_current_limit: Medium current threshold (default 1.2 pu).
    :param low_current_limit: Low current threshold (default 1.1 pu).
    :return: One-input, four-output discrete comparator template.
    :raises ValueError: Nonfinite current limit parameter.
    """
    values: tuple[float, float, float] = (
        high_current_limit,
        medium_current_limit,
        low_current_limit,
    )
    if not all(math.isfinite(val) for val in values):
        raise ValueError('IF_comparisor current limits must be finite')
    else:
        pass

    model_name: str = 'IF_comparisor' if name is None else name
    c: ControlRealization = ControlRealization(vf, model_name)

    # Declare input port and threshold parameters.
    p: Var = c.input('p', Const(0.0))
    high_limit: Var = c.parameter('HighCurrentLimit', high_current_limit)
    medium_limit: Var = c.parameter('MediumCurrentLimit', medium_current_limit)
    low_limit: Var = c.parameter('LowCurrentLimit', low_current_limit)

    outputs: tuple[Var, Var, Var, Var] = add_if_comparisor_stage(
        c,
        p,
        high_limit,
        medium_limit,
        low_limit,
    )
    return c.finish(outputs, 'Discrete over-excitation limiter current comparator')
