# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Resolve persisted branch measurement ports after assigning RMS models."""
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Var
from VeraGridEngine.enumerations import VarPowerFlowReferenceType


def resolve_deferred_branch_signals(grid: MultiCircuit) -> None:
    """Bind STBSVC branch ports to the current branch model's terminal power.

    :param grid: Grid with assigned RMS branch models.
    :return: None.
    :raises ValueError: If a persisted source or its terminal power is missing.
    """
    branches = {branch.idtag: branch for branch in grid.get_branches(add_hvdc=True)}
    prefix: str = 'STBSVC_BRANCH_'
    for generator in grid.generators:
        block: Block
        for block in generator.rms_model.get_all_blocks():
            if block.name.startswith(prefix):
                fields: list[str] = block.name[len(prefix):].split('_', 1)
                if len(fields) != 2 or fields[0] not in ('F', 'T') or len(block.in_vars) != 1:
                    raise ValueError('Malformed STBSVC branch signal binding')
                else:
                    pass
                branch = branches.get(fields[1], None)
                if branch is None or branch.rms_model.empty():
                    raise ValueError('STBSVC branch signal requires its source branch RMS model')
                else:
                    pass
                ref: VarPowerFlowReferenceType = (VarPowerFlowReferenceType.Pf if fields[0] == 'F'
                                                  else VarPowerFlowReferenceType.Pt)
                power: Var | None = branch.rms_model.external_mapping.get(ref, None)
                if power is None:
                    raise ValueError('STBSVC branch RMS model lacks selected terminal active power')
                else:
                    grid.var_factory.add_network_connection(block.in_vars[0], power)
            else:
                pass
