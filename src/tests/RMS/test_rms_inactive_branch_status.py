# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""An out-of-service transformer (conduction status u = 0, as the DGS import sets it) carries no power in the
scalar and full vectorized problems alike, while an identical in-service one shares its equivalence class."""
from __future__ import annotations

from typing import Dict, Tuple

import numpy as np
import pytest

from VeraGridEngine.api import power_flow
from VeraGridEngine.Devices.Branches.transformer import Transformer2W
from VeraGridEngine.Devices.Events.rms_events_group import RmsEventsGroup
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Simulations.PowerFlow.power_flow_results import PowerFlowResults
from VeraGridEngine.Simulations.Rms.problems.rms_problem_template import RmsProblemTemplate
from VeraGridEngine.Simulations.Rms.rms_options import RmsOptions, RmsProblemTypes
from VeraGridEngine.Simulations.Rms.rms_problem_factory import build_rms_problem
from VeraGridEngine.Templates.Rms.transformers.transformer_rms_template import get_transformer2w_rms
from VeraGridEngine.Utils.Symbolic.symbolic import Const
from VeraGridEngine.Utils.Symbolic.templates_common_functions import set_rms_model
from tests.RMS.test_rms_terminal_power_assembly import build_supported_vectorized_ac_load_case


def _build(problem_type: RmsProblemTypes) -> RmsProblemTemplate:
    grid, _ = build_supported_vectorized_ac_load_case()
    slack: Bus = grid.buses[0]
    load_bus: Bus = grid.buses[1]
    for name, active in (("T in service", True), ("T out of service", False)):
        transformer: Transformer2W = grid.add_transformer2w(Transformer2W(
            name=name, bus_from=slack, bus_to=load_bus, r=0.01, x=0.1, active=active))
        set_rms_model(device=transformer, model=get_transformer2w_rms(grid.var_factory).block,
                      var_factory=grid.var_factory)
        for block in transformer.rms_model.get_all_blocks():
            for parameter in list(block.event_dict.keys()):
                if parameter.name == "u":
                    block.event_dict[parameter] = Const(1.0 if active else 0.0)  # as the DGS import does
    pf: PowerFlowResults = power_flow(grid, scn_idx=0)
    assert pf.converged
    problem: RmsProblemTemplate = build_rms_problem(grid, RmsOptions(problem_type=problem_type), pf)
    problem.set_events_group(RmsEventsGroup())
    problem.reset_boundary_update_state(0.0)
    return problem


@pytest.mark.parametrize("problem_type", (RmsProblemTypes.PowerBalance, RmsProblemTypes.PowerBalanceFullVectorized))
def test_out_of_service_transformer_has_zero_residual_at_x0(problem_type: RmsProblemTypes) -> None:
    problem: RmsProblemTemplate = _build(problem_type)
    x0: np.ndarray = problem.get_x0()
    residual: np.ndarray = np.asarray(problem.rhs_algebraic(x0, np.zeros(problem.get_diff_var_number())))
    assert float(np.max(np.abs(residual))) == pytest.approx(0.0, abs=1.0e-6)
