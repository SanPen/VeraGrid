# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL StepDetector, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Controls.PSSE.Relays.BaseClasses.StepDetector fast signal tracker."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Var


def build_step_detector_template(
    vf: VarFactory,
    name: str | None = None,
    Tj: float = 1e-4,
) -> RmsModelTemplate:
    """Build a first-order fast tracker of an input signal.

    The state ``y`` tracks ``u`` with time constant ``Tj`` so that at an
    instantaneous step of ``u``, ``y`` holds the pre-event value of ``u``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param Tj: Time constant of the fast tracker in seconds (must be >= 1e-6).
    :return: Single-input, single-output fast tracker template.
    :raises ValueError: If ``Tj`` is nonfinite or smaller than ``1e-6``.
    """
    if not math.isfinite(Tj) or Tj < 1e-6:
        raise ValueError("StepDetector time constant Tj must be finite and >= 1e-6")
    else:
        pass

    instance_name: str = "StepDetector" if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    # Declare monitored input signal and tracker time constant.
    u: Var = c.input("u", Const(0.0))
    tj_var: Var = c.parameter("Tj", Tj)

    # First-order lag initialized at the equilibrium input value.
    y: Var = c.lag("y", u, tj_var, Tj, u)
    return c.finish((y,), "Fast tracker of a signal: its value just before an event")
