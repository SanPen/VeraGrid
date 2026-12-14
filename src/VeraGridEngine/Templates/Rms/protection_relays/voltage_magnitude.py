# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL VoltageMagnitude, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Controls.PSSE.Relays.BaseClasses.VoltageMagnitude bus voltage monitor."""
from __future__ import annotations

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_voltage_magnitude_template(
    vf: VarFactory,
    name: str | None = None,
) -> RmsModelTemplate:
    """Build a zero-current bus voltage magnitude measurement block.

    Computes ``V = sqrt(vr^2 + vi^2)`` from the monitored bus rectangular
    phasor voltage components without injecting any current into the bus.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :return: Two-input (``vr``, ``vi``), one-output (``V``) measurement template.
    """
    instance_name: str = "VoltageMagnitude" if name is None else name

    # Monitored bus rectangular voltage inputs, initialized at 1.0 + j0.0 pu.
    vr: Var = vf.add_var(f"vr_{instance_name}", reference=VarPowerFlowReferenceType.Vr)
    vi: Var = vf.add_var(f"vi_{instance_name}", reference=VarPowerFlowReferenceType.Vi)

    # Output voltage magnitude in per unit.
    v_out: Var = vf.add_var(f"V_{instance_name}")
    mag_expr: Expr = sym.sqrt(vr * vr + vi * vi)

    external_mapping: dict[VarPowerFlowReferenceType, Var] = dict()
    external_mapping[VarPowerFlowReferenceType.Vr] = vr
    external_mapping[VarPowerFlowReferenceType.Vi] = vi

    init_eqs: dict[Var, Expr] = dict()
    init_eqs[vr] = Const(1.0)
    init_eqs[vi] = Const(0.0)
    init_eqs[v_out] = mag_expr

    block: Block = Block(
        name=instance_name,
        algebraic_vars=list((v_out,)),
        algebraic_eqs=list((v_out - mag_expr,)),
        in_vars=list((vr, vi)),
        out_vars=list((v_out,)),
        init_eqs=init_eqs,
        external_mapping=external_mapping,
    )

    template: RmsModelTemplate = RmsModelTemplate(name=instance_name)
    template.tpe = DeviceType.NoDevice
    template.block = block
    template.comment = "Bus voltage magnitude at a zero-current pin"
    return template
