# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL StateOfChargeLogic, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""State of charge logic for the REECC battery electrical controller."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_state_of_charge_logic_template(
    vf: VarFactory,
    name: str | None = None,
    SOCmin: float = 0.2,
    SOCmax: float = 0.8,
) -> RmsModelTemplate:
    """Build the battery state-of-charge limit flag logic for REECC.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param SOCmin: Minimum allowable state of charge in per unit.
    :param SOCmax: Maximum allowable state of charge in per unit.
    :return: Algebraic logic template outputting ipmax_SOC and ipmin_SOC multipliers.
    :raises ValueError: Nonfinite thresholds or inverted SOCmin > SOCmax.
    """
    if not math.isfinite(SOCmin) or not math.isfinite(SOCmax):
        raise ValueError('StateOfChargeLogic parameters must be finite')
    elif SOCmin > SOCmax:
        raise ValueError('StateOfChargeLogic requires SOCmin <= SOCmax')
    else:
        pass

    instance_name: str = 'StateOfChargeLogic' if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    # Declare allowable state-of-charge thresholds.
    soc_min: Var = c.parameter('SOCmin', SOCmin)
    soc_max: Var = c.parameter('SOCmax', SOCmax)

    # Initialize SOC at the midpoint of the allowable range for standalone equilibrium.
    soc: Var = c.input('SOC', Const(0.5) * (soc_min + soc_max))

    # heaviside(x) is 1 for x > 0 and 0 for x <= 0:
    # ipmax_SOC = 0 when SOC <= SOCmin (i.e. SOC - SOCmin <= 0), else 1.
    # ipmin_SOC = 0 when SOC >= SOCmax (i.e. SOCmax - SOC <= 0), else 1.
    ipmax_soc_expr: Expr = sym.heaviside(soc - soc_min)
    ipmin_soc_expr: Expr = sym.heaviside(soc_max - soc)

    ipmax_soc: Var = c.algebraic('ipmax_SOC', ipmax_soc_expr, ipmax_soc_expr)
    ipmin_soc: Var = c.algebraic('ipmin_SOC', ipmin_soc_expr, ipmin_soc_expr)

    return c.finish((ipmax_soc, ipmin_soc), 'State of charge logic for REECC')
