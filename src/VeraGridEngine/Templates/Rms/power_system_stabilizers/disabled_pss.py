# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL DisabledPSS, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Disabled power system stabilizer (DisabledPSS) with constant zero output."""
from __future__ import annotations

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Var


def build_disabled_pss_template(vf: VarFactory, name: str | None = None) -> RmsModelTemplate:
    """Build the DisabledPSS template with two open inputs and zero output.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :return: Disabled PSS controller template producing constant zero output.
    """
    # Resolve the instance label so generated symbols remain unique across machines.
    instance_name: str = 'DisabledPSS' if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    # Expose both BasePSS input ports so exciters or machines can connect without altering wiring.
    c.input('V_S1', Const(0.0))
    c.input('V_S2', Const(0.0))

    # Fix the stabilizing output to zero algebraically, matching Modelica Constant(k=0).
    vothsg: Var = c.algebraic('VOTHSG', Const(0.0), Const(0.0))

    return c.finish((vothsg,), 'Disabled power system stabilizer with constant zero output')
