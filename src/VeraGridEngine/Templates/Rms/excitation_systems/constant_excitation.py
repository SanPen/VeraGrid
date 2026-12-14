# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL ConstantExcitation, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""ConstantExcitation feed-through excitation model."""
from __future__ import annotations

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Var


def build_constant_excitation_template(
    vf: VarFactory,
    name: str | None = None,
) -> RmsModelTemplate:
    """Build the ConstantExcitation template.

    Extends ``BaseExciter`` by feeding ``EFD0`` directly through to ``EFD``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :return: BaseExciter-compatible feed-through template.
    """
    label: str = "ConstantExcitation" if name is None else name
    c: ControlRealization = ControlRealization(vf, label)

    # Expose standard BaseExciter input ports.
    ecomp: Var = c.input("ECOMP", Const(1.0))
    vothsg: Var = c.input("VOTHSG", Const(0.0))
    vuel: Var = c.input("VUEL", Const(0.0))
    voel: Var = c.input("VOEL", Const(0.0))
    xadifd: Var = c.input("XADIFD", Const(0.0))
    efd0: Var = c.input("EFD0", Const(1.0))
    _ = (ecomp, vothsg, vuel, voel, xadifd)

    # Feed through EFD0 directly to EFD.
    efd: Var = c.algebraic("EFD", efd0, efd0)
    return c.finish((efd,), "Constant Excitation (feed through)")
