# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Controls.Simulink.TG.TurbinePm, copyright
# 2016-2026 Luigi Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Hydraulic turbine model with mechanical power output (Simulink TG TurbinePm)."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var


def build_simulink_turbine_pm_template(vf: VarFactory, name: str | None = None,
                                       p0: float = 0.5) -> RmsModelTemplate:
    """Build the Simulink-derived hydraulic turbine template outputting mechanical power.

    Reproduces ``Electrical.Controls.Simulink.TG.TurbinePm``: water
    flow ``q`` evolves under ``dq/dt = Hs - (q / z)^2`` with ``Hs = 1`` and
    ``Tw = 1``, and mechanical power is ``Pm = q * (q / z)^2``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param p0: Initial electrical/mechanical power in per unit (must be positive).
    :return: Single-input, single-output hydraulic turbine template.
    :raises ValueError: Nonfinite or nonpositive initial power ``p0``.
    """
    # Validate p0 because z initializes to p0 and appears in the denominator q / z.
    if not math.isfinite(p0) or p0 <= 0.0:
        raise ValueError('Initial power p0 must be finite and positive')
    else:
        pass

    instance_name: str = 'SimulinkTurbinePm' if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    # Declare model parameter and gate-opening input port.
    p0_param: Var = c.parameter('p0', p0)
    z: Var = c.input('z', p0_param)

    # Water flow state q initialized at p0; head H = (q / z)^2 equals 1 at equilibrium.
    q: Var = vf.add_var(name='q_' + instance_name)
    ratio: Expr = q / z
    head: Var = c.algebraic('Head', ratio * ratio, Const(1.0))

    # Water column dynamics: dq/dt = Tw * (Hs - H) with Hs = 1 and Tw = 1.
    c.differential(q, Const(1.0) - head, p0_param)

    # Mechanical power output Pm = q * H.
    pm: Var = c.algebraic('Pm', q * head, p0_param)

    return c.finish((pm,), 'Hydraulic turbine model with mechanical power output')
