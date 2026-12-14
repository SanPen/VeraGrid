# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Wind.GE.Type_3.Turbine.Multi_Powers,
# copyright 2016-2026 Luigi Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Power-series multiplexer block for GE Type 3 wind turbine Cp evaluation."""
from __future__ import annotations

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var


def build_multi_powers_expressions(u1: Expr) -> tuple[Expr, Expr, Expr, Expr, Expr]:
    """Compute ``(1, u1, u1^2, u1^3, u1^4)`` for a scalar input expression.

    :param u1: Scalar input expression.
    :return: Five-tuple of monomials from degree 0 to degree 4.
    """
    u2: Expr = u1 * u1
    u3: Expr = u2 * u1
    u4: Expr = u3 * u1
    return (Const(1.0), u1, u2, u3, u4)


def build_ge_type3_multi_powers_template(
        vf: VarFactory,
        name: str | None = None,
) -> RmsModelTemplate:
    """Build the ``Wind.GE.Type_3.Turbine.Multi_Powers`` template.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :return: One-input, five-output power-series multiplexer template.
    """
    ctrl: ControlRealization = ControlRealization(vf, 'Multi_Powers' if name is None else name)
    u1_in: Var = ctrl.input('u1', Const(1.0))

    powers: tuple[Expr, Expr, Expr, Expr, Expr] = build_multi_powers_expressions(u1_in)
    outputs: list[Var] = list()
    for idx, expr in enumerate(powers, 1):
        out_var: Var = ctrl.algebraic(f'y{idx}', expr, expr)
        outputs.append(out_var)

    return ctrl.finish(tuple(outputs), 'Power-series multiplexer block (Multi_Powers)')
