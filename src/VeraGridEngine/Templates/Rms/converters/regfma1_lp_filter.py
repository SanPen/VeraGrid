# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL LPFilter, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""First-order low-pass filter for REGFMA1 control schemes."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Var


def build_regfma1_lp_filter_template(
    vf: VarFactory,
    name: str | None = None,
    Tr: float = 0.01,
    y0val: float = 40.0 / 100.0,
) -> RmsModelTemplate:
    """Build the REGFMA1 LPFilter first-order low-pass filter block.

    Implements ``1 / (1 + s * Tr)`` initialized at ``y0val``. When ``Tr == 0``,
    the stage reduces to a pure algebraic pass-through.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param Tr: Filter time constant in seconds.
    :param y0val: Initial output value in pu on system base.
    :return: First-order low-pass filter template.
    :raises ValueError: Nonfinite parameters or negative time constant.
    """
    if not (math.isfinite(Tr) and math.isfinite(y0val)):
        raise ValueError('LPFilter parameters must be finite')
    elif Tr < 0.0:
        raise ValueError('LPFilter time constant Tr must be nonnegative')
    else:
        pass

    instance_name: str = 'LPFilter' if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    # Declare filter time constant and initial output parameters.
    tr: Var = c.parameter('Tr', Tr)
    y0: Var = c.parameter('y0val', y0val)

    # Expose input signal initialized at equilibrium y0val.
    u: Var = c.input('u', y0)

    # Realize 1 / (1 + s * Tr) lag (or algebraic pass-through when Tr == 0).
    y: Var = c.lag('y', u, tr, Tr, y0)

    return c.finish((y,), 'REGFMA1 first-order low-pass filter')
