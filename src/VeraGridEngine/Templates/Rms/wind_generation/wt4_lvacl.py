# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Wind.PSSE.Submodels.LVACL, copyright
# 2016-2026 Luigi Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Low voltage active current limiter (LVACL) submodel for PSSE Type 4 wind generators."""
from __future__ import annotations

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_wt4_lvacl_template(
        vf: VarFactory,
        name: str | None = None,
) -> RmsModelTemplate:
    """Build the PSSE Type 4 low voltage active current limiter (LVACL).

    Scales active current command ``Ip_LVPL`` to zero below 0.4 pu voltage,
    linearly by ``1.25 * Vt`` between 0.4 pu and 0.8 pu, and passes it
    unattenuated above 0.8 pu.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :return: Two-input, one-output algebraic limiter template.
    """
    c: ControlRealization = ControlRealization(vf, 'WT4_LVACL' if name is None else name)

    # Declare open input ports with nominal equilibrium guesses.
    vt: Var = c.input('Vt', Const(1.0))
    ip_lvpl: Var = c.input('Ip_LVPL', Const(0.0))

    # Piecewise-linear voltage attenuation: 0 for Vt < 0.4, 1.25*Vt*Ip_LVPL for
    # 0.4 <= Vt <= 0.8, and Ip_LVPL for Vt > 0.8.
    below: Expr = sym.heaviside(Const(0.4) - vt)
    above: Expr = sym.heaviside(vt - Const(0.8))
    mid: Expr = Const(1.0) - below - above
    ip_out_expr: Expr = above * ip_lvpl + mid * (ip_lvpl * Const(1.25) * vt)
    ip_lvacl: Var = c.algebraic('Ip_LVACL', ip_out_expr, ip_out_expr)

    return c.finish((ip_lvacl,), 'PSSE Type 4 wind low voltage active current limiter (LVACL)')
