# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Controls.Simulink.TG.TurbineTm, copyright
# 2016-2026 Luigi Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Hydraulic turbine model with mechanical torque output (Simulink TG TurbineTm)."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var


def build_simulink_turbine_tm_template(vf: VarFactory, name: str | None = None,
                                       init_Turbine_V1: float = 0.5) -> RmsModelTemplate:
    """Build the Simulink-derived hydraulic turbine template outputting mechanical torque.

    Reproduces ``Electrical.Controls.Simulink.TG.TurbineTm``: water
    flow ``q`` evolves under ``dq/dt = Hs - (q / z)^2`` with ``Hs = 1`` and
    ``Tw = 1``, mechanical power is ``Pm = q * (q / z)^2``, and mechanical
    torque is ``Tm = Pm / Omega``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param init_Turbine_V1: Initial water flow / torque in per unit (must be positive).
    :return: Two-input, one-output hydraulic turbine template.
    :raises ValueError: Nonfinite or nonpositive ``init_Turbine_V1``.
    """
    # Validate init_Turbine_V1 because z initializes to it and divides q.
    if not math.isfinite(init_Turbine_V1) or init_Turbine_V1 <= 0.0:
        raise ValueError('Initial turbine state init_Turbine_V1 must be finite and positive')
    else:
        pass

    instance_name: str = 'SimulinkTurbineTm' if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    # Declare model parameter and input ports (gate opening z and rotor speed Omega).
    init_param: Var = c.parameter('init_Turbine_V1', init_Turbine_V1)
    z: Var = c.input('z', init_param)
    omega: Var = c.input('Omega', Const(1.0))

    # Water flow state q initialized at init_Turbine_V1; head H = (q / z)^2 equals 1 at equilibrium.
    q: Var = vf.add_var(name='q_' + instance_name)
    ratio: Expr = q / z
    head: Var = c.algebraic('Head', ratio * ratio, Const(1.0))

    # Water column dynamics: dq/dt = (1 / Tw) * (Hs - H) with Hs = 1 and Tw = 1.
    c.differential(q, Const(1.0) - head, init_param)

    # Mechanical torque output Tm = (q * H) / Omega.
    pm: Var = c.algebraic('Pm', q * head, init_param)
    tm: Var = c.algebraic('Tm', pm / omega, init_param)

    return c.finish((tm,), 'Hydraulic turbine model with mechanical torque output')
