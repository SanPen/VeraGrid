# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Min_select, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Controls/PSSE/TG/BaseClasses/GGOV1/Min_select template."""
from __future__ import annotations

import math
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_min_select_template(
    vf: VarFactory,
    name: str | None = None,
    nu: int = 0,
    frs0: float = 0.0,
) -> RmsModelTemplate:
    """Build the GGOV1 low-value selector block.

    Outputs the minimum element across ``nu`` scalar input ports ``u1..u{nu}``.
    When ``nu == 0`` (the Modelica default for an unconnected vector port),
    outputs the initial reference ``frs0``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name, defaulting to ``Min_select``.
    :param nu: Nonnegative number of input signals.
    :param frs0: Initial output and default equilibrium value for inputs.
    :return: ``nu``-input, one-output minimum-value selector template.
    :raises ValueError: Negative ``nu`` or nonfinite ``frs0``.
    """
    if nu < 0:
        raise ValueError('Min_select parameter nu must be nonnegative')
    elif not math.isfinite(frs0):
        raise ValueError('Min_select parameter frs0 must be finite')
    else:
        pass

    instance_name: str = 'Min_select' if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)
    frs0_param: Var = c.parameter('frs0', frs0)

    # Fold symbolic minimum across all declared inputs, or output frs0 when nu == 0.
    y_min: Var
    if nu == 0:
        y_min = c.algebraic('yMin', frs0_param, frs0_param)
    else:
        inputs: list[Var] = list()
        for idx in range(1, nu + 1):
            inputs.append(c.input(f'u{idx}', frs0_param))
        min_expr: Expr = inputs[0]
        for signal in inputs[1:]:
            min_expr = sym.min(min_expr, signal)
        y_min = c.algebraic('yMin', min_expr, frs0_param)

    return c.finish((y_min,), 'GGOV1 low-value selector')
