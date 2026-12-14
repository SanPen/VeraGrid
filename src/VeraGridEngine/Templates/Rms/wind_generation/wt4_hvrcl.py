# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Wind.PSSE.Submodels.HVRCL, copyright
# 2016-2026 Luigi Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""High voltage reactive current limiter (HVRCL) submodel for PSSE Type 4 wind generators."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_wt4_hvrcl_template(
        vf: VarFactory,
        name: str | None = None,
        VHVRCR: float = 1.2,
        CurHVRCR: float = 0.0,
) -> RmsModelTemplate:
    """Build the PSSE Type 4 high voltage reactive current limiter (HVRCL).

    Clamps reactive current ``Iq`` to ``CurHVRCR`` whenever terminal voltage
    ``Vt`` strictly exceeds ``VHVRCR``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param VHVRCR: Threshold terminal voltage for HVRCL activation in per unit.
    :param CurHVRCR: Reactive current limit applied above ``VHVRCR`` in per unit.
    :return: Two-input, one-output algebraic limiter template.
    :raises ValueError: Nonfinite parameters or nonpositive voltage threshold.
    """
    if not (math.isfinite(VHVRCR) and math.isfinite(CurHVRCR)):
        raise ValueError('HVRCL parameters must be finite')
    elif VHVRCR <= 0.0:
        raise ValueError('HVRCL threshold voltage VHVRCR must be positive')
    else:
        pass

    c: ControlRealization = ControlRealization(vf, 'WT4_HVRCL' if name is None else name)

    # Declare open input ports with nominal equilibrium guesses.
    vt: Var = c.input('Vt', Const(1.0))
    iq: Var = c.input('Iq', Const(0.0))

    # Declare runtime parameters.
    vhvrcr_p: Var = c.parameter('VHVRCR', VHVRCR)
    cur_hvrcr_p: Var = c.parameter('CurHVRCR', CurHVRCR)

    # Switch to CurHVRCR when Vt > VHVRCR; heaviside(x) is 1 for x > 0 and 0 for x <= 0.
    overvoltage: Expr = sym.heaviside(vt - vhvrcr_p)
    iq_out_expr: Expr = overvoltage * cur_hvrcr_p + (Const(1.0) - overvoltage) * iq
    iq_hvrcl: Var = c.algebraic('Iq_HVRCL', iq_out_expr, iq_out_expr)

    return c.finish((iq_hvrcl,), 'PSSE Type 4 wind high voltage reactive current limiter (HVRCL)')
