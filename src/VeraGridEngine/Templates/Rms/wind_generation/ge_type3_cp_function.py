# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Wind.GE.Type_3.Turbine.Cp_function,
# copyright 2016-2026 Luigi Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Aerodynamic power coefficient (Cp) polynomial block for GE Type 3 wind turbine."""
from __future__ import annotations

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Templates.Rms.wind_generation.ge_type3_multi_powers import build_multi_powers_expressions
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var


def build_ge_type3_cp_function_template(
        vf: VarFactory,
        name: str | None = None,
) -> RmsModelTemplate:
    """Build the ``Wind.GE.Type_3.Turbine.Cp_function`` template.

    Evaluates the 5x5 bivariate polynomial ``Cp(Lambda, Theta)`` using the
    GE Type 3 aerodynamic coefficient matrix.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :return: Two-input, one-output power coefficient template.
    """
    ctrl: ControlRealization = ControlRealization(vf, 'Cp_function' if name is None else name)
    lambda_in: Var = ctrl.input('Lambda', Const(8.0))
    theta_in: Var = ctrl.input('Theta', Const(0.0))

    lambda_powers: tuple[Expr, Expr, Expr, Expr, Expr] = build_multi_powers_expressions(lambda_in)
    theta_powers: tuple[Expr, Expr, Expr, Expr, Expr] = build_multi_powers_expressions(theta_in)

    # GE Type 3 polynomial coefficient matrix K[i][j] for Theta^i * Lambda^j.
    k_matrix: tuple[tuple[float, ...], ...] = (
        (-0.41909, 0.21808, -0.012406, -0.00013365, 0.000011524),
        (-0.067606, 0.060405, -0.013934, 0.0010683, -0.000023895),
        (0.015727, -0.010996, 0.0021495, -0.00014855, 0.0000027937),
        (-0.00086018, 0.00057051, -0.00010479, 0.0000059924, -0.000000089194),
        (0.000014788, -0.0000094839, 0.0000016167, -0.000000071535, 0.00000000049686),
    )

    cp_expr: Expr = Const(0.0)
    for row_idx, row in enumerate(k_matrix):
        row_sum: Expr = Const(0.0)
        for col_idx, coeff in enumerate(row):
            row_sum = row_sum + Const(coeff) * lambda_powers[col_idx]
        cp_expr = cp_expr + row_sum * theta_powers[row_idx]

    y_out: Var = ctrl.algebraic('y', cp_expr, cp_expr)
    return ctrl.finish((y_out,), 'Aerodynamic power coefficient polynomial block (Cp_function)')
