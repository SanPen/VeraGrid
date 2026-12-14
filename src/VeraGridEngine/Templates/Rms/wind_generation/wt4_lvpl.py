# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Wind.PSSE.Submodels.LVPL, copyright
# 2016-2026 Luigi Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Low voltage power logic (LVPL) submodel for PSSE Type 4 wind generators."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_wt4_lvpl_template(
        vf: VarFactory,
        name: str | None = None,
        VLVPL1: float = 0.4,
        VLVPL2: float = 0.9,
        GLVPL: float = 1.22,
) -> RmsModelTemplate:
    """Build the PSSE Type 4 low voltage power logic (LVPL) algebraic block.

    Outputs ``0`` for ``Vt < VLVPL1``, ``1e6`` for ``Vt > VLVPL2``, and the
    linear ramp ``(GLVPL / (VLVPL2 - VLVPL1)) * (Vt - VLVPL1)`` in between.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param VLVPL1: Lower LVPL voltage breakpoint in per unit.
    :param VLVPL2: Upper LVPL voltage breakpoint in per unit.
    :param GLVPL: LVPL ceiling gain at ``VLVPL2``.
    :return: One-input, one-output algebraic logic template.
    :raises ValueError: Nonfinite parameters or unordered voltage breakpoints.
    """
    values: tuple[float, ...] = (VLVPL1, VLVPL2, GLVPL)
    if not all(math.isfinite(value) for value in values):
        raise ValueError('LVPL parameters must be finite')
    elif VLVPL2 <= VLVPL1:
        raise ValueError('LVPL voltage breakpoints must satisfy VLVPL2 > VLVPL1')
    else:
        pass

    c: ControlRealization = ControlRealization(vf, 'WT4_LVPL' if name is None else name)

    # Declare open input port with nominal equilibrium guess.
    vt: Var = c.input('Vt', Const(1.0))

    # Declare runtime parameters.
    vlvpl1_p: Var = c.parameter('VLVPL1', VLVPL1)
    vlvpl2_p: Var = c.parameter('VLVPL2', VLVPL2)
    glvpl_p: Var = c.parameter('GLVPL', GLVPL)

    # Piecewise-linear characteristic: 0 below VLVPL1, 1e6 above VLVPL2,
    # and K * (Vt - VLVPL1) for VLVPL1 <= Vt <= VLVPL2.
    below: Expr = sym.heaviside(vlvpl1_p - vt)
    above: Expr = sym.heaviside(vt - vlvpl2_p)
    mid: Expr = Const(1.0) - below - above
    slope: Expr = glvpl_p / (vlvpl2_p - vlvpl1_p)
    lvpl_expr: Expr = above * Const(1.0e6) + mid * (slope * (vt - vlvpl1_p))
    lvpl_out: Var = c.algebraic('LVPL', lvpl_expr, lvpl_expr)

    return c.finish((lvpl_out,), 'PSSE Type 4 wind low voltage power logic (LVPL)')
