# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL MechaBlk, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""MechaBlk mechanical shaft model for PSAT Type 3 wind turbines."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_psat_type3_mecha_blk_template(
        vf: VarFactory,
        name: str | None = None,
        Sbase: float = 100000000.0,
        Pnom: float = 10000000.0,
        Hm: float = 0.3,
        Pc: float = 0.016,
) -> RmsModelTemplate:
    """Build the PSAT Type-3 single-mass mechanical shaft block.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param Sbase: System base apparent power in VA.
    :param Pnom: Nominal turbine power in VA.
    :param Hm: Rotor inertia constant in seconds.
    :param Pc: Initial active power from power flow in pu.
    :return: Two-input, one-output mechanical shaft template.
    :raises ValueError: Invalid or non-positive mechanical parameters.
    """
    values: tuple[float, ...] = (Sbase, Pnom, Hm, Pc)
    if not all(math.isfinite(value) for value in values):
        raise ValueError('MechaBlk parameters must be finite')
    elif min(Sbase, Pnom, Hm) <= 0.0:
        raise ValueError('MechaBlk Sbase, Pnom, and Hm must be positive')
    else:
        pass

    template_name: str = 'MechaBlk' if name is None else name
    c: ControlRealization = ControlRealization(vf, template_name)

    # Declare parameters for inertia and initial speed calculation.
    sbase_var: Var = c.parameter('Sbase', Sbase)
    pnom_var: Var = c.parameter('Pnom', Pnom)
    hm_var: Var = c.parameter('Hm', Hm)
    pc_var: Var = c.parameter('Pc', Pc)

    # Declare mechanical and electrical torque inputs, initialized to equilibrium.
    tm: Var = c.input('Tm', pc_var)
    tel: Var = c.input('Tel', pc_var)

    # Compute initial shaft speed using the piecewise PSAT speed-power curve.
    omega_init: Expr = sym.hard_sat(
        Const(0.5) * pc_var * sbase_var / pnom_var + Const(0.5),
        Const(0.5),
        Const(1.0),
    )

    # Integrate net accelerating torque over 2*Hm.
    omega_state: Var = vf.add_var(name=f'omega_m_{template_name}')
    omega_m: Var = c.differential(
        omega_state,
        (tm - tel) / (Const(2.0) * hm_var),
        omega_init,
    )

    return c.finish((omega_m,), 'OpenIPSL PSAT Type 3 MechaBlk shaft inertia model')
