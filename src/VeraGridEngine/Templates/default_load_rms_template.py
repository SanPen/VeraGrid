# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Expr, Var
from VeraGridEngine.enumerations import DeviceType, ParamPowerFlowReferenceType, VarPowerFlowReferenceType


def get_load_rms_template(
        vfactory: VarFactory,
        name: str = "Load rms template",
        pl0_init: float | None = None,
        ql0_init: float | None = None,
) -> RmsModelTemplate:
    """Build the RMS constant-power load model.

    ``Pl0`` and ``Ql0`` remain runtime event parameters. When an optional value
    is unset, the associated Load device supplies its P/Q value through
    ``api_obj_mapping`` and the stored expression is ``Const(None)``. A numeric
    General option omits that mapping and becomes the authoritative baseline
    while preserving event support.

    :param vfactory: Variable factory used by the symbolic model.
    :param name: Model name.
    :param pl0_init: Optional active-power override in p.u.
    :param ql0_init: Optional reactive-power override in p.u.
    :return: RMS load template.
    """
    templ: RmsModelTemplate = RmsModelTemplate()
    templ.tpe = DeviceType.LoadDevice
    templ.name = name

    inputs: list[Var] = list([
        vfactory.add_var("Vm", reference=VarPowerFlowReferenceType.Vm),
        vfactory.add_var("Va", reference=VarPowerFlowReferenceType.Va),
    ])

    Pl0: Var = vfactory.add_var("Pl0")
    Ql0: Var = vfactory.add_var("Ql0")
    Pl: Var = vfactory.add_var("Pl", reference=VarPowerFlowReferenceType.P)
    Ql: Var = vfactory.add_var("Ql", reference=VarPowerFlowReferenceType.Q)

    block: Block = Block()

    # Each event parameter has exactly one initial source. Without an explicit
    # option the Load device supplies it through api_obj_mapping; otherwise the
    # selected numeric literal is stored directly.
    pl0_expression: Expr
    ql0_expression: Expr
    if pl0_init is None:
        pl0_expression = vfactory.add_const(None)
    else:
        pl0_expression = vfactory.add_const(pl0_init)
    if ql0_init is None:
        ql0_expression = vfactory.add_const(None)
    else:
        ql0_expression = vfactory.add_const(ql0_init)
    block.event_dict[Pl0] = pl0_expression
    block.event_dict[Ql0] = ql0_expression

    block.algebraic_vars = list([Pl, Ql])
    block.algebraic_eqs = list([Pl - Pl0, Ql - Ql0])

    block.in_vars = inputs
    block.out_vars = list([Pl, Ql])

    block.name = name

    templ.block.children.append(block)

    templ.block.external_mapping = dict({
        VarPowerFlowReferenceType.Va: inputs[1],
        VarPowerFlowReferenceType.Vm: inputs[0],
        VarPowerFlowReferenceType.P: Pl,
        VarPowerFlowReferenceType.Q: Ql,
    })

    # The static Load.P/Q values establish the default baseline, while the
    # event_dict ownership above keeps both references mutable. An explicit
    # template option remains authoritative and therefore omits only that
    # variable's device mapping.
    block.api_obj_mapping = dict()
    if pl0_init is None:
        block.api_obj_mapping[ParamPowerFlowReferenceType.Pl0] = Pl0
    else:
        pass
    if ql0_init is None:
        block.api_obj_mapping[ParamPowerFlowReferenceType.Ql0] = Ql0
    else:
        pass
    templ.block.in_vars = inputs
    templ.block.out_vars = list([Pl, Ql])

    return templ
