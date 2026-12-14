# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL ConstantPower, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Controls/PSSE/TG/ConstantPower template."""
from __future__ import annotations

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Var


def build_constant_power_template(
    vf: VarFactory,
    name: str | None = None,
) -> RmsModelTemplate:
    """Build the ``ConstantPower`` feed-through governor template.

    Exposes ``SPEED`` and ``PMECH0`` inputs from ``BaseGovernor`` and passes
    ``PMECH0`` directly through to ``PMECH``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name, defaulting to ``ConstantPower``.
    :return: Two-input, one-output ConstantPower template.
    """
    instance_name: str = 'ConstantPower' if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    # Declare BaseGovernor inputs; SPEED is unused in constant-power feed-through.
    _speed: Var = c.input('SPEED', Const(0.0))
    pmech0: Var = c.input('PMECH0', Const(0.5))

    pmech: Var = c.algebraic('PMECH', pmech0, pmech0)
    return c.finish((pmech,), 'Constant power (feed-through) governor')
