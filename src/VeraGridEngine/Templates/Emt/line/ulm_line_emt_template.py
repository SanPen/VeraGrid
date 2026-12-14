# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

"""Symbolic terminal layout for the phase-domain ULM EMT companion."""

from VeraGridEngine.Devices.Dynamic.emt_template import EmtModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Var
from VeraGridEngine.enumerations import DeviceType, EmtLineTypes, VarPowerFlowReferenceType


def get_ulm_line_emt_template(vf: VarFactory, phN: bool = False, phA: bool = True,
                              phB: bool = True, phC: bool = True, name: str = 'ULM line') -> EmtModelTemplate:
    """Define the terminal variables and retained Norton history sources of a ULM line.

    :param vf: Variable factory that owns the symbolic variables.
    :param phN: Include the neutral conductor.
    :param phA: Include phase A.
    :param phB: Include phase B.
    :param phC: Include phase C.
    :param name: Display name of the template.
    :return: Symbolic shell; no fit or history state is attached to it.
    """
    template: EmtModelTemplate = EmtModelTemplate()
    template.tpe = DeviceType.LineDevice
    template.name = name
    template.block.name = EmtLineTypes.ULM.value
    phase_mask: tuple[bool, ...] = (phN, phA, phB, phC)
    from_refs: tuple[VarPowerFlowReferenceType, ...] = (
        VarPowerFlowReferenceType.vf_N, VarPowerFlowReferenceType.vf_A,
        VarPowerFlowReferenceType.vf_B, VarPowerFlowReferenceType.vf_C,
    )
    to_refs: tuple[VarPowerFlowReferenceType, ...] = (
        VarPowerFlowReferenceType.vt_N, VarPowerFlowReferenceType.vt_A,
        VarPowerFlowReferenceType.vt_B, VarPowerFlowReferenceType.vt_C,
    )
    # Keep phase ordering identical at both terminals so the companion can
    # bind each Norton row to exactly one retained current parameter.
    voltages: list[Var] = list()
    for terminal, references in (('f', from_refs), ('t', to_refs)):
        for phase, active, reference in zip(('N', 'A', 'B', 'C'), phase_mask, references):
            if active:
                voltages.append(vf.add_var(name=f'v{terminal}_{phase}', reference=reference))
                current: Var = vf.add_var(name=f'Ih_{terminal}_{phase}')
                template.block.event_dict[current] = vf.add_const(0.0)
            else:
                pass
    template.block.in_vars = voltages
    return template
