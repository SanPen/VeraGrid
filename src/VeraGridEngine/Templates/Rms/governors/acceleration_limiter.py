# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL AccelerationLimiter, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Controls/PSSE/TG/BaseClasses/GGOV1/AccelerationLimiter template."""
from __future__ import annotations

import math
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var


def build_acceleration_limiter_template(
    vf: VarFactory,
    name: str | None = None,
    Ka: float = 10.0,
    Ta: float = 0.1,
    DELT: float = 0.005,
) -> RmsModelTemplate:
    """Build the GE GGOV1 and GGOV1DU governor acceleration limiter template.

    Differentiates shaft speed deviation through a filtered derivative
    ``s / (1 + s * Ta)``, compares it against the acceleration setpoint
    ``ASET``, scales by ``Ka * DELT``, and adds the result to ``FSR`` to
    produce ``FSRA``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name, defaulting to ``AccelerationLimiter``.
    :param Ka: Acceleration limiter gain in per unit.
    :param Ta: Acceleration limiter derivative time constant in seconds.
    :param DELT: Simulation time step parameter in seconds.
    :return: Three-input, one-output acceleration limiter template.
    :raises ValueError: Nonfinite parameters or nonpositive derivative time constant.
    """
    # Validate finite parameters and positive derivative filter time constant.
    if not all(math.isfinite(val) for val in (Ka, Ta, DELT)):
        raise ValueError('AccelerationLimiter parameters must be finite')
    elif Ta <= 0.0 or DELT < 0.0:
        raise ValueError('AccelerationLimiter requires Ta > 0 and DELT >= 0')
    else:
        pass

    instance_name: str = 'AccelerationLimiter' if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    # Declare open input ports with equilibrium defaults.
    speed: Var = c.input('SPEED', Const(0.0))
    aset: Var = c.input('ASET', Const(0.0))
    fsr: Var = c.input('FSR', Const(0.0))

    # Declare runtime parameters matching names and defaults.
    ka: Var = c.parameter('Ka', Ka)
    ta: Var = c.parameter('Ta', Ta)
    delt: Var = c.parameter('DELT', DELT)

    # Realize Modelica.Blocks.Continuous.Derivative(k=1, T=Ta, y_start=0)
    # as a washout filter with high-frequency gain 1 / Ta so that
    # y_s8 = (s / (1 + s * Ta)) * SPEED and y_s8(0) = 0 at steady state.
    s8_y: Var = c.washout('s8', speed, ta, Ta, Const(1.0) / ta, speed)

    # Compute acceleration error (ASET - d(SPEED)/dt), scale by Ka * DELT,
    # and add to the governor fuel stroke reference FSR.
    accel_error: Expr = aset - s8_y
    accel_term: Expr = ka * delt * accel_error
    fsra_init: Expr = fsr + ka * delt * aset
    fsra: Var = c.algebraic('FSRA', fsr + accel_term, fsra_init)

    return c.finish((fsra,), 'GE GGOV1/GGOV1DU governor acceleration control')
